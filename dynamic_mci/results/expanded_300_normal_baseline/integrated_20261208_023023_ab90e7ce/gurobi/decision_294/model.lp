\ Model mci_next_dispatch
\ LP format - for model browsing. Use MPS format to capture full model detail.
\ Signature: 0xb20fab50b1bf35d7
Maximize multi-objectives
  triage_priority: Priority=3 Weight=1 AbsTol=0 RelTol=0
   assign[0] + assign[1] + assign[2] + assign[3] + assign[4] + assign[5]
   + assign[6] + assign[7] + assign[8] + assign[9] + assign[10]
   + assign[11] + assign[12] + assign[13] + assign[14] + assign[15]
   + assign[16] + assign[17] + assign[18] + assign[19] + assign[20]
   + assign[21] + assign[22] + assign[23] + assign[24] + assign[25]
   + assign[26] + assign[27]
  waiting_time: Priority=2 Weight=1 AbsTol=0 RelTol=0
   470.25 assign[0] + 470.25 assign[1] + 470.25 assign[2] + 470.25 assign[3]
   + 470.25 assign[4] + 470.25 assign[5] + 470.25 assign[6]
   + 470.25 assign[7] + 470.25 assign[8] + 470.25 assign[9]
   + 470.25 assign[10] + 470.25 assign[11] + 470.25 assign[12]
   + 470.25 assign[13] + 469.5 assign[14] + 469.5 assign[15]
   + 469.5 assign[16] + 469.5 assign[17] + 469.5 assign[18]
   + 469.5 assign[19] + 469.5 assign[20] + 468.75 assign[21]
   + 468.75 assign[22] + 468.75 assign[23] + 468.75 assign[24]
   + 468.75 assign[25] + 468.75 assign[26] + 468.75 assign[27]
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
