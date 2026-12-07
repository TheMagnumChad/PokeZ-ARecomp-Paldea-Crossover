# XD round 10 (2026-12-04): Titan entrances, phase-2 stand-ins, collision, reward chain, Dondozo water

Static only. Nothing was queued. New files: XD10_phase2.py, XD10_collide.py, XD10_lockon_hook.md, this note.
Progress log: D:/Games/Paldea/temp/progress-XD10.txt.

## 1. Entrance and between-phase motions (SV vs the port vs Z-A)

The data behind this section is in D:/Games/Paldea/temp/xd/:
- `titan-clips.txt` lists every clip from SV `_base.tracr` and every graph parameter from `_base.tracp`. A `*`
  marks a clip already present in the port.
- `titan-clip-lengths.json` gives frame counts at 60 fps.
- `clips/` holds private copies of the SV clips.

**How SV plays entrances.** Each entrance is an event clip in the Pokémon's OWN animation graph. Script drives it
through graph parameters. The nushi scenes hold no clip names, only placement, `trinity_GroundPlaceComponent`,
`DisableRideJump/DisableFly` and particle names.

| Titan | SV entrance / between-phase clips (frames) | Graph params | In W12 port |
|---|---|---|---|
| Klawf | walljump01 prestart 16 → start 6 → walljumpup01_loop 61; walljumpdown01 start 47 / loop 61; wallland01 370; wallwait01_loop 321; wallwalk 61, wallrun 31; eve_walleye01 56/31/16; eve_turn_l180 38/51/107 (21 special clips) | eve_walljump_trigger, eve_walleye_bool, wallaction_bool, wall_sidemove_slider, wallmove_turn_float, eve_turn_trigger | none |
| Bombirdier | none Titan-specific: the rock drop is particles and objects (`nushirock_fall`); it uses its normal 20xxx flying set | none | flying set yes |
| Orthworm | nushi_battlein start 290 / loop 181 / end 351 (burrow-out); aboveground 81; underground_loop 11; peep 60/121/31; nushi_roar02 141; nushi_turn_l180 61 (15 special clips) | underground_battlestart_trigger, underground_bool/int, nushi_roar_trigger, nushi_turn_trigger, nushi_eat_bool | none |
| Iron Treads | 08300/08301 roll loop 385; 08330/08331 201 (roll-in and roll-away) | nushi_run_bool, nushi_run_angle_float | none |
| Dondozo | 15290_nushieat01 251 (swallows Tatsugiri); the surfacing is placement under the lake plus the normal swim set | nushieat_trigger | not in Z-A stock |
| Tatsugiri | uniquewait 00700–00702 49/221/61 | none | yes (Z-A stock) |

- **The flee.** No clip named "escape" or "flee" exists. SV's flee uses the run graph (Klawf wallrun, Treads
  nushi_run roll, Orthworm underground_loop) driven along a scripted path, plus particles (`escape_eff`,
  `nushisteel_dig`, `nushiground_rollsmoke`).
- **What the port carries.** The W12 port converts SV's clips for these species. Its packed folders hold the common
  set only: none of the 21 + 15 + 4 + 1 event clips above are present.
- **What Z-A's Rogue intro plays.** It is a demo timeline, not a named clip slot. It lives in
  `ik_demo/ee/m_bousou_cmn/`.
  - `m_bousou_pm0718_010.trtml`: the non-Mega intro (roar, camera, fade-in), with size keys
    (PokeSizeCategory / DefSizeM / IsAdjustScale).
  - `m_bousou_pm0359.trtml`: drives the boss's own graph with Animation/SetInt `once_action_int` and
    Animation/SetTrigger `once_action_trigger` on the boss DEF target, plus Title/Character/PlayVirtualAnimation.
- **Can an SV clip go in that slot as data?** Yes, with two pieces of work:
  - (a) Give each Titan form its own animation set: the catalog `animations` field of the Titan row (titan-scale-03
    already has per-form rows), with the SV clip converted into the once-action branch. The clip conversion follows
    the XR_slots_all pattern, and is a queue slot.
  - (b) Write one intro `.trtml` per Titan, cloned from pm0359, that sets the int and fires the trigger.
  - Open point: the `once_action_int` value that selects the branch has not been decoded yet, so read it from a
    stock tracn before building.
  - Klawf's wall cling needs no wall collider, because SV's walljump/wallland clips carry the motion.

