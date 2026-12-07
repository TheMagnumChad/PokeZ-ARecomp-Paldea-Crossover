# UB: Paldea / Kitakami / Blueberry area coverage and story-path gaps

Static analysis, 2026-12-02. No game, compiler, lock, commit or new data. Sources: `W21_steps.json` (101 steps), `W21_install_pipeline.md`, `KS_release_layers.md`, `JR_navmesh.md`, `W4_streaming.md`, `W4Town_towns.md`, `W4C_ground_models.md`, `W4D_dlc_world.md`, `DR_dlc_towns.md`, `CE_transitions.md`, `EA/EB/EH/DY/KN` notes, `W9X_titans.md`, `EG_star_barrage.md`, `PG_progression.md`, `IM_gyms.md`, `JN_house_hang.md`, `CLAUDE-CHECKPOINT.md`, the fly-point inventory `claude2/W4-scene-points-fly.json`, and run folder names under `private/unified-za-qa` and `private/runs` (names only, nothing read from game data).

How to read the table
- **Release** = which W21 step produces the mounted root (W21 composes roots at install; "mounted" means a native run has mounted that root, not that it is in a sealed player release).
- **Terrain/coll.** = W4 / W4C / W4V / W4T status. **Nav** = navmesh+imap link. **Names** = placenames. **Spawns** = W5/W16. **NPCs** = W24 / OX stages.
- **Nav is "none" everywhere** (JR_navmesh: 0 of 147 staged roots link a navmesh or imap; no generator exists). Only a load-test stock link (`t1_i001`/`t1_resident`) was ever mounted. It is omitted from the rows below.
- "Static only" = no mounted native run found by label; "native: <run>" = a run reached the area (load/render evidence, not full gameplay).

## 1. Paldea field

| Area (root) | Release / step | Terrain / coll. | Placenames | Spawns | NPCs | Interiors linked | Native evidence |
|---|---|---|---|---|---|---|---|
| Whole field, 100 SV tiles (`p1_wrld` -> `p1_wrlv`, seamless) | `w4-world`, `w4c-ground`, `w4v-layers`, `w4l-seams`, `w4t-terrain`, `hy-course`, `w4town-towns` (compose) | W4 heightfield + colliders (windows vs 18,000 limit); W4C holes, caves, rocks, bridges; W4V water/grass/CLOD; W4T cliff material. Water layer failed in last stage-apply (W21 doc) | W4 places on the root | `w5-ao`, `w5-wrlv`, `w5sv-tables`, `w16-behavior` | W6T/W6C trainers on wrlv; W24 cast | CE door table (65 SV doors, only ~11 staged) | native: `w4-wrld`, `w4-ws-*`, `w4-strip*`, `fk-gym`/`fk-sand`/`fk-hill`/`fk-poco` reached `PLACENAME_p1_wrlv`; `w4t st02` world mounted; no run walks the full route |
| South Province Area One + Cabo Poco start (`p1_poco`, tt01) | tile parts + `w4town` | yes | yes | AO/registered, W5R `w5r-0501-zone` | Poco kids etc. | Poco house (EK) | native: ~290 mounted `poco` runs, `w4-poco`, `w4-town-tt01`; spawn pass verified in several, "spawner pass not run" in the stock-host replay |
| South Provinces 2-6, East 1-3, West 1-2, North 1-3, Asado, Casseroya, Dalizapa, Socarrat, Inlet Grotto, Glaseado Mt. etc. | all inside `p1_wrlv` tiles | heightfield + W4C/W4V; named caves/grottos are tile models under W4C (no separate roots) | via W4 place table (18 raid/fly scenepoints per area) | W5 area tables | few; most trainers are W6T/W6C | none (open air) | static only for most; edge/horizon/ground runs sample 4-5 tiles only. Grotto/cave floors: W4C `near_y` rules, no cave-by-cave walk |
| Cabo Poco (tt01) | `w4town-towns` | town bands s,m; 107 roots | yes | town wilds (W13) | 2 holders | 4 door sheets | native: `w4-town-tt01` |
| Los Platos (tt02) | same | s,m; 31 roots | yes | - | 36 holders | none promoted | native: `w4-town-tt02`, `w4-tt02-sup` |
| Cortondo (tt03, gym 1) | same | s,m; 76 roots | yes | - | 60 holders | gym `p1_dg01`, 6 doors | native: `w4-town-tt03`; **`fk-ct` / `fk-ct-fo1r` plaza stalls on a loading tip** (f9400+), `jr-ct-sh/nv/t3` bisect specs ready, not run |
| Artazon (tt04, gym 2) | same | s,m,xl; 139 roots | yes | - | 106 holders | gym + 18 doors | native: `w4-town-tt04` |
| Porto Marinada (tt05) | same | s,m; 82 | yes | - | 80 | none | native: `w4-town-tt05` |
| Medali (tt06, gym 5) | same | s,m; 98 | yes | - | 82 | 34 door sheets | native: `w4-town-tt06` x2 |
| Zapapico (tt07) | same | s,m; 104 | yes | - | 59 | 4 doors | native: `w4-town-tt07` |
| Montenevera/Glaseado side (tt08, gym 7 Ryme) | same | s,m; 61 | yes | - | 30 | 8 doors | native: `w4-town-tt08`, `w4-st08` |
| Alfornada (tt09, gym 6 Tulip) | same | s,m; 74 | yes | - | 69 | 10 doors | native: `w4-town-tt09` |
| Cascarrafa (tc02, gym 4) | same | s,m; 153 | yes | - | 182 | 44 doors | native: `w4-town-tc02` |
| Levincia (tc03, gym 3) | same | s,m,l; 349 | yes | - | 186 | 120 templates | static only (frame cost unverified) |
| Glaseado Mountain | tile terrain, no town scene | W4C/W4V | yes | W5 | - | Grusha gym is `p1_dg08` | static only |
| Mesagoza exterior (tc01 / c01) | `w4town` + CE | resident 109 blocks, 65 MB | yes | - | 4 holders | 46 doors to city | native: w4-mesa-terrain-a01 loads |
| Mesagoza city (`p1_mesa`, `p1_msa1/2`, `msb1`, `msc1`, `mc02`, `reg1`, `s1a1`) | `dy-mesagoza`, `dy-wrlv`, `ce-doors` | DY city (15 proxies, 6 W4T tiles) | yes | - | `DY_city_people`, QY services | Academy, 4 Centers (stubs) | native: **full city root stalls on a loading tip** (`w4-mesa-np-02` f07900); `ci-mesa-a01` (animation-deps fix) and `ce-mesa-south/city-a01` queued; no pass recorded in notes read |

