"""VY: per-draw cost cuts on the content side (unmounted layers; counts printed).

  vy52-ground-shared  One material file per TILE: the 16 ground sub-meshes of a tile all name the same material rows
                      (p1_tl_AA_BB, identical bytes per name, checked) but each loads its own a_sch_studio01.trmtr. The
                      tile's first sub-mesh (k=0) gets the tile's superset (one row per layer pair); the other 15 trmdl
                      point at it ('../m<k0>/a_sch_studio01.trmtr'; texture paths are '../p1_tl/...' from the same depth).
                      Z-A's GroundVertexBlend3MT takes 2 layers of separate maps (no texture-array/atlas option), so one
                      row per pair is the floor. Built from vy49-ground-parts (merged parts).
  vy53-placeholder    Every placeholder texture binding (<= 4x4 px, or uniform <= 32x32) of a terrain_model material is
                      repointed at ONE canonical existing file per identical content (format + size + pixels; the
                      canonical file keeps its own unique internal name). Options are not changed (turning maps off
                      per material would ADD shader variants, not collapse them). Built on the effective bytes
                      (vy50-shadow-proxy > vy42-ground-refs > store) so it supersedes vy50 for the files it touches.
  vy51-far-ground     vy5 'split-res' + ground group box 600/640 -> GROUND_BOX: the 3x3 neighbours' full ground loads only
                      near their shared edge; beyond, the W4 CombineLOD tile (64x64, baked albedo) draws. Streamed setups.
Usage: VY_material_slim.py counts | build OUT_PARENT
"""
import hashlib, json, os, posixpath, sys
from collections import defaultdict
from pathlib import Path

import numpy as np

import W4_ground_blend as G
from VY_budget_layers import write

P = Path('D:/Games/Paldea/pc-agent-20261114/private')
S = Path('D:/Games/Paldea/shared-build/store/violet-station-assets@9e28c73ca8/romfs')
VY49 = P / 'vy49-ground-parts/romfs'
ROOTS = [P / 'vy50-shadow-proxy/romfs', P / 'vy42-ground-refs/romfs', S]       # effective precedence
GROUND_BOX = 350.0


