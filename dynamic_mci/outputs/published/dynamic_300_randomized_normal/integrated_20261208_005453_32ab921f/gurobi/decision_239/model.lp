\ Model mci_next_dispatch
\ LP format - for model browsing. Use MPS format to capture full model detail.
\ Signature: 0x8a06610027e40515
Maximize multi-objectives
  triage_priority: Priority=3 Weight=1 AbsTol=0 RelTol=0
   assign[0] + assign[1] + assign[2] + assign[3] + assign[4] + assign[5]
   + assign[6] + assign[7] + assign[8] + assign[9] + assign[10]
   + assign[11] + assign[12] + assign[13] + assign[14] + assign[15]
   + assign[16] + assign[17] + assign[18] + assign[19] + assign[20]
   + assign[21] + assign[22] + assign[23] + assign[24] + assign[25]
   + assign[26] + assign[27] + assign[28] + assign[29]
  waiting_time: Priority=2 Weight=1 AbsTol=0 RelTol=0
   1412.8717 assign[0] + 1412.8717 assign[1] + 1412.8717 assign[2]
   + 1412.8717 assign[3] + 1412.8717 assign[4] + 1412.8717 assign[5]
   + 1412.8717 assign[6] + 1412.8717 assign[7] + 1412.8717 assign[8]
   + 1412.8717 assign[9] + 1410.6856 assign[10] + 1410.6856 assign[11]
   + 1410.6856 assign[12] + 1410.6856 assign[13] + 1410.6856 assign[14]
   + 1410.6856 assign[15] + 1410.6856 assign[16] + 1410.6856 assign[17]
   + 1410.6856 assign[18] + 1410.6856 assign[19] + 1410.6217 assign[20]
   + 1410.6217 assign[21] + 1410.6217 assign[22] + 1410.6217 assign[23]
   + 1410.6217 assign[24] + 1410.6217 assign[25] + 1410.6217 assign[26]
   + 1410.6217 assign[27] + 1410.6217 assign[28] + 1410.6217 assign[29]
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
   - 7.844016666666667 assign[20] - 12.47625 assign[21]
   - 17.15588333333334 assign[22] - 29.68405 assign[23]
   - 11.45273333333333 assign[24] - 7.642133333333334 assign[25]
   - 28.59343333333333 assign[26] - 26.42548333333333 assign[27]
   - 25.52446666666667 assign[28] - 30.8179 assign[29]
  deterministic_tiebreak: Priority=0 Weight=1 AbsTol=0 RelTol=0
   - assign[1] - 2 assign[2] - 3 assign[3] - 4 assign[4] - 5 assign[5]
   - 6 assign[6] - 7 assign[7] - 8 assign[8] - 9 assign[9] - 10 assign[10]
   - 11 assign[11] - 12 assign[12] - 13 assign[13] - 14 assign[14]
   - 15 assign[15] - 16 assign[16] - 17 assign[17] - 18 assign[18]
   - 19 assign[19] - 20 assign[20] - 21 assign[21] - 22 assign[22]
   - 23 assign[23] - 24 assign[24] - 25 assign[25] - 26 assign[26]
   - 27 assign[27] - 28 assign[28] - 29 assign[29]
Subject To
 exactly_one_dispatch: assign[0] + assign[1] + assign[2] + assign[3]
   + assign[4] + assign[5] + assign[6] + assign[7] + assign[8] + assign[9]
   + assign[10] + assign[11] + assign[12] + assign[13] + assign[14]
   + assign[15] + assign[16] + assign[17] + assign[18] + assign[19]
   + assign[20] + assign[21] + assign[22] + assign[23] + assign[24]
   + assign[25] + assign[26] + assign[27] + assign[28] + assign[29] = 1
Bounds
Binaries
 assign[0] assign[1] assign[2] assign[3] assign[4] assign[5] assign[6]
 assign[7] assign[8] assign[9] assign[10] assign[11] assign[12] assign[13]
 assign[14] assign[15] assign[16] assign[17] assign[18] assign[19]
 assign[20] assign[21] assign[22] assign[23] assign[24] assign[25]
 assign[26] assign[27] assign[28] assign[29]
End
