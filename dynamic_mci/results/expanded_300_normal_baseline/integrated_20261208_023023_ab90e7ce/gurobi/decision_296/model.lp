\ Model mci_next_dispatch
\ LP format - for model browsing. Use MPS format to capture full model detail.
\ Signature: 0xfcb9ac94d0e6c2dd
Maximize multi-objectives
  triage_priority: Priority=3 Weight=1 AbsTol=0 RelTol=0
   assign[0] + assign[1] + assign[2] + assign[3] + assign[4] + assign[5]
   + assign[6] + assign[7] + assign[8] + assign[9] + assign[10]
   + assign[11] + assign[12] + assign[13]
  waiting_time: Priority=2 Weight=1 AbsTol=0 RelTol=0
   471 assign[0] + 471 assign[1] + 471 assign[2] + 471 assign[3]
   + 471 assign[4] + 471 assign[5] + 471 assign[6] + 470.25 assign[7]
   + 470.25 assign[8] + 470.25 assign[9] + 470.25 assign[10]
   + 470.25 assign[11] + 470.25 assign[12] + 470.25 assign[13]
  travel_time: Priority=1 Weight=1 AbsTol=0 RelTol=0
   - 12.47625 assign[0] - 17.15588333333334 assign[1] - 29.68405 assign[2]
   - 28.59343333333333 assign[3] - 26.42548333333333 assign[4]
   - 25.52446666666667 assign[5] - 30.8179 assign[6] - 12.47625 assign[7]
   - 17.15588333333334 assign[8] - 29.68405 assign[9]
   - 28.59343333333333 assign[10] - 26.42548333333333 assign[11]
   - 25.52446666666667 assign[12] - 30.8179 assign[13]
  deterministic_tiebreak: Priority=0 Weight=1 AbsTol=0 RelTol=0
   - assign[1] - 2 assign[2] - 3 assign[3] - 4 assign[4] - 5 assign[5]
   - 6 assign[6] - 7 assign[7] - 8 assign[8] - 9 assign[9] - 10 assign[10]
   - 11 assign[11] - 12 assign[12] - 13 assign[13]
Subject To
 exactly_one_dispatch: assign[0] + assign[1] + assign[2] + assign[3]
   + assign[4] + assign[5] + assign[6] + assign[7] + assign[8] + assign[9]
   + assign[10] + assign[11] + assign[12] + assign[13] = 1
Bounds
Binaries
 assign[0] assign[1] assign[2] assign[3] assign[4] assign[5] assign[6]
 assign[7] assign[8] assign[9] assign[10] assign[11] assign[12] assign[13]
End
