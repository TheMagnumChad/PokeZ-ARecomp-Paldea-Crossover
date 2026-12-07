# GA story arc handoff

Each row is a proposed transition. Violet literals locate source evidence. The generator records their exact Lua prototype paths privately. Inventory and map markers alone do not establish event ownership or flag write order. A dash marks an unresolved binding.

| Arc | Beat and required transition | Violet lookup literals | Existing pieces and missing glue |
|---|---|---|---|
| Ending | Zero Gate reunion after all three paths, descend together | PLAY_TR_DIVE_TO_ATLANTIS | GC stages a two-line arrival talk at the p1_az0b landing (CE/DA door path). The three-path gate and group descent are missing. |
| Ending | Visit four research stations, resolve encounters, release each seal | common_atlantis_base FEVT_ATLANTIS_BASE_A1_EVENT_END FEVT_ATLANTIS_BASE_A2_EVENT_END FEVT_ATLANTIS_BASE_A3_EVENT_END common_1070 common_1090 common_1110 common_1130 | GC stages the four lock buttons in p1_ei11–14, in order: seals 1–3 in the existing FEVT A1–A3 rows, seal 4 (common_1130) in PLD_GC_SEAL_4. Station encounters are missing. |
| Ending | Open lab, survive ambush, meet AI Turo and win trainer battle | atlantis_area_event | GC stages lab arrival, the professor by edition (Sada/Turo), menu and trainer battle (W6C path). Stand-in party; the SV six need W12P packs. Ambush and lab door lock are missing. |
| Ending | Paradise Protection Protocol locks balls, ride partner duels rival, farewell and credits | FSYS_SCENARIO_GAME_CLEAR | GC stages the ride legend return talk and sets FSYS_SCENARIO_GAME_CLEAR. The professor_A/B_02 legend duel (W9), ball lock, farewell staging and credits are missing. |
| Ace | Geeta inspection and eight rematch wins unlock enrollment | SchoolTournament | DK and EH supply battle and tournament references. Track distinct gyms and register bracket. |
| Ace | Arven, Jacq, Dendra, Geeta in order, loss resets attempt | FEVT_1ST_BATTLE_TOURNAMENT_LOST | Dispatch four trainer results. Loss flag cannot stand for a championship. |
| Ace | First title opens repeat brackets and raid progression | PLAY_UI_TOURNAMENT_ALARM | Persist inaugural win once, select repeat opponents at entry and deduplicate rewards. |
| Teal | Arrive, survey signboards, festival outfit, Ogre Oustin’, meet Ogerpon | FSYS_YMAP_ONI_BALLOON | EB locations and EC rivals need festival scheduling and mask handoff. |
| Teal | Grandfather, Crystal Pool Milotic, mask repair, Kieran duel and shrine release | - | EC rival and W9 boss need material consumption and scene ordering. |
| Teal | Recover three stolen masks, then Kieran at Dreaded Den | sdc01_0400 FEVT_SDC01_0380_CLUE1 | DS bosses and EC rival need three independent recoveries. Clue alone cannot award a mask. |
| Teal | Four-mask Ogerpon fight, capture, Carmine farewell | sdc01_0460 FSYS_SCENARIO_GAME_CLEAR_SU1 | DS phases need one capture handoff and confirmed ownership before departure. |
| Teal | Optional Ogre Clan seven distinct wins unlock Muramasa | - | EC stages eight trainers. Persist win mask and claimed milestones independently of Ogerpon progression. |
| Indigo | Exchange admission, class hand-in and club invitation | sdc02_0000 | EB and EC need admission, BP debit and trial enrollment. |
| Indigo | Crispin sandwich, Amarys flight, Lacey quiz, Drayton local-caught battles, then four doubles | WEVT_SDC02_HONOO_CLEAR_NUM WEVT_SDC02_HAGANE_CLEAR_NUM WEVT_SDC02_FAIRY_CLEAR_NUM WEVT_SDC02_DRAGON_CLEAR_NUM | EC singles need doubles conversion. Track trial eligibility separately from each leader victory. |
| Indigo | Defeat champion Kieran, accept Briar expedition | - | EC needs champion result and gates for base ending and Kitakami completion before descent. |
| Indigo | Underdepths barriers, Terapagos awakening, Kieran capture, Stellar crisis, joint battle and player capture | SDC02_0330_kodaikame FSYS_SCENARIO_GAME_CLEAR_SU2 | EA rooms and DS bosses need barrier sequencing, phase transitions, ownership confirmation and return. |

