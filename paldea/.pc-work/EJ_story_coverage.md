# EJ - Scarlet/Violet story coverage in the Z-A host

Read each row as a player objective. **Static staged** means the named workstream has authored data or a fixture for part of that objective. **Native passed** applies only to the precise operation described. **Missing** means the reviewed workstream notes record no implementation of the playable sequence. Unresolved IDs need a source-to-beat join. Endpoint flags establish completion evidence only. Edition pairs share a row where their story structure agrees. The local source is Violet.

Evidence: W7's private flag inventory was checked against the W25 Violet Lua copy. W25's scene inventory and EG4's decoded barrage tables identify gym and base mechanics. Port status comes from the W1, N/X, AD, W6C/W6T, W7, W9, W24, W25, DK, EC, DS, EG, EA/EB/EH and CE notes, with checkpoint entries for W7 save/Continue, W5 field spawning, DZ Glaseado and EG5. Source-game reference replays are excluded from host pass counts.

| Beat | SV event/flag IDs | Workstream(s) | Status | Gap |
|---|---|---|---|---|
| Opening - wake, Mom, uniform/bag, Clavell and school invitation | common_0030, common_0040 | W1 / N/X / W24 | static staged | Home dialogue bindings exist. Join first arrival, actor talk, gifts and exit. |
| Walk the starters to the estate, meet Nemona, choose and name a starter, first beach battle | common_0060-0080 (approach and choice) | N/X / AD / W6C | static staged | Grant the chosen starter and select the corresponding rival team on the same save. |
| Poco Path catch lesson, sandwich rescue, Inlet Grotto and Houndoom, lighthouse Arven fight and Poke Ball handoff | Unresolved | AD / W5 / W6T / W7 | missing | Chain catch, escort, rescue and ownership flags to the lighthouse departure. |
| Los Platos Pokemon Center, Mesagoza gate rival fight and Tera tutorial, rescue Penny from grunts | Unresolved | CE / W6T / W24 | missing | Join gate arrival, Tera Orb grant and school approach. |
| Class introduction, cafeteria Arven, Cassiopeia call, staff room Nemona, director/professor, dorm and Treasure Hunt | Unresolved | EH / W7 / W1 | missing | Route school visits, time skip, assembly, ride unlock and all three quest offers. |
| Save and continue between story beats (shared prerequisite) | W7 SV registration probe key[1] (test selector) | W7 | native passed | 03 save/Continue restored one SV key. Multi-step quest resume still needs proof. |
| Victory Road - Cortondo - olive roll and Katy | WEVT_GYM_MUSHI_CLEAR | W25 / DK / W7 | static staged | Roll physics and finish contact. Verify badge/TM and next objective after victory. |
| Victory Road - Artazon - find ten Sunflora and beat Brassius | WEVT_GYM_KUSA_CLEAR | W25 / DK / W7 | static staged | Follower collection and return count. Verify badge/TM and next objective after victory. |
| Victory Road - Levincia - Iono's three Clavell searches, Gym Trainers and Iono | WEVT_GYM_DENKI_CLEAR | W25 / DK / W7 | static staged | Target selection and interleaved battles. Verify badge/TM and next objective after victory. |
| Victory Road - Cascarrafa - return Kofu's wallet at Porto Marinada, auction and Kofu | WEVT_GYM_MIZU_CLEAR | W25 / DK / W7 | static staged | Verify bids, purse and return trip. Verify badge/TM and next objective after victory. |
| Victory Road - Medali - clues, secret menu order and Larry | WEVT_GYM_NORMAL_CLEAR | W25 / DK / W7 | static staged | Restaurant order and court change. Verify badge/TM and next objective after victory. |
| Victory Road - Montenevera - three opening acts and Ryme | WEVT_GYM_GHOST_CLEAR | W25 / DK / W7 | static staged | Restore doubles and audience effects. Verify badge/TM and next objective after victory. |
| Victory Road - Alfornada - emotional spectrum practice and Tulip | WEVT_GYM_ESPER_CLEAR | W25 / DK / W7 | static staged | Timed inputs and intervening fights. Verify badge/TM and next objective after victory. |
| Victory Road - Glaseado - slope run and Grusha | WEVT_GYM_KOORI_CLEAR | W25 / DZ / DK / W7 | static staged | Rebuild DZ against current trainer fix and verify timed gates. Verify badge/TM and next objective after victory. |
| Nemona challenges at the third, fifth and seventh gym milestones | Unresolved | W6T / W7 / W24 | missing | Schedule the rival by badge count, independently of gym order and starter choice. |
| Pokemon League assessment interview | Unresolved | DK / EH / W7 | missing | Implement answers, failure/retry and Elite Test admission. |
| Elite Test - Rika, Poppy, Larry, Hassel, then Top Champion Geeta | Unresolved | DK / W6C / W7 | static staged | Six League actors share the exterior entrance in DK. Chain four fights, Geeta and Champion rank. |
| Nemona's final challenge in Mesagoza | Unresolved | DK / W24 / W7 | static staged | Move champion fight to the plaza, select starter-dependent team and complete Victory Road. |
| Path of Legends - Klawf | FEVT_NUSHI_IWA_EVENT_END | W9 / W7 / W24 | static staged | Connect pursuit, Arven-assisted fight, Herba Mystica picnic, Mabosstiff recovery and dash unlock. |
| Path of Legends - Bombirdier | FEVT_NUSHI_HIKOU_EVENT_END | W9 / W7 / W24 | static staged | Connect pursuit, Arven-assisted fight, Herba Mystica picnic, Mabosstiff recovery and swim unlock. |
| Path of Legends - Orthworm | FEVT_NUSHI_HAGANE_EVENT_END | W9 / W7 / W24 | static staged | Connect pursuit, Arven-assisted fight, Herba Mystica picnic, Mabosstiff recovery and high jump unlock. |
| Path of Legends - Great Tusk / Iron Treads | FEVT_NUSHI_JIMEN_EVENT_END | W9 / W7 / W24 | static staged | Connect pursuit, Arven-assisted fight, Herba Mystica picnic, Mabosstiff recovery and glide unlock. Select by edition. |
| Path of Legends - Dondozo and Tatsugiri | FEVT_NUSHI_DRAGON_EVENT_END | W9 / W7 / W24 | static staged | Connect pursuit, Arven-assisted fight, Herba Mystica picnic, Mabosstiff recovery and climb unlock. |
| Arven's lighthouse lab visit, full-team battle and expedition invitation | Unresolved | W6T / W7 / EA | missing | Consume five Titan clears and recruit the expedition party. |
| Starfall Street - Segin / Giacomo | WEVT_DAN_AKU_CLEAR | EG / W9 / W6T / W7 | static staged | Link gate encounter, timed 30-KO barrage, boss team and Starmobile to flashback, badge, TM, LP and supply delivery. |
| Starfall Street - Schedar / Mela | WEVT_DAN_HONOO_CLEAR | EG / W9 / W6T / W7 | static staged | Link gate encounter, timed 30-KO barrage, boss team and Starmobile to flashback, badge, TM, LP and supply delivery. |
| Starfall Street - Navi / Atticus | WEVT_DAN_DOKU_CLEAR | EG / W9 / W6T / W7 | static staged | Link gate encounter, timed 30-KO barrage, boss team and Starmobile to flashback, badge, TM, LP and supply delivery. |
| Starfall Street - Ruchbah / Ortega | WEVT_DAN_FAIRY_CLEAR | EG / W9 / W6T / W7 | static staged | Link gate encounter, timed 30-KO barrage, boss team and Starmobile to flashback, badge, TM, LP and supply delivery. |
| Starfall Street - Caph / Eri | WEVT_DAN_KAKUTOU_CLEAR | EG / W9 / W6T / W7 | static staged | Link gate encounter, timed 30-KO barrage, boss team and Starmobile to flashback, badge, TM, LP and supply delivery. |
| Clive reveals Clavell, academy entrance duel, nighttime courtyard Penny battle, Operation Star resolution | Unresolved | W6T / W24 / EH / W7 | missing | Wire five-base gate, both battles, identity reveal and Penny's final reward. |
| The Way Home - Zero Gate reunion, descent with friends, disable four research-station locks | FEVT_ATLANTIS_BASE_A1_EVENT_END, A2/A3 siblings (partial) | EA / CE / W5 / W7 | static staged | Nine EA room imports cover geometry. Add companion dialogue, station encounters, four lock writes and lab gate. |
| Zero Lab - Paradox ambush, professor reveal, AI Sada/Turo battle, Paradise Protection Protocol, ride partner duel, farewell and credits | FSYS_SCENARIO_GAME_CLEAR (endpoint) | EA / W9 / W6T / W7 | missing | Select edition, enforce ball lock, switch ride form, resolve time machine and return home. |
| Postgame - Geeta's inspection and eight stronger gym leader rematches | Unresolved | DK / W6T / W7 | missing | Track second clears separately and report to Geeta. |
| Academy Ace Tournament - inaugural Arven, Jacq, Dendra and Geeta bracket, repeat tournaments | FEVT_1ST_BATTLE_TOURNAMENT_LOST | EH / DK / W7 | missing | Add enrollment, four rounds, defeat/retry, repeat pools and subsequent raid-unlock calls. |
| Teal Mask - Briar's school trip, Mossui arrival, Carmine and Kieran, three signboards and local legend | Unresolved | EB / EC / W24 / W7 | static staged | EC stages three Carmine and five Kieran battles independently. Schedule by survey, time and progress. |
| Festival of Masks - dress up, Ogre Oustin', meet Ogerpon and recover dropped mask, hear grandfather's account | Unresolved | EB / W7 / W24 | missing | Wire festival night, minigame, secrecy and next-day objectives. |
| Crystal Pool crystal and Milotic, repair Teal Mask, Kieran steals mask, shrine confrontation and resurrection | Unresolved | W9 / EC / W7 | missing | Join material fetch, repair, Kieran duel and Loyal Three release. |
| Rescue Ogerpon and reclaim masks from Okidogi, Munkidori and Fezandipiti | sdc01_0400 | DS / EC / W7 | static staged | Gate each Titan-sized encounter and recovered mask, then recognize all three returns. |
| Dreaded Den - Kieran's challenge, four-mask Ogerpon battle, capture, Carmine farewell and departure | sdc01_0460; FSYS_SCENARIO_GAME_CLEAR_SU1 | DS / EC / W7 | static staged | Join phases to capture, party ownership, farewell and DLC completion. |
| Optional Kitakami - seven Ogre Clan battles, then Muramasa | Unresolved | EC / W7 | static staged | All eight encounters staged. Count seven distinct wins, unlock leader and pay milestone rewards. |
| Indigo Disk - Cyrano invitation, Lacey entrance battle, Terarium class and Alolan form, Carmine reunion, join League Club | Unresolved | EB / EC / W5 / W7 | missing | Implement exchange-student admission, class hand-in, cafeteria meeting, BP and club access. |
| BB League - Crispin - spicy sandwich, then Elite Four battle | WEVT_SDC02_HONOO_CLEAR_NUM | EC / W7 / EB | static staged | EC stages the opponent in singles. Implement trial rules, BP admission, doubles and ranking. |
| BB League - Amarys - flying time trial, then Elite Four battle | WEVT_SDC02_HAGANE_CLEAR_NUM | EC / W7 / EB | static staged | EC stages the opponent in singles. Implement trial rules, BP admission, doubles and ranking. |
| BB League - Lacey - Pokemon quiz, then Elite Four battle | WEVT_SDC02_FAIRY_CLEAR_NUM | EC / W7 / EB | static staged | EC stages the opponent in singles. Implement trial rules, BP admission, doubles and ranking. |
| BB League - Drayton - three Terarium-only trainer battles, then Elite Four battle | WEVT_SDC02_DRAGON_CLEAR_NUM | EC / W7 / EB | static staged | EC stages the opponent in singles. Implement trial rules, BP admission, doubles and ranking. |
| BB Champion Kieran, reconciliation begins and Briar summons the party | Unresolved | EC / W7 / EB | static staged | Restore doubles, champion succession and expedition prerequisites. |
| Underdepths - descend with Briar, Carmine and Kieran, clear crystal barriers, awaken Terapagos, Kieran captures it, Stellar crisis and joint battle | FSYS_SCENARIO_GAME_CLEAR_SU2 (endpoint) | EA / DS / W7 | static staged | Connect barrier guardians, chamber, Master Ball, phased fight, player capture and return. |
| Crystal Pool encounter with the professor and book exchange (optional coda) | Unresolved | EB / W24 / W7 | missing | Gate the encounter on DLC completion and book possession. |
| Mochi Mayhem - Mythical Pecha Berry at Peachy's, friends' visit, missing remote, possessed villagers, grandparents, Arven and Penny, Nemona, Pecharunt capture and farewell | FSYS_SCENARIO_LAST_EPISODE_CLEAR (endpoint) | EB / EC / DS / W24 / W7 | missing | Implement invitation, shop trigger, possession scenes, battle order, capture and epilogue clear. |

