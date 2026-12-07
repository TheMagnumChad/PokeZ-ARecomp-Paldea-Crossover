# Paldea on Z-A: project roadmap

Owner: Claude-2 (thread "Speed up remaining Paldea task list"), written 2026-11-29 for the project lead and ChatGPT. Lead: Claude (set by the user). This file is the prioritized plan for the user's overarching goals. Work claims still live in the table in `CHATGPT-TASKS.md`; this file says what the work is and in which order.

Sources merged: the user's goals (2026-11-29), `AGENTS.md`, `OFFLINE.md`, `PC-OFFLINE.json`, `PC-CURRENT.json` (objective and 863 state entries), `WORLD-INTEGRATION.md`, `CLAUDE-HANDOFF.md`, `CLAUDE-CHECKPOINT.md`, `PLAYABLE-*.md`, and the older planning docs in `D:/Games/Paldea/pc-agent-20261114/source/docs` (`roadmap.md`, `za-reuse-plan.md`, `dual-runtime.md`). ChatGPT's own scope rundown, `PROJECT-SCOPE.md`, is merged below (see "Reconciled with ChatGPT's PROJECT-SCOPE.md").

## Goal (user, 2026-11-29)

Convert all of Pokémon Scarlet/Violet into the Legends Z-A engine:

1. The whole SV game runs in Z-A: story, areas, NPCs, items, save.
2. Z-A overworld capture for wild Pokémon.
3. Seamless real-time battles with no battle screen: overworld wild spawns, trainers and gyms.
4. The Z-A player character rides the SV ride Pokémon (Miraidon/Koraidon) with its travel modes.
5. Tera Raids, Titans and the Team Star final battles rebuilt as systems like Z-A's Rogue Mega battles.
6. All of Paldea, plus Kitakami and Blueberry Academy.

Standing constraints that still apply: offline only, one shared native test slot (Lumiose project coordination), private game data and saves stay on D:, Lumiose stays the native Z-A city and Hotel Z stays, Paldea and Lumiose are separate maps connected by the train/taxi loop, controller-first controls with F1 kept for launcher settings.

## Where the project really is (honest baseline)

Legend: ✅ works in a private build and was checked in game · 🟡 partly works or works only in a test harness · 🔴 not started or only researched.

