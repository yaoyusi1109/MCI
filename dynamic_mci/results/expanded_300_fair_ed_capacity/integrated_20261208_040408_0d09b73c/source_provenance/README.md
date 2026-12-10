# ED capacity static review: ed_policy_approved_h001_20261208_040820_f7af2853

This review uses the approved provisional combined H001 physical limit. H001_TRU and H001_ED are receiving destinations sharing the one H001 inventory; 72 monitored and 17 non-monitored published spaces become 20 and 4 available beds at 29%. The original source scope remains unresolved. The historical 13 TRU bays are not added.

The legacy comparison is the immutable 50-patient acceptance snapshot `results/expanded_resource_acceptance/integrated_20261208_021552_c86e5838/scenario_snapshot/hospitals.csv`, totaling 1,371 estimated licensed-inpatient beds. It is not the current active scenario. In the comparison CSV, `available_beds` and `available_beds_legacy_licensed_estimate` refer to that legacy inventory; suffixed percentage columns contain the ED estimates.

Published all-hospital inventories contain 635 monitored and 225 non-monitored spaces. At 29%, separately floored estimates total 176 monitored and 58 non-monitored beds before designation filtering.

| Demand mix | Scope | Eligible monitored | Eligible non-monitored | Maximum assigned | Shortfall |
| --- | --- | ---: | ---: | ---: | ---: |
| INITIAL | APPROVED_PROVISIONAL_H001_COMBINED_PHYSICAL_LIMIT | 75 | 58 | 133 | 164 |
| PREVIOUS_REALIZED_REFERENCE | APPROVED_PROVISIONAL_H001_COMBINED_PHYSICAL_LIMIT | 75 | 58 | 133 | 164 |

Both demand mixes have 297 non-BLACK patients. The initial cohort additionally has three initially BLACK patients, with no automatic transport. All seven availability fractions are static capacity audits, not simulation or resource sensitivity experiments. Maximum flow shares each hospital/type pool across RED and YELLOW; it does not implement clinical dispatch priority. No travel, personnel, deterioration, turnover, critical-care constraint, bed reuse, or receiving throughput is inferred. 29% remains an assumed availability fraction, not measured real-time ED availability. This command creates review artifacts only and does not change scenarios or execute a simulation.
