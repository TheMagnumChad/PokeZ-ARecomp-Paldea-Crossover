"""Sample original Lumiose ground sectors under stock jump-table positions."""
import json
from pathlib import Path
from statistics import median
from tempfile import TemporaryDirectory
from unittest.mock import patch

import numpy as np
import XU_ground as xu
import XU_court_heights as geo
import W4C_ground_models as models
from W4_area_import import resolve
from verify_za_wild_spawn_tables import IMAGE
from XG_arrival_heights import stock
from XG_arrival_xu import OUT, TEMP


def measure():
    requested = [f"world/ik_scene/field/unity_output/t1_g{i:02}_/t1_g{i:02}_0.trscn" for i in range(1, 41)]
    scenes = resolve(requested, image=IMAGE, limit=96 << 20)
    instances = [(name, key, m) for name, (_, scene, _) in scenes.items() if scene is not None
                 for key, m in models.scene_col_refs(scene)[0]]
    bodies = resolve(sorted({key for _, key, _ in instances}), image=IMAGE, limit=256 << 20)
    tris, unavailable = {}, []
    with TemporaryDirectory(prefix="stock-floor-", dir=TEMP) as tmp:
        member = Path(tmp) / "stock.trcol"
        for i, (scene, key, matrix) in enumerate(instances):
            raw = bodies[key][1]
            if not raw:
                unavailable.append(key)
                continue
            member.write_bytes(raw)
            try:
                local = geo.col_tris(member)
            except (ValueError, AssertionError, IndexError, KeyError):
                unavailable.append(key)
                continue
            if len(local):
                tris[f"{scene}:{key}:{i}"] = local @ matrix[:3, :3].T + matrix[:3, 3]
    keys = list(tris)
    assert keys
    lo = np.array([tris[k].reshape(-1, 3).min(0) for k in keys])
    hi = np.array([tris[k].reshape(-1, 3).max(0) for k in keys])
    rows = []
    with patch.multiple(xu, _IDX=(keys, lo, hi), _TRIS=tris):
        for row in stock():
            if not row["key"].startswith("t1_"):
                continue
            x, y, z = row["xyz"]
            floor, status = xu.snap(x, z, y)
            rows.append(dict(row, floor_y=floor if status == "collider" else None,
                             clearance_m=round(y-floor, 6) if status == "collider" else None))
    values = [r["clearance_m"] for r in rows if r["clearance_m"] is not None]
    result = {"requested_ground_scenes": len(requested), "decoded_instances": len(keys),
              "unavailable_colliders": unavailable, "matched": len(values), "eligible": len(rows),
              "median_m": median(values) if values else None,
              "range_m": [min(values), max(values)] if values else None, "rows": rows}
    with (OUT / "stock-clearance.json").open("x", encoding="utf-8") as f:
        json.dump(result, f, indent=2)
    print({k: result[k] for k in ("decoded_instances", "matched", "eligible", "median_m", "range_m")})


if __name__ == "__main__":
    measure()
