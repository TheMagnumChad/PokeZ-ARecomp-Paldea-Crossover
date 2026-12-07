# XD round 9 (2026-12-04): Titan spawn heights, b-step, five Titan specs, what reviewers should see

## 1. Phase-1 points vs SV's own ground (XD9_points.py → D:/Games/Paldea/temp/xd/titan-points.json)

The mounted walkable collider equals SV's heightfield (±0.05 m) at every point. SV has no template or prefab collision
within 15 m of any point. The off-ground points are therefore the starts of SV's scripted entrances.

| Titan | SV y vs ground | Verdict |
|---|---|---|
| Klawf p1 | +6.5 m | Wall cling. SV ground reaches 141 m only 10.5 m away, and the scene has `nushirock_fall`. Intended mid-air pose; collider OK. |
| Bombirdier p1 | +38.4 m | Airborne entrance. Nothing in tile 01_04 is above 383.7. Intended mid-air. |
| Bombirdier p2 | +2.3 m | Hill top (383.7). Near enough; grounded too. |
| Orthworm p1 | −3.2 m | Burrowed (`dig_eff`). Intended inside terrain. |
| Iron Treads / Great Tusk p1 | +50 m | Drop-in entrance; SV `escape_eff` is on the ground. Intended mid-air. |
| Dondozo p1 | −12.8 m under the flat 31.98 lake level | Intended in water. The port's collider there is solid (XU item 3). |
| Dondozo p2 | +5.4 m over SV ground, −3.8 m under a 49.23 surface | Open (XU item 2). |

XU request: D:/Games/Paldea/temp/xd/xu-request-titan-colliders.md. It asks for refined colliders over the arenas,
the lake answer and the Dondozo phase-2 surface. It asks for no perch or wall colliders.

## 2. What Z-A does with an off-ground boss spawn, and how SV holds Klawf on the wall

- **Z-A data has no snap control.**
  - The Rogue boss spawner row (btl_spn_boss_0359_01) carries objectName, createScenePath, additionalFlagList [1],
    battleAreaId, appearanceInfo min/max 1, aiInfo null, with no ground or snap field. The Titan rows are clones.
  - No snap or ground-fit string exists in main.rodata, apart from Havok navmesh and ragdoll ones.
  - Position comes from the placed object: UN_titans writes the SV xyz unchanged into both the transform row and the
    spawner scene payload.
  - So any fall or snap would come from runtime character physics, and nothing in the data says which happens.
    xd-klawf-t01 frames 8800–9400 show it.
- **SV holds Klawf with a script, not physics.** nushi_iwa_010's pre-start group places the Titan actor with a
  scripted pose (`gaze_point`, `move_effect_pos_L/R`, `nushirock_fall` children) and plays an event motion before
  handing over to the battle. The Z-A port has no equivalent of that event motion.
- **What the port does:** spawn the battle-ready Titan on SV's ground under its SV point (XD9 overlay `ground`:
  transform Position.Y plus both spawner scene payloads). The entrance becomes the Rogue boss intro
  (`m_bousou_pm0718_010`: roar, camera, fade-in). A faithful wall-cling or drop-in would need SV's event motion
  ported as an intro timeline per Titan. That is a later visual item, not a blocker.

## 3. The b-step (phase 2)

- **What the data does today:**
  - After the phase-1 KO, kind-20 result rows write `FSYS_YMAP_SCENARIO_NUSI_<X>`.
  - The phase-2 spawner's activation condition requires that flag, so phase 2 appears at its own SV point
    (Klawf: 18 m away; Orthworm 190 m, Iron Treads 120 m, Dondozo 280 m).
  - There is no chase, no SV escape motion and no Arven ally cut-in. SV's `battle_ally` tr0070_senior is in routes,
    but Z-A fights are singles.
- **Stand-ins needed for a faithful b-step:**
  - (a) A "Titan flees" beat. Minimum: despawn plus the phase-2 Titan's own Rogue intro.
  - (b) A map marker or path to the phase-2 point for the far Titans.
  - (c) An Arven line at phase 2 (W24 Arven NPC at the 020 trigger, talk only).
  - The proof does not need these: it walks to the phase-2 point.
