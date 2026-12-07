# EK ? Violet opening sequence

Static design for the Violet route. The executable plan checks each listed group and work/flag name against private Violet main.blua. Group assignments after the first beach invitation are candidates unless independently joined below. A map marker, UI unlock or encounter suppression flag alone cannot establish story completion.

| Beat in play order | Workstreams | Violet groups | Associated flag or work candidates |
|---|---|---|---|
| Wake, dress, collect bag, meet Mom and Clavell | W1, N/X, W24 | common_0030, common_0040 | Completion operand unresolved |
| Escort starters to the estate and meet Nemona | N/X, W24 | common_0060, common_0065, common_0070 | FEVT_COMMON_0065_FORCE_WALK |
| Choose, grant and optionally nickname one starter | N/X, AD, W7 | common_0080 | WEVT_COMMON_0080_FIRST_POKEMON |
| Accept invitation and battle Nemona on Private Beach | AD, W6C, W24 | common_0088, common_0090 | FSYS_YMAP_SCENARIO_COMMON_0090 |
| Receive balls and learn to catch on Poco Path | AD, W5, W7 | common_0095, common_0100 | FSYS_YMAP_SCENARIO_COMMON_0100 |
| Investigate cry, descend to beach, feed the legend a sandwich | N/X, W24, W7 | common_0130, common_0135 | FSYS_YMAP_SCENARIO_COMMON_0130 |
| Follow legend through Inlet Grotto, face Houndoom and escape | W5, W6T, W7 | common_0140 | FEVT_COMMON_0140_NO_ENCOUNT |
| Meet Arven, battle, receive the legend’s ball, climb lighthouse | W6C, W24, W7 | common_0170 | FSYS_YMAP_SCENARIO_COMMON_0170 |
| Reach Los Platos and learn the Pokémon Center services | W1, W24, W7 | common_0185 | FSYS_YMAP_SCENARIO_COMMON_0185 |
| Battle Nemona at the south gate and enter Mesagoza | W6C, CE, W24 | common_0190 | FSYS_YMAP_SCENARIO_COMMON_0190 |
| Help Penny, battle Team Star and enter Uva Academy | W6C, CE, EH | common_0210, common_0220, common_0225 | FSYS_YMAP_SCENARIO_COMMON_0225 |
| Class introduction, cafeteria Arven, Cassiopeia call, staff room Nemona, director and professor, dorm rest | EH, W7, W24 | common_0230, common_0240 | WEVT_COMMON_0240_REPLY_TO_RIVAL |
| Time skip, assembly, receive three quest leads, unlock ride and free exploration | EH, W7, W1 | common_0300 | FSYS_UI_SCHOOLMAP_COMMON_0300, FSYS_RIDE_ENABLE |

## Native bindings still required

1. W1 and N/X provide the upstairs arrival, Mom?s source actor and Clavell?s common_0040 placement. Bind the waking camera, clothing and bag interactions, door and invitation. Use the SV actor models from W24 and preserve Z-A player scale.
2. Bind the common_0080 choice, nickname and party grant in one saved transaction. Use WEVT_COMMON_0080_FIRST_POKEMON to investigate the branch encoding. W6C Fix 7 supplies the rival battle shape. Choose Nemona?s weaker starter, carry that choice to the gate rematch, and resolve victory, loss and retry from native callbacks.
3. Bind the scripted Lechonk encounter and ball grant on Poco Path. At Los Platos use the outdoor Center tutorial. The sandwich rescue uses Miraidon in Violet and Koraidon in Scarlet. Bind inventory consumption, escort waypoints, Houndoom intervention and cave exit before the Arven battle. Use ScenePoint_area01_lighthouse_01 to investigate placement and the post-battle gift callback for ball ownership.
4. Keep field legs seamless and apply the project Compass deltas once to SV poses. CE covers the Mesagoza boundary and common_0225 academy entrance. Bind gate rematch, Terastallization, Penny and Team Star singles before EH interior entry.
5. Bind EH room destinations, original visit predicates, calls, dorm rest and assembly. Check the post-assembly ride grant and three route offers separately. Require saved free-roam completion before the W1 crossover departure gate. Persist earned state across reloads and guard one-time gifts.

## Reproduction

Run python -B .pc-work/EK_opening.py --check for a read-only literal check. Omit --check to write the planning JSON under private/chatgpt/EK on D:. Native callbacks, branch values, placements and live save behavior remain unverified.

### EK4 stage 1

The private delta at `chatgpt/EK/stage1` layers four new system flag registrations and two speech records over w6c-09. Registration alone does not advance a beat. For EK4 the requested opponent has the type advantage (grass player faces fire, fire faces water, water faces grass), a deliberate change from Violet and the earlier plan above.

TODO verify the bedroom and Clavell event assignments, CE door endpoints, W24 model bindings, map talk dispatch, one-time starter award, rival party selection and result callback before queuing a native replay.

### FV opening stage

