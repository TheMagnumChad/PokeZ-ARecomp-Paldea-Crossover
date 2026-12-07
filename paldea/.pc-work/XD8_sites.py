"""XD8: Titan site readiness, appended as columns to D:/Games/Paldea/temp/xd/titan-sites.tsv (existing columns kept
first, so VY's reader is unaffected; rows for the six Titans' actors). Read-only.
Per row: tile = (floor(x/500), floor(-z/500)); XU_ground.snap at the SV point (status, collider y, SV y - collider y);
colliders = layers whose collider bboxes (XU col-index-v2: pin + XU staged + candidate group) cover x/z;
terrain = files of that tile's mesh dirs (p1_wrld_wn<XXYY>, lod_tile_<XXYY>) in the pin (VY ground layers are per model);
story = the routes.json flag the row's scenario requires -> sets (phase 1/2 win flags, herb/feeding/end flags).
Usage: XD8_sites.py   (prints the per-Titan summary)"""
import json
import math
import sys
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True
import XU_ground  # noqa: E402

TSV = Path('D:/Games/Paldea/temp/xd/titan-sites.tsv')
INDEX = Path('D:/Games/Paldea/temp/xu/col-index-v2.json')
ROUTES = Path('D:/Games/Paldea/pc-agent-20261114/private/un/titans-06-stock/routes.json')
PIN = Path('D:/Games/Paldea/shared-build/store/violet-station-assets@9e28c73ca8/romfs/field_graphic/p1')
NEW = ['tile', 'snap', 'collider_y', 'sv_minus_collider', 'colliders', 'terrain_files', 'story']


def layer_of(path):
    parts = path.split('/')
    for key in ('store', 'private'):
        if key in parts:
            return parts[parts.index(key) + 1].split('@')[0]
    return parts[0]


def story(routes):
    out = {}
    for r in routes:
        k = r['key'].lower()
        for p in r['phases']:
            scen = p['point']['scenario'].split('/')[-2].rstrip('_')
            out[scen] = f"{p['requires_flag'] or '-'} -> {p['won_flag']}"
        out[f'nushi_{k}_030'] = (f"{r['phases'][-1]['won_flag']} -> {r['herb_received']}, {r['feeding_unlock']}, "
                                 f"{r['recovery_complete']}")
    return out


def main():
    idx = json.loads(INDEX.read_text(encoding='utf-8'))
    cells = defaultdict(list)                       # 100 m buckets of collider bboxes
    for f, (x0, _, z0, x1, _, z1) in idx.items():
        for i in range(int(min(x0, x1) // 100), int(max(x0, x1) // 100) + 1):
            for j in range(int(min(z0, z1) // 100), int(max(z0, z1) // 100) + 1):
                cells[i, j].append((f, x0, z0, x1, z1))
    flags = story(json.loads(ROUTES.read_text(encoding='utf-8')))
    terrain = {}
    lines = TSV.read_text(encoding='utf-8').splitlines()
    head = lines[0].split('\t')
    if head[-len(NEW):] == NEW:                    # re-run: drop the old appended columns
        head = head[:-len(NEW)]
    col = {h: i for i, h in enumerate(head)}
    rows, summary = [], defaultdict(list)
    for line in lines[1:]:
        r = line.split('\t')[:len(head)]
        x, y, z = (float(r[col[c]]) for c in ('x', 'y', 'z'))
        tile = f'{math.floor(x / 500):02d}_{math.floor(-z / 500):02d}'
        if tile not in terrain:
            t = tile.replace('_', '')
            n = sum(1 for d in (PIN / f'p1_wrld_wn{t}', PIN / f'p1_wrld_lod_tile_{t}') if d.is_dir() for _ in d.rglob('*'))
            terrain[tile] = f'pin violet-station-assets {n}'   # VY ground layers (vy54/vy56) are per model, not per tile
        hits = Counter(layer_of(f) for f, x0, z0, x1, z1 in cells[int(x // 100), int(z // 100)]
                       if min(x0, x1) <= x <= max(x0, x1) and min(z0, z1) <= z <= max(z0, z1))
        if abs(x) < 1 and abs(z) < 1:               # SceneObject rows with local coordinates
            snap, cy, d = 'local coords', '', ''
        else:
            cy, snap = XU_ground.snap(x, z, y)
            if snap != 'collider':                  # nearest walkable surface 100 m below .. 10 m above
                walk = [h for h, ny in XU_ground.surfaces(x, z, y - 100, y + 10) if ny >= 0.7]
                if walk:
                    cy, snap = min(walk, key=lambda h: abs(h - y)), 'collider (off band)'
            ok = snap.startswith('collider')
            d = f'{y - cy:.1f}' if ok else ''
            cy = f'{cy:.2f}' if ok else ''
        scen = r[col['scenario']]
        rows.append(r + [tile, snap, cy, d, ' '.join(f'{k}:{v}' for k, v in sorted(hits.items())),
                         terrain[tile], flags.get(scen, '')])
        if r[col['role']] in ('titan_phase1', 'titan_phase2', 'arven_talk', 'event_trigger') and snap != 'local coords':
            summary[r[col['sv_titan']]].append(f"{r[col['role']]}@{tile} {snap} d={d or '-'}")
    TSV.write_text('\n'.join(['\t'.join(head + NEW)] + ['\t'.join(r) for r in rows]) + '\n', encoding='utf-8')
    for k, v in summary.items():
        print(k, '|', '; '.join(v))
    print('terrain', terrain)


if __name__ == '__main__':
    main()
