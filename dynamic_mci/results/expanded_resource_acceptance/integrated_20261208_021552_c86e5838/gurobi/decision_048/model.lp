\ Model mci_next_dispatch
\ LP format - for model browsing. Use MPS format to capture full model detail.
\ Signature: 0x25c461fa93143fcf
Maximize multi-objectives
  triage_priority: Priority=3 Weight=1 AbsTol=0 RelTol=0
   assign[0] + assign[1] + assign[2] + assign[3] + assign[4] + assign[5]
   + assign[6] + assign[7] + assign[8] + assign[9] + assign[10]
   + assign[11] + assign[12] + assign[13] + assign[14] + assign[15]
   + assign[16] + assign[17]
  waiting_time: Priority=2 Weight=1 AbsTol=0 RelTol=0
   33.75 assign[0] + 33.75 assign[1] + 33.75 assign[2] + 33.75 assign[3]
   + 33.75 assign[4] + 33.75 assign[5] + 33.75 assign[6] + 33.75 assign[7]
   + 33.75 assign[8] + 33.75 assign[9] + 33.75 assign[10]
   + 33.75 assign[11] + 33.75 assign[12] + 33.75 assign[13]
   + 33.75 assign[14] + 33.75 assign[15] + 33.75 assign[16]
   + 33.75 assign[17]
  travel_time: Priority=1 Weight=1 AbsTol=0 RelTol=0
   - 7.844016666666667 assign[0] - 12.47625 assign[1]
   - 17.15588333333334 assign[2] - 29.68405 assign[3]
   - 11.45273333333333 assign[4] - 28.59343333333333 assign[5]
   - 26.42548333333333 assign[6] - 25.52446666666667 assign[7]
   - 30.8179 assign[8] - 7.844016666666667 assign[9] - 12.47625 assign[10]
   - 17.15588333333334 assign[11] - 29.68405 assign[12]
   - 11.45273333333333 assign[13] - 28.59343333333333 assign[14]
   - 26.42548333333333 assign[15] - 25.52446666666667 assign[16]
   - 30.8179 assign[17]
  deterministic_tiebreak: Priority=0 Weight=1 AbsTol=0 RelTol=0
   - assign[1] - 2 assign[2] - 3 assign[3] - 4 assign[4] - 5 assign[5]
   - 6 assign[6] - 7 assign[7] - 8 assign[8] - 9 assign[9] - 10 assign[10]
   - 11 assign[11] - 12 assign[12] - 13 assign[13] - 14 assign[14]
   - 15 assign[15] - 16 assign[16] - 17 assign[17]
Subject To
 exactly_one_dispatch: assign[0] + assign[1] + assign[2] + assign[3]
   + assign[4] + assign[5] + assign[6] + assign[7] + assign[8] + assign[9]
   + assign[10] + assign[11] + assign[12] + assign[13] + assign[14]
   + assign[15] + assign[16] + assign[17] = 1
Bounds
Binaries
 assign[0] assign[1] assign[2] assign[3] assign[4] assign[5] assign[6]
 assign[7] assign[8] assign[9] assign[10] assign[11] assign[12] assign[13]
 assign[14] assign[15] assign[16] assign[17]
End