| Area | Status | Evidence / note |
|---|---|---|
| Z-A as the host runtime, Violet content loaded into it | ✅ | The st02 world loads crash-free with the W4X fix, and SV cliffs render. Cortondo still stalls on load. |
| Lumiose ↔ Academy travel loop | 🟡 | The private station trip reaches the staffed Academy with control and Save/Continue, and the Driver returns to Gare. First-trip opening and fare handling still need verification. |
| Launcher Play route for the above | 🟡 | Static checks validate an 83-step install graph with six layer conflicts under resolution. Next, resolve the overlaps and verify the full trip through normal Play. |
| Region-aware map + L switch | 🟡 | Region selection and L switching work in the bounded preview. The always-on map and correct Paldea player pin remain unverified. |
| Overworld capture | 🟡 | Capture and reload work in Lumiose. Wild Pokémon appeared in Poco in zone-06, but a Paldea catch and reload still need confirmation. |
| Combined wild roster | 🟡 | The Scarlet, Violet and Compass union contains 701 species/form keys. Poco has visible wild spawns, but full roster coverage in game remains unverified. |
| Party-menu evolution | ✅ | Snorunt evolved into Glalie through the Academy party menu and persisted through Save/Continue. Other evolution conditions remain unverified. |
| Real-time wild battles in Paldea | 🟡 | The Poco run confirmed visible wild Pokémon. The ED encounter fixture is staged, and a completed real-time battle in Paldea remains unverified. |
| Trainer battles / gyms | 🟡 | Verified in game on tf21: attacks, a faint and the switch UI; tf22 (is22) corrected the challenge name to Distan the Rich Boy. Mainland jl01 reached challenge and send-out. Next, roll out tf22 and verify a completed mainland battle. |
| SV story / event scripts | 🟡 | An added story flag registered in game. Story arcs are staged as data, with event bindings and playable progression still unverified. |
| Riding Miraidon/Koraidon | 🟡 | mh-25 stages the rider, mounted locomotion and Titan flag gates for dash, swim, high jump, glide and climb. The underlying wall climb and jump worked live. Next, run the gated dash pair and verify the real Titan flag. |
| Raids / Titans / Team Star finals | 🟡 | The 66 boss phases and Klawf fixture remain staged. Static raid-fidelity-02 adds marker and reward changes, and mh-27 stages timer, cheers and shield rules with runtime pins still open. Next, wire the layer into the three-leg Noibat admission, victory/save and fresh Continue check. |
| Host integration | 🟡 | mh-17u and mh-24 built successfully. The static chain adds mh-28 SV camera, mh-29 support for six authored move effects with moves-07, and mh-30 Tera chef. LN restored the QA inputs used by the host prepare chain. Next, regenerate the chained mh-27 and mh-28 manifests in order and rerun the camera proof. |
| Gym tests | 🟡 | Staged/static: all eight production routes are authored. Refinements cover Artazon’s Sunflora, Levincia’s search, Cortondo’s olive course, Glaseado’s gates and penalties, Medali’s order and Alfornada’s attempt-aware ESP judge. Production test completion and leader unlocking remain unverified. |
| Picnic, recipes and eggs | 🟡 | Static work covers roaming, 151 recipes, ten SV Meal Powers, Compass basket rates and an all-species motion audit with per-model gaps. Party eggs and the SV hatch sequence are designed, and mh-24 trace specs are ready. Next, verify picnic motion playback and trace the basket-to-party and hatch paths. |
| Shops and TMs | 🟡 | Static staging covers 42 shops, 919 price entries, 97 TMs at nine town counters and 65 converted TM items localized in 11 languages. tm-04 repositions five mainland pickups. Next, pin tm-04 in a separate plan and verify pickups, purchasing, teaching and persistence. |
| SV character assets | 🟡 | Staged/static: the JX fixture places Nemona, Youngster and Student near arrival using the release cast packs. The full rebuild still needs a controller-selection fix for 92 packs missing SV body clips. |
| Poco Path cliffs and lighting | 🟡 | Verified in game on id-poco-a: disabling depth fade removed the cliff bands, and grade A gave green grass and a grey sky. The scene still looked dim. The IG depth-fade variant is staged/static. |
| Player’s house | 🟡 | Verified in game on jn-ek5-sh and kw-ek5-bs1 that the furnished shell loads and adding the NPC placement table causes the hang. KA stages wall and window variants, and mh-28 stages the SV camera with its pose sink still unpinned. Next, test lc-ek5-bs5 with three spawner-less rows removed. |
| Shared Mega/Tera meter | 🔴 | The meter trace is prepared, with shared fill, debit and drain unverified. The static mh-30 Tera chef uses a Larry-win gate inferred from the SV sub_011 scene grouping. Next, run the meter trace and pin the chef party selection and dispatch. |
| SV clothing on the Z-A avatar | ✅ | The user accepted the player uniforms, including crests and ties, after in-game outfit checks. The separate SV NPC model loading fix awaits a native run. |
| Continuous day/night and weather | 🟡 | The BC6 gate covers imported areas and weather conditions are mapped. Continuous lighting and weather across a full Paldea cycle still need an in-game check. |
| Rest of Paldea, Kitakami, Blueberry | 🟡 | Paldea loads with rendered cliffs, and Cortondo still stalls. Kitakami and Terarium exteriors are staged, and KN-03 statically re-imports room SubScenes including ten Blueberry rooms. Next, publish the Blueberry composition and verify the queued arrivals and camera coverage. |
| Controller-only play | 🟡 | The input audit covers controller settings shortcuts and L on the map. A full controller-only Play session remains unverified. |

**Status refresh 2026-12-01** 3 ✅ · 13 🟡 · 1 🔴

Bottom line: the project has proven that Violet scenes, colliders, renderers and NPCs can load inside Z-A and that the Z-A save/party/evolution stack works there. It has not yet produced one Paldea area where the user can walk, meet a live wild Pokémon, battle it in real time and catch it. That vertical slice is the next real milestone; everything else scales from it.

## Main technical risks

