\ Model mci_next_dispatch
\ LP format - for model browsing. Use MPS format to capture full model detail.
\ Signature: 0x9906f944f6ee4c59
Maximize multi-objectives
  triage_priority: Priority=3 Weight=1 AbsTol=0 RelTol=0
   assign[0] + assign[1] + assign[2] + assign[3] + assign[4] + assign[5]
   + assign[6] + assign[7] + assign[8] + assign[9] + assign[10]
   + assign[11] + assign[12] + assign[13] + assign[14] + assign[15]
   + assign[16] + assign[17] + assign[18] + assign[19] + 3 assign[20]
   + 3 assign[21] + 3 assign[22] + 3 assign[23] + assign[24] + assign[25]
   + assign[26] + assign[27] + assign[28] + assign[29] + assign[30]
   + assign[31] + assign[32] + assign[33]
  waiting_time: Priority=2 Weight=1 AbsTol=0 RelTol=0
   0.6217 assign[0] + 0.6217 assign[1] + 0.6217 assign[2] + 0.6217 assign[3]
   + 0.6217 assign[4] + 0.6217 assign[5] + 0.6217 assign[6]
   + 0.6217 assign[7] + 0.6217 assign[8] + 0.6217 assign[9]
   + 0.6217 assign[10] + 0.6217 assign[11] + 0.6217 assign[12]
   + 0.6217 assign[13] + 0.6217 assign[14] + 0.6217 assign[15]
   + 0.6217 assign[16] + 0.6217 assign[17] + 0.6217 assign[18]
   + 0.6217 assign[19] + 0.1263 assign[20] + 0.1263 assign[21]
   + 0.1263 assign[22] + 0.1263 assign[23] + 0.1263 assign[24]
   + 0.1263 assign[25] + 0.1263 assign[26] + 0.1263 assign[27]
   + 0.1263 assign[28] + 0.1263 assign[29] + 0.1263 assign[30]
   + 0.1263 assign[31] + 0.1263 assign[32] + 0.1263 assign[33]
  travel_time: Priority=1 Weight=1 AbsTol=0 RelTol=0
   - 7.844016666666667 assign[0] - 12.47625 assign[1]
   - 17.15588333333334 assign[2] - 29.68405 assign[3]
   - 11.45273333333333 assign[4] - 7.642133333333334 assign[5]
   - 28.59343333333333 assign[6] - 26.42548333333333 assign[7]
   - 25.52446666666667 assign[8] - 30.8179 assign[9]
   - 7.844016666666667 assign[10] - 12.47625 assign[11]
   - 17.15588333333334 assign[12] - 29.68405 assign[13]
   - 11.45273333333333 assign[14] - 7.642133333333334 assign[15]
   - 28.59343333333333 assign[16] - 26.42548333333333 assign[17]
   - 25.52446666666667 assign[18] - 30.8179 assign[19]
   - 4.231716666666666 assign[20] - 12.11265 assign[21]
   - 19.16458333333333 assign[22] - 17.72245 assign[23]
   - 7.844016666666667 assign[24] - 12.47625 assign[25]
   - 17.15588333333334 assign[26] - 29.68405 assign[27]
   - 11.45273333333333 assign[28] - 7.642133333333334 assign[29]
   - 28.59343333333333 assign[30] - 26.42548333333333 assign[31]
   - 25.52446666666667 assign[32] - 30.8179 assign[33]
  deterministic_tiebreak: Priority=0 Weight=1 AbsTol=0 RelTol=0
   - assign[1] - 2 assign[2] - 3 assign[3] - 4 assign[4] - 5 assign[5]
   - 6 assign[6] - 7 assign[7] - 8 assign[8] - 9 assign[9] - 10 assign[10]
   - 11 assign[11] - 12 assign[12] - 13 assign[13] - 14 assign[14]
   - 15 assign[15] - 16 assign[16] - 17 assign[17] - 18 assign[18]
   - 19 assign[19] - 20 assign[20] - 21 assign[21] - 22 assign[22]
   - 23 assign[23] - 24 assign[24] - 25 assign[25] - 26 assign[26]
   - 27 assign[27] - 28 assign[28] - 29 assign[29] - 30 assign[30]
   - 31 assign[31] - 32 assign[32] - 33 assign[33]
Subject To
 exactly_one_dispatch: assign[0] + assign[1] + assign[2] + assign[3]
   + assign[4] + assign[5] + assign[6] + assign[7] + assign[8] + assign[9]
   + assign[10] + assign[11] + assign[12] + assign[13] + assign[14]
   + assign[15] + assign[16] + assign[17] + assign[18] + assign[19]
   + assign[20] + assign[21] + assign[22] + assign[23] + assign[24]
   + assign[25] + assign[26] + assign[27] + assign[28] + assign[29]
   + assign[30] + assign[31] + assign[32] + assign[33] = 1
Bounds
Binaries
 assign[0] assign[1] assign[2] assign[3] assign[4] assign[5] assign[6]
 assign[7] assign[8] assign[9] assign[10] assign[11] assign[12] assign[13]
 assign[14] assign[15] assign[16] assign[17] assign[18] assign[19]
 assign[20] assign[21] assign[22] assign[23] assign[24] assign[25]
 assign[26] assign[27] assign[28] assign[29] assign[30] assign[31]
 assign[32] assign[33]
End