## 2. Interiors that matter for the story

| Area | Release / step | Geometry / coll. | Nav | Link | NPCs | Native evidence |
|---|---|---|---|---|---|---|
| Player house (`p1_ekhm`, `p1_ekdr`) | `ka-house`, `ma-house`, `jy-story`, `kn-rooms` | KA bedroom + KN re-import | none | CE door stubs | Mom (NR fix: `createScenePath ./`) | native: `nr-ek5-bed` **loads**; `ns-ek5-bed` with SV Mom W24 model HANGS (NS bisect pending) |
| Academy (`p1_acad`, `dm00-dm39`, `dyhs`, `dys1-6`, `dl02`, `dl11`, `drm1`) | `eh-academy`, `eh-wrlv`, `kn-rooms` (60 rooms) | EH rooms + KN SubScene recursion | none (test-only) | CE lobby pair; Mesagoza exterior stairs | W24 cast, Penny at `msc1` | native: ~200 `acad` runs, CE lobby retained travel run; KN "not tested in gameplay" |
| Gyms `p1_dg01..dg08` (+ `vga1, vgb1..vge1` arenas) | `w25-gym-tests`, `hy-course`, W6C | loaded and ran battles | none | doors via CE (not all staged) | leaders via W6C/W24 | native: `du-cort-gym-a01`, `fk-gym`, `w4p2-gym`, `nu-ek5-gym`; battle mechanics verified, leader tests (Katy olive, Brassius, Iono...) statics + specs |
| Pokemon Centers `p1_ce02..ce05` | `ce-doors`, `ch-services` | floor+return placeholders ("QA stubs"); SV Centers are outdoor services | none | 4 stubs | CH services | static only |
| Shops / stalls | `ma-compose` (HC/HM/IJ lineups) | no interiors (outdoor in SV) | n/a | - | QY/CH | static only |
| Mesagoza League / Elite Four / Geeta | none staged | - | - | - | - | none; K_gyms_league_star says each needs its own trigger |
| Area Zero (`p1_az0b`, `p1_zero`, Zero Gate `p1_ceaz`/`cezg`, 9 rooms EA) | `w4z-area-zero`, `ea-rooms` | 67 ground meshes, 6,301 collider peak; 9 rooms staged static | none | Zero Gate stub -> az0b; descent is a stub | - | native: W4Z st01/land/deep queued, no pass found; staging folders gone, composed at run time |
| Team Star bases (5) | none | not staged (EG: data + design only) | - | - | W24 grunts planned | static only |
| Titan sites (5) | `w9-bosses`, W9X | field spawners in wrlv | - | - | - | **no Titan fought in Paldea**; stock arena only |
| Cavern/ Tera raid sites | `cv-raids`, `w4-scene-points-raid` | - | - | - | - | static only |

## 3. Kitakami and Blueberry

