# XD10 → VX: host hook for the lock-on aim height on Titans (one page)

## Problem
- Z-A's lock-on camera reads one global block, `world/ik_data/field/camera/field_camera/data` → `lockOn`.
  It holds `lockOnTargetOffset` (0, 0.7, 0) and `trackingTargetOffset` (0, 2, 0). Both are absolute metres above
  the target's root and are not scaled by target size. The block also holds `distanceRange` 20, `cameraLengthMin` 5
  and `divisionRate` 0.5.
- Titans are drawn at SV's size (titan-scale-03), so their bodies are far taller than 0.7 m. The reticle and the
  framing point therefore sit at the feet or belly:

| Titan form (dev/form) | Model height × scale | Body centre (½ H) | Stock aim |
|---|---|---|---|
| Klawf 962/1 | 1.072 × 5 = 5.36 m | 2.68 m | 0.7 m |
| Bombirdier 959/1 | 1.606 × 5 = 8.03 m | 4.02 m | 0.7 m |
| Orthworm 944/1 | 0.508 × 5 / 8 = 2.54 / 4.06 m | 1.27 / 2.03 m | 0.7 m |
| Iron Treads 986/1 | 0.864 × 8 = 6.91 m | 3.46 m | 0.7 m |
| Dondozo 931/1 | 4.094 × 2.5 = 10.24 m | 5.12 m | 0.7 m |
| Tatsugiri 952/6 | 0.135 × 2 = 0.27 m | 0.14 m | 0.7 m (aims above it) |

- Model heights come from D:/Games/Paldea/temp/xd/titan-sv-sizes.json, where the SV and Z-A meshes are identical.
  Orthworm's two values are phase 1 (talentScale 0 → cfg min 5) and phase 2 (255 → cfg max 8).

## Why data cannot fix it
- There is one `lockOn` block for every target. Editing it would move the aim on every Pokémon in Z-A.
- No per-species field in model_param, the cfg or the catalog feeds the lock-on point. The cfg slots 3–8 are the
  close-up battle camera, not field lock-on.

## Hook (host side, runtime only, no data change)
- **Where:** the per-frame lock-on target position. This is where the camera adds `lockOnTargetOffset` to the
  locked Pokémon's root, or reads the offset member that za_native_camera_parameter_pair's `read_camera_members`
  resolves for `lockOn`. VX owns finding the call site.
- **Rule:** `aim_y = max(stock 0.7, 0.5 × mesh_height × instance_draw_scale)`.
  - Apply it only when the target's (devNo, formNo) is in the Titan set above.
  - The instance draw scale is the value the cfg slots 1/2 and talentScale already produced, so the hook needs no
    table of sizes, only the set of Titan forms. If the host cannot read mesh height, use the ½ H column above as a
    six-row constant table.
  - Optionally apply the same rule to `trackingTargetOffset`: `max(2, 0.8 × H)`.
- **Also consider:** add `distanceRange += collision radius` for the same set. Otherwise the lock breaks while the
  player stands at a 30 m Dondozo's tail (titan-scale-03c gives a stageCollision radius of 13.2 m).
- **Must not change:** non-Titan targets, Rogue Megas (they keep 0.7), the global block in data, and anything off
  the lock-on path.

## Proof
1. Run t01 with the hook on.
2. At frames 9550–10700 the Klawf reticle should sit on the shell centre at about 2.7 m, and the camera framing
   should not dip below the shell rim.
3. A control Rogue Mega (any stock bousou boss) should show the reticle unchanged at 0.7 m.
