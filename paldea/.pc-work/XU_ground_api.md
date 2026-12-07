# XU_ground: standing height on the mounted Paldea colliders

```python
import sys; sys.path.insert(0, r'C:\Users\sjbel\OneDrive\Documents\ChatGPT\Pokemon Legends Paldea\.pc-work')
import XU_ground
y, status = XU_ground.snap(x, z, authored_y)      # status: 'collider' | 'no collider' | 'no index'
hits = XU_ground.surfaces(x, z, lo_y, hi_y)       # [(height, normal_y)] every collider surface in that range
```

- **snap**: the WALKABLE collider surface (normal_y >= 0.707, i.e. slope < 45 deg) nearest `authored_y`, searched
  2 m below to 0.5 m above it (then to 1.5 m above: SV spawn points can sit under their own ground). Roofs, awnings,
  props above are never picked. Pass the AUTHORED (SV) height, not a heightfield value: from the sand under the
  Cabo Poco court the nearest surface is the sand, from SV's height it is the court (self-check: `python XU_ground.py`).
- **no collider**: y is returned unchanged; the spot needs a collider, not a height (e.g. SV structures not converted).
- **Seated/leaning NPCs** (SV sit/half-sit/lean idle): do not snap; keep the authored height (DT patch does this).
- **Wild spawn points (XT)**: call `surfaces()` and keep points whose chosen surface is walkable AND not water (y above
  sea 27.1 - 0.5 m wading; rivers: check the p1_wrld_water mesh) AND not inside a town footprint (test x,z against
  the bboxes in col-index-v2.json whose key folder starts `p1n` or `p1_y`: town and Mesagoza-city colliders).
- **Index**: `D:/Games/Paldea/temp/xu/col-index-v2.json` (bbox per collider block, 123k blocks): store layers
  violet-station-assets, ek5, academy-area-registry, cgroup@e92751e52e, w6t-paldea-trainers, then
  xu-terrain-col-02/03/04 (later wins; terrain chunks those layers dropped from their ground scenes are removed).
  Falls back to v1 `col-index.json` (store only) if v2 is missing.
- **Rebuild** after any collider layer changes: `python .pc-work/XU_npc_heights4.py index` (~10 min, static).
  To add a layer, append it to `COL` (private col layers) or `XU_npc_heights.COL_LAYERS` (store layers).
- Reader: converted hknp blocks (`XU_court_heights.col_tris`: verts/512 world, quads -> 2 tris), one section each.

## Regions (r40): `XU_ground_regions.py`
- `snap(region, x, z, y)` and `surfaces(region, x, z, lo, hi)` take region `kitakami`, `blueberry`, `areazero` or `paldea` (which delegates to XU_ground). Statuses are the same.
- A region never falls back to another region. A point outside the region's index box returns `no index`.
- **Indexes:** `D:/Games/Paldea/temp/xu/col-index-{region}.json`. Built by `XU_ground_regions.py index REGION`, about 1 minute each.
  - Kitakami: 20,530 colliders from w4-staging/p1_dlc1, the sealed base of p1_dk1b with the same tiles and donors.
  - Blueberry: 22,660 from p1_dlc2, the base of p1_db2b.
  - Area Zero: 6,301 from p1_az0b-uv01, in Paldea's frame.
- **Fly receipts:** `XU_fly_receipts.py` writes `fly-receipts.tsv`.
