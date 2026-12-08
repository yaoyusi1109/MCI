\ Model mci_next_dispatch
\ LP format - for model browsing. Use MPS format to capture full model detail.
\ Signature: 0xcce005851afceb17
Maximize multi-objectives
  triage_priority: Priority=3 Weight=1 AbsTol=0 RelTol=0
   assign[0] + assign[1] + assign[2] + assign[3] + assign[4] + assign[5]
   + assign[6] + assign[7] + assign[8] + assign[9] + assign[10]
   + assign[11] + assign[12] + assign[13] + assign[14] + assign[15]
   + assign[16] + assign[17] + assign[18] + assign[19] + assign[20]
   + assign[21] + assign[22] + assign[23] + assign[24] + assign[25]
   + assign[26] + assign[27] + assign[28] + assign[29] + assign[30]
   + assign[31] + assign[32] + assign[33] + assign[34] + assign[35]
  waiting_time: Priority=2 Weight=1 AbsTol=0 RelTol=0
   33 assign[0] + 33 assign[1] + 33 assign[2] + 33 assign[3] + 33 assign[4]
   + 33 assign[5] + 33 assign[6] + 33 assign[7] + 33 assign[8]
   + 33 assign[9] + 33 assign[10] + 33 assign[11] + 33 assign[12]
   + 33 assign[13] + 33 assign[14] + 33 assign[15] + 33 assign[16]
   + 33 assign[17] + 33 assign[18] + 33 assign[19] + 33 assign[20]
   + 33 assign[21] + 33 assign[22] + 33 assign[23] + 33 assign[24]
   + 33 assign[25] + 33 assign[26] + 33 assign[27] + 33 assign[28]
   + 33 assign[29] + 33 assign[30] + 33 assign[31] + 33 assign[32]
   + 33 assign[33] + 33 assign[34] + 33 assign[35]
  travel_time: Priority=1 Weight=1 AbsTol=0 RelTol=0
   - 7.844016666666667 assign[0] - 12.47625 assign[1]
   - 17.15588333333334 assign[2] - 29.68405 assign[3]
   - 11.45273333333333 assign[4] - 28.59343333333333 assign[5]
   - 26.42548333333333 assign[6] - 25.52446666666667 assign[7]
   - 30.8179 assign[8] - 7.844016666666667 assign[9] - 12.47625 assign[10]
   - 17.15588333333334 assign[11] - 29.68405 assign[12]
   - 11.45273333333333 assign[13] - 28.59343333333333 assign[14]
   - 26.42548333333333 assign[15] - 25.52446666666667 assign[16]
   - 30.8179 assign[17] - 7.844016666666667 assign[18]
   - 12.47625 assign[19] - 17.15588333333334 assign[20]
   - 29.68405 assign[21] - 11.45273333333333 assign[22]
   - 28.59343333333333 assign[23] - 26.42548333333333 assign[24]
   - 25.52446666666667 assign[25] - 30.8179 assign[26]
   - 7.844016666666667 assign[27] - 12.47625 assign[28]
   - 17.15588333333334 assign[29] - 29.68405 assign[30]
   - 11.45273333333333 assign[31] - 28.59343333333333 assign[32]
   - 26.42548333333333 assign[33] - 25.52446666666667 assign[34]
   - 30.8179 assign[35]
  deterministic_tiebreak: Priority=0 Weight=1 AbsTol=0 RelTol=0
   - assign[1] - 2 assign[2] - 3 assign[3] - 4 assign[4] - 5 assign[5]
   - 6 assign[6] - 7 assign[7] - 8 assign[8] - 9 assign[9] - 10 assign[10]
   - 11 assign[11] - 12 assign[12] - 13 assign[13] - 14 assign[14]
   - 15 assign[15] - 16 assign[16] - 17 assign[17] - 18 assign[18]
   - 19 assign[19] - 20 assign[20] - 21 assign[21] - 22 assign[22]
   - 23 assign[23] - 24 assign[24] - 25 assign[25] - 26 assign[26]
   - 27 assign[27] - 28 assign[28] - 29 assign[29] - 30 assign[30]
   - 31 assign[31] - 32 assign[32] - 33 assign[33] - 34 assign[34]
   - 35 assign[35]
Subject To
 exactly_one_dispatch: assign[0] + assign[1] + assign[2] + assign[3]
   + assign[4] + assign[5] + assign[6] + assign[7] + assign[8] + assign[9]
   + assign[10] + assign[11] + assign[12] + assign[13] + assign[14]
   + assign[15] + assign[16] + assign[17] + assign[18] + assign[19]
   + assign[20] + assign[21] + assign[22] + assign[23] + assign[24]
   + assign[25] + assign[26] + assign[27] + assign[28] + assign[29]
   + assign[30] + assign[31] + assign[32] + assign[33] + assign[34]
   + assign[35] = 1
Bounds
Binaries
 assign[0] assign[1] assign[2] assign[3] assign[4] assign[5] assign[6]
 assign[7] assign[8] assign[9] assign[10] assign[11] assign[12] assign[13]
 assign[14] assign[15] assign[16] assign[17] assign[18] assign[19]
 assign[20] assign[21] assign[22] assign[23] assign[24] assign[25]
 assign[26] assign[27] assign[28] assign[29] assign[30] assign[31]
 assign[32] assign[33] assign[34] assign[35]
End