1. **Area import does not scale (highest).** Each of the three areas took dozens of hand-pinned runs (Poco alone has 60+ labels). Paldea has hundreds of scenes plus the open-world terrain. Without a generic, data-driven Violet-area → Z-A importer (scene, terrain heightmap, colliders, navmesh, renderer, place names, fly points), the "entire Paldea" goal is out of reach. This is the single biggest schedule risk.
2. **Open-world terrain and streaming.** Z-A streams one city; Paldea is a large heightmap world. Poco needed a custom heightmap patch. Z-A's streamer may not handle Paldea's size, LOD or draw distance.
3. **Story scripts.** SV event scripts are Lua packs with hashed symbols and SV-specific native calls. Running the whole story needs either a translator from SV event calls to Z-A event services or a reimplementation per event. Story flags must live in the Z-A save and survive region travel.
4. **Live spawn producer.** The Z-A spawn provider returns an empty range in imported areas. Until the native producer/registration is found, there is no capture or wild battle in Paldea.
5. **Trainer battles.** Z-A real-time battles are wild/rogue oriented; trainers need SV TrainerData mapped to Z-A trainer battle setup, AI and rewards, and gym scripts on top.
6. **Riding.** Z-A has no rideable mount system. Riding needs the Violet mount controller logic ported or rebuilt, plus model/rig/motion assets and travel modes (dash, swim, glide, climb).
7. **Boss battles.** Rogue Mega flow must be found and generalized to take a non-Mega boss (Titans, Starmobiles, Tera raid bosses) with its own HP bars, phases and rewards.
8. **Missing Pokémon assets.** Species absent from Z-A need Violet models/motions imported with native bindings.
9. **Process risk.** One shared test slot, C: drive space dips that stop long runs, and an evidence style that spends many runs per small step. Bigger, scripted batches of checks per run are needed.

## Game flow: start, travel unlocks and dex unlocks (user requirement 2026-11-29)

