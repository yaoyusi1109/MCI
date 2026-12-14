# B1 Cost of incident command

TODO: section 5, "Cost of command today" (Just Analysis). Script: `code/b1_command_cost.py`.
Source: `ed_personnel_activity_utilization.csv` and `ed_experiment_summary.json` of every run.

| File | Content |
| --- | --- |
| `command_by_run.csv` | Per run: command person-minutes and share, first/final commander, transfer minute |
| `activity_share_E2.csv` | Share of personnel time by activity, E2 fleet sizes at fraction 0.29 (NORMAL) |
| `personnel_time_by_activity.png` | Stacked shares by fleet size |

Findings:
- In all 378 runs command is one person for the whole 1,440 minutes. A MedStar clinician holds it for the
  first 4.5 minutes, then fire personnel (F002) take over.
- Command is 0.9% (49 ambulances) to 6.3% (2 ambulances) of recorded personnel time, and an ambulance
  clinician loses only 4.5 minutes to it. A non-EMS commander (skipped TODO) could gain at most that.
- Reassessing and stabilizing dominate personnel time at small fleets.