def ground_shared():
    from W4_area_visible import folder
    tiles = sorted({p.parent.name for p in VY49.glob('field_graphic/p1/m*/a_sch_studio01.trmsh')})
    by_tile = defaultdict(list)
    import re
    for d in tiles:
        idx = int(d[1:], 16); by_tile[idx // 16].append(d)
    out, rep = {}, {}
    for t, dirs in by_tile.items():
        dirs.sort(key=lambda d: int(d[1:], 16))
        rows, inst = {}, 0
        for d in dirs:
            m = G.fb_read((VY49 / 'field_graphic/p1' / d / 'a_sch_studio01.trmtr').read_bytes(), 'trmtr')
            inst += len(m['Materials'])
            for r in m['Materials']:
                s = json.dumps(r, sort_keys=True)
                assert rows.setdefault(r['Name'], s) == s, (d, r['Name'])
        home = dirs[0]
        sup = G.fb_read((VY49 / 'field_graphic/p1' / home / 'a_sch_studio01.trmtr').read_bytes(), 'trmtr')
        sup['Materials'] = [json.loads(s) for s in rows.values()]
        out[f'field_graphic/p1/{home}/a_sch_studio01.trmtr'] = G.fb_write(sup, 'trmtr')
        for d in dirs[1:]:
            mdl = G.fb_read((VY49 / 'field_graphic/p1' / d / 'a_sch_studio01.trmdl').read_bytes(), 'trmdl')
            mdl['Materials'] = [f'../{home}/a_sch_studio01.trmtr']
            out[f'field_graphic/p1/{d}/a_sch_studio01.trmdl'] = G.fb_write(mdl, 'trmdl')
        tex = {x['File'] for s in rows.values() for x in json.loads(s)['Textures']}
        rep[f'{t // 10:02}_{t % 10:02}'] = {'material_rows_before': inst, 'after': len(rows), 'textures': len(tex),
                                            'material_files_before': len(dirs), 'after_files': 1}
    return out, rep


def effective(rel):
    for r in ROOTS:
        if (r / rel).exists():
            return r / rel
    return None


def placeholders(scope=None):
    import W10C_tex as T
    import W12_env
    W12_env.toolkit()
    import za_formats as zf
    mtrs = set()
    for r in ROOTS:
        mtrs |= {p.relative_to(r).as_posix() for p in (r / 'field_graphic/terrain_model').glob('*/*.trmtr')}
    if scope:
        mtrs = {m for m in mtrs if m.split('/')[2] in scope}
    canon, key_of, info = {}, {}, {}
    def tex_key(rel):
        if rel in key_of:
            return key_of[rel]
        p = effective(rel)
        k = None
        if p is not None:
            b = p.read_bytes(); t = zf.Bntx(b).textures[0]
            if t.width <= 32 and t.height <= 32:
                a = np.asarray(T.decode(b)[0])
                if (t.width <= 4 and t.height <= 4) or a.reshape(-1, a.shape[-1]).std(0).max() < 1.0:
                    k = (t.ftype, t.variant, t.width, t.height, hashlib.sha256(a.tobytes()).hexdigest())
        key_of[rel] = k
        return k
    out, before, after, binds, rebound = {}, set(), set(), 0, 0
    for rel in sorted(mtrs):
        src = effective(rel)
        t = G.fb_read(src.read_bytes(), 'trmtr')
        base = posixpath.dirname(rel); changed = False
        for m in t['Materials']:
            for x in m['Textures']:
                trel = posixpath.normpath(posixpath.join(base, x['File']))
                binds += 1; before.add(trel)
                k = tex_key(trel)
                if k is None:
                    after.add(trel); continue
                c = canon.setdefault(k, trel)
                after.add(c)
                if c != trel:
                    x['File'] = posixpath.relpath(c, base); changed = True; rebound += 1
        if changed:
            out[rel] = G.fb_write(t, 'trmtr')
    return out, {'material_files': len(mtrs), 'files_changed': len(out), 'bindings': binds, 'rebound': rebound,
                 'distinct_textures_before': len(before), 'after': len(after), 'placeholder_kinds': len(canon)}


def far_ground():
    import VY_stream_variants as V
    import W4_scene_write as W
    out = {}
    for b in V.BLOCKS:
        s = V._read(V.L.format(b=b, s='{s}'))
        s = V.split(s, b)
        g = s['objects'][0]
        if b in V.RES:
            s = V.res_l(s, b)
        else:
            g['children'][0] = V._box(g['children'][0], GROUND_BOX)
        body = W.write(s); assert W.parse(body) == s
        out.update({V.L.format(b=b, s=x): body for x in ('', '_0')})
    for b in V.RES:
        body = W.write(V.res_bk(V._read(V.BK.format(b=b, s='{s}')), b))
        out.update({V.BK.format(b=b, s=x): body for x in ('', '_0')})
    return out


if __name__ == '__main__':
    gs, grep = ground_shared()
    court = ['ground_un_area01_cave01', 'ground_un_region00_cliff51', 'ground_un_region00_cliff40', 'ground_un_region00_cliff22',
             'ground_un_region00_cliff44', 'ground_un_region00_com_cliff05', 'ground_un_region00_com_cliff02',
             'ground_un_rock01_red', 'ground_un_rock02_red', 'ground_un_rock03_red', 'ground_un_rock04_red', 'ground_un_rock05_red']
    _, cph = placeholders(set(court))
    ph, prep = placeholders()
    fg = far_ground()
    for t in ('04_01', '05_01', '04_02', '05_02'):
        print('ground', t, grep.get(t))
    tot = [sum(v[k] for v in grep.values()) for k in ('material_rows_before', 'after')]
    print('ground all tiles material rows', tot[0], '->', tot[1], '| material files', sum(v['material_files_before'] for v in grep.values()), '->', len(grep))
    print('placeholders court cliffs/cave/rocks', cph)
    print('placeholders all terrain_model', prep)
    print('far-ground files', len(fg), 'ground box', GROUND_BOX)
    if sys.argv[1:2] != ['build']:
        sys.exit()
    out = Path(sys.argv[2])
    for name, files in (('vy52-ground-shared', gs), ('vy53-placeholder', ph), ('vy51-far-ground', fg)):
        r = write(out / name, files); print(name, len(r), 'files', sum(x['bytes'] for x in r.values()) // 2 ** 20, 'MB')