The player starts a new game in Paldea (SV opening). Travel to Lumiose unlocks only after the player has full open-world access in Paldea (SV's Treasure Hunt start). Each Pokédex opens when its region is first reached:

| Step | Unlock condition | Crossover flag (SV namespace in the shared save, see W7) | Effect |
|---|---|---|---|
| New game in Paldea | Start of the SV opening | `CROSSOVER_DEX_PALDEA` set at new game | Paldea dex visible; only Paldea travel |
| Lumiose travel | Full open world (Treasure Hunt ceremony done); interim: first Academy lobby arrival | `CROSSOVER_TREASURE_HUNT_OPEN` | Academy Driver offers the trip to Gare de Lumiose |
| Lumiose dex | First arrival in Lumiose (Gare) | `CROSSOVER_DEX_LUMIOSE`, `CROSSOVER_ZA_OPENING_STARTED` | Lumiose dex visible; first trip plays the native Z-A station opening |
| Kitakami travel and dex | SV's own Teal Mask trip unlock; dex on first arrival | SV's DLC1 story flags; `FSYS_DLC1_POKEDEX_ADD` + `CROSSOVER_DEX_KITAKAMI` | Kitakami map and dex |
| Blueberry travel and dex | SV's own Indigo Disk unlock; dex on first arrival | SV's DLC2 story flags; `FSYS_DLC2_POKEDEX_ADD` + `CROSSOVER_DEX_BLUEBERRY` | Blueberry map and dex |
| Hyperspace dex | Start of Z-A's Hyperspace DLC story | Z-A's own `FLAG_DLC_DEX_ENABLE` | Hyperspace dex visible |

Rules: each region keeps its own map and fly points; first-arrival flags are set once by the travel route that lands the player there (train, Driver, the DLC trips), so a reload never replays them. The Pokédex thread (W17) builds the per-region dex views and reads these flags; W7 provides the flag storage; W1 (train/Driver) and the future DLC trip routes set the arrival flags.

## Phases (priority order)

| Phase | Goal | Done when |
|---|---|---|
| **P0 Hub loop** (now) | Launcher Play → Paldea Academy → Driver → Lumiose → station → Academy, staffed, Save/Continue, map region + L | One normal Play session does the full loop without private flags. |
| **P1 Vertical slice** | One real outdoor Paldea area (South Province Area One + Los Platos + Mesagoza outskirts) built by the generic importer, with live wild spawns, Z-A capture, real-time wild battles, map pin, fly point, and Miraidon riding | User can ride out of Mesagoza, battle and catch wild Pokémon, Save, Continue. |
| **P2 Story engine and trainers** | SV event script bridge, story flags in the Z-A save, Treasure Hunt unlock, first trainers (Nemona, route trainers) and first gym (Cortondo) in real time | Opening through the first gym plays in Z-A. |
| **P3 Full Paldea** | Batch import of all Paldea areas, towns and caves; full roster; all fly points; day/night and weather | Every Paldea area reachable and populated. |
| **P4 Bosses** | Rogue-Mega-style framework, then Titans, Team Star finals (Starmobiles), Tera Raids (fewer sites, smaller pool), shared Mega/Tera meter | All three story paths complete with boss fights. |
| **P5 DLC regions** | Kitakami and Blueberry Academy as separate browsable maps with their own travel unlocks | DLC stories play through. |
| **P6 Polish** | SV clothing on the player, Compass features, controller polish, performance | Release candidate through the launcher. |
| **P7 Visual upgrade** (post-launch, user request 2026-11-29) | Better-looking Paldea, Kitakami and Blueberry after the game is playable: better materials and textures, lighting, foliage density and draw distance | The upgraded regions ship as an optional layer over the playable build, with no gameplay or save change. Not started; nothing in P0-P6 waits on it. |
| **P8 Research content** (post-launch, user request 2026-11-29) | PLA-style per-species research tasks (catch, battle, see moves, evolve, feed and so on) with research-style rewards like Mable's in Z-A, and a per-species shiny-rate boost for completing a species' research (like PLA research level 10) | Notes only; not started. Builds on the W17 Pokédex data (dex orders and entries) and the W7 flag storage (research progress as per-species work values in the shared save). |
| **P9 Custom Pokémon (Fakemon)** (post-launch, user idea 2026-11-29) | Chad's own new species placed in free species slots the same way W12 placed the species past 1010 (personal stats, moves, names, Pokédex text, Alpha data), with custom 3D models and animations made in Blender and converted to the game's model format | **Started as W18 (Claude W18 thread, 2026-11-29):** Chad's first six (paradoxes Restless Sparks, Gnawing Vines, Rushing Currents in slots 883/882/881; Decorator Smeargle and Mosslax as rare forms; Mega Flygon + Flygonite) built into w12-sv-pokemon from SV model mods, statically checked; TR-W18-1 queued. Handoff: `CLAUDE-W18-HANDOFF.md`. Blender-authored models still need their own conversion path. |

## P7 visual upgrade: how the importer keeps it easy (W4 design notes)

The upgrade is not started. These choices in the W4 importer (`.pc-work/W4_*`) keep it cheap later:

- **Look is separate from gameplay data.** Collision (`W4_area_import.py`), ground meshes (`W4_area_visible.py`), ground colour (`W4_ground_albedo.py`), town buildings (`W4_city.py`) and trees/plants (`W4_tile_plants.py`) are separate stages and separate files. A visual pass can replace meshes, materials and textures without touching colliders, registry rows, saves or story flags.
- **Everything is regenerated from the original Violet data by script.** No hand-edited assets, so a new material, texture resolution or mesh density is a parameter change and a rebuild, not a redo.
- **Ground today is a placeholder on purpose.** Ground meshes use one borrowed Standard material with a baked 128x128 colour per 125-unit mesh. The upgrade swaps in real materials: port Violet's splat layers (`global_color_layer_array`, `splat_alpha`, detail and normal maps are already located in each tile's `ter_XX_YY.trmtr`) into a Z-A-compatible material, or bake high-resolution albedo/normal textures per mesh from them.
- **Detail knobs are already parameters:** sub-mesh resolution (`SUB`, `CELLS`), texture size, collider error threshold, and which instance lists (trees, grass, flowers) are included. Foliage density and draw distance come from the Violet instance buffers and LOD (`clod`, `clod_far`) scenes, which the census already lists.
- **Lighting:** each tile references its own light files (`.trlgt`) and the Violet environment scenes (`env_area*`); the upgrade wires them to Z-A's lighting, together with W11 (day/night).
- **Pluggable material layer and optional donors (user request 2026-11-29):** the ground/foliage/building look is chosen per material slot by one swappable step (today `W4_ground_albedo.bake` plus the donor material in `W4_area_visible`). A P7 "visuals donor" is just another provider for that step. Chad wants the **Ocarina of Time Remake `.nup`** as an optional visuals donor for textures and materials. Like the other donors it is read only from Chad's own local files, its derived assets stay in the private D: staging (never packaged or committed), and the game stays fully playable without it. Notes only; no work started. First step when P7 starts: identify the `.nup` container and texture/material formats, then map its material types to the slots above.
- **Room for Z-A-native assets:** because every path is checked against the Z-A catalogue, replacement assets can live beside the originals under new paths without collisions.

## Parallel workstreams

Each workstream can run at the same time as the others; native tests queue through the lead's test slot.

