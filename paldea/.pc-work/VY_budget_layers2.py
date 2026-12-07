"""VY: budget layers, revised after XP's host-perf numbers (instancer culling cost follows SET SIZE; shadow pass ~1,500
draws). Replaces vy47-grass-cluster (withdrawn: 2x2 clusters made sets 4x larger) and rebuilds vy46-budget.

  vy47-grass-dist   main-grass materials only: LeafScaleDistanceOffset 80 -> 40 (SV draws its grass to 30-41 units).
                    Sets stay per 62.5 m cell (W4V), as stock-sized as density allows (count = XP).
                    Grass/flowers already have CastShadow 0 (= stock t1_pl Standard rows); nothing to turn off there.
  vy50-shadow-proxy Stock Z-A casts shadows through a dedicated 'Shadow'-shader material (t1_pl003/012, t1_g02_1, t1_g21_1:
                    visible rows CastShadow 0, the Shadow row 1). SV models carry the same Shadow rows, but some visible
                    rows ALSO cast (e.g. ground_un_rock01_red: Standard 1 + Shadow 1 = drawn twice into the shadow map).
                    Rule: in every terrain_model material file that has a Shadow row, other rows CastShadow 1 -> 0.
  vy46-budget       vy47-grass-dist + vy48-mesagoza-once + vy49-ground-parts + vy50-shadow-proxy (hard links).
Usage: VY_budget_layers2.py build OUT_PARENT | counts
"""
import hashlib, json, os, sys
from pathlib import Path

import W4_ground_blend as G
from VY_budget_layers import S, P, write, grass_materials

ROOTS = [S, P / 'vy42-ground-refs/romfs']


def cast(m):
    return next((p.get('Value', 0) for p in m.get('IntParams', []) if p['Name'] == 'CastShadow'), 0)


def shadow_proxy():
    out, rep = {}, {}
    for root in ROOTS:
        for f in (root / 'field_graphic/terrain_model').glob('*/*.trmtr'):
            rel = f.relative_to(root).as_posix()
            if rel in out:
                continue
            t = G.fb_read(f.read_bytes(), 'trmtr')
            ms = t['Materials']
            if not any(m['Shader'] and m['Shader'][0]['Name'] == 'Shadow' for m in ms):
                continue
            n = 0
            for m in ms:
                if m['Shader'] and m['Shader'][0]['Name'] != 'Shadow' and cast(m) == 1:
                    for p in m['IntParams']:
                        if p['Name'] == 'CastShadow':
                            p['Value'] = 0; n += 1
            if n:
                out[rel] = G.fb_write(t, 'trmtr'); rep[rel.split('/')[-1]] = n
    return out, rep


def shadow_draws(changed):
    """Shadow-pass draw estimate for the court tiles from VY_draw_budget's json: per model, mesh parts whose material
    casts x (instancers + placements); before / after vy50."""
    bud = json.loads(Path('D:/Games/Paldea/temp/vy-draw-budget.json').read_text())
    before = after = 0
    rows = []
    for name, v in bud.items():
        mdl = None
        for root in ROOTS:
            hits = list((root / 'field_graphic').rglob(name)) if False else []
        # model folder = name without extension for terrain_model; wg for grass
        stem = name[:-6]
        cand = [r / 'field_graphic/terrain_model' / stem / name for r in ROOTS] + \
               [r / 'field_graphic/terrain_model' / stem.rsplit('_', 1)[0] / name for r in ROOTS] + \
               [r / 'field_graphic/wg' / stem / name for r in ROOTS]
        mdl = next((c for c in cand if c.exists()), None)
        if mdl is None:
            continue
        d = G.fb_read(mdl.read_bytes(), 'trmdl')
        mtr = mdl.parent / d['Materials'][0]
        if not mtr.exists():
            continue
        t = G.fb_read(mtr.read_bytes(), 'trmtr')
        cmap = {m['Name']: cast(m) for m in t['Materials']}
        rel = mtr.relative_to(next(r for r in ROOTS if str(mtr).startswith(str(r)))).as_posix()
        cmap_after = dict(cmap)
        if rel in changed:
            t2 = G.fb_read(changed[rel], 'trmtr'); cmap_after = {m['Name']: cast(m) for m in t2['Materials']}
        msh = G.fb_read((mdl.parent / d['Meshes'][0]['PathName']).read_bytes(), 'trmsh')
        mats = [p['MaterialName'] for x in msh['Meshes'] for p in x['meshParts']]
        n = v['instancers'] + v['placements']
        b = sum(cmap.get(m, 0) for m in mats) * n; a = sum(cmap_after.get(m, 0) for m in mats) * n
        before += b; after += a
        if b: rows.append((b, a, name))
    return before, after, sorted(rows, reverse=True)[:8]


if __name__ == '__main__':
    gm = grass_materials()
    sp, srep = shadow_proxy()
    b, a, top = shadow_draws(sp)
    print('vy47-grass-dist materials', len(gm), '| vy50 files', len(sp), 'rows', sum(srep.values()))
    print('court tiles shadow-pass draws (static, all placements resident) before', b, 'after', a)
    for r in top:
        print('  ', r)
    if sys.argv[1:2] != ['build']:
        sys.exit()
    out = Path(sys.argv[2])
    write(out / 'vy47-grass-dist', gm)
    write(out / 'vy50-shadow-proxy', sp)
    comb = {}
    for name in ('vy47-grass-dist', 'vy48-mesagoza-once', 'vy49-ground-parts', 'vy50-shadow-proxy'):
        for rel in json.loads((out / name / f'{name}.json').read_text())['files']:
            assert rel not in comb, (name, rel)
            comb[rel] = out / name / 'romfs' / rel
    r = write(out / 'vy46-budget', {}, comb)
    print('vy46-budget', len(r), 'files', sum(x['bytes'] for x in r.values()) // 2 ** 20, 'MB')
