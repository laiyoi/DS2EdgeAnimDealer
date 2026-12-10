# Odradek Animation Index & State Mapping

- **Arm `DSSimpleAnimationComponentResource`**: `31126:29223` (93 animations)
- **Body `DSSimpleAnimationComponentResource`**: `31126:19773` (64 animations)

## 1. State Machine Comparison (Arm vs Body)

| State | Arm Play Indices | Arm Check `[+0x9c]` | Body Play Indices | Body Check `[+0x9c]` |
| --- | --- | --- | --- | --- |
| `Drown` | - | - | 56 | 56 |
| `ForceSleep` | 79, 85 | 79 | 53, 56 | 53, 56 |
| `Guard` | 34, 35, 38, 87 | 87 | 19, 20, 21, 22, 23, 58 | 19, 23, 58 |
| `KnotSpace` | 79, 85 | 79 | 53, 56 | 53, 56 |
| `ManualLight` | 0, 85, 87 | 58, 87 | 53, 56, 58, 63 | 53, 56, 58 |
| `Pacify` | 49, 50, 51, 52, 65, 66, 67, 68, 69, 70, 71, 72, 87 | - | 29, 31, 32, 33, 34, 35, 36, 37 | - |
| `SearchEnemy` | 4, 6, 7, 8, 9, 39, 40, 44, 58, 85, 86, 87, 92 | 4, 6, 9, 39, 40, 58, 86, 87, 92 | 3, 5, 6, 7, 8, 24, 25, 29, 43, 44, 57, 58, 62 | 3, 5, 8, 24, 25, 43, 57, 58, 62 |
| `Sequence` | 85 | - | 53, 56 | 56 |
| `Sleep` | 79, 85 | 79 | 53, 56 | 53, 56 |
| `StressMax` | 0, 1, 2, 87 | 0, 1, 87 | 0, 1, 2, 58 | 0, 1, 58 |
| `UseSensor` | 24, 57, 76, 78, 87 | 79, 87 | 29, 52, 58 | 52, 58 |

## 2. Arm Index Remapping Pairs (`DSOdradekArmComponent::PlayAnimation`)

| Base Arm Index | Remapped Variant Index | Helper RVA |
| --- | --- | --- |
| 44 | 20 | `0xdd8840` |
| 56 | 20 | `0xdd8840` |
| 57 | 20 | `0xdd8840` |
| 45 | 21 | `0xdd8840` |
| 28 | 10 | `0xdd8840` |
| 38 | 19 | `0xdd8840` |
| 37 | 18 | `0xdd8840` |
| 34 | 15 | `0xdd8840` |
| 35 | 16 | `0xdd8840` |
| 36 | 17 | `0xdd8840` |
| 33 | 14 | `0xdd8840` |
| 32 | 13 | `0xdd8840` |
| 30 | 11 | `0xdd8840` |
| 31 | 12 | `0xdd8840` |
| 64 | 22 | `0xdd8840` |

## 3. Arm Animations (`0..N-1`)

