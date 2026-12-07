"""W4D probe (Claude child, 2026-11-30): read-only census of the DLC donor scenes behind the W4V visual review.

  --roots <area> <part> [regex]   every root of the part's donor scenes: models, colliders, SRT chain, material
                                  shaders; rock/cliff roots get model vs collider world AABBs (in memory)
  --helpers <area> <part>         roots whose materials are SV helper volumes (covermesh / fade_inside / Unlit /
                                  BGTransparent) with their names and sizes
  --water <area>                  water roots in the far part donors and the collider surface names

No game, no lock, no compiler, no writes outside the printed JSON (stdout). RAM: one part at a time.
"""
from functools import lru_cache
import json
import os
import posixpath
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

ROCK = re.compile(r'rock|cliff|iwa|gake|stone|wall', re.I)


def scenes_of(area, part):
    import W4D_dlc_world as D
    D.configure(area)
    p = D.parts(area)
    if part in p['tiles']:
        return p['tiles'][part]
    if part == D.REGIONS[area]['far']:
        return p['far']
    return p['places'][part]


def walk(obj, chain, out, root_index, scene):
    from W4V_probe import strings
    from W4V_water import so_srt
    if obj['type'] == 'trinity_SceneObject':
        chain = [so_srt(obj['payload'])] + chain
        name = max((s for s in strings(obj['payload']) if not s.startswith('trinity')), key=len, default='')
    else:
        name = None
    rec = out.setdefault(root_index, {'scene': scene, 'names': [], 'models': [], 'colliders': [], 'types': set(),
                                       'chains': {}})
    rec['types'].add(obj['type'])
    if name:
        rec['names'].append(name)
    for c in obj['children']:
        if c['type'] == 'trinity_ModelComponent':
            for s in strings(c['payload']):
                if s.endswith('.trmdl'):
                    rec['models'].append(s)
                    rec['chains'][s] = chain
        elif c['type'] == 'trinity_CollisionComponent':
            for s in strings(c['payload']):
                if s.endswith('.trcol'):
                    rec['colliders'].append(s)
                    rec['chains'][s] = chain
        walk(c, chain, out, root_index, scene)


def roots(area, part):
    import W4_scene_write as sw
    import W4_area_import as w
    paths = scenes_of(area, part)
    got = w.resolve(list(paths), limit=512 << 20)
    out = {}
    for path in paths:
        data = got[path][1]
        for i, o in enumerate(sw.parse(data)['objects']):
            walk(o, [], out, (path.rsplit('/', 1)[-1], i), path)
    return out


@lru_cache(None)
def model_info(model):
    """(local AABB lo, hi, [(material, shader)])"""
    import numpy as np
    from W4V_water import mesh, pos_col
    m = mesh(model)
    pts = np.concatenate([s['attrs'][:, pos_col(s):pos_col(s) + 3] for s in m['shapes']])
    shaders = [(r['Name'], r['Shader'][0]['Name']) for r in m['materials']]
    return pts.min(0).tolist(), pts.max(0).tolist(), shaders


@lru_cache(None)
def col_local(col):
    import W4_area_import as w
    from W4_collider_convert import legacy_triangles
    body = w.resolve([col])[col][1]
    from W4V_probe import strings
    attrs = sorted({s for s in strings(body) if s.startswith('attr_')})
    try:
        tris, rep = legacy_triangles(body)
    except Exception as e:  # noqa: BLE001
        return None, None, attrs, str(e)[:80]
    pts = [p for t in tris for p in t]
    if not pts:
        return None, None, attrs, 'empty'
    lo = [min(p[i] for p in pts) for i in range(3)]
    hi = [max(p[i] for p in pts) for i in range(3)]
    return lo, hi, attrs, len(tris)


def world_box(lo, hi, chain):
    from W4_collider_convert import chain_matrix, apply
    m = chain_matrix(chain or [((1, 1, 1), (0, 0, 0), (0, 0, 0))])
    c = [apply(m, (x, y, z)) for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]
    return [round(min(p[i] for p in c), 1) for i in range(3)], [round(max(p[i] for p in c), 1) for i in range(3)]


