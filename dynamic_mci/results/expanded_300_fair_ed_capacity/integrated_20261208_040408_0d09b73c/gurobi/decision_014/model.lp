\ Model mci_next_dispatch
\ LP format - for model browsing. Use MPS format to capture full model detail.
\ Signature: 0xcfe18065dc86a08e
Maximize multi-objectives
  triage_priority: Priority=3 Weight=1 AbsTol=0 RelTol=0
   2 assign[0] + 2 assign[1] + 2 assign[2] + 2 assign[3] + 2 assign[4]
   + 2 assign[5] + 2 assign[6] + 2 assign[7] + 2 assign[8] + 2 assign[9]
   + 2 assign[10] + 2 assign[11] + 2 assign[12] + 2 assign[13]
   + 2 assign[14] + 2 assign[15] + 2 assign[16] + 2 assign[17]
   + 2 assign[18] + 2 assign[19] + 2 assign[20] + 2 assign[21]
   + 2 assign[22] + 2 assign[23] + 2 assign[24] + 2 assign[25]
   + 2 assign[26] + 2 assign[27] + 2 assign[28] + 2 assign[29]
   + 2 assign[30] + 2 assign[31] + 2 assign[32] + 2 assign[33]
   + 2 assign[34] + 2 assign[35] + 2 assign[36] + 2 assign[37]
   + 2 assign[38] + 2 assign[39] + 2 assign[40] + 2 assign[41]
  waiting_time: Priority=2 Weight=1 AbsTol=0 RelTol=0
   3 assign[0] + 3 assign[1] + 3 assign[2] + 3 assign[3] + 3 assign[4]
   + 3 assign[5] + 3 assign[6] + 3 assign[7] + 3 assign[8] + 2.25 assign[9]
   + 2.25 assign[10] + 2.25 assign[11] + 2.25 assign[12] + 2.25 assign[13]
   + 2.25 assign[14] + 1.5 assign[15] + 1.5 assign[16] + 1.5 assign[17]
   + 1.5 assign[18] + 1.5 assign[19] + 1.5 assign[20] + 1.5 assign[21]
   + 1.5 assign[22] + 1.5 assign[23] + 0.75 assign[24] + 0.75 assign[25]
   + 0.75 assign[26] + 0.75 assign[27] + 0.75 assign[28] + 0.75 assign[29]
   + 0.75 assign[30] + 0.75 assign[31] + 0.75 assign[32]
  travel_time: Priority=1 Weight=1 AbsTol=0 RelTol=0
   - 12.11265 assign[0] - 19.16458333333333 assign[1] - 17.72245 assign[2]
   - 12.11265 assign[3] - 19.16458333333333 assign[4] - 17.72245 assign[5]
   - 12.11265 assign[6] - 19.16458333333333 assign[7] - 17.72245 assign[8]
   - 12.11265 assign[9] - 19.16458333333333 assign[10]
   - 17.72245 assign[11] - 12.11265 assign[12]
   - 19.16458333333333 assign[13] - 17.72245 assign[14]
   - 12.11265 assign[15] - 19.16458333333333 assign[16]
   - 17.72245 assign[17] - 12.11265 assign[18]
   - 19.16458333333333 assign[19] - 17.72245 assign[20]
   - 12.11265 assign[21] - 19.16458333333333 assign[22]
   - 17.72245 assign[23] - 12.11265 assign[24]
   - 19.16458333333333 assign[25] - 17.72245 assign[26]
   - 12.11265 assign[27] - 19.16458333333333 assign[28]
   - 17.72245 assign[29] - 12.11265 assign[30]
   - 19.16458333333333 assign[31] - 17.72245 assign[32]
   - 12.11265 assign[33] - 19.16458333333333 assign[34]
   - 17.72245 assign[35] - 12.11265 assign[36]
   - 19.16458333333333 assign[37] - 17.72245 assign[38]
   - 12.11265 assign[39] - 19.16458333333333 assign[40]
   - 17.72245 assign[41]
  deterministic_tiebreak: Priority=0 Weight=1 AbsTol=0 RelTol=0
   - assign[1] - 2 assign[2] - 3 assign[3] - 4 assign[4] - 5 assign[5]
   - 6 assign[6] - 7 assign[7] - 8 assign[8] - 9 assign[9] - 10 assign[10]
   - 11 assign[11] - 12 assign[12] - 13 assign[13] - 14 assign[14]
   - 15 assign[15] - 16 assign[16] - 17 assign[17] - 18 assign[18]
   - 19 assign[19] - 20 assign[20] - 21 assign[21] - 22 assign[22]
   - 23 assign[23] - 24 assign[24] - 25 assign[25] - 26 assign[26]
   - 27 assign[27] - 28 assign[28] - 29 assign[29] - 30 assign[30]
   - 31 assign[31] - 32 assign[32] - 33 assign[33] - 34 assign[34]
   - 35 assign[35] - 36 assign[36] - 37 assign[37] - 38 assign[38]
   - 39 assign[39] - 40 assign[40] - 41 assign[41]
Subject To
 exactly_one_dispatch: assign[0] + assign[1] + assign[2] + assign[3]
   + assign[4] + assign[5] + assign[6] + assign[7] + assign[8] + assign[9]
   + assign[10] + assign[11] + assign[12] + assign[13] + assign[14]
   + assign[15] + assign[16] + assign[17] + assign[18] + assign[19]
   + assign[20] + assign[21] + assign[22] + assign[23] + assign[24]
   + assign[25] + assign[26] + assign[27] + assign[28] + assign[29]
   + assign[30] + assign[31] + assign[32] + assign[33] + assign[34]
   + assign[35] + assign[36] + assign[37] + assign[38] + assign[39]
   + assign[40] + assign[41] = 1
 capacity_H001_MONITORED: <= 13
 capacity_H001_NON_MONITORED: <= 4
 capacity_H002_MONITORED: assign[0] + assign[3] + assign[6] + assign[9]
   + assign[12] + assign[15] + assign[18] + assign[21] + assign[24]
   + assign[27] + assign[30] + assign[33] + assign[36] + assign[39] <= 9
 capacity_H002_NON_MONITORED: <= 9
 capacity_H003_MONITORED: assign[1] + assign[4] + assign[7] + assign[10]
   + assign[13] + assign[16] + assign[19] + assign[22] + assign[25]
   + assign[28] + assign[31] + assign[34] + assign[37] + assign[40] <= 29
 capacity_H003_NON_MONITORED: <= 8
 capacity_H004_MONITORED: <= 9
 capacity_H004_NON_MONITORED: <= 4
 capacity_H005_MONITORED: <= 6
 capacity_H005_NON_MONITORED: <= 2
 capacity_H006_MONITORED: assign[2] + assign[5] + assign[8] + assign[11]
   + assign[14] + assign[17] + assign[20] + assign[23] + assign[26]
   + assign[29] + assign[32] + assign[35] + assign[38] + assign[41] <= 11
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
 assign[20] assign[21] assign[22] assign[23] assign[24] assign[25]
 assign[26] assign[27] assign[28] assign[29] assign[30] assign[31]
 assign[32] assign[33] assign[34] assign[35] assign[36] assign[37]
 assign[38] assign[39] assign[40] assign[41]
End