| Area | Release / step | Terrain / coll. | Spawns | Interiors | Native evidence |
|---|---|---|---|---|---|
| Kitakami (`p1_dlc1` -> `p1_dk1b` -> `p1_dk1v`) | `w4d-dlc1`, `w4d2-parity`, `dn-terarium`, DR (847 outdoor placements, 84 new colliders) | W4D parts + DR; 11 SV towns (`su2_town_01..11`) fly points; 4 Oni / shrine / hagane etc. | `w5d-dlc-spawns` | Mossui Community Center CE pair + stub | native: `w4d-k1-mossui` (structure pass, water opaque), `k1-hzn`, `k1-edge`; **`k1-woods` failed (flat colour boxes)** |
| Blueberry Terarium (`p1_dlc2` -> `p1_db2b` -> `p1_db2v`: Central Plaza, 4 biomes, Chargestone Cavern, Torchlit Labyrinth) | `w4d-dlc2`, `dn-terarium`, DR (836 placements, 278 colliders) | W4D + DR | `w5d-dlc-spawns` | EB rooms (`p1_eb*`, `ed10/11`, `ei11..23`), League Club | native: `w4d-b2-plaza/hzn/edge` (technical pass, snow flat) |
| Blueberry Academy exterior | separate SV room | - | - | DR records arrival anchor only | static only |
| Trials / Blueberry League | `sl-encounters`, `sz-trials`, `ds-bosses` | - | - | - | static: specs only |

Scenepoints: 66 SV fly/scene points staged (Paldea area lighthouses/scenic/yagura, 11+4 Kitakami, Terarium) in `W4-scene-points-fly.json`. Fly menu (W3/W1) not run natively.

## 4. Cross-cutting status
- **Navmesh / imap: absent for every imported area** (Paldea field, towns, rooms, DLC). Loads do not need it (`jn-ek5-sh`, `p1_acad`, gyms), but wandering NPCs, follower and wild Pokemon AI need it. No generator for `.trnm`/`.imap` exists (SV ships ter_navmesh files; ~70 MB, Havok 2022.2, not converted).
- **W21 install blockers** (W21 doc s6): no relocatable private root, flatc/Blender not shipped, composer takes one `w4` release (layers need folding), W4V water stage failed, W4Z not built, KS audit lists many stages (HC/HM, IJ, IF, HJ, KA/KN, JY, HY, HL) as "missing" at its time (LB applied 2026-12-01 added steps; whether built is not stated).
- **Seamless rule**: transitions allowed by design = Mesagoza gates, Zero Gate, interior doors, DLC fly. Only 11 CE door pairs exist (4 Mesagoza, Academy lobby, 4 Center stubs, 2 Area Zero stubs) of 65 SV door templates plus 283 town door sheets, so most buildings are exterior-only shells.

## 5. Prioritized gap list (house -> Academy -> gyms -> Titans -> Star bases -> Area Zero)

1. **Mesagoza city root stalls on the loading screen** (w4-mesa-np-02; CI animation-dependency fix and ce-mesa-south/city specs queued, none shown passing). Blocks the Academy hub, 4 CE gates, and the Academy approach. Highest.
2. **Cortondo (and possibly every town) plaza stall** (`fk-ct`). Gym 1 is the first town on the path; Levincia is untested. Run `jr-ct-sh` -> `nv` -> `t3` to find whether the cause is a town band, then fix before any other town.
3. **House -> Academy hand-off**: house loads with stock Mom, but SV Mom W24 model hangs (`ns-ek5-bed`); the CE house door / Academy exit gate chain (0215/0225/0300/0310) is generated but not shown end-to-end; only 11 door pairs of the 65 SV doors exist, so the Academy, gyms and Centers are reachable only by door stubs.
4. **Navmesh/imap missing everywhere**: no wandering NPCs, followers or wild AI in Paldea. Need either a generator (Havok `hkaiNavMesh`, SV ter_navmesh as source) or a stock-link workaround plus verified behaviour. Static NPCs and battles work without.
5. **Gyms 1-8 as an in-path sequence**: interiors loaded and battles ran; the area-to-gym door transitions, per-gym tests (Medali/Alfornada/Montenevera near-1:1, Larry ESP, Tulip), and PG progression have specs but no consolidated native pass on `p1_wrlv`.
6. **Titans (5)**: never fought in Paldea location; need W12 boss/spawner proof on wrlv, then phase gating, riding abilities (W8) unlocks.
7. **Team Star bases (5)**: no area staged; need a gate scene, barrage HUD/followers, Starmobile hand-off (EG static only). Blocks main story path.
8. **Area Zero / Zero Gate**: W4Z unbuilt in a native pass, rooms static, descent is a stub; also needs its own navmesh (a_w23). Blocks the ending.
9. **Pokemon League / Geeta / Elite Four**: no area or trigger staged.
10. **Kitakami k1-woods flat boxes, Blueberry visuals/water**; DLC story (trials) specs only. Does not block the Paldea main path.
11. **W21 installability**: relocatable root, tool shipping, W4V water, layer folding for the single `w4` release; blocks a player build, not walking in the dev slot.
12. **Polish**: town local lights/particles, caves (named grottos) per-cave walks, fly menu, raid sites (CV), day/night per area.