## Persistence and battle dependencies

Reserve ceilings of four new W7 rows for Ending (four station seals), two for Ace (enrollment and first title), four for Teal (three recovered masks and Clan leader clear), and five for Indigo (four leader victories and champion). Reuse a verified existing row before allocating its fallback. The combined ceiling is 2,010 of 2,048 from the 1,995 baseline, leaving 38. Source work literals are lookup evidence and consume zero new native work rows.

Use an FG-style versioned per-save sidecar for scene cursors, rematch and Clan win masks, reward receipts, tournament bracket and round, and trial progress. Missing sidecar fields default to unstarted, reconciled with existing native clears. Record pending grants by encounter identity and reconcile party/reward receipts on reload before advancing. Loss or abandonment returns to the last confirmed checkpoint. Exact native battle callbacks and sidecar transactions still need implementation.

Trainer battles require W6C Fixes 15–20+ and W12P SV species packs. Boss encounters require W9. These are static plans.

GD stages the Teal beat graph and receipt hashes at D:/Games/Paldea/pc-agent-20261114/private/chatgpt/GD. EC trainer rows require W6C Fixes 10–19 and W12P species packs. Native event, mask, ownership and clear callbacks remain TODO. The arrival-to-talk spec is listed in D:/Games/Paldea/temp/gd-ready.txt. Deep lint requires the FS k1 restage. Gameplay remains unverified.

GF stages the Indigo Disk beat graph under D:/Games/Paldea/pc-agent-20261114/private/chatgpt/GF. Four independently gated trials unlock EC singles and all four victories unlock Kieran. The expedition requires the base and Kitakami endings. Five W7 fallback flags cover leader and champion wins. Native event, battle and completion bindings remain TODO. The arrival-to-club spec is listed in D:/Games/Paldea/temp/gf-ready.txt. Deep lint requires the FS b2 overlay manifest. Gameplay remains unverified.

GG stages the Academy Ace desk, inaugural bracket, repeat draw, rewards and two W7 flag roles in D:/Games/Paldea/pc-agent-20261114/private/chatgpt/GG. The Compass singles projections cover 13 entrants with starter variants. Native battle, desk, eligibility, pack and reward bindings remain TODO. The EH desk spec passed deep lint. Gameplay is unverified.

## GC: Area Zero stage (static, 2026-12-01)

Station seal binding resolved: Violet's warp-panel table (main.blua proto 0.2335) makes the station 1–4 panels valid after common_1070, common_1090, common_1110 and common_1130. common_1130 is the fourth release; its bank says all locks are disabled, and 1070/1090/1110 count three, two and one remaining. Violet has no A4 flag. Storing seals 1–3 in FEVT_ATLANTIS_BASE_A1–A3_EVENT_END rests on the name match; their SV write site is not decoded.

[GC_stage.py](GC_stage.py) wrote `private/gc1` (71 files, Violet). [GC_run.py](GC_run.py) mounts it after CE doors-02, the W4Z stage, EA doors-04, W12 and W16, links the NPC and court scenes into the private roots and selects BC5. Ending uses 3 of its 4 new W7 rows: PLD_GC_ENTRY, PLD_GC_SEAL_4, PLD_GC_AI_BEATEN. No other arc rows were added. The gc1 flag table is W7 plus those three, so a combined install must merge it with the CE and EK appends.

Spec [GC_gc-a01-spec.json](GC_gc-a01-spec.json): Zero Gate, station 1, seal 1; stop 15800, stand-in content, QA warp from the arrival talk to the station 1 approach. Deep lint and dry check passed. The W4Z p1_az0b stage and EA doors-04 are not staged, so run W4Z st01, then EA rooms st01, then GC (D:/Games/Paldea/temp/gc-ready.txt). Nothing here has run natively; the lab, battle and return beats have no spec.