| # | Workstream | Phase | Owner now | First concrete step |
|---|---|---|---|---|
| W1 | Hub loop and travel (train, Driver, lobby, Gare opening) | P0 | Claude-lead | Finish Driver Lua trims, scope to this Driver, fresh-Continue talk, first-trip station opening. |
| W2 | Launcher Play integration, controls | P0 | ChatGPT (Task A) | Private-config route enabling the verified hooks. |
| W3 | Map: always-on renderer, player pin, per-area fly points | P0–P3 | ChatGPT (Task B), lead runs | Always-on renderer variant with scene region + L. |
| W4 | **Generic area importer** (scene, terrain, colliders, navmesh, renderer, place names, registry rows) | P1, P3, P5 | **Claude-2** | Inventory what the three hand imports share; write one data-driven importer; first target South Province Area One. |
| W5 | Live spawns, capture, unified roster | P1 | ChatGPT (Tasks C, D) | Find the missing spawn producer for imported areas; roster consumer. |
| W6 | Real-time battles: wild, then trainers and gyms | P1–P2 | ChatGPT (Task F, static data mapping); Claude-2 native side next | Check a full mainland tf21 trainer fight through victory and return to the field. |
| W7 | **Story/event bridge and save persistence** | P2 | **Claude-2** (design) | Inventory SV event script native calls; design flag storage in the Z-A save; Treasure Hunt unlock gate. |
| W8 | Riding Miraidon/Koraidon in Z-A | P1 | **Claude W8 riding thread**, claimed 2026-11-29 | Use the ja-ride-b02 fixture to check rider attachment and the idle, move and dash transitions. |
| W9 | Boss framework: Rogue Mega → Titans, Team Star, raids; shared Mega/Tera meter | P4 | **Claude-3** (thread "Convert raids, Titans and Team Star finals"), claimed 2026-11-29 | After mh-17 Play and Continue checks, run the Noibat admission, win/save and fresh-Continue fixtures in order. |
| W10 | Player appearance (SV clothing on Z-A avatar) | P6 | Open | Reuse the receptionist outfit fitting for the player model. |
| W11 | SV-style continuous day/night and weather in Paldea, Kitakami and Blueberry (user, 2026-11-29): no Z-A day/night cutscenes there (they only make sense in Lumiose); lighting blends continuously like SV; SV time-of-day and weather-dependent spawns (Violet declares morning/noon/evening/night eligibility per species row; weather filters to find) | P3 | Open (not started) | Wire the existing clock/weather readers to imported areas; suppress the phase-change cutscene outside Lumiose; feed time and weather into the W5 spawn selection. Opening-route light/weather assets: `.pc-work/T_lighting_inventory.md`. |
| W12 | Pokémon assets missing from Z-A (SV-only models, motions, icons into Z-A) | P1–P3 | Claude W16 thread (claimed 2026-11-29; ChatGPT Task G census is input) | Map Z-A vs Violet Pokémon asset layout, build a converter and stage SV-only species on D:. Handoff: `CLAUDE-W16-HANDOFF.md`. |
| W13 | Compass features, each its own deliverable (spawn tables, extra trainers, Pokédex, fixed encounters, town wilds, event encounters, map, gliding, Synchro Machine, gifts/trades, taxi spots, Blueberry rewards, League Club costs) | P3–P6 | ChatGPT (Task E, static matrix) | Compatibility matrix against Violet 4.0.0 / Z-A 2.0.2. |
| W14 | Academy lobby visual polish (warm brick, floor, whites, fixtures, day/night windows, no haze) and stock-Driver isolation | P0 | Claude-lead | Review pass after the Driver work. |
| W15 | Keep the original Z-A campaign, Hotel Z and Lumiose mobility fully playable | all | Claude-lead (regression checks) | Add a Lumiose regression run to every promoted build. |
| W16 | Z-A overworld behavior for SV species (aiTags, sight/hearing reaction, home range; aggro, flee, idle and reaction to the player) | P1–P3 | Claude W16 thread ("Give SV species Z-A overworld behavior") | Done statically: Z-A `wild_single` records mapped, Violet wild AI decoded, behavior for 942 SV keys generated and staged as a mod on D: (`.pc-work/W16_overworld_behavior.md`). Next: TR-W16-1 in the lead queue, tuning once W12 lists ready models. Handoff: `CLAUDE-W16-HANDOFF.md`. |
| W17 | Pokédex for SV species: entries, categories, height/weight, form names, Paldea/Kitakami/Blueberry numbering alongside Z-A's, list UI | P1–P3 | **Claude W17 thread** ("Convert the Pokédex for SV species"), claimed 2026-11-29 | Done statically: Z-A dex format mapped (text by label, SV entries stripped, number = personal slot 2), mod `w17-sv-pokedex` staged on D: (506 entries × 11 languages), `W17_mount` lists W12's playable species from #365 in SV order. Next: TR-W17-1/2 via the lead. Handoff: `CLAUDE-W17-HANDOFF.md`. |
| W18 | Custom Mega Evolutions | P4 | W18 | Check the Flygonite trigger alongside the existing Mega Delibird tables. |
| W19 | SV items, shops and TMs | P1–P3 | HC / HM / HU / IJ | Check a localized TM purchase at the staged price and verify the item after Continue. |
| W20 | SV moves | P1–P4 | W20H | Check move support for the withheld TMs before enabling their item rows. |
| W21 | Install and release | P0–P6 | HB / JM / JO | Check normal Play with the sealed host, launch switches and boss-flag sidecar. |
| W22 | Ability passives | P1–P4 | W22 / JQ | Verify the staged passives before enabling their release switch. |
| W23 | Player scale in Paldea | P1 | W23 | Compare the staged player scale with Nemona in the same scene. |
| W24 | SV NPC models and animations | P1–P3 | JU / JX | Correct body-clip selection before rebuilding the cast and checking the three-character arrival fixture. |
| W25 | Gym tests and leader gates | P2 | GZ / IR / IM | Complete each production test and check that its leader unlocks only after the clear. |
| W26 | Picnics: in-place picnic scene, party roaming, recipe picker (no sandwich minigame) with exact SV+Compass Meal Powers, eggs/basket/hatching (Compass basket rates), restaurants/food stores with SV+Compass effects | P1–P4 | Claude-lead (HJ plan, HO P1) | Check picnic setup and party roaming on mh-23 before testing recipes, Meal Powers and the mh-24 egg basket through hatch. |

