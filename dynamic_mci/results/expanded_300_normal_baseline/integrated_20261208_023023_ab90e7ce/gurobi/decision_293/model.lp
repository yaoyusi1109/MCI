\ Model mci_next_dispatch
\ LP format - for model browsing. Use MPS format to capture full model detail.
\ Signature: 0xc2a2f9e522900d78
Maximize multi-objectives
  triage_priority: Priority=3 Weight=1 AbsTol=0 RelTol=0
   assign[0] + assign[1] + assign[2] + assign[3] + assign[4] + assign[5]
   + assign[6] + assign[7] + assign[8] + assign[9] + assign[10]
   + assign[11] + assign[12] + assign[13] + assign[14] + assign[15]
   + assign[16] + assign[17] + assign[18] + assign[19] + assign[20]
   + assign[21] + assign[22] + assign[23] + assign[24] + assign[25]
   + assign[26] + assign[27] + assign[28] + assign[29] + assign[30]
   + assign[31] + assign[32] + assign[33] + assign[34]
  waiting_time: Priority=2 Weight=1 AbsTol=0 RelTol=0
   468.75 assign[0] + 468.75 assign[1] + 468.75 assign[2] + 468.75 assign[3]
   + 468.75 assign[4] + 468.75 assign[5] + 468.75 assign[6]
   + 468.75 assign[7] + 468.75 assign[8] + 468.75 assign[9]
   + 468.75 assign[10] + 468.75 assign[11] + 468.75 assign[12]
   + 468.75 assign[13] + 468.75 assign[14] + 468.75 assign[15]
   + 468.75 assign[16] + 468.75 assign[17] + 468.75 assign[18]
   + 468.75 assign[19] + 468.75 assign[20] + 468 assign[21]
   + 468 assign[22] + 468 assign[23] + 468 assign[24] + 468 assign[25]
   + 468 assign[26] + 468 assign[27] + 467.25 assign[28]
   + 467.25 assign[29] + 467.25 assign[30] + 467.25 assign[31]
   + 467.25 assign[32] + 467.25 assign[33] + 467.25 assign[34]
  travel_time: Priority=1 Weight=1 AbsTol=0 RelTol=0
   - 12.47625 assign[0] - 17.15588333333334 assign[1] - 29.68405 assign[2]
   - 28.59343333333333 assign[3] - 26.42548333333333 assign[4]
   - 25.52446666666667 assign[5] - 30.8179 assign[6] - 12.47625 assign[7]
   - 17.15588333333334 assign[8] - 29.68405 assign[9]
   - 28.59343333333333 assign[10] - 26.42548333333333 assign[11]
   - 25.52446666666667 assign[12] - 30.8179 assign[13]
   - 12.47625 assign[14] - 17.15588333333334 assign[15]
   - 29.68405 assign[16] - 28.59343333333333 assign[17]
   - 26.42548333333333 assign[18] - 25.52446666666667 assign[19]
   - 30.8179 assign[20] - 12.47625 assign[21]
   - 17.15588333333334 assign[22] - 29.68405 assign[23]
   - 28.59343333333333 assign[24] - 26.42548333333333 assign[25]
   - 25.52446666666667 assign[26] - 30.8179 assign[27]
   - 12.47625 assign[28] - 17.15588333333334 assign[29]
   - 29.68405 assign[30] - 28.59343333333333 assign[31]
   - 26.42548333333333 assign[32] - 25.52446666666667 assign[33]
   - 30.8179 assign[34]
  deterministic_tiebreak: Priority=0 Weight=1 AbsTol=0 RelTol=0
   - assign[1] - 2 assign[2] - 3 assign[3] - 4 assign[4] - 5 assign[5]
   - 6 assign[6] - 7 assign[7] - 8 assign[8] - 9 assign[9] - 10 assign[10]
   - 11 assign[11] - 12 assign[12] - 13 assign[13] - 14 assign[14]
   - 15 assign[15] - 16 assign[16] - 17 assign[17] - 18 assign[18]
   - 19 assign[19] - 20 assign[20] - 21 assign[21] - 22 assign[22]
   - 23 assign[23] - 24 assign[24] - 25 assign[25] - 26 assign[26]
   - 27 assign[27] - 28 assign[28] - 29 assign[29] - 30 assign[30]
   - 31 assign[31] - 32 assign[32] - 33 assign[33] - 34 assign[34]
Subject To
 exactly_one_dispatch: assign[0] + assign[1] + assign[2] + assign[3]
   + assign[4] + assign[5] + assign[6] + assign[7] + assign[8] + assign[9]
   + assign[10] + assign[11] + assign[12] + assign[13] + assign[14]
   + assign[15] + assign[16] + assign[17] + assign[18] + assign[19]
   + assign[20] + assign[21] + assign[22] + assign[23] + assign[24]
   + assign[25] + assign[26] + assign[27] + assign[28] + assign[29]
   + assign[30] + assign[31] + assign[32] + assign[33] + assign[34] = 1
Bounds
Binaries
 assign[0] assign[1] assign[2] assign[3] assign[4] assign[5] assign[6]
 assign[7] assign[8] assign[9] assign[10] assign[11] assign[12] assign[13]
 assign[14] assign[15] assign[16] assign[17] assign[18] assign[19]
 assign[20] assign[21] assign[22] assign[23] assign[24] assign[25]
 assign[26] assign[27] assign[28] assign[29] assign[30] assign[31]
 assign[32] assign[33] assign[34]
End
