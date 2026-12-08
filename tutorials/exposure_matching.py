"""Match a simulated adult six-month concentration in the TRUST weight bands."""

import argparse
from dataclasses import dataclass
from math import isclose
from pathlib import Path

import qspquest

MODEL_FILE = Path(__file__).with_name("faust_2026_azd7442_pediatric_pk.qsp")
DAYS_PER_MONTH = 30.45
SIX_MONTHS_DAYS = 6 * DAYS_PER_MONTH


@dataclass(frozen=True)
class Scenario:
    weight_kg: float
    age_months: float
    study_dose_mg: float
    infusion_minutes: float | None = None
    thigh_injection: bool = False

    @property
    def route(self) -> str:
        return "IM" if self.infusion_minutes is None else "IV"


ADULT = Scenario(weight_kg=70, age_months=480, study_dose_mg=600)
PEDIATRIC = (
    ("1.5 to <5", Scenario(3.5, 0, 60, thigh_injection=True)),
    ("1.5 to <5", Scenario(3.5, 0, 50, infusion_minutes=7)),
    ("5 to <15", Scenario(10.1, 24, 150, thigh_injection=True)),
    ("5 to <15", Scenario(10.1, 24, 110, infusion_minutes=10)),
    ("15 to <40", Scenario(25.1, 96, 300, infusion_minutes=15)),
    ("40 and up", Scenario(55.6, 168, 600, thigh_injection=True)),
    ("40 and up", Scenario(55.6, 168, 440, infusion_minutes=25)),
)


def run_scenario(model, case, dose_mg, times):
    if case.infusion_minutes is None:
        dose = qspquest.bolus("depot", dose_mg, "mg", at=0, time_unit="d")
    else:
        dose = qspquest.infusion(
            "central", dose_mg, "mg", at=0, time_unit="d",
            duration=case.infusion_minutes / (24 * 60),
        )

    request = qspquest.run_request(
        end=SIX_MONTHS_DAYS, times=times, time_unit="d",
        side="post", administrations=[dose], rtol=1e-10, atol=1e-11,
    )
    # Term gestation contributes 280 days to postmenstrual age at dose.
    request["regimen"]["covariates"] = {
        "body_weight": qspquest.quantity(case.weight_kg, "kg"),
        "postmenstrual_age_at_dose": qspquest.quantity(280 + case.age_months * DAYS_PER_MONTH, "d"),
        "thigh_injection": qspquest.quantity(float(case.thigh_injection), "1"),
    }
    return {x["name"]: x for x in model.run(request)["outputs"]}


def six_month_readouts(model, case, dose_mg):
    outputs = run_scenario(model, case, dose_mg, [SIX_MONTHS_DAYS])
    concentration = outputs["concentration"]
    auc = outputs["auc"]
    if concentration["unit"] != "mg/L" or auc["unit"] != "mg.d/L":
        raise ValueError("Expected total serum concentration in mg/L and AUC in mg.d/L")
    return concentration["values"][0], auc["values"][0]


def plot_curves(model, matches, target, path):
    import matplotlib

    matplotlib.use("Agg")
    from matplotlib import pyplot as plt

    times = sorted({
        0.0, 0.25, 0.5, *range(1, int(SIX_MONTHS_DAYS) + 1), SIX_MONTHS_DAYS,
        *(case.infusion_minutes / (24 * 60) for _, case, _ in matches if case.infusion_minutes is not None),
    })
    adult = run_scenario(model, ADULT, ADULT.study_dose_mg, times)["concentration"]["values"]
    bands = dict.fromkeys(band for band, _, _ in matches)
    fig, axes = plt.subplots(2, 2, figsize=(9.2, 6.2), sharex=True, sharey=True, layout="constrained")
    routes = {
        "IM": ("#0f766e", "--"),
        "IV": ("#a54c1a", "-."),
    }
    for ax, band in zip(axes.flat, bands, strict=True):
        ax.plot(times, adult, color="#243445", lw=2.1, label="Adult · 600 mg IM")
        for weight_band, case, dose in matches:
            if weight_band == band:
                concentration = run_scenario(model, case, dose, times)["concentration"]["values"]
                color, linestyle = routes[case.route]
                ax.plot(times, concentration, color=color, linestyle=linestyle,
                        lw=2.1, label=f"Matched pediatric {case.route}")
        ax.axvline(SIX_MONTHS_DAYS, color="#697483", ls=":", lw=1.1)
        ax.plot(SIX_MONTHS_DAYS, target, "D", color="#243445", markerfacecolor="white",
                markersize=5, markeredgewidth=1.4, label=f"Six-month target · {target:.2f} mg/L")
        ax.set_title("≥40 kg" if band == "40 and up" else f"{band} kg", loc="left", weight="semibold")
        ax.set(xlim=(0, 193), xticks=[0, 30, 60, 90, 120, 150, SIX_MONTHS_DAYS],
               xticklabels=["0", "30", "60", "90", "120", "150", "182.7"])
        ax.spines[["top", "right"]].set_visible(False)
        ax.grid(axis="y", color="#dce1e6", linewidth=0.7)
        ax.set_axisbelow(True)
    axes[0, 0].set_ylim(bottom=0)
    fig.supxlabel("Time after dose (days)")
    fig.supylabel("Combined serum AZD7442 (mg/L)")
    fig.legend(*axes[0, 0].get_legend_handles_labels(), loc="outside upper center", ncols=2, frameon=False)
    fig.savefig(path, dpi=180, facecolor="white")
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--plot", type=Path, metavar="PNG", help="Save the concentration curves (requires Matplotlib)")
    args = parser.parse_args()
    model = qspquest.CompiledModel(MODEL_FILE.read_text(encoding="utf-8"))
    target, adult_auc = six_month_readouts(model, ADULT, ADULT.study_dose_mg)
    print(f"Adult simulated target at day {SIX_MONTHS_DAYS:.1f}: {target:.4f} mg/L")
    print(f"Adult AUC to six months: {adult_auc:.0f} mg·day/L\n")
    header = (
        f"{'Band (kg)':<12} {'Route':<5} {'Plan mg':>8} {'Plan C6':>9}"
        f" {'Match mg':>9} {'Match C6':>9} {'AUC ratio':>9}"
    )
    print(header)
    matches = []
    for band, case in PEDIATRIC:
        study_c6, _ = six_month_readouts(model, case, case.study_dose_mg)
        # The PK equations are linear in dose for a fixed case and route.
        matched_dose = case.study_dose_mg * target / study_c6
        matched_c6, matched_auc = six_month_readouts(model, case, matched_dose)
        if not isclose(matched_c6, target, rel_tol=2e-7):
            raise RuntimeError(f"Six-month concentration did not match for {band} kg {case.route}")
        matches.append((band, case, matched_dose))
        print(f"{band:<12} {case.route:<5} {case.study_dose_mg:8.0f} {study_c6:9.4f}"
              f" {matched_dose:9.2f} {matched_c6:9.4f} {matched_auc / adult_auc:9.3f}")

    if args.plot is not None:
        plot_curves(model, matches, target, args.plot)


if __name__ == "__main__":
    main()
