# B1 Ambulances busy over time

TODO: section 4, "Ambulance utilization over time" (Just Analysis). Script: `code/b1_ambulance_utilization.py`.
Source: event logs (`integrated_results.json`) of the E2 fleet-size and timing runs. These files are git-ignored
and exist only on the machine that ran the experiments.

| File | Content |
| --- | --- |
| `busy_summary.csv` | Per run: peak busy ambulances and when, busy ambulance-minutes, minutes when every arrived ambulance was busy, last assignment |
| `busy_timeseries.csv` | Arrived and busy ambulances on a 15-minute grid |
| `ambulances_busy.png` | Busy ambulances over the first 12 hours, 12/24/49 ambulances, fractions 0.29 and 0.60 |

Busy = from assignment (loading starts) to the return to the scene, including the 60-minute hospital turnover.

Findings:
- At fraction 0.29 with 49 ambulances, at most 46 are busy at once; every ambulance is busy for only about
  16 minutes in total and the last assignment is at minute 228, when beds run out.
- With 12 ambulances all are busy for 280–360 minutes: the fleet binds.
- With 2 ambulances, only 13 trips happen in 24 hours although vehicles are often idle: the crews are busy
  reassessing and stabilizing (see B1_command_cost).
