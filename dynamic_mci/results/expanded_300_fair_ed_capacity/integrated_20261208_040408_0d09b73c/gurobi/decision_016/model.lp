\ Model mci_next_dispatch
\ LP format - for model browsing. Use MPS format to capture full model detail.
\ Signature: 0xa7c4bb1dae49ebf0
Maximize multi-objectives
  triage_priority: Priority=3 Weight=1 AbsTol=0 RelTol=0
   2 assign[0] + 2 assign[1] + 2 assign[2] + 2 assign[3] + 2 assign[4]
   + 2 assign[5] + 2 assign[6] + 2 assign[7] + 2 assign[8] + 2 assign[9]
   + 2 assign[10] + 2 assign[11] + 2 assign[12] + 2 assign[13]
   + 2 assign[14] + 2 assign[15] + 2 assign[16] + 2 assign[17]
   + 2 assign[18] + 2 assign[19] + 2 assign[20] + 2 assign[21]
   + 2 assign[22] + 2 assign[23] + 2 assign[24] + 2 assign[25]
   + 2 assign[26] + 2 assign[27] + 2 assign[28] + 2 assign[29]
   + 2 assign[30] + 2 assign[31] + 2 assign[32] + 2 assign[33]
   + 2 assign[34] + 2 assign[35] + 2 assign[36] + 2 assign[37]
   + 2 assign[38] + 2 assign[39] + 2 assign[40] + 2 assign[41]
   + 2 assign[42] + 2 assign[43] + 2 assign[44] + 2 assign[45]
   + 2 assign[46] + 2 assign[47] + 2 assign[48] + 2 assign[49]
   + 2 assign[50] + 2 assign[51] + 2 assign[52] + 2 assign[53]
   + 3 assign[54] + 3 assign[55] + 3 assign[56] + 2 assign[57]
   + 2 assign[58] + 2 assign[59] + 2 assign[60] + 2 assign[61]
   + 2 assign[62] + 2 assign[63] + 2 assign[64] + 2 assign[65]
   + 2 assign[66] + 2 assign[67] + 2 assign[68] + 3 assign[69]
   + 3 assign[70] + 3 assign[71] + 2 assign[72] + 2 assign[73]
   + 2 assign[74] + 2 assign[75] + 2 assign[76] + 2 assign[77]
  waiting_time: Priority=2 Weight=1 AbsTol=0 RelTol=0
   6 assign[0] + 6 assign[1] + 6 assign[2] + 6 assign[3] + 6 assign[4]
   + 6 assign[5] + 5.25 assign[6] + 5.25 assign[7] + 5.25 assign[8]
   + 5.25 assign[9] + 5.25 assign[10] + 5.25 assign[11] + 4.5 assign[12]
   + 4.5 assign[13] + 4.5 assign[14] + 4.5 assign[15] + 4.5 assign[16]
   + 4.5 assign[17] + 4.5 assign[18] + 4.5 assign[19] + 4.5 assign[20]
   + 3.75 assign[21] + 3.75 assign[22] + 3.75 assign[23] + 3.75 assign[24]
   + 3.75 assign[25] + 3.75 assign[26] + 3.75 assign[27] + 3.75 assign[28]
   + 3.75 assign[29] + 3 assign[30] + 3 assign[31] + 3 assign[32]
   + 3 assign[33] + 3 assign[34] + 3 assign[35] + 3 assign[36]
   + 3 assign[37] + 3 assign[38] + 2.25 assign[39] + 2.25 assign[40]
   + 2.25 assign[41] + 2.25 assign[42] + 2.25 assign[43] + 2.25 assign[44]
   + 2.25 assign[45] + 2.25 assign[46] + 2.25 assign[47] + 1.5 assign[48]
   + 1.5 assign[49] + 1.5 assign[50] + 1.5 assign[51] + 1.5 assign[52]
   + 1.5 assign[53] + 1.5 assign[54] + 1.5 assign[55] + 1.5 assign[56]
   + 0.75 assign[57] + 0.75 assign[58] + 0.75 assign[59] + 0.75 assign[60]
   + 0.75 assign[61] + 0.75 assign[62] + 0.75 assign[63] + 0.75 assign[64]
   + 0.75 assign[65]
  travel_time: Priority=1 Weight=1 AbsTol=0 RelTol=0
   - 12.11265 assign[0] - 19.16458333333333 assign[1] - 17.72245 assign[2]
   - 12.11265 assign[3] - 19.16458333333333 assign[4] - 17.72245 assign[5]
   - 12.11265 assign[6] - 19.16458333333333 assign[7] - 17.72245 assign[8]
   - 12.11265 assign[9] - 19.16458333333333 assign[10]
   - 17.72245 assign[11] - 12.11265 assign[12]
   - 19.16458333333333 assign[13] - 17.72245 assign[14]
   - 12.11265 assign[15] - 19.16458333333333 assign[16]
   - 17.72245 assign[17] - 12.11265 assign[18]
   - 19.16458333333333 assign[19] - 17.72245 assign[20]
   - 12.11265 assign[21] - 19.16458333333333 assign[22]
   - 17.72245 assign[23] - 12.11265 assign[24]
   - 19.16458333333333 assign[25] - 17.72245 assign[26]
   - 12.11265 assign[27] - 19.16458333333333 assign[28]
   - 17.72245 assign[29] - 12.11265 assign[30]
   - 19.16458333333333 assign[31] - 17.72245 assign[32]
   - 12.11265 assign[33] - 19.16458333333333 assign[34]
   - 17.72245 assign[35] - 12.11265 assign[36]
   - 19.16458333333333 assign[37] - 17.72245 assign[38]
   - 12.11265 assign[39] - 19.16458333333333 assign[40]
   - 17.72245 assign[41] - 12.11265 assign[42]
   - 19.16458333333333 assign[43] - 17.72245 assign[44]
   - 12.11265 assign[45] - 19.16458333333333 assign[46]
   - 17.72245 assign[47] - 12.11265 assign[48]
   - 19.16458333333333 assign[49] - 17.72245 assign[50]
   - 12.11265 assign[51] - 19.16458333333333 assign[52]
   - 17.72245 assign[53] - 12.11265 assign[54]
   - 19.16458333333333 assign[55] - 17.72245 assign[56]
   - 12.11265 assign[57] - 19.16458333333333 assign[58]
   - 17.72245 assign[59] - 12.11265 assign[60]
   - 19.16458333333333 assign[61] - 17.72245 assign[62]
   - 12.11265 assign[63] - 19.16458333333333 assign[64]
   - 17.72245 assign[65] - 12.11265 assign[66]
   - 19.16458333333333 assign[67] - 17.72245 assign[68]
   - 12.11265 assign[69] - 19.16458333333333 assign[70]
   - 17.72245 assign[71] - 12.11265 assign[72]
   - 19.16458333333333 assign[73] - 17.72245 assign[74]
   - 12.11265 assign[75] - 19.16458333333333 assign[76]
   - 17.72245 assign[77]
  deterministic_tiebreak: Priority=0 Weight=1 AbsTol=0 RelTol=0
   - assign[1] - 2 assign[2] - 3 assign[3] - 4 assign[4] - 5 assign[5]
   - 6 assign[6] - 7 assign[7] - 8 assign[8] - 9 assign[9] - 10 assign[10]
   - 11 assign[11] - 12 assign[12] - 13 assign[13] - 14 assign[14]
   - 15 assign[15] - 16 assign[16] - 17 assign[17] - 18 assign[18]
   - 19 assign[19] - 20 assign[20] - 21 assign[21] - 22 assign[22]
   - 23 assign[23] - 24 assign[24] - 25 assign[25] - 26 assign[26]
   - 27 assign[27] - 28 assign[28] - 29 assign[29] - 30 assign[30]
   - 31 assign[31] - 32 assign[32] - 33 assign[33] - 34 assign[34]
   - 35 assign[35] - 36 assign[36] - 37 assign[37] - 38 assign[38]
   - 39 assign[39] - 40 assign[40] - 41 assign[41] - 42 assign[42]
   - 43 assign[43] - 44 assign[44] - 45 assign[45] - 46 assign[46]
   - 47 assign[47] - 48 assign[48] - 49 assign[49] - 50 assign[50]
   - 51 assign[51] - 52 assign[52] - 53 assign[53] - 54 assign[54]
   - 55 assign[55] - 56 assign[56] - 57 assign[57] - 58 assign[58]
   - 59 assign[59] - 60 assign[60] - 61 assign[61] - 62 assign[62]
   - 63 assign[63] - 64 assign[64] - 65 assign[65] - 66 assign[66]
   - 67 assign[67] - 68 assign[68] - 69 assign[69] - 70 assign[70]
   - 71 assign[71] - 72 assign[72] - 73 assign[73] - 74 assign[74]
   - 75 assign[75] - 76 assign[76] - 77 assign[77]