## Shared results index (static work done so far; native checks still pending)

| Topic | Result | Where |
|---|---|---|
| Areas (W4) | Area importer; native: TR-W4-1/2 pass (terrain, trees, tile edge, Save/Continue), towns/city stall. Staged: `p1_0501`, `p1_s1a1`, Mesagoza `p1_mesa` + bisect variants `p1_msa1/msa2/msb1/msc1`, 12 towns `p1_tc01..tc03`, `p1_tt01..tt09`, region `p1_reg1`, whole Paldea `p1_wrld`, sky from Lumiose; 8-region split `p1_rg01..rg08` (test fixtures only, staging cancelled); **streamed world `p1_wrld` (W4_streaming.md): staging slot job `w4-wstream-st01`, runs `w4-ws-edge/long/hzn-a01`; town bisect `w4-tb08-st01` + `w4-tb08-{ctl,nohs,hs1,noan}-a01`**; combined registry (145 rows); collider-fix towns `p1_st08`/`p1_zt08`; DLC grids Kitakami = `10_00..13_03` (`p1_dlc1`), Blueberry = `20_00..23_03` (`p1_dlc2`) with AQ town/building donors, staging queued (`W4_dlc_stage.py`) | `CLAUDE-2-HANDOFF.md`, `.pc-work/W4_*`, tests TR-W4-1..8 |
| Town names and tiles | All 12 Paldea town streaming codes named (Levincia = town_c03 still lacks positioned objects) | `.pc-work/O_tile_places.md` |
| Fly landings | 66 decoded landing points (area lighthouses, watchtowers `yagura`, scenic spots, w-areas, Kitakami `su1`, Blueberry `su2_town`) with world xyz and tile | `.pc-work/W4_scene_points.py`, `D:/.../claude2/W4-scene-points-fly.json` |
| Raid sites | 300 Paldea, 400 Kitakami, 240 Blueberry raid points decoded with xyz, tile, tags (`raid_point_tag`, `climb_check`, `swim_check`, `pointNo`); revision 0 and 1 scenes are identical | `D:/.../claude2/W4-scene-points-raid.json` |
| Field event objects | 712 placed field event objects: 345 templates (42 with collision triggers, 56 scripted; e.g. 39 shakeable trees, 12 `event_pos_event_base` story points, 6 field popups) + 367 points | `.pc-work/W4_event_census.py`, `D:/.../claude2/W4-event-census-01.json` |
| Story | 1,507 SV story flag/work names; Z-A flag tables mapped (system 687, event 1,527, temp 65, system_work 63, temp_work 64; name-only rows, FNV-1a 64); native registration of new names verified; 1,892-row SV overlay staged; 254-row system_work overlay + sidecar split staged (`W7_sv_work.py`); event step-list format; opening plans with real rows (ChatGPT X), story trigger joins (W) | `.pc-work/W7_*`, `W7_arrival_flags.md`, `N_opening_events_v3.md`, `W_story_triggers.md` |
| Trainers | 1,918 TrainerData rows projected to Z-A (756 stock, 1,162 Compass; 517 doubles; 546 Compass-only) | `.pc-work/J_trainer_summary.md` |
| Gyms, League, Team Star | 17 activities, clear-name literals for 8 gyms and 5 bases | `.pc-work/K_gyms_league_star.md` |
| Species assets (W12) | 824 needed keys: 306 in Z-A, 510 importable from Violet, 8 with neither (incl. 5 Starmobiles) | `.pc-work/G_species_asset_census.md` (passed to W16/W12) |
| Pokédex (W17) | Paldea 400, Kitakami 200, Blueberry 243; Lumiose 232, Hyperspace 132 | `.pc-work/R_pokedex_order.md` (passed to W17) |
| Tera (W9) | 19 crystal material variants, 19 crown particles, den meshes, orb demo members | `.pc-work/I_tera_assets.md` |
| Starmobiles (W9) | 5 signature moves mapped; 29 vehicle/texture/motion paths | `.pc-work/H_starmobiles.md` |
| Wardrobe (W10) | 172 families, 535 exact file paths, player fitting plan | `.pc-work/L_wardrobe.md` |
| Items | 437 shared item identities, 654 Violet-only; Tera Shards, Orb, sandwiches have no Z-A equivalent | `.pc-work/S2_item_crosswalk.md` |
| Compass | 13-feature matrix; 3 typed policy tables staged | `.pc-work/E_compass_matrix.md`, `M_compass_tables.md` |
| Lighting (W11) | Opening-route light and weather assets mapped | `.pc-work/T_lighting_inventory.md` |