def ground_y(area, x, z):
    import W4D_dlc_world as D
    try:
        return D.sample(area, x, z)['y']
    except Exception:  # noqa: BLE001
        return None


def cmd_roots(area, part, rx=None):
    rx = re.compile(rx, re.I) if rx else ROCK
    out = []
    summary = {'roots': 0, 'rock_roots': 0, 'rock_with_collider': 0, 'rock_without_collider': 0}
    for key, r in roots(area, part).items():
        summary['roots'] += 1
        text = ' '.join(r['models'] + r['names'])
        if not rx.search(text):
            continue
        summary['rock_roots'] += 1
        summary['rock_with_collider' if r['colliders'] else 'rock_without_collider'] += 1
        row = {'root': f'{key[0]}#{key[1]}', 'names': r['names'][:3], 'types': sorted(r['types']),
               'models': [posixpath.basename(m) for m in r['models']], 'colliders': [posixpath.basename(c) for c in r['colliders']]}
        try:
            m = r['models'][0]
            lo, hi, shaders = model_info(m)
            row['shaders'] = sorted({s for _, s in shaders})
            wlo, whi = world_box(lo, hi, r['chains'][m])
            row['model_world'] = [wlo, whi]
            row['rot'] = [[round(v, 3) for v in s[1]] for s in r['chains'][m]]
            row['scale'] = [[round(v, 3) for v in s[0]] for s in r['chains'][m]]
            g = ground_y(area, (wlo[0] + whi[0]) / 2, (wlo[2] + whi[2]) / 2)
            row['ground_y_centre'] = g
        except Exception as e:  # noqa: BLE001
            row['model_error'] = str(e)[:120]
        for c in r['colliders'][:2]:
            clo, chi, attrs, n = col_local(c)
            row.setdefault('col', []).append({'file': posixpath.basename(c), 'attrs': attrs, 'tris': n,
                                              'world': world_box(clo, chi, r['chains'][c]) if clo else None})
        out.append(row)
    print(json.dumps({'summary': summary, 'rows': out}, indent=0))


def cmd_helpers(area, part):
    out = []
    for key, r in roots(area, part).items():
        for m in r['models']:
            try:
                lo, hi, shaders = model_info(m)
            except Exception as e:  # noqa: BLE001
                out.append({'root': f'{key[0]}#{key[1]}', 'model': m, 'error': str(e)[:100]})
                continue
            hit = [s for s in shaders if re.search(r'cover|fade|inside|dummy|col|mask|occl', s[0], re.I)
                   or s[1] in ('Unlit', 'BGTransparent')]
            if hit:
                wlo, whi = world_box(lo, hi, r['chains'][m])
                out.append({'root': f'{key[0]}#{key[1]}', 'names': r['names'][:2], 'model': m, 'materials': shaders,
                            'world': [wlo, whi], 'size': [round(b - a, 1) for a, b in zip(wlo, whi)]})
    print(json.dumps(out, indent=0))


def cmd_water(area):
    import W4D_dlc_world as D
    far = D.REGIONS[area]['far']
    out = []
    for key, r in roots(area, far).items():
        text = ' '.join(r['models'] + r['names'] + r['colliders'])
        if re.search(r'water|sea|mizu|pool|river|lake', text, re.I):
            out.append({'root': f'{key[0]}#{key[1]}', 'names': r['names'][:3], 'models': r['models'],
                        'colliders': [(c, col_local(c)[2]) for c in r['colliders']]})
    print(json.dumps(out, indent=0))


if __name__ == '__main__':
    import violet_scene_compose as vc
    import tools.trinity_resource_metadata as trm
    vc.OBJECT_LIMIT, vc.NODE_LIMIT = 1 << 18, 1 << 21
    trm.MAX_OBJECTS = 1 << 18
    a = sys.argv[1:]
    if a[:1] == ['--roots']:
        cmd_roots(a[1], a[2], a[3] if len(a) > 3 else None)
    elif a[:1] == ['--helpers']:
        cmd_helpers(a[1], a[2])
    elif a[:1] == ['--water']:
        cmd_water(a[1])
    else:
        raise SystemExit(__doc__)
