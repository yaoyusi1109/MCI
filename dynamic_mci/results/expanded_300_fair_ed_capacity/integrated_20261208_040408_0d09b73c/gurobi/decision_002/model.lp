\ Model mci_next_dispatch
\ LP format - for model browsing. Use MPS format to capture full model detail.
\ Signature: 0x41c786dadc7d632c
Maximize multi-objectives
  triage_priority: Priority=3 Weight=1 AbsTol=0 RelTol=0
   3 assign[0] + 3 assign[1] + 3 assign[2] + 2 assign[3] + 2 assign[4]
   + 2 assign[5]
  waiting_time: Priority=2 Weight=1 AbsTol=0 RelTol=0
   2.25 assign[0] + 2.25 assign[1] + 2.25 assign[2] + 0.75 assign[3]
   + 0.75 assign[4] + 0.75 assign[5]
  travel_time: Priority=1 Weight=1 AbsTol=0 RelTol=0
   - 12.11265 assign[0] - 19.16458333333333 assign[1] - 17.72245 assign[2]
   - 12.11265 assign[3] - 19.16458333333333 assign[4] - 17.72245 assign[5]
  deterministic_tiebreak: Priority=0 Weight=1 AbsTol=0 RelTol=0
   - assign[1] - 2 assign[2] - 3 assign[3] - 4 assign[4] - 5 assign[5]
Subject To
 exactly_one_dispatch: assign[0] + assign[1] + assign[2] + assign[3]
   + assign[4] + assign[5] = 1
 capacity_H001_MONITORED: <= 19
 capacity_H001_NON_MONITORED: <= 4
 capacity_H002_MONITORED: assign[0] + assign[3] <= 15
 capacity_H002_NON_MONITORED: <= 9
 capacity_H003_MONITORED: assign[1] + assign[4] <= 29
 capacity_H003_NON_MONITORED: <= 8
 capacity_H004_MONITORED: <= 9
 capacity_H004_NON_MONITORED: <= 4
 capacity_H005_MONITORED: <= 6
 capacity_H005_NON_MONITORED: <= 2
 capacity_H006_MONITORED: assign[2] + assign[5] <= 11
 capacity_H006_NON_MONITORED: <= 4
 capacity_H007_MONITORED: <= 9
 capacity_H007_NON_MONITORED: <= 6
 capacity_H008_MONITORED: <= 8
 capacity_H008_NON_MONITORED: <= 0
 capacity_H009_MONITORED: <= 15
 capacity_H009_NON_MONITORED: <= 4
 capacity_H010_MONITORED: <= 6
 capacity_H010_NON_MONITORED: <= 2
 capacity_H011_MONITORED: <= 8
 capacity_H011_NON_MONITORED: <= 6
 capacity_H012_MONITORED: <= 21
 capacity_H012_NON_MONITORED: <= 3
 capacity_H013_MONITORED: <= 11
 capacity_H013_NON_MONITORED: <= 4
 capacity_H014_MONITORED: <= 8
 capacity_H014_NON_MONITORED: <= 2
Bounds
Binaries
 assign[0] assign[1] assign[2] assign[3] assign[4] assign[5]
End