## JY arc audit and ports (2026-12-01, static)

Checked against (a) the stock pre-battle call (tf21, IE_tf21.md), (b) the single release world p1_wrlv (HB_install_world.md, IT_wrlv.py) and (c) imported rooms without navmesh/imap (JN_house_hang.md). JR's survey (JR_navmesh.md) does not exist yet. Queue log `lead-t3-q4.log`: the only arc run is ie-ek5-a (and its jh/jn retries); nothing is verified in game for any arc. New stages are under `private/jy` (EK, GD, GF, GG, ce-wrlv-az), first-beat specs are listed in `D:/Games/Paldea/temp/jy-ready.txt`. Generator `JY_stage.py`, runner and specs `JY_run.py`. Nothing committed.

| Arc | Staged | (a) tf21 | (b) p1_wrlv | (c) rooms | Verified in game | Missing |
|---|---|---|---|---|---|---|
| EK opening | ek5 and ek5-tf21 (567 files); new ek6-tf21 | ek5-tf21 stages the call on the Nemona pick; its run (ie-ek5-a) never got past the first load | Stage holds no p1_wrld bytes. Exterior is the t1 harness; the Cabo Poco door endpoint is only recorded (now as p1_wrlv) | p1_ekhm loads with the shell alone (jn-ek5-sh) but not with the full house: ie-ek5-a and jh-ek5-a sat on the loading tip from f4220. Navmesh/imap links are not the proven cause. ek6-tf21 drops props, animations and the doors link | Nothing | Stairs, Clavell, Nemona, battle and result are unrun. Production exterior in p1_wrlv (placements, court, door), W24 models, W12P starters |
| GC Ending | gc1 and gc1-tf21 (71 files, no p1_wrld bytes) | Call on the AI battle pick; never run | gc1-tf21 needs no port; the old runner mounted p1_wrld. jy-gc-a01 boots in p1_az0b with no p1_wrld. ce-wrlv-az is CE doors-02 renamed to p1_wrlv (40 files, not mounted by any spec) | Station rooms and the lab (p1_ei11-14, p1_ei21) come from the same DU importer as p1_ekhm; expect the same load problem. Not mounted in the first beat | Nothing | W4Z p1_az0b stage (held spec), EA doors-04 (not staged), station encounters, ambush, lab door, ball lock, credits. Release CE is doors-01, which has no Zero Gate route |
| GD Teal Mask | Beat graph only before; new gd1-tf21 (Carmine/Kieran lines from sdc01_0050 at the p1_dlc1 arrival, existing flag FSYS_YMAP_SCENARIO_SDC01_0050) | No battle in the first beat. EC-tf21 holds the Carmine rows with the call; not placed in Mossui | p1_dlc1 is the staged release DLC area; the old spec needed unstaged p1_dk1b | Outdoor, none | Nothing | The Carmine fight in Mossui, festival, masks, Ogerpon, Dreaded Den. Stand-in NPC model and spot |
| GF Indigo | Beat graph only before; new gf1-tf21 (Cyrano lines from sdc02_0010 at the p1_dlc2 entry, flag FSYS_YMAP_SCENARIO_SDC02_0010) | Same: no battle in the first beat | p1_dlc2 staged; old spec needed unstaged p1_db2b | Outdoor, none. Academy entrance room is unported | Nothing | Class hand-in, club, BP, four trials, doubles, champion |
| GG Ace | Plans only before; new gg1-tf21 (desk NPC and Enter/Not yet menu in the p1_acad hall, one new flag PLD_GG_ENROLLED, authored English text) | No battle yet; the bracket must be built under W6_TALK=tf21 | Hall comes from CE doors-02 assets, no world. EH rooms-01 is not staged; eh-wrlv needs it | p1_acad is composed on stock t1_i001 and has loaded before | Nothing | Eligibility gate, bracket, rounds, repeat draw, rewards, SV desk text and model |

