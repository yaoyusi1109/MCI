# B1 How many beds are needed?

TODO: section 1, "How many beds are needed?" (Just Analysis). Script: `code/b1_beds_needed.py`.
Sources: E1, E1c and F1 runs in `dynamic_mci/results/final_report_experiments/runs/`, plus the legacy
near-unconstrained run `dynamic_mci/results/expanded_300_normal_baseline/integrated_20261208_023023_ab90e7ce`.

| File | Content |
| --- | --- |
| `minimum_fraction.csv` | Smallest uniform availability fraction whose *usable* pools cover the need |
| `beds_by_run.csv` | Per run: usable/unusable pools, beds used, patients still blocked by capacity at 24 h |
| `legacy_by_hospital.csv` | Beds used per hospital in the legacy run (old capacity method, no space types) |
| `beds_needed.png` | Usable beds, beds used and used + blocked, vs fraction (49 ambulances, NORMAL) |

Findings (300 patients; usable = RED/YELLOW monitored space at trauma-eligible services, GREEN non-monitored space):
- Need by initial triage: 96 monitored (21 RED + 75 YELLOW) and 201 non-monitored (GREEN).
- When every published space is available (F1, fraction 1.0, 49 ambulances) the incident clears and uses
  124 monitored + 173 non-monitored beds; some GREEN patients worsen to YELLOW before transport and move pools.
- Smallest uniform fraction covering that need: monitored 0.37–0.48, non-monitored 0.80–0.94.
  The GREEN pool binds: at 0.29 only 58 usable non-monitored spaces exist, at 0.60 only 130.
- "Used + blocked at 24 h" is a lower bound for one run: patients who became expectant while waiting also
  needed a bed earlier, and they are not counted.
- Expectant is a modeled disposition, not death. Single seed (seed-42 draws).
