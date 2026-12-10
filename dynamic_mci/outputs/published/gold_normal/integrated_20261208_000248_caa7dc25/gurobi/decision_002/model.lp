\ Model mci_next_dispatch
\ LP format - for model browsing. Use MPS format to capture full model detail.
\ Signature: 0xc508a731043565ca
Maximize multi-objectives
  triage_priority: Priority=3 Weight=1 AbsTol=0 RelTol=0
   assign[0] + assign[1] + assign[2] + assign[3] + assign[4] + assign[5]
   + assign[6] + assign[7] + assign[8] + assign[9]
  waiting_time: Priority=2 Weight=1 AbsTol=0 RelTol=0
   0.6217 assign[0] + 0.6217 assign[1] + 0.6217 assign[2] + 0.6217 assign[3]
   + 0.6217 assign[4] + 0.6217 assign[5] + 0.6217 assign[6]
   + 0.6217 assign[7] + 0.6217 assign[8] + 0.6217 assign[9]
  travel_time: Priority=1 Weight=1 AbsTol=0 RelTol=0
   - 7.844016666666667 assign[0] - 12.47625 assign[1]
   - 17.15588333333334 assign[2] - 29.68405 assign[3]
   - 11.45273333333333 assign[4] - 7.642133333333334 assign[5]
   - 28.59343333333333 assign[6] - 26.42548333333333 assign[7]
   - 25.52446666666667 assign[8] - 30.8179 assign[9]
  deterministic_tiebreak: Priority=0 Weight=1 AbsTol=0 RelTol=0
   - assign[1] - 2 assign[2] - 3 assign[3] - 4 assign[4] - 5 assign[5]
   - 6 assign[6] - 7 assign[7] - 8 assign[8] - 9 assign[9]
Subject To
 exactly_one_dispatch: assign[0] + assign[1] + assign[2] + assign[3]
   + assign[4] + assign[5] + assign[6] + assign[7] + assign[8] + assign[9]
   = 1
Bounds
Binaries
 assign[0] assign[1] assign[2] assign[3] assign[4] assign[5] assign[6]
 assign[7] assign[8] assign[9]
End
