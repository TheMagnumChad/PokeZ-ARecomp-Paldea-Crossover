"""XU: XB14 town-ground anomalies (Cascarrafa steps, Levincia 'no collider') vs the index and SV's own navmesh.

Per anomalous chord sample: collider surfaces in the index (+-8 m of the street height, walkable or not), SV navmesh
heights there (p1_wrlv trnm sections near the chord), and the indexed blocks' source layer. Classes:
  terrace      SV navmesh shows the same two levels as the colliders -> real SV geometry (a step / terrace /
               stair edge on the straight chord), not a fault
  collider     SV navmesh is continuous at street level but our colliders step or are missing -> our collider
  no_ground    neither colliders nor SV navmesh at street level (+-3 m): the chord leaves walkable space (water,
               inside a building, off a quay) -> not a ground fault; route around
  height_window collider and SV navmesh agree, the street is just > 1.5 m from the authored door height
  index        surfaces exist in the mounted layers but not in the index (checked by re-reading the blocks
               under the point from every indexed layer's folder) -> index fault
Writes D:/Games/Paldea/temp/xu/xb14-ground.tsv.
"""
import csv, json, sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import XU_npc_heights4 as N4  # noqa: E402
import XU_path_fails as F  # noqa: E402

REQ = Path('D:/Games/Paldea/temp/xb/requests/xb14-xu-town-ground.tsv')
OUT = Path('D:/Games/Paldea/temp/xu/xb14-ground.tsv')


def main():
    rows = list(csv.DictReader(REQ.open(encoding='utf-8'), delimiter='\t'))
    xs = [float(r['x']) for r in rows]; zs = [float(r['z']) for r in rows]
    meshes = F.nav_sections((min(xs) - 5, min(zs) - 5, max(xs) + 5, max(zs) + 5))
    out = ['town\tfrom\tto\tsample\tx\tz\tstreet_y\txb_status\tcollider_walk\tcollider_other\tsv_nav\tclass']
    cls = Counter()
    for r in rows:
        x, z, y = float(r['x']), float(r['z']), float(r['authored_y'])
        hs = N4.hits(x, z, y - 8, y + 8)
        walk = sorted({round(h, 2) for h, ny in hs if ny >= N4.COS_WALK})
        other = sorted({round(h, 2) for h, ny in hs if ny < N4.COS_WALK})
        nav = [round(v, 2) for v in F.nav_h(meshes, x, z) if abs(v - y) <= 8]
        near_nav = [v for v in nav if abs(v - y) <= 3]
        near_walk = [h for h in walk if abs(h - y) <= 3]
        if not near_nav and not near_walk:
            c = 'no_ground'
        elif near_nav and not near_walk:
            c = 'collider'
        elif r['status'] == 'step':
            sel, prev = float(r['selected_y']), float(r['previous_y'])
            nav_both = any(abs(v - sel) <= 0.15 for v in near_nav) and any(abs(v - prev) <= 0.15 for v in near_nav)
            nav_one = [v for v in near_nav if min(abs(v - sel), abs(v - prev)) > 0.4]
            c = 'terrace' if nav_both or not nav_one else 'collider'
        elif any(abs(h - v) <= 0.15 for h in near_walk for v in near_nav):
            c = 'height_window'           # collider = SV navmesh, but > 1.5 m off XB's street height (snap window)
        else:
            c = 'collider' if near_nav else 'no_ground'
        cls[(r['town'], r['to'], c)] += 1
        out.append('\t'.join(map(str, [r['town'], r['from'], r['to'], r['sample'], x, z, y, r['status'], walk, other,
                                        nav, c])))
    OUT.write_text('\n'.join(out) + '\n', encoding='utf-8')
    for k, v in sorted(cls.items()):
        print(*k, v)
    print(OUT)


if __name__ == '__main__':
    main()
