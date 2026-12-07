# Pegcetacoplan and complement-mediated hemolysis in PNH

[Browse models](../../../MODEL_CATALOG.md) · [Setup](../../../README.md#setup) · [Python](../../../tutorials/python-quickstart.md) · [R](../../../tutorials/r-quickstart.md)

Simulate C3 inhibition by pegcetacoplan in a mixed PNH erythrocyte population.

**Runnable · 1 experiment.** Version 0.1.0.

## Run an experiment

Complete [setup](../../../README.md#setup), then run this Python code from any working directory:

```python
from qspquest_models import Library

model = Library().load('qspquest_cruikshank_2026_pnh_pegcetacoplan', version='0.1.0')
result = model.run('pnh-type-mix')
model.write_csv(result, 'model-example-python.csv')
print(len(result['times']), 'rows')
```

### Choose an experiment

A preset is a named experiment with fixed inputs. Summary and table replays return stored
values; they are not new fits and may not change over time.

| Experiment ID (pass to `model.run`) | Purpose | Time range | Rows |
| --- | --- | --- | ---: |
| `pnh-type-mix` | Pnh type mix | 0–462 d | 463 |

## Inputs and outputs

Each experiment supplies the parameters, initial state, dosing schedule and sampling times.
[Compare presets or change an input](../../../tutorials/change-inputs.md) when exploring another condition.

`model-example-python.csv` contains `time`, `side` and the primary readouts below. `side` distinguishes
samples before (`pre`) and after (`post`) a dosing or other discrete event.
State columns use `state__`; retained constant source values use `source__`.

| Primary column | Meaning | Unit |
| --- | --- | --- |
| `hemoglobin` | Modeled hemoglobin concentration | `g/L` |
| `ldh_activity` | Modeled lactate dehydrogenase activity | `umol/min/L` |
| `free_drug` | Free drug concentration | `mg/L` |
| `c3_fragments_fold` | Erythrocyte-bound C3 fragments relative to baseline | `1` |
| `free_c3` | Unbound complement C3 concentration | `mg/L` |

Python exports these primary readouts by default. To export every output and biological state:

```python
model.write_csv(result, 'technical-trajectory.csv', all_readouts=True)
```

The CLI uses the same selection (`--all-readouts` exports the complete table):

```sh
python -m qspquest_models --model qspquest_cruikshank_2026_pnh_pegcetacoplan --model-version 0.1.0 --scenario pnh-type-mix --csv model-example-cli.csv
```

In R, `qspquest_data_frame(result)` returns the same primary columns.
Use `qspquest_data_frame(result, all_readouts = TRUE)` for the complete table.
[R setup and examples](../../../tutorials/r-quickstart.md).

<details>
<summary>Technical inventory: 15 outputs and 113 states</summary>

| Technical column | Unit |
| --- | --- |
| `amount_dose_peg_sc_amount` | `umol` |
| `c3_fragments_fold` | `1` |
| `c3_fragments_per_cell` | `1` |
| `c3_plus_bound_complexes` | `mg/L` |
| `evh_rate` | `1/d` |
| `free_c3` | `mg/L` |
| `free_c5` | `mg/L` |
| `free_drug` | `mg/L` |
| `free_factor_b` | `mg/L` |
| `hemoglobin` | `g/L` |
| `ivh_rate` | `1/d` |
| `ldh_activity` | `umol/min/L` |
| `mac` | `umol/L` |
| `total_c3` | `mg/L` |
| `total_drug` | `mg/L` |
| `state__b` | `umol/L` |
| `state__ba` | `umol/L` |
| `state__bb` | `umol/L` |
| `state__c3` | `umol/L` |
| `state__c3_h2o_b_fluid` | `umol/L` |
| `state__c3_h2o_bb_fluid` | `umol/L` |
| `state__c3_h2o_bbh_fluid` | `umol/L` |
| `state__c3_h2o_cr1_fluid` | `umol/L` |
| `state__c3_h2o_fluid` | `umol/L` |
| `state__c3_h2o_h_fluid` | `umol/L` |
| `state__c3a` | `umol/L` |
| `state__c3b_fluid` | `umol/L` |
| `state__c3b_host` | `umol/L` |
| `state__c3bb_fluid` | `umol/L` |
| `state__c3bb_host` | `umol/L` |
| `state__c3bbb_fluid` | `umol/L` |
| `state__c3bbb_host` | `umol/L` |
| `state__c3bbbc3b_host` | `umol/L` |
| `state__c3bbbc3bc5_host` | `umol/L` |
| `state__c3bbbc3bc5b_host` | `umol/L` |
| `state__c3bbbc3bc5bc6_host` | `umol/L` |
| `state__c3bbbc3bcr1_host` | `umol/L` |
| `state__c3bbbc3bdaf_host` | `umol/L` |
| `state__c3bbbc3bh_host` | `umol/L` |
| `state__c3bbbc3bp_host` | `umol/L` |
| `state__c3bbbc3bpc5_host` | `umol/L` |
| `state__c3bbbc3bpc5b_host` | `umol/L` |
| `state__c3bbbc3bpc5bc6_host` | `umol/L` |
| `state__c3bbbcr1_fluid` | `umol/L` |
| `state__c3bbbcr1_host` | `umol/L` |
| `state__c3bbbdaf_host` | `umol/L` |
| `state__c3bbbh_fluid` | `umol/L` |
| `state__c3bbbh_host` | `umol/L` |
| `state__c3bbbp_host` | `umol/L` |
| `state__c3bbp_host` | `umol/L` |
| `state__c3bcr1_fluid` | `umol/L` |
| `state__c3bcr1_host` | `umol/L` |
| `state__c3bh_fluid` | `umol/L` |
| `state__c3bh_host` | `umol/L` |
| `state__c3dg_fluid` | `umol/L` |
| `state__c3dg_host` | `umol/L` |
| `state__c5` | `umol/L` |
| `state__c5a` | `umol/L` |
| `state__c5b` | `umol/L` |
| `state__c5b7_host` | `umol/L` |
| `state__c5b7_micelle` | `umol/L` |
| `state__c5b8_fluid` | `umol/L` |
| `state__c5b8_host` | `umol/L` |
| `state__c5b9_10_host` | `umol/L` |
| `state__c5b9_11_host` | `umol/L` |
| `state__c5b9_12_host` | `umol/L` |
| `state__c5b9_13_host` | `umol/L` |
| `state__c5b9_14_host` | `umol/L` |
| `state__c5b9_15_host` | `umol/L` |
| `state__c5b9_16_host` | `umol/L` |
| `state__c5b9_17_host` | `umol/L` |
| `state__c5b9_1_fluid` | `umol/L` |
| `state__c5b9_1_host` | `umol/L` |
| `state__c5b9_2_host` | `umol/L` |
| `state__c5b9_3_host` | `umol/L` |
| `state__c5b9_4_host` | `umol/L` |
| `state__c5b9_5_host` | `umol/L` |
| `state__c5b9_6_host` | `umol/L` |
| `state__c5b9_7_host` | `umol/L` |
| `state__c5b9_8_host` | `umol/L` |
| `state__c5b9_9_host` | `umol/L` |
| `state__c6` | `umol/L` |
| `state__c7` | `umol/L` |
| `state__c8` | `umol/L` |
| `state__c9` | `umol/L` |
| `state__cd59` | `umol/L` |
| `state__cd59c5b9_1_host` | `umol/L` |
| `state__cn` | `umol/L` |
| `state__cnc5b7_fluid` | `umol/L` |
| `state__cnc5b8_fluid` | `umol/L` |
| `state__cnc5b9_1_fluid` | `umol/L` |
| `state__cr1` | `umol/L` |
| `state__d` | `umol/L` |
| `state__daf` | `umol/L` |
| `state__dose_peg_sc_amount` | `umol` |
| `state__h` | `umol/L` |
| `state__hc5b7_fluid` | `umol/L` |
| `state__i` | `umol/L` |
| `state__ic3b_fluid` | `umol/L` |
| `state__ic3b_host` | `umol/L` |
| `state__ic3bcr1_fluid` | `umol/L` |
| `state__ic3bcr1_host` | `umol/L` |
| `state__ic3bp_host` | `umol/L` |
| `state__mac_host` | `umol/L` |
| `state__nfc3b` | `umol/L` |
| `state__nhc3b` | `umol/L` |
| `state__p` | `umol/L` |
| `state__peg_c3` | `umol/L` |
| `state__peg_c3_c3` | `umol/L` |
| `state__peg_c3_c3b` | `umol/L` |
| `state__peg_c3_nfc3b` | `umol/L` |
| `state__peg_c3_nhc3b` | `umol/L` |
| `state__peg_c3b` | `umol/L` |
| `state__peg_c3b_c3b` | `umol/L` |
| `state__peg_c3b_nfc3b` | `umol/L` |
| `state__peg_c3b_nhc3b` | `umol/L` |
| `state__peg_central_amount` | `umol/L` |
| `state__peg_nfc3b` | `umol/L` |
| `state__peg_nfc3b_nfc3b` | `umol/L` |
| `state__peg_nfc3b_nhc3b` | `umol/L` |
| `state__peg_nhc3b` | `umol/L` |
| `state__peg_nhc3b_nhc3b` | `umol/L` |
| `state__peg_transit_amount` | `umol/L` |
| `state__total_surface` | `umol/L` |
| `state__vn` | `umol/L` |
| `state__vnc5b7_fluid` | `umol/L` |
| `state__vnc5b8_fluid` | `umol/L` |
| `state__vnc5b9_1_fluid` | `umol/L` |

</details>

Column names follow the source paper. A unit of `1` means the engine uses the source's number
as-is, without a physical unit or conversion; do not infer a unit from the column name.
[How to interpret outputs](../../../tutorials/understand-results.md) explains this distinction.

### Check your result

The `pnh-type-mix` starter has **463 rows**. Reference checkpoints:

| Column | First row | Minimum (time, side) | Maximum (time, side) | Last row |
| --- | ---: | --- | --- | ---: |
| `hemoglobin` | 92.4482 | 92.4482 (0 d, post) | 143.021 (462 d, post) | 143.021 |
| `ldh_activity` | 1651.68 | 200.499 (462 d, post) | 1651.68 (0 d, post) | 200.499 |
| `free_drug` | 0 | 0 (0 d, post) | 4.42627 (12 d, post) | 0.240989 |
| `c3_fragments_fold` | 1 | 0.187877 (462 d, post) | 1 (0 d, post) | 0.187877 |
| `free_c3` | 996.738 | 31.5628 (12 d, post) | 996.738 (0 d, post) | 171.566 |

These rounded values help you recognize the expected result; they are not pass/fail tolerances.
The [full starter reference](starter-preview.json) contains simulated values produced by running this archive.
The original stored CSV may omit states.
[Read the original stored result without installing the engine](../../../tutorials/understand-results.md#read-a-stored-result).

## Interpretation and limits

These examples use fixed inputs. They do not perform population fitting or support clinical dosing decisions.
Units have not been independently checked for this version.

The preset uses days, micromoles for dose amounts, and unit-labeled output coordinates. Comprehensive dimensional qualification is open.

Pegcetacoplan dynamics and the 462-day mixed-PNH regimen specified in Data S2. The QSPQuest trajectory matched the independently integrated Data S2 equations at 463 daily times. Hemoglobin and LDH in Figure 4 and C3 fragment fold change in Figure 6 agreed approximately. The Figure 2h scale corresponds to counting each C3-bearing drug complex once.

Outside this version’s scope:

- Direct runtime comparison with MATLAB SimBiology
- Clinical series, population fitting and published uncertainty bands

## Reference

[Source and reuse terms](SOURCE_REFERENCE.md) · [Archive format](../../../tutorials/model-format.md)
