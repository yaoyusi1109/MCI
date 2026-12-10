\ Model mci_next_dispatch
\ LP format - for model browsing. Use MPS format to capture full model detail.
\ Signature: 0x57e5617d5d7c2272
Maximize multi-objectives
  triage_priority: Priority=3 Weight=1 AbsTol=0 RelTol=0
   assign[0] + assign[1] + assign[2] + assign[3] + assign[4] + assign[5]
   + assign[6] + assign[7] + assign[8] + assign[9] + 2 assign[10]
   + 2 assign[11] + 2 assign[12] + 2 assign[13] + 2 assign[14]
   + 2 assign[15] + 2 assign[16] + 2 assign[17] + 2 assign[18]
   + 2 assign[19] + 2 assign[20] + 2 assign[21] + 2 assign[22]
   + 2 assign[23]
  waiting_time: Priority=2 Weight=1 AbsTol=0 RelTol=0
   0.6217 assign[0] + 0.6217 assign[1] + 0.6217 assign[2] + 0.6217 assign[3]
   + 0.6217 assign[4] + 0.6217 assign[5] + 0.6217 assign[6]
   + 0.6217 assign[7] + 0.6217 assign[8] + 0.6217 assign[9]
   + 0.6217 assign[10] + 0.6217 assign[11] + 0.6217 assign[12]
   + 0.6217 assign[13] + 0.6217 assign[14] + 0.6217 assign[15]
   + 0.6217 assign[16] + 0.6217 assign[17] + 0.6217 assign[18]
   + 0.6217 assign[19] + 0.6217 assign[20] + 0.6217 assign[21]
   + 0.6217 assign[22] + 0.6217 assign[23]
  travel_time: Priority=1 Weight=1 AbsTol=0 RelTol=0
   - 7.844016666666667 assign[0] - 12.47625 assign[1]
   - 17.15588333333334 assign[2] - 29.68405 assign[3]
   - 11.45273333333333 assign[4] - 7.642133333333334 assign[5]
   - 28.59343333333333 assign[6] - 26.42548333333333 assign[7]
   - 25.52446666666667 assign[8] - 30.8179 assign[9]
   - 4.231716666666666 assign[10] - 12.11265 assign[11]
   - 19.16458333333333 assign[12] - 7.844016666666667 assign[13]
   - 12.47625 assign[14] - 17.72245 assign[15]
   - 17.15588333333334 assign[16] - 29.68405 assign[17]
   - 11.45273333333333 assign[18] - 7.642133333333334 assign[19]
   - 28.59343333333333 assign[20] - 26.42548333333333 assign[21]
   - 25.52446666666667 assign[22] - 30.8179 assign[23]
  deterministic_tiebreak: Priority=0 Weight=1 AbsTol=0 RelTol=0
   - assign[1] - 2 assign[2] - 3 assign[3] - 4 assign[4] - 5 assign[5]
   - 6 assign[6] - 7 assign[7] - 8 assign[8] - 9 assign[9] - 10 assign[10]
   - 11 assign[11] - 12 assign[12] - 13 assign[13] - 14 assign[14]
   - 15 assign[15] - 16 assign[16] - 17 assign[17] - 18 assign[18]
   - 19 assign[19] - 20 assign[20] - 21 assign[21] - 22 assign[22]
   - 23 assign[23]
Subject To
 exactly_one_dispatch: assign[0] + assign[1] + assign[2] + assign[3]
   + assign[4] + assign[5] + assign[6] + assign[7] + assign[8] + assign[9]
   + assign[10] + assign[11] + assign[12] + assign[13] + assign[14]
   + assign[15] + assign[16] + assign[17] + assign[18] + assign[19]
   + assign[20] + assign[21] + assign[22] + assign[23] = 1
Bounds
Binaries
 assign[0] assign[1] assign[2] assign[3] assign[4] assign[5] assign[6]
 assign[7] assign[8] assign[9] assign[10] assign[11] assign[12] assign[13]
 assign[14] assign[15] assign[16] assign[17] assign[18] assign[19]
 assign[20] assign[21] assign[22] assign[23]
End