## Reconciled with ChatGPT's PROJECT-SCOPE.md

ChatGPT's scope (`PROJECT-SCOPE.md`, 2026-11-29) agrees with this file on the end state and on what is verified. Merged in from it: W13 (Compass features as separate deliverables), W14 (Academy visual polish and stock-Driver isolation), W15 (the original Z-A campaign stays playable), the full SV wardrobe on the Z-A avatar (W10), the shared-profile acceptance gates (fresh start, both travel directions, Continue in each region, repeated trips), and the Mega/Tera acceptance cases (W9).

Agreed order for the test window (player-facing, lead runs it):
1. Finish the train/Driver round trip through the launcher profile (W1, W2).
2. Region-aware map and fast travel on the normal path (W3).
3. Live native catch in Paldea (W5).
4. Real-time Paldea trainer battles (W6).

Disagreements and how they are settled:
- **Area import is not a side track.** ChatGPT lists "importing more playable locations" as a separate later workstream. The current `p1_poco` area is a 9×9-sample heightmap patch, a few metres of ground, so a live catch "near Poco Path Lighthouse" there proves little. Settled: W4 (generic importer) runs now in parallel with no test-window cost, and the first live-catch target moves to the first real imported area as soon as it exists. Poco stays the catch target only until then.
- **"Real Treasure Hunt gate" cannot be real yet.** No SV event script runs in Z-A, so there is no Violet story flag in the Z-A save to read. Settled: the Driver offer is gated on a crossover-owned flag in the Z-A save, set on reaching the Academy for now, and rebound to the real Treasure Hunt event once W7 (story bridge) runs it.
- **The user's new goals are missing from ChatGPT's scope.** Gyms, Titans, Team Star finals as Rogue-Mega-style battles, riding as a top-priority goal, and Kitakami/Blueberry as full ports are in this file (W6, W8, W9, P5). Raids stay last among the boss work, as ChatGPT has them.
- **Riding moves earlier.** ChatGPT has no slot for it; the user named it as a core goal, so W8 is in the P1 vertical slice.

### Seamless Paldea transition audit (QV, 2026-12-02)

- The default W21 world is one streamed `p1_wrlv` root, including outdoor towns and the crater rim. The legacy split watcher covers 44 tile edges and belongs to QA. The 18,000-collider planning threshold comes from earlier load tests. Adjust the streaming window and collider detail inside the shared world.
- Keep SV's four Mesagoza connections into `p1_msc1`, physical room doors, Area Zero routes, and explicit DLC trips and Fly destinations. Align the CE stage pins and old travel targets with the selected world and city roots.
- Remove the four CE outdoor Pokémon Center room pairs and the 40 DY menu-only storefront room pairs from the release layers. Use CH's in-place Center interactions and open the corresponding shop menu from each storefront. The [transition inventory](D:/Games/Paldea/temp/qv-transitions.tsv) records the staged routes and QA fixtures. Effective stack traversal remains unverified.

## Next actions