## 2. Phase-2 stand-ins (UNMOUNTED): private/xd/phase2-standin-01 (XD10_phase2.py stage | check)

The layer has 23 romfs files plus pins.json and manifest.json. Its inputs are the files cgroup@1f631653b6 serves,
with their sha256 recorded, and `check` exits 1 on drift.
- **Flee beat.** One kind-20 row per phase-1 boss, inserted AHEAD of UN's row with UN's exact gate.
  - It shows the system line "<Titan> fled from battle!" (SV btl_set Teleport, species from SV monsname, 10
    languages, bank `pld_xd`), then runs UN's own commands.
  - The despawn is UN's spawner gate (won_flag FALSE), which the layer keeps.
  - Phase 2 then appears at its SV point.
- **Arven.** The W24 Arven NPC already stands at SV's 030 friend spot, and that spot IS the phase-2 point for every
  Titan (0.4–9 m away).
  - His appearing condition moves from "terminal won" to "phase-1 won AND EVENT_END false".
  - A kind-1 row ahead of UW's says SV's nushi_<x>_020 friend lines (Klawf: "You found it?!", "No Klawf has got any
    business being that big!", ...) while the terminal flag is false, then repeats every UW branch unchanged.
- **Marker.** pins.json holds 3 rows in XG35's pin format (pin_class titan) at the phase-2 point for Orthworm, Iron
  Treads and Dondozo. Each is revealed by the phase-1 won flag and cleared by the terminal won flag.
  - Z-A stock has no data-driven world objective pin. These rows are for XG's host map, whose Titan art slot is
    still unbound (XG_map_pin_v3.md).
- **Flags used.**

| Titan | Phase-1 won flag | Terminal won flag | Event-end flag |
|---|---|---|---|
| Klawf | FSYS_YMAP_SCENARIO_NUSI_IWA | ..._IWA_02 | FEVT_NUSHI_IWA_EVENT_END |
| Bombirdier | FSYS_YMAP_SCENARIO_NUSI_HIKOU | ..._HIKOU_02 | FEVT_NUSHI_HIKOU_EVENT_END |
| Orthworm | FSYS_YMAP_SCENARIO_NUSI_HAGANE | ..._HAGANE_02 | FEVT_NUSHI_HAGANE_EVENT_END |
| Iron Treads | FSYS_YMAP_SCENARIO_NUSI_JIMEN | ..._JIMEN_02 | FEVT_NUSHI_JIMEN_EVENT_END |
| Dondozo | FSYS_YMAP_SCENARIO_NUSI_DRAGON | CROSSOVER_UN_DRAGON_FINISH | FEVT_NUSHI_DRAGON_EVENT_END |

- **Risks to watch on first run:**
  - (a) A `say` inside a kind-20 battle-result row is unproven. UW only uses `say` in talk and menu rows.
  - (b) If the talk dispatcher runs every matching row instead of the first, the post-terminal UW lines play twice.
- **To mount:** copy the romfs into the test overlay after the XD layers, the same way XD8_klawf does.

## 3. Collision radius: private/xd/titan-scale-03c (XD10_collide.py), plus the lock-on hook

- **The variant.** It is titan-scale-03 with each Titan form's model_param scaled by (Titan cfg max ÷ the species'
  normal cfg mid):
  - the collision radii;
  - the capsule height where shapeType is set (Dondozo's horizontal capsules, 6.85 → 35.3);
  - the swimming depth.
- **Results:**

| Titan | Factor | stageCollision radius (m) |
|---|---|---|
| Klawf | ×5 | 0.92 → 4.60 |
| Bombirdier | ×5.56 | 4.20 |
| Orthworm | ×5.33 | 7.11 (interactionCollision 37.3: watch it) |
| Iron Treads | ×8 | 4.50 |
| Dondozo | ×5.16 | 13.25 |
| Tatsugiri | ×0.755 | 0.10 |

- **Status.** It is unmounted. Queue it in place of titan-scale-03 only if t01 shows the player inside the shell.
  The XD8 input check still applies.
- **Lock-on.** The fixed 0.7 m aim height needs a host hook. The one-page spec for VX is XD10_lockon_hook.md, using
  aim = max(0.7, ½ × mesh height × draw scale) for Titan forms only.

## 4. Klawf reward chain, end to end (static trace)

| Step | Flag / data | Writer (layer) | Reader (layer) | Status |
|---|---|---|---|---|
| Phase-1 KO | FSYS_YMAP_SCENARIO_NUSI_IWA (cmd 8) | UN kind-20 `spn_pld_titan_klawf_01` (un-titans-06, trigger_boss_battle_global) | UN phase-2 spawner gate; XD10 Arven, flee and pin | ok |
| Phase-2 KO | FSYS_YMAP_SCENARIO_NUSI_IWA_02 + WEVT_NUSHI_IWA_CLEAR = 1 (cmd 9) | UN kind-20 `_02` | un-arven placement (Arven appears); UW talk gate | ok |
| Herba given | FEVT_NUSHI_IWA_FOOD_GET (cmd 8) + CROSSOVER_UW_IWA_PICNIC | UW kind-1 talk `npc_un_arven_iwa` (uw-herba) | UW talk/menu gates | **Break A** |
| Ride unlocked | FSYS_RIDE_DASH_ENABLE + CROSSOVER_UW_IWA_FED + FEVT_NUSHI_IWA_EVENT_END | UW kind-10 menu result (W25C menu, base 30200) | ja-ride host (JA_ride_host.c:81 hash scan, gate :219) | **Break B** |
| Titan pin cleared | reveal FSYS_YMAP_SCENARIO_NUSI_IWA, clear FEVT_NUSHI_IWA_EVENT_END | XG35 pin bindings (private/xg-map-pins-02/pins.json) | XG host map | **Break C** |
| Picnic recipe use | Sweet Herba item (W19 slots 2709–2713) | — | IF recipe picker (Herba recipes consume bag items) | **Break D** |

- **Break A.** The Herba flag is set but NO item is given. UW issues no cmd 25 (give item).
  - Fix: add `cmd 25 <Sweet Herba symbol> 1` to UW's herb branch.
  - That needs a TF_grant resolver row for the W19 Herba slot, because new items resolve by name (UY_merge.md).
  - Owner: UW / W19.
- **Break B.** Ride flags are written, but LU_ride_unlocks.md marks the mounted dash gate and its speed gain as
  unverified, and ja-ride must be in the host.
- **Break C.** Titan pin drawing is unbound (Titan art slot), and the pin only appears after phase 1 is won. Before
  the fight there is no pin, which is unlike SV's Path of Legends list (check that SV icon's reveal flag).