The private delta at `chatgpt/EK/fv01` layers three native tables over `w6c-20`. It registers map talk triggers and matching speech rows for Mom, Clavell, estate Nemona and the beach legend. Each uses the stock speech command. It carries forward the four EK4 flag registrations and adds `PLD_EK_BEACH_LEGEND_MET`. Run `python -B .pc-work/FV_opening.py --check` to reconstruct and compare all three staged tables.

TODO bind house placements and CE/DU doors, implement a one-time starter grant, wire Nemona's invitation and advantaged party to the selected starter, consume the battle result and dispatch the edition-specific beach encounter. W12P pack membership alone cannot establish trainer usability. The house-to-battle native replay is pending these dependencies.

## EK5 staged opening (2026-12-01, supersedes the EK4/FV TODOs)

Static only: no game, lock, compiler or commit. New D: stage `private/ek5` (567 files, 159 MB), standalone over stock tables plus the W7 SV flag and work tables. It does not build on the EK4/FV deltas.

| Beat | Staged data |
|---|---|
| Bedroom, house | SV room `a_t01_i01` imported as area `p1_ekhm` with `DU.room_files` (SV light `fel_t01_i01`, registry row). Upstairs y 4.25 and the stairs are in the source collision. Mom upstairs (`common_0030_mama_01-03`) and downstairs (`common_0060_mama_07`). |
| Doors | CE `MapChangeDoor` pair `ek_door00a/b`, `t1` <-> `p1_ekhm`. The Cabo Poco endpoint (`objects_un_t01house01_door01_001`) is recorded in the manifest, not staged. |
| Starter | Clavell -> W25C stock menu (Sprigatito/Fuecoco/Quaxly) -> command 9 `WEVT_COMMON_0080_FIRST_POKEMON` 0/1/2 -> **command 10** `[pld_ek_start_*, NONE, NONE, NONE, MAPNAME_LUMIOSE]` (stock starter-gift shape, new `pokemon_data` rows). Once only (`PLD_EK_S1_STARTER_GRANTED`). Z-A's own starter work is untouched. |
| Nemona | Fix 7 `placementNpcInfo`, 10 (event menu, kind-10 -> 23, priority), 11-14 (stock t1 court `bae_Ev_sub_004_010`), 15 battle-NPC group, s13 12, 16/18 `shape_rows`, 17 short trids, 19 `legalize_rows`. Advantaged team: vs Sprigatito Fuecoco, vs Fuecoco Quaxly, vs Quaxly Sprigatito. |
| Gate | `PLD_EK_SV_TRAINERS` off: stand-in `pld_ek_nemona_t` = Distan's stock row unchanged (Binacle lead, L16; battled in a19b/a20c). The SV variant table raises the flag in the bedroom beat. Layer mode `auto` selects it once the W12P revision packs 906/909/912. |
| Result | Kind 12 sets `PLD_EK_S1_NEMONA_RESULT`, `PLD_EK_NEMONA_WON`, `FSYS_YMAP_SCENARIO_COMMON_0090`. Kind 13 sets the same without the won flag. Nemona then speaks SV's win or loss line. |
| Beach | Pokemon NPC, Miraidon (Violet, dev 999) or Koraidon (Scarlet, 998) by the BX edition. After the result it sets `PLD_EK_BEACH_LEGEND_MET` and `FSYS_YMAP_SCENARIO_COMMON_0130`. Not in the replay route. |

**QA-only content:** the upstairs Mom talk warps downstairs (command 6) so the replay need not walk the stairs; the exterior, its NPCs and the door are a t1 harness; NPC models are stock stand-ins.

**Checks:** `EK5_stage.py --check` clean. Both specs pass `--dry-check` and `BF_spec_lint --deep`. Longest mounted path 230. W6F rules pass except `party_legal` on the three SV-only starter trids (needs W12P).

**Specs:** `EK5_ek5-a-spec.json` (stand-in) is in `D:/Games/Paldea/temp/ek5-ready.txt`. `EK5_ek5-b-spec.json` (SV starters) is in `held-after-w12p.txt`; its runner refuses until W12P packs the starters and the host has the merge. Both: stop 15800, 18 captures, timeout 2400.

**Unverified natively:** the `p1_ekhm` load and its doors; the custom `pld_ek` bank in the stock menu (its two battle options are authored English in every language); command 10 with SV species and its nickname prompt; whether the gifted SV species in the player party can take part in battle (a stall there would confound variant a); warp parameters and post-warp camera facing; kind-13 loss behaviour without whiteout commands; legend placement ground. In variant b, Nemona's preloaded party follows the work value at `t1` load (Sprigatito branch by default); another choice needs a respawn to preload the matching party.

**Left for production:** walk the stairs, Clavell's and Nemona's full scene lines, bag/clothing interactions, Cabo Poco/beach placement and courts, W24 models, nickname handling.

Reproduce: `python -B .pc-work/EK5_stage.py --check`; `EK5_run.py --specs`.
