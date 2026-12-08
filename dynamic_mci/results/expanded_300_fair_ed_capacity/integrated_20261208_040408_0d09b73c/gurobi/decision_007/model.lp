\ Model mci_next_dispatch
\ LP format - for model browsing. Use MPS format to capture full model detail.
\ Signature: 0xfedde9751689f417
Maximize multi-objectives
  triage_priority: Priority=3 Weight=1 AbsTol=0 RelTol=0
   2 assign[0] + 2 assign[1] + 2 assign[2] + 2 assign[3] + 2 assign[4]
   + 2 assign[5] + 2 assign[6] + 2 assign[7] + 2 assign[8] + 2 assign[9]
   + 2 assign[10] + 2 assign[11] + 2 assign[12] + 2 assign[13]
   + 2 assign[14] + 3 assign[15] + 3 assign[16] + 3 assign[17]
   + 2 assign[18] + 2 assign[19] + 2 assign[20]
  waiting_time: Priority=2 Weight=1 AbsTol=0 RelTol=0
   1.5 assign[0] + 1.5 assign[1] + 1.5 assign[2] + 0.75 assign[3]
   + 0.75 assign[4] + 0.75 assign[5] + 0.75 assign[6] + 0.75 assign[7]
   + 0.75 assign[8]
  travel_time: Priority=1 Weight=1 AbsTol=0 RelTol=0
   - 4.231716666666666 assign[0] - 19.16458333333333 assign[1]
   - 17.72245 assign[2] - 4.231716666666666 assign[3]
   - 19.16458333333333 assign[4] - 17.72245 assign[5]
   - 4.231716666666666 assign[6] - 19.16458333333333 assign[7]
   - 17.72245 assign[8] - 4.231716666666666 assign[9]
   - 19.16458333333333 assign[10] - 17.72245 assign[11]
   - 4.231716666666666 assign[12] - 19.16458333333333 assign[13]
   - 17.72245 assign[14] - 4.231716666666666 assign[15]
   - 19.16458333333333 assign[16] - 17.72245 assign[17]
   - 4.231716666666666 assign[18] - 19.16458333333333 assign[19]
   - 17.72245 assign[20]
  deterministic_tiebreak: Priority=0 Weight=1 AbsTol=0 RelTol=0
   - assign[1] - 2 assign[2] - 3 assign[3] - 4 assign[4] - 5 assign[5]
   - 6 assign[6] - 7 assign[7] - 8 assign[8] - 9 assign[9] - 10 assign[10]
   - 11 assign[11] - 12 assign[12] - 13 assign[13] - 14 assign[14]
   - 15 assign[15] - 16 assign[16] - 17 assign[17] - 18 assign[18]
   - 19 assign[19] - 20 assign[20]
Subject To
 exactly_one_dispatch: assign[0] + assign[1] + assign[2] + assign[3]
   + assign[4] + assign[5] + assign[6] + assign[7] + assign[8] + assign[9]
   + assign[10] + assign[11] + assign[12] + assign[13] + assign[14]
   + assign[15] + assign[16] + assign[17] + assign[18] + assign[19]
   + assign[20] = 1
 capacity_H001_MONITORED: assign[0] + assign[3] + assign[6] + assign[9]
   + assign[12] + assign[15] + assign[18] <= 17
 capacity_H001_NON_MONITORED: <= 4
 capacity_H002_MONITORED: <= 12
 capacity_H002_NON_MONITORED: <= 9
 capacity_H003_MONITORED: assign[1] + assign[4] + assign[7] + assign[10]
   + assign[13] + assign[16] + assign[19] <= 29
 capacity_H003_NON_MONITORED: <= 8
 capacity_H004_MONITORED: <= 9
 capacity_H004_NON_MONITORED: <= 4
 capacity_H005_MONITORED: <= 6
 capacity_H005_NON_MONITORED: <= 2
 capacity_H006_MONITORED: assign[2] + assign[5] + assign[8] + assign[11]
   + assign[14] + assign[17] + assign[20] <= 11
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
 assign[0] assign[1] assign[2] assign[3] assign[4] assign[5] assign[6]
 assign[7] assign[8] assign[9] assign[10] assign[11] assign[12] assign[13]
 assign[14] assign[15] assign[16] assign[17] assign[18] assign[19]
 assign[20]
End