| Index | ObjectId | Frames | Duration (s) | States (`DS2.exe`) | Events / Sounds |
| --- | --- | --- | --- | --- | --- |
| 0 | `31126:6547` | 241 | 4.004 | ManualLight, StressMax | sd_sfx_odr_sam_autointoxication_st |
| 1 | `31126:8465` | 61 | 1.001 | StressMax | sd_sfx_odr_sam_autointoxication_ed |
| 2 | `31126:18565` | 229 | 3.804 | StressMax | sd_sfx_odr_sam_autointoxication_lp |
| 3 | `31126:33083` | 61 | 1.001 | - | - |
| 4 | `31126:12103` | 235 | 3.904 | SearchEnemy | sd_sfx_odr_sam_convulsion |
| 5 | `31126:21522` | 77 | 1.268 | - | sd_sfx_odr_sam_cross_rnd_lp, sd_sfx_odr_sam_cross_st |
| 6 | `31126:24867` | 29 | 0.467 | SearchEnemy | sd_sfx_odr_sam_cross_ed |
| 7 | `31126:12685` | 61 | 1.001 | SearchEnemy | - |
| 8 | `31126:40274` | 168 | 2.786 | SearchEnemy | sd_sfx_odr_sam_cross_lp |
| 9 | `31126:17940` | 72 | 1.185 | SearchEnemy | sd_sfx_odr_sam_cross_st |
| 10 | `31126:43781` | 61 | 1.001 | - | - |
| 11 | `31126:44032` | 31 | 0.501 | - | - |
| 12 | `31126:34296` | 37 | 0.601 | - | - |
| 13 | `31126:10723` | 399 | 6.640 | - | - |
| 14 | `31126:8890` | 31 | 0.501 | - | - |
| 15 | `31126:28191` | 26 | 0.417 | - | - |
| 16 | `31126:10487` | 24 | 0.384 | - | - |
| 17 | `31126:38310` | 24 | 0.384 | - | - |
| 18 | `31126:15779` | 161 | 2.669 | - | - |
| 19 | `31126:19470` | 21 | 0.334 | - | - |
| 20 | `31126:16404` | 61 | 1.001 | - | - |
| 21 | `31126:28862` | 61 | 1.001 | - | - |
| 22 | `31126:5194` | 399 | 6.640 | - | - |
| 23 | `31126:47133` | 133 | 2.202 | - | sd_sfx_odr_sam_damage |
| 24 | `31126:31790` | 61 | 1.001 | UseSensor | - |
| 25 | `31126:44365` | 81 | 1.335 | - | - |
| 26 | `31126:24204` | 383 | 6.373 | - | - |
| 27 | `31126:31056` | 43 | 0.701 | - | - |
| 28 | `31126:36491` | 61 | 1.001 | - | - |
| 29 | `31126:41892` | 161 | 2.669 | - | sd_sfx_odr_sam_good |
| 30 | `31126:21327` | 31 | 0.501 | - | - |
| 31 | `31126:37761` | 37 | 0.601 | - | - |
| 32 | `31126:7766` | 399 | 6.640 | - | - |
| 33 | `31126:17483` | 31 | 0.501 | - | - |
| 34 | `31126:4305` | 26 | 0.417 | Guard | - |
| 35 | `31126:35279` | 24 | 0.384 | Guard | - |
| 36 | `31126:17510` | 24 | 0.384 | - | - |
| 37 | `31126:30583` | 161 | 2.669 | - | - |
| 38 | `31126:12672` | 21 | 0.334 | Guard | - |
| 39 | `31126:19113` | 61 | 1.001 | SearchEnemy | - |
| 40 | `31126:47533` | 47 | 0.767 | SearchEnemy | - |
| 41 | `31126:39311` | 301 | 5.005 | - | sd_sfx_odr_sam_happy_a |
| 42 | `31126:9568` | 195 | 3.237 | - | sd_sfx_odr_sam_happy_b |
| 43 | `31126:27886` | 61 | 1.001 | - | - |
| 44 | `31126:25827` | 61 | 1.001 | SearchEnemy | - |
| 45 | `31126:9302` | 61 | 1.001 | - | - |
| 46 | `31126:40282` | 155 | 2.569 | - | sd_sfx_odradek_sam_pacify_end |
| 47 | `31126:6545` | 523 | 8.709 | - | - |
| 48 | `31126:33599` | 52 | 0.851 | - | sd_sfx_odradek_sam_pacify_start |
| 49 | `31126:11666` | 318 | 5.289 | Pacify | sd_sfx_odradek_sam_pacify_end |
| 50 | `31126:6364` | 561 | 9.343 | Pacify | - |
| 51 | `31126:26136` | 167 | 2.769 | Pacify | sd_sfx_odradek_sam_pacify_start |
| 52 | `31126:12389` | 103 | 1.702 | Pacify | sd_sfx_odradek_sam_pacify_ready |
| 53 | `31126:24900` | 161 | 2.669 | - | sd_sfx_odr_sam_pain_ed |
| 54 | `31126:12095` | 245 | 4.071 | - | sd_sfx_odr_sam_pain_lp |
| 55 | `31126:26414` | 43 | 0.701 | - | sd_sfx_odr_sam_pain_st |
| 56 | `31126:40934` | 177 | 2.936 | - | - |
| 57 | `31126:43618` | 231 | 3.837 | UseSensor | - |
| 58 | `31126:37888` | 46 | 0.751 | ManualLight, SearchEnemy | - |
| 59 | `31126:46643` | 61 | 1.001 | - | - |
| 60 | `31126:27504` | 41 | 0.667 | - | - |
| 61 | `31126:6502` | 241 | 4.004 | - | - |
| 62 | `31126:42924` | 31 | 0.501 | - | - |
| 63 | `31126:6355` | 31 | 0.501 | - | - |
| 64 | `31126:16232` | 399 | 6.640 | - | - |
| 65 | `31126:37840` | 155 | 2.569 | Pacify | - |
| 66 | `31126:15712` | 523 | 8.709 | Pacify | - |
| 67 | `31126:28013` | 52 | 0.851 | Pacify | - |
| 68 | `31126:13572` | 103 | 1.702 | Pacify | - |
| 69 | `31126:33274` | 155 | 2.569 | Pacify | - |
| 70 | `31126:46421` | 523 | 8.709 | Pacify | - |
| 71 | `31126:22173` | 52 | 0.851 | Pacify | - |
| 72 | `31126:24190` | 103 | 1.702 | Pacify | - |
| 73 | `31126:46514` | 277 | 4.605 | - | sd_sfx_odradek_sam_scared_lp |
| 74 | `31126:37241` | 141 | 2.336 | - | sd_sfx_odr_sam_scared_ed |
| 75 | `31126:18572` | 93 | 1.535 | - | sd_sfx_odradek_sam_scared_lp_short |
| 76 | `31126:31115` | 61 | 1.001 | UseSensor | - |
| 77 | `31126:11980` | 61 | 1.001 | - | - |
| 78 | `31126:15823` | 61 | 1.001 | UseSensor | - |
| 79 | `31126:36168` | 89 | 1.468 | ForceSleep, KnotSpace, Sleep, UseSensor | sd_sfx_odr_sam_deactivate_start_beep, sd_sfx_odr_sam_sleep |
| 80 | `31126:11139` | 181 | 3.003 | - | - |
| 81 | `31126:43150` | 89 | 1.468 | - | - |
| 82 | `31126:8433` | 61 | 1.001 | - | - |
| 83 | `31126:10145` | 89 | 1.468 | - | - |
| 84 | `31126:44801` | 91 | 1.502 | - | - |
| 85 | `53311:0` | 61 | 1.001 | ForceSleep, KnotSpace, ManualLight, SearchEnemy, Sequence, Sleep | - |
| 86 | `31126:22072` | 131 | 2.169 | SearchEnemy | sd_sfx_odr_sam_pre_surprise, sd_sfx_odr_sam_surprise |
| 87 | `31126:41775` | 79 | 1.301 | Guard, ManualLight, Pacify, SearchEnemy, StressMax, UseSensor | sd_sfx_odr_sam_activate_start_beep, sd_sfx_odr_sam_wakeup |
| 88 | `31126:29727` | 79 | 1.301 | - | - |
| 89 | `31126:45677` | 79 | 1.301 | - | - |
| 90 | `31126:10628` | 61 | 1.001 | - | - |
| 91 | `31126:33143` | 293 | 4.872 | - | sd_sfx_odr_sam_worry_1st, sd_sfx_odr_sam_worry_2nd, sd_sfx_odr_sam_worry_3rd |
| 92 | `31126:23297` | 161 | 2.669 | SearchEnemy | - |