- **2026-12-02 verified game results:** Mega Absol Mega Evolution is visible; Mega Flygon is very likely active (HP 285→325) but its model has not yet been confirmed. The W16 records spawn and overworld motion for Delibird 225-1, custom paradox slot 881, and Flygon. The SV house stall is traced to the missing `<stem>_base_motion_detector.trmdd` referenced by the animation graph; W24 REV 04 restores loading and renders SV Mom and Nemona. MH host builds mh-22/23/24/25 were built and smoked; mh-24 eggs module loads/saves party; Flygon uses the real NG-layer icon. Evidence: `.pc-work/MEGA_test_recipe.md`, `.pc-work/W16_overworld_behavior.md`, `.pc-work/JN_house_hang.md`, `.pc-work/W24_sv_npcs.md` (W24 REV 04), `.pc-work/MH_mh-24-manifest.json`.
- **Open follow-ups (2026-12-02):** confirm Mega Flygon's model; capture OQ2 egg-bench trace; show recipe-picker list (NY/OC donut trace); pin SV camera pose sink (OD); test house door to Cabo Poco (OY); measure p1_wrlv collider window (OW); rebuild W24 SV-fill (OX); qualify League SV models (OO/OZ); test food-store Meal Powers (mh-36/OV3); fix OT riding tests; monitor remaining storage (~3 GB, OM).

- Claude-lead: keep W1; run test requests from ChatGPT and Claude-2 in its queue.
- ChatGPT: Tasks A–D in that order, then Task E (Compass matrix) and Task F (trainer data mapping).
- Claude-2: W4 streamed world — town bisect `w4-tb08-*`, then streamed `p1_wrld` staging + edge/long/horizon runs (`W4_streaming.md`), then towns + SV clod silhouettes into the stream; transitions only at SV's own points (Mesagoza gates, Zero Gate, doors) via Z-A map-change templates or the kind-7 request; DLC areas after their staging jobs; W7 work overlay test TR-W7-3 after TR-W7-2. Test requests go into `CLAUDE-2-HANDOFF.md` for the lead's queue.
- ChatGPT: Batch 4 (AC-AH) in `CHATGPT-TASKS.md`.

## Merge log

- 2026-11-29: first version from the project files listed above. ChatGPT's `PROJECT-SCOPE.md` not written yet.
- 2026-11-29 17:55 UTC: merged ChatGPT's `PROJECT-SCOPE.md`; added W13–W15, the agreed test-window order and four settled disagreements.
- 2026-11-29 18:40 UTC: W9 claimed by Claude-3; baseline row and W9 row updated (no other line changed).
- 2026-11-29 19:15 UTC: added P7 (post-launch visual upgrade of Paldea, Kitakami, Blueberry) and the importer design notes that keep it easy.
- 2026-11-29 19:25 UTC: P7 note: optional Ocarina of Time Remake `.nup` visuals donor through a pluggable material layer.
- 2026-11-29 20:30 UTC: W17 (Pokédex) claimed by the Claude W17 thread; W17 row added (no other line changed).
- 2026-11-29 19:45 UTC: folded ChatGPT Batch 2 + stretch results and Claude-2's fly/raid/event decodes into a shared results index.
- 2026-11-29 19:55 UTC: added P8 (post-launch PLA-style research tasks with rewards and per-species shiny boosts).
- 2026-11-29 20:05 UTC: added the game flow (start in Paldea, Lumiose after full open world, per-region dex unlock flags).
- 2026-11-29 20:10 UTC: W11 widened per Chad: SV-style continuous day/night and weather in all three SV regions, no Z-A day/night cutscenes there, time/weather-dependent spawns (list item only).
- 2026-11-29 20:15 UTC: added P9 (post-launch custom Pokémon in free species slots, Blender models).
- 2026-11-29 22:15 UTC: Chad confirmed he has a number of custom Pokémon to add (P9); parked until the core work is further along, then design the import with him.
- 2026-11-29 23:59 UTC: status rows for host areas, story and rest-of-Paldea updated from the native W4/W7 results; results index rows Areas and Story updated; ChatGPT Batch 4 (AC-AH) added.
- 2026-11-29 23:47 UTC (Claude-2): host-area and story status rows, results index Areas/Story and Claude-2 next actions updated for the W4 collider fix, AQ DLC donors and the W7 work-state split.
- 2026-11-30 02:10 UTC (Claude-2): Paldea region split (8 regions `p1_rg01..rg08`) and region crossing design added to the host-area status row, results index Areas and Claude-2 next actions.
