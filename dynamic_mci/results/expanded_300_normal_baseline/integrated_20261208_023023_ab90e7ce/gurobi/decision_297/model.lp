\ Model mci_next_dispatch
\ LP format - for model browsing. Use MPS format to capture full model detail.
\ Signature: 0x6630a1dfd5328960
Maximize multi-objectives
  triage_priority: Priority=3 Weight=1 AbsTol=0 RelTol=0
   assign[0] + assign[1] + assign[2] + assign[3] + assign[4] + assign[5]
   + assign[6]
  waiting_time: Priority=2 Weight=1 AbsTol=0 RelTol=0
   470.25 assign[0] + 470.25 assign[1] + 470.25 assign[2] + 470.25 assign[3]
   + 470.25 assign[4] + 470.25 assign[5] + 470.25 assign[6]
  travel_time: Priority=1 Weight=1 AbsTol=0 RelTol=0
   - 12.47625 assign[0] - 17.15588333333334 assign[1] - 29.68405 assign[2]
   - 28.59343333333333 assign[3] - 26.42548333333333 assign[4]
   - 25.52446666666667 assign[5] - 30.8179 assign[6]
  deterministic_tiebreak: Priority=0 Weight=1 AbsTol=0 RelTol=0
   - assign[1] - 2 assign[2] - 3 assign[3] - 4 assign[4] - 5 assign[5]
   - 6 assign[6]
Subject To
 exactly_one_dispatch: assign[0] + assign[1] + assign[2] + assign[3]
   + assign[4] + assign[5] + assign[6] = 1
Bounds
Binaries
 assign[0] assign[1] assign[2] assign[3] assign[4] assign[5] assign[6]
End
