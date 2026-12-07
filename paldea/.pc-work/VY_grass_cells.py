"""VY: vy59-grass-cells = W4V grass for the court tiles rebuilt with W4V's own option W4V_GRASS_CELLS=16 (31.25 m cells),
everything else as the staged W4V grass (mat za, LOAD 40, DENSITY 1.0, same seeded instances). W4V is not edited: its
tile_build() runs in this process with the option set before import, using the staged models.json.
Streaming/culling: each cell is its own ConditionalStreamingGroup (cell box + LOAD 40): outside it the cell's scene is
unloaded (no set reaches the GPU culling pass); inside, every set is culled on the GPU. The .trins/instancer format has
no per-set draw distance; LOAD 40 already equals SV's own grass range (f10 30-41) and vy47 shrinks main grass by 40.
Same tufts, same density: only the grouping changes (sets ~4x smaller, ~1/2.5 the resident area).
The tiles' l-scenes (p1_l0401/0501) are built on vy5 'res' (the 85c2/90p stack): old 8x8 cell groups dropped
(VY_layer_drop 'q'), the 16x16 groups + deps appended. Usage: VY_grass_cells.py OUT_DIR | --check
"""
import os
os.environ['W4V_GRASS_CELLS'] = '16'
import hashlib, json, sys
from pathlib import Path

import numpy as np

import W4V_grass as V
import W4V_layers as L
import W4_scene_write as W
import VY_stream_variants as S
from VY_layer_drop import drop
from VY_budget_layers import write

TILES = ('04_01', '05_01')
RES = Path('D:/Games/Paldea/pc-agent-20261114/private/vy5-overlay')


def res_l(b):
    man = json.loads((RES / 'vy5-overlay.json').read_text())
    root = RES / 'res' / 'romfs' if (RES / 'res').exists() else RES / 'romfs'
    rel = S.L.format(b=b, s='_0')
    p = root / rel
    if not p.exists():
        p = next(RES.rglob(rel.split('/')[-1]))
    return p.read_bytes()


def build():
    assert V.CELLS == 16
    models = json.loads((L.layer_dir('p1_wrld', 'grass') / 'models.json').read_text())
    out, rep = {}, {}
    for tile in TILES:
        files, plan = V.tile_build('p1_wrld', tile, {m: v['model'] for m, v in models.items()})
        b = tile.replace('_', '')
        scene = W.parse(drop(res_l(b), 'q'))
        scene['objects'] += [L.obj_from_json(g) for g in plan['groups']]
        scene['deps'] = list(scene['deps']) + plan['literals']
        body = W.write(scene)
        assert W.parse(body) == scene
        files.update({S.L.format(b=b, s=x): body for x in ('', '_0')})
        out.update(files)
        sizes = [len(V.read_trins(v)[1]) for k, v in files.items() if k.endswith('.trins')]
        rep[tile] = {'instances': plan['stats']['instances'], 'cells': plan['stats']['cells'], 'sets': len(sizes),
                     'set_mean': round(float(np.mean(sizes))), 'set_max': int(max(sizes))}
    return out, rep


if __name__ == '__main__':
    f, rep = build()
    print(rep, len(f), 'files')
    if sys.argv[1:] not in ([], ['--check']):
        write(Path(sys.argv[1]), f); print(sys.argv[1])