## 4. Body Animations (`0..N-1`)

| Index | ObjectId | Frames | Duration (s) | States (`DS2.exe`) | Events / Sounds |
| --- | --- | --- | --- | --- | --- |
| 0 | `31126:35182` | 241 | 4.004 | StressMax | sd_sfx_odr_sam_autointoxication_oneshot |
| 1 | `31126:25580` | 61 | 1.001 | StressMax | - |
| 2 | `31126:13797` | 229 | 3.804 | StressMax | sd_sfx_odr_sam_autointoxication_shudder_01, sd_sfx_odr_sam_autointoxication_shudder_02 |
| 3 | `31126:7289` | 235 | 3.904 | SearchEnemy | - |
| 4 | `31126:26211` | 77 | 1.268 | - | - |
| 5 | `31126:46077` | 29 | 0.467 | SearchEnemy | - |
| 6 | `31126:40798` | 61 | 1.001 | SearchEnemy | - |
| 7 | `31126:20994` | 168 | 2.786 | SearchEnemy | - |
| 8 | `31126:5070` | 72 | 1.185 | SearchEnemy | - |
| 9 | `31126:18747` | 26 | 0.417 | - | - |
| 10 | `31126:36699` | 133 | 2.202 | - | - |
| 11 | `31126:26559` | 81 | 1.335 | - | - |
| 12 | `31126:40587` | 383 | 6.373 | - | sd_sfx_odr_sam_drown |
| 13 | `31126:4854` | 43 | 0.701 | - | - |
| 14 | `31126:6047` | 161 | 2.669 | - | - |
| 15 | `31126:24118` | 31 | 0.501 | - | sd_sfx_odr_sam_spin_fast_end |
| 16 | `31126:45030` | 37 | 0.601 | - | sd_sfx_odr_sam_spin_fast_single |
| 17 | `31126:22849` | 399 | 6.640 | - | sd_sfx_odr_sam_spin_fast_lp, sd_sfx_odr_sam_spin_fast_single |
| 18 | `31126:39907` | 31 | 0.501 | - | sd_sfx_odr_sam_spin_fast_single |
| 19 | `31126:12959` | 26 | 0.417 | Guard | sd_sfx_odr_sam_spin_fast_end, sd_sfx_bb_feaver_spin_lp |
| 20 | `31126:24691` | 24 | 0.384 | Guard | sd_sfx_odr_sam_spin_fast_single, sd_sfx_bb_feaver_spin_lp |
| 21 | `31126:29326` | 24 | 0.384 | Guard | sd_sfx_odr_sam_spin_fast_single, sd_sfx_bb_feaver_spin_lp |
| 22 | `31126:12751` | 161 | 2.669 | Guard | sd_sfx_bb_feaver_spin_lp, sd_sfx_odr_sam_warning_click |
| 23 | `31126:24829` | 21 | 0.334 | Guard | sd_sfx_odr_sam_spin_fast_single, sd_sfx_bb_feaver_spin_lp |
| 24 | `31126:26755` | 61 | 1.001 | SearchEnemy | sd_sfx_odr_sam_spin_fast_start |
| 25 | `31126:38677` | 47 | 0.767 | SearchEnemy | sd_sfx_odr_sam_spin_fast_lp |
| 26 | `31126:6348` | 301 | 5.005 | - | - |
| 27 | `31126:41913` | 195 | 3.237 | - | - |
| 28 | `31126:28859` | 61 | 1.001 | - | - |
| 29 | `31126:29413` | 61 | 1.001 | Pacify, SearchEnemy, UseSensor | - |
| 30 | `31126:32928` | 61 | 1.001 | - | - |
| 31 | `31126:40793` | 155 | 2.569 | Pacify | - |
| 32 | `31126:32245` | 523 | 8.709 | Pacify | - |
| 33 | `31126:4280` | 52 | 0.851 | Pacify | - |
| 34 | `31126:24299` | 318 | 5.289 | Pacify | - |
| 35 | `31126:46589` | 561 | 9.343 | Pacify | - |
| 36 | `31126:41278` | 167 | 2.769 | Pacify | sd_sfx_odr_sam_warning_click |
| 37 | `31126:14244` | 103 | 1.702 | Pacify | - |
| 38 | `31126:13596` | 161 | 2.669 | - | - |
| 39 | `31126:29778` | 245 | 4.071 | - | - |
| 40 | `31126:12445` | 43 | 0.701 | - | - |
| 41 | `31126:29204` | 177 | 2.936 | - | sd_sfx_odr_sam_passive_search_s |
| 42 | `31126:30295` | 231 | 3.837 | - | sd_sfx_odr_sam_passive_search_l, sd_sfx_odr_sam_passive_search_single, sd_sfx_odr_sam_turn |
| 43 | `31126:37311` | 46 | 0.751 | SearchEnemy | sd_sfx_odr_sam_cross_ed |
| 44 | `31126:27761` | 61 | 1.001 | SearchEnemy | sd_sfx_odr_sam_spin_fast_single |
| 45 | `31126:6507` | 41 | 0.667 | - | sd_sfx_odr_sam_spin_fast_single |
| 46 | `31126:11007` | 241 | 4.004 | - | - |
| 47 | `31126:8420` | 31 | 0.501 | - | - |
| 48 | `31126:47864` | 31 | 0.501 | - | - |
| 49 | `31126:38817` | 277 | 4.605 | - | - |
| 50 | `31126:21549` | 141 | 2.336 | - | - |
| 51 | `31126:44389` | 93 | 1.535 | - | - |
| 52 | `31126:38297` | 61 | 1.001 | UseSensor | - |
| 53 | `31126:25924` | 89 | 1.468 | ForceSleep, KnotSpace, ManualLight, Sequence, Sleep | - |
| 54 | `31126:46638` | 181 | 3.003 | - | - |
| 55 | `31126:29933` | 91 | 1.502 | - | - |
| 56 | `31347:0` | 61 | 1.001 | Drown, ForceSleep, KnotSpace, ManualLight, Sequence, Sleep | - |
| 57 | `31126:43511` | 131 | 2.169 | SearchEnemy | - |
| 58 | `31126:36340` | 79 | 1.301 | Guard, ManualLight, SearchEnemy, StressMax, UseSensor | - |
| 59 | `31126:27478` | 16 | 0.250 | - | sd_sfx_odr_sam_warning_click |
| 60 | `31126:23028` | 179 | 2.970 | - | - |
| 61 | `31126:41267` | 293 | 4.872 | - | - |
| 62 | `31126:25942` | 161 | 2.669 | SearchEnemy | - |
| 63 | `31126:29074` | 61 | 1.001 | ManualLight | - |