- **Break D.** Herba recipes never get their ingredient (follows from Break A). The UW picnic itself is a scripted
  legend scene and needs no item.
- **Conflict to avoid.** EU_boss_progression (older fixture) writes FOOD_GET, ride and EVENT_END at victory. It
  must not be mounted with UW, or Arven never appears.

## 5. Dondozo once the lake is water

- **Roots against the surface:**

| Phase | Root | Surface | Placement |
|---|---|---|---|
| Phase 1 | 19.19 | Lake 31.98 | −12.8 m: SV's surfacing start; SV's battle pose is scripted |
| Phase 2 | 45.40 | SV ground 40.04 (+5.4 m); mounted surface 49.23 (−3.8 m) | Lake level 31.98 within 8 m, so it is a shore edge |
| Tatsugiri | 49.58 | Ground 49.23 | +0.35 m, on land |

- **What Z-A has in stock:**
  - No swimming boss: all 169 boss_btl_data rows are land Rogue Megas, including the water species (Slowbro,
    Starmie, Barbaracle) on rooftop or plaza arenas.
  - No water-surface battle rule.
  - What exists is per-species `minAltThreshold.swimming` (root depth while swimming; Dondozo −0.8) plus
    swimmingMove. Wild Pokémon use it in water, and a field battle happens wherever the target is.
- **Shore or ride.** The player fights from the SHORE.
  - Z-A battles are on foot. Riding into battle is not a stock state.
  - The swim ride may not be unlocked when Dondozo comes up: it depends on the Titan order, and the ability line is
    chosen by ordinal.
- **What the fight needs:**
  - (a) A phase-1 spawn in water within lock-on reach of the south shore. distanceRange is 20 m, Dondozo's half
    length is about 15 m, and SV's point is about 30 m from the shore at z ≈ −4000. So use about (1630, 31.98,
    −3985), or the shore arrival.
  - (b) titan-scale-03c's swimming depth of −4.1 m, so it floats half-submerged instead of standing on the bottom.
  - (c) The lock-on distanceRange extension in the hook spec.
  - (d) Phase 2: put it on the 49.23 surface, pending XU's answer.
