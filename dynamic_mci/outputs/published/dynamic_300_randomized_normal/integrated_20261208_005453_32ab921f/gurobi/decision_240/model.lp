\ Model mci_next_dispatch
\ LP format - for model browsing. Use MPS format to capture full model detail.
\ Signature: 0x1ea9ba933c6df28d
Maximize multi-objectives
  triage_priority: Priority=3 Weight=1 AbsTol=0 RelTol=0
   assign[0] + assign[1] + assign[2] + assign[3] + assign[4] + assign[5]
   + assign[6] + assign[7] + assign[8] + assign[9] + assign[10]
   + assign[11] + assign[12] + assign[13] + assign[14] + assign[15]
   + assign[16] + assign[17] + assign[18] + assign[19]
  waiting_time: Priority=2 Weight=1 AbsTol=0 RelTol=0
   1410.6856 assign[0] + 1410.6856 assign[1] + 1410.6856 assign[2]
   + 1410.6856 assign[3] + 1410.6856 assign[4] + 1410.6856 assign[5]
   + 1410.6856 assign[6] + 1410.6856 assign[7] + 1410.6856 assign[8]
   + 1410.6856 assign[9] + 1410.6217 assign[10] + 1410.6217 assign[11]
   + 1410.6217 assign[12] + 1410.6217 assign[13] + 1410.6217 assign[14]
   + 1410.6217 assign[15] + 1410.6217 assign[16] + 1410.6217 assign[17]
   + 1410.6217 assign[18] + 1410.6217 assign[19]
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
  deterministic_tiebreak: Priority=0 Weight=1 AbsTol=0 RelTol=0
   - assign[1] - 2 assign[2] - 3 assign[3] - 4 assign[4] - 5 assign[5]
   - 6 assign[6] - 7 assign[7] - 8 assign[8] - 9 assign[9] - 10 assign[10]
   - 11 assign[11] - 12 assign[12] - 13 assign[13] - 14 assign[14]
   - 15 assign[15] - 16 assign[16] - 17 assign[17] - 18 assign[18]
   - 19 assign[19]
Subject To
 exactly_one_dispatch: assign[0] + assign[1] + assign[2] + assign[3]
   + assign[4] + assign[5] + assign[6] + assign[7] + assign[8] + assign[9]
   + assign[10] + assign[11] + assign[12] + assign[13] + assign[14]
   + assign[15] + assign[16] + assign[17] + assign[18] + assign[19] = 1
Bounds
Binaries
 assign[0] assign[1] assign[2] assign[3] assign[4] assign[5] assign[6]
 assign[7] assign[8] assign[9] assign[10] assign[11] assign[12] assign[13]
 assign[14] assign[15] assign[16] assign[17] assign[18] assign[19]
End
