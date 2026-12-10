# Final-report experiment matrix

NORMAL and FAIR on the same 300 saved patients, resources and seed-42 draws; routes replayed from
recorded Valhalla answers. Expectant/BLACK is a modeled disposition, not death. Makespan is the
observed last delivery and is read together with the delivered, expectant and unserved counts.

| Experiment | Runs found | Runs planned |
| --- | ---: | ---: |
| [E1_capacity](E1_capacity/comparison.csv) | 8 | 8 |
| [E2_ambulances](E2_ambulances/comparison.csv) | 20 | 20 |
| [E2_timing](E2_timing/comparison.csv) | 12 | 12 |
| [E4_robustness](E4_robustness/comparison.csv) | 10 | 10 |
| [E1c_bed_distribution](E1c_bed_distribution/comparison.csv) | 24 | 24 |
| [E6_fair_contrast](E6_fair_contrast/comparison.csv) | 8 | 8 |
| [E5_deterioration](E5_deterioration/comparison.csv) | 18 | 18 |

Each run folder under `runs/<run_key>/<run_id>/` keeps the full published output
(event log, time-span tables, capacity and personnel tables, native Gurobi model/solution
exports, routes, validation and workbooks). Raw Gurobi logs stay local.