Subject To
 exactly_one_dispatch: assign[0] + assign[1] + assign[2] + assign[3]
   + assign[4] + assign[5] + assign[6] + assign[7] + assign[8] + assign[9]
   + assign[10] + assign[11] + assign[12] + assign[13] + assign[14]
   + assign[15] + assign[16] + assign[17] + assign[18] + assign[19]
   + assign[20] + assign[21] + assign[22] + assign[23] + assign[24]
   + assign[25] + assign[26] + assign[27] + assign[28] + assign[29]
   + assign[30] + assign[31] + assign[32] + assign[33] + assign[34]
   + assign[35] + assign[36] + assign[37] + assign[38] + assign[39]
   + assign[40] + assign[41] + assign[42] + assign[43] + assign[44]
   + assign[45] + assign[46] + assign[47] + assign[48] + assign[49]
   + assign[50] + assign[51] + assign[52] + assign[53] + assign[54]
   + assign[55] + assign[56] + assign[57] + assign[58] + assign[59]
   + assign[60] + assign[61] + assign[62] + assign[63] + assign[64]
   + assign[65] + assign[66] + assign[67] + assign[68] + assign[69]
   + assign[70] + assign[71] + assign[72] + assign[73] + assign[74]
   + assign[75] + assign[76] + assign[77] = 1
 capacity_H001_MONITORED: <= 12
 capacity_H001_NON_MONITORED: <= 4
 capacity_H002_MONITORED: assign[0] + assign[3] + assign[6] + assign[9]
   + assign[12] + assign[15] + assign[18] + assign[21] + assign[24]
   + assign[27] + assign[30] + assign[33] + assign[36] + assign[39]
   + assign[42] + assign[45] + assign[48] + assign[51] + assign[54]
   + assign[57] + assign[60] + assign[63] + assign[66] + assign[69]
   + assign[72] + assign[75] <= 8
 capacity_H002_NON_MONITORED: <= 9
 capacity_H003_MONITORED: assign[1] + assign[4] + assign[7] + assign[10]
   + assign[13] + assign[16] + assign[19] + assign[22] + assign[25]
   + assign[28] + assign[31] + assign[34] + assign[37] + assign[40]
   + assign[43] + assign[46] + assign[49] + assign[52] + assign[55]
   + assign[58] + assign[61] + assign[64] + assign[67] + assign[70]
   + assign[73] + assign[76] <= 29
 capacity_H003_NON_MONITORED: <= 8
 capacity_H004_MONITORED: <= 9
 capacity_H004_NON_MONITORED: <= 4
 capacity_H005_MONITORED: <= 6
 capacity_H005_NON_MONITORED: <= 2
 capacity_H006_MONITORED: assign[2] + assign[5] + assign[8] + assign[11]
   + assign[14] + assign[17] + assign[20] + assign[23] + assign[26]
   + assign[29] + assign[32] + assign[35] + assign[38] + assign[41]
   + assign[44] + assign[47] + assign[50] + assign[53] + assign[56]
   + assign[59] + assign[62] + assign[65] + assign[68] + assign[71]
   + assign[74] + assign[77] <= 11
 capacity_H006_NON_MONITORED: <= 4
 capacity_H007_MONITORED: <= 9
 capacity_H007_NON_MONITORED: <= 6
 capacity_H008_MONITORED: <= 8
 capacity_H008_NON_MONITORED: <= 0
 capacity_H009_MONITORED: <= 15
 capacity_H009_NON_MONITORED: <= 4
 capacity_H010_MONITORED: <= 6
 capacity_H010_NON_MONITORED: <= 2
 capacity_H011_MONITORED: <= 8
 capacity_H011_NON_MONITORED: <= 6
 capacity_H012_MONITORED: <= 21
 capacity_H012_NON_MONITORED: <= 3
 capacity_H013_MONITORED: <= 11
 capacity_H013_NON_MONITORED: <= 4
 capacity_H014_MONITORED: <= 8
 capacity_H014_NON_MONITORED: <= 2
Bounds
Binaries
 assign[0] assign[1] assign[2] assign[3] assign[4] assign[5] assign[6]
 assign[7] assign[8] assign[9] assign[10] assign[11] assign[12] assign[13]
 assign[14] assign[15] assign[16] assign[17] assign[18] assign[19]
 assign[20] assign[21] assign[22] assign[23] assign[24] assign[25]
 assign[26] assign[27] assign[28] assign[29] assign[30] assign[31]
 assign[32] assign[33] assign[34] assign[35] assign[36] assign[37]
 assign[38] assign[39] assign[40] assign[41] assign[42] assign[43]
 assign[44] assign[45] assign[46] assign[47] assign[48] assign[49]
 assign[50] assign[51] assign[52] assign[53] assign[54] assign[55]
 assign[56] assign[57] assign[58] assign[59] assign[60] assign[61]
 assign[62] assign[63] assign[64] assign[65] assign[66] assign[67]
 assign[68] assign[69] assign[70] assign[71] assign[72] assign[73]
 assign[74] assign[75] assign[76] assign[77]
End