- **Phase-2 proof spec:** `XD9_xd-klawf-t03-spec.json`, a clone of XD2 b05 with titan-scale-03, Klawf phase 1
  grounded, phase-1 KO to phase-2 KO, and both flags in the log. It passes lint except for its seed:
  `site-xd-klawf-site`, made by `WF_site_save --capture-from xd-klawf-a03 --name xd-klawf-site --hour 10` after
  a03 passes.

## 4. Proof specs (not queued; lint OK; overlay dry-run OK, 76 files each)

The paths are listed in D:/Games/Paldea/temp/xd/xd9-specs.txt.

| Spec | Arrival | Grounded spawn | Depends on |
|---|---|---|---|
| XD9_xd-klawf-t02 | a03 arrival | p1 at 134.63 (SV 141.08) | nothing; it is the fix for whatever t01 shows |
| XD9_xd-bomb-t01 | (519, 385.26, -2313) | p1 at 375.21, p2 at 383.77 | t01 passing |
| XD9_xd-orth-t01 | 25 m toward p2 (3873.8, 168.3, -2987.8) | p1 at 158.04 | t01 passing |
| XD9_xd-treads-t01 | 20 m toward escape_eff (654.0, 160.5, -2842.6) | p1 at 159.26 | t01 passing |
| XD9_xd-dondozo-t01 | 35 m south on the shore (1632.0, 50.7, -4004.9) | p1 at 32.03 on the lake level | t01 passing + XU item 3 |

None needs a refined collider to run. The refined colliders are for accuracy once the Titans move around the arena.

## 5. What a reviewer should expect (do not "fix" these)

Sizes are SV's own: SV's Titan scale × the same mesh, measured in XD8_sv_sizes.py.

- **Dondozo:** about 30 m long and 10 m tall, roughly five times a normal Z-A Dondozo (Z-A draws it at 0.485,
  about 5.8 m). That is correct for SV.
- **Tatsugiri:** about 0.6 m long, which is smaller than a normal Z-A Tatsugiri (Z-A draws it at 2.4–2.9, about
  0.8 m). That is correct for SV. Tatsugiri is the third phase of the Dondozo boss.
- Klawf is about 12 m wide, Bombirdier about 15 m wingspan, Orthworm 12.5 m then 20 m long, Iron Treads about 11.5 m
  wide.

## Camera check for Dondozo (Z-A lock-on camera, field_camera/data `lockOn`)

- **The values:**
  - `distanceRange` 20: lock-on reach.
  - `cameraLengthMin` 5: the camera stays at least 5 m back.
  - `radiusOffset` 2.
  - `horizonMin` 8.
  - `divisionRate` 0.5: the camera frames the point halfway between player and target.
  - `pitchOffsetNear/Far` -13/-15°.
  - `lockOnTargetOffset` (0, 0.7, 0) and `trackingTargetOffset` (0, 2, 0) are absolute metres, not scaled by the
    target's size.
- **The comparison:** Rogue Mega cfgs (slots 3–8) only tune the close-up camera. They are body-relative, and stock
  only tested them on bosses up to 2.5× (about 5 m). Every Titan is outside that range, and Dondozo is 6×.
- **The camera stays outside the model while the player does:** the camera sits behind the player and at least 5 m
  back. The lake (about 470 × 355 m around phase 1) easily holds a 30 m Dondozo with the player on the shore.
- **The risk is the player, not the camera:**
  - **Walking into the body.** The model_param collision radii (Klawf stageCollision 0.92 m, npcCollision 1.19 m)
    are per-species metres. If the engine does not scale them by instance size, the player can walk into a 5×
    Klawf's shell, or into Dondozo's 15 m half-length. Then camera and player are inside the model.
  - **Reticle at the feet.** The lock-on point is 0.7 m above the root: Klawf's feet, and Dondozo's belly line
    10 m below its top.
- **What to watch in t01:** at 9550–10700, does the player stop at Klawf's shell? Is the reticle at the feet?
- **Fix if needed:** the Titan forms already have their own model_param rows (titan-scale-03), so the collision
  radii can be scaled for Titans only, with no host hook. The fixed 0.7 m lock-on offset is a host value: raising it
  per target needs a hook.
