# Match six-month AZD7442 concentrations across weight bands

Use QSPQuest to turn a simulated adult concentration into a target for
pediatric weight-band scenarios. The historical TRUST study used serum
concentration at six months after a single adult 600 mg intramuscular (IM)
dose to guide selection of pediatric IM and intravenous (IV) doses. This
tutorial works through the same endpoint with one representative subject per
band. Use these calculations for research training. [TRUST §2.2 and Table 1](https://doi.org/10.1111/cts.70791)

## Set up and run

Use Python 3.10 or later. From the QSPQuest model-library checkout or source
distribution, run the [example script](exposure_matching.py). The accompanying
[QSPQuest model](faust_2026_azd7442_pediatric_pk.qsp) contains the deterministic
combined-serum PK equations. The script requires only the QSPQuest Python
package.

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install qspquest==0.1.1
python tutorials/exposure_matching.py
```

## Simulate the adult target

The example gives 600 mg total AZD7442 to a representative 70 kg adult
through the IM depot, using the adult model’s gluteal reference. It observes
combined serum concentration at day **182.7**, using 30.45 days per month.
This produces **14.3467 mg/L** (the same numeric value in µg/mL) and an area
under the curve (AUC) to six months of approximately **6,487 mg·day/L**. The
target is a prediction for the chosen adult inputs. [Adult PK model](https://doi.org/10.1128/aac.01587-23)

## Calculate and verify each match

The pediatric runs use term gestation, fixed representative weights, and
postmenstrual age that advances after dose. The example uses a maturation
function estimated for nirsevimab to modify systemic clearance. The 3.5 kg
newborn is an extrapolation into the planned lowest band, which enrolled no
participants. The other inputs pair the study’s weight-band medians of 10.1,
25.1, and 55.6 kg with illustrative ages of 24 months, 8 years, and 14 years.
The script uses the thigh effect for pediatric IM inputs and representative
infusion durations within the study’s 7–25 minute range. [TRUST §§2.1–2.2 and Table 2](https://doi.org/10.1111/cts.70791) ·
[Nirsevimab maturation model](https://doi.org/10.1002/jcph.2401)

The adult model’s thigh effect is an empirical site coefficient. Applied
uncapped, it gives a thigh IM bioavailability of `0.671 × exp(0.416) ≈ 1.017`,
slightly above a physical fraction of 1. Its use for children is an
assumption. Concentration is proportional to bioavailability, so capping it
at 1 would raise the three pediatric IM matched amounts by about 1.7%. The IV
rows, the adult gluteal target and the AUC ratios would be unchanged.
[Adult PK model](https://doi.org/10.1128/aac.01587-23)

1. Select the weight, age and route. Use the depot for IM and a timed infusion
   into the central compartment for IV.
2. Run the historical planned amount as a probe. Read the combined serum
   concentration at the same six-month time point.
3. Multiply the probe dose by the adult target divided by the probe
   concentration. This scaling is exact for the linear dose response in
   this model with the other inputs fixed.
4. Simulate again at the unrounded matched dose and check that it reaches
   the adult target.

For the 10.1 kg IV example, the 110 mg probe gives **13.9297 mg/L** at six
months. The matched amount is `110 × 14.3467 / 13.9297 ≈ 113.29 mg`.

## Read the output

Both concentration columns are simulated. The study amount comes from
Table 1. The matched amount is the result of the calculation above. The AUC
ratio divides pediatric AUC at the matched amount by adult AUC over the
same six months. The two lowest-band rows are extrapolations without
observations from that band in TRUST.

| Weight band (kg) | Route | TRUST planned (mg) | C6 at planned dose (mg/L) | Matched amount (mg) | Matched AUC / adult AUC |
| --- | --- | ---: | ---: | ---: | ---: |
| 1.5 to <5 | IM | 60 | 47.3753 | 18.17 | 0.990 |
| 1.5 to <5 | IV | 50 | 36.1297 | 19.85 | 1.097 |
| 5 to <15 | IM | 150 | 21.7715 | 98.85 | 1.441 |
| 5 to <15 | IV | 110 | 13.9297 | 113.29 | 1.651 |
| 15 to <40 | IV | 300 | 16.5748 | 259.67 | 1.545 |
| ≥40 | IM | 600 | 24.8384 | 346.56 | 1.063 |
| ≥40 | IV | 440 | 16.2617 | 388.19 | 1.193 |

All seven matched runs report **14.3467 mg/L** in the `Match C6` column.
Several accumulate substantially more AUC than the adult run. In the 5 to
<15 kg IV example, matching the end concentration produced 65% higher AUC.
The target time and the exposure metric therefore matter when comparing
regimens.

### Compare the concentration curves

![Four panels compare adult and matched pediatric AZD7442 concentration curves. All meet the marked 14.35 mg/L target at day 182.7. Most pediatric IV curves are higher earlier.](exposure-matching.png)

Each panel repeats the adult 600 mg IM curve on the same linear
concentration scale. The 1.5 to <5 kg panel shows the newborn extrapolation.
The diamond marks the shared six-month target. In the 5 to <15 kg band,
both matched pediatric curves rise above the adult
curve early, leaving more area under the curve by the time they converge.
The IV infusions last minutes, so their initial rises appear nearly
vertical on the six-month axis.

To regenerate the figure, install the optional plotting dependency and
rerun the same example with an output path.

```sh
python -m pip install matplotlib==3.10.8
python tutorials/exposure_matching.py --plot exposure-matching.png
```

TRUST used population simulations and a clinical adult reference. Its planned
amounts incorporate a distribution of characteristics within bands and
study constraints. For example, Table 1 omits an IM regimen in the 15 to
<40 kg band because the required injection volume exceeded the study limit.
The worked example uses simulated typical subjects, continuous dose amounts,
and a single concentration target. [TRUST §§2.1–2.2 and Figure 3](https://doi.org/10.1111/cts.70791)

To explore the age assumption, change `Scenario(10.1, 24, 110, infusion_minutes=10)`
to `Scenario(10.1, 18, 110, infusion_minutes=10)` in the script and rerun it.
The younger case clears the drug more slowly, moving its matched amount from
113.29 mg to 95.97 mg.
