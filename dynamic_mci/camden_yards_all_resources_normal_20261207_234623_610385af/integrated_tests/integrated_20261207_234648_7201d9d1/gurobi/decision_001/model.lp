\ Model mci_next_dispatch
\ LP format - for model browsing. Use MPS format to capture full model detail.
\ Signature: 0xb20fab50b1bf35d7
Maximize multi-objectives
  triage_priority: Priority=3 Weight=1 AbsTol=0 RelTol=0
   3 assign[0] + 3 assign[1] + 3 assign[2] + 3 assign[3] + 2 assign[4]
   + 2 assign[5] + 2 assign[6] + 2 assign[7] + 2 assign[8] + 2 assign[9]
   + 2 assign[10] + 2 assign[11] + 2 assign[12] + 2 assign[13]
   + 2 assign[14] + 2 assign[15] + 2 assign[16] + 2 assign[17] + assign[18]
   + assign[19] + assign[20] + assign[21] + assign[22] + assign[23]
   + assign[24] + assign[25] + assign[26] + assign[27]
  waiting_time: Priority=2 Weight=1 AbsTol=0 RelTol=0
   0.6217 assign[0] + 0.6217 assign[1] + 0.6217 assign[2] + 0.6217 assign[3]
   + 0.6217 assign[4] + 0.6217 assign[5] + 0.6217 assign[6]
   + 0.6217 assign[7] + 0.6217 assign[8] + 0.6217 assign[9]
   + 0.6217 assign[10] + 0.6217 assign[11] + 0.6217 assign[12]
   + 0.6217 assign[13] + 0.6217 assign[14] + 0.6217 assign[15]
   + 0.6217 assign[16] + 0.6217 assign[17] + 0.6217 assign[18]
   + 0.6217 assign[19] + 0.6217 assign[20] + 0.6217 assign[21]
   + 0.6217 assign[22] + 0.6217 assign[23] + 0.6217 assign[24]
   + 0.6217 assign[25] + 0.6217 assign[26] + 0.6217 assign[27]
  travel_time: Priority=1 Weight=1 AbsTol=0 RelTol=0
   - 4.231716666666666 assign[0] - 12.11265 assign[1]
   - 19.16458333333333 assign[2] - 17.72245 assign[3]
   - 4.231716666666666 assign[4] - 12.11265 assign[5]
   - 19.16458333333333 assign[6] - 7.844016666666667 assign[7]
   - 12.47625 assign[8] - 17.72245 assign[9] - 17.15588333333334 assign[10]
   - 29.68405 assign[11] - 11.45273333333333 assign[12]
   - 7.642133333333334 assign[13] - 28.59343333333333 assign[14]
   - 26.42548333333333 assign[15] - 25.52446666666667 assign[16]
   - 30.8179 assign[17] - 7.844016666666667 assign[18]
   - 12.47625 assign[19] - 17.15588333333334 assign[20]
   - 29.68405 assign[21] - 11.45273333333333 assign[22]
   - 7.642133333333334 assign[23] - 28.59343333333333 assign[24]
   - 26.42548333333333 assign[25] - 25.52446666666667 assign[26]
   - 30.8179 assign[27]
  deterministic_tiebreak: Priority=0 Weight=1 AbsTol=0 RelTol=0
   - assign[1] - 2 assign[2] - 3 assign[3] - 4 assign[4] - 5 assign[5]
   - 6 assign[6] - 7 assign[7] - 8 assign[8] - 9 assign[9] - 10 assign[10]
   - 11 assign[11] - 12 assign[12] - 13 assign[13] - 14 assign[14]
   - 15 assign[15] - 16 assign[16] - 17 assign[17] - 18 assign[18]
   - 19 assign[19] - 20 assign[20] - 21 assign[21] - 22 assign[22]
   - 23 assign[23] - 24 assign[24] - 25 assign[25] - 26 assign[26]
   - 27 assign[27]
Subject To
 exactly_one_dispatch: assign[0] + assign[1] + assign[2] + assign[3]
   + assign[4] + assign[5] + assign[6] + assign[7] + assign[8] + assign[9]
   + assign[10] + assign[11] + assign[12] + assign[13] + assign[14]
   + assign[15] + assign[16] + assign[17] + assign[18] + assign[19]
   + assign[20] + assign[21] + assign[22] + assign[23] + assign[24]
   + assign[25] + assign[26] + assign[27] = 1
Bounds
Binaries
 assign[0] assign[1] assign[2] assign[3] assign[4] assign[5] assign[6]
 assign[7] assign[8] assign[9] assign[10] assign[11] assign[12] assign[13]
 assign[14] assign[15] assign[16] assign[17] assign[18] assign[19]
 assign[20] assign[21] assign[22] assign[23] assign[24] assign[25]
 assign[26] assign[27]
End
