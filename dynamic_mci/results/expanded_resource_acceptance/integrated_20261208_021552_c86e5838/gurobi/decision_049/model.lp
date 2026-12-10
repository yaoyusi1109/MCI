\ Model mci_next_dispatch
\ LP format - for model browsing. Use MPS format to capture full model detail.
\ Signature: 0x2d311547c2483c42
Maximize multi-objectives
  triage_priority: Priority=3 Weight=1 AbsTol=0 RelTol=0
   assign[0] + assign[1] + assign[2] + assign[3] + assign[4] + assign[5]
   + assign[6] + assign[7] + assign[8]
  waiting_time: Priority=2 Weight=1 AbsTol=0 RelTol=0
   55.5 assign[0] + 55.5 assign[1] + 55.5 assign[2] + 55.5 assign[3]
   + 55.5 assign[4] + 55.5 assign[5] + 55.5 assign[6] + 55.5 assign[7]
   + 55.5 assign[8]
  travel_time: Priority=1 Weight=1 AbsTol=0 RelTol=0
   - 7.844016666666667 assign[0] - 12.47625 assign[1]
   - 17.15588333333334 assign[2] - 29.68405 assign[3]
   - 11.45273333333333 assign[4] - 28.59343333333333 assign[5]
   - 26.42548333333333 assign[6] - 25.52446666666667 assign[7]
   - 30.8179 assign[8]
  deterministic_tiebreak: Priority=0 Weight=1 AbsTol=0 RelTol=0
   - assign[1] - 2 assign[2] - 3 assign[3] - 4 assign[4] - 5 assign[5]
   - 6 assign[6] - 7 assign[7] - 8 assign[8]
Subject To
 exactly_one_dispatch: assign[0] + assign[1] + assign[2] + assign[3]
   + assign[4] + assign[5] + assign[6] + assign[7] + assign[8] = 1
Bounds
Binaries
 assign[0] assign[1] assign[2] assign[3] assign[4] assign[5] assign[6]
 assign[7] assign[8]
End