Hall mount was run into a temporary private directory (members, 405 assets, root link and travel route checked); the other specs only passed `--dry-check` and `BF_spec_lint --deep` (GC is held on the missing W4Z stage). The deep lint covers model references only.

## Top 15 gaps, ranked by progression dependency

1. W7 / W6C - Connect quest triggers to battle outcomes and durable, once-only rewards; verify loss, retry and Continue.
2. W1 / N/X / AD - Deliver a playable first trip from home through starter choice, cave rescue and academy launch.
3. W25 / DZ / DK - Connect all eight gym tests to badge awards and badge-count rival gates.
4. W9 / W7 - Connect Titan phases to Herba Mystica, Mabosstiff and the five traversal abilities.
5. EG / W9 - Run a timed Star Barrage through the boss, Starmobile and persistent base clear.
6. DK / W6T - Implement the League interview, consecutive Elite Test and starter-dependent Nemona finale.
7. EH / W6T - Complete Clavell and Penny's reveal and courtyard battle.
8. W6T / EA - Gate Arven's final duel and the four-person expedition on route completion.
9. EA / W5 - Walk and resume all four station locks with the companions and scripted encounters.
10. EA / W9 - Deliver edition-specific AI professor and ride-partner finale through credits.
11. DK / EH - Stage eight inspection rematches and the Academy Ace bracket.
12. EB / EC / DS - Sequence festival, mask repair, Loyal Three and Ogerpon capture.
13. EC / EB - Implement BB trials, restrictions, doubles and Champion succession.
14. EA / DS - Connect Underdepths guardians and Terapagos phases to capture and the DLC ending.
15. W7 / EB / DS - Implement the berry-triggered Mochi Mayhem quest through Pecharunt.
