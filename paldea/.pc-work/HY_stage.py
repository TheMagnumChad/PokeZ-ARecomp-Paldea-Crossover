"""HY data side: SV's Cortondo olive course pieces as Z-A world objects with collision (one W4 part).

Input: HY_course.py's flat placement scene (private D:/.../claude/HY/r1/course_flat_0.trscn: 90 world-posed roots,
the SV Model + trcol Collision components verbatim). It is served to the W4 part builder (W4_area_scene.build,
part=True, the W4Town route: SV models converted by the W4 render path, SV colliders re-encoded as Z-A collision
blocks with W4C's encoder) under a private SV-style path, exactly as W4Town serves its transformed town scenes.

  HY_stage.py --dry       build in memory, FO_refcheck the result against stock Z-A (no writes)
  HY_stage.py --stage     build and write the part under HY/r1/stage/romfs + manifest.json (private D:)
  HY_stage.py --check     the staged files against manifest.json + FO_refcheck (must be 0 missing)
Mounting (lead): the part scene is world/ik_scene/field/unity_output/p1_nhyc_/p1_nhyc_0.trscn; it needs a block link
in p1_wrld (W4Town block_scene form, area box over the invisible-wall volume) - listed in manifest.json 'mount'.
No game launch, no lock, no compiler. Game data stays on private D:.
"""
from collections import Counter
from hashlib import sha256
import json
import os
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True
os.environ['W4_PLACE_COL'] = 'za'
os.environ['W4_ANIM_COMPANIONS'] = '1'
os.environ.setdefault('W4_SRT_VERSION', '2')

HY = Path('D:/Games/Paldea/pc-agent-20261114/private/claude/HY/r1')
STAGE = HY / 'stage'
SERVED = 'world/scene/parts/field/streaming_event/world_gym_mushi/hy_course_flat_/hy_course_flat_0.trscn'
AREA = 'p1nhyc'          # + band key -> 7 chars (W4 envelope width): p1nhycs
STEM = 'p1_nhycs'
TILE = '02_03'


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def sha(b):
    return sha256(b).hexdigest()


def flat():
    course = json.loads((HY / 'course.json').read_text())
    data = (HY / 'course_flat_0.trscn').read_bytes()
    require(sha(data) == course['flat_scene']['sha256'], 'flat scene is not the sealed HY one (HY_course --check)')
    return data, course


def render_only(data):
    """The flat scene without its SV trcol components: collision comes from the Z-A blocks encoded above, so the
    part scene keeps no reference to SV collider paths (FO_refcheck 0 missing)."""
    import W4_scene_write as W
    scene = W.parse(data)
    for o in scene['objects']:
        o['children'] = [c for c in o['children'] if c['type'] != 'trinity_CollisionComponent']
    out = W.write(scene)
    require(W.parse(out) == scene, 'render scene round trip')
    return out


def build():
    import numpy as np
    import W4C_ground_models as C
    import W4Town_towns as T
    import W4V_layers as L
    import W4_area_scene as S
    import W4_city
    import W4_collider_convert as CC
    from W4_collider_convert import Encoder
    data, course = flat()
    _, tris = T.collision(data)                          # world triangles of every trcol (W4C SRT v2)
    require(len(tris) > 0, 'no course collision')
    payloads, erep = C.encode_world(Encoder(), np.asarray(tris))
    T.patch_resolve({SERVED: render_only(data)})
    require(W4_city.MODE_COL == 'za', 'W4_PLACE_COL=za must be set before W4_city is imported')
    report = {'components': 0, 'mode': 'hy', 'blocks': len(payloads)}
    original_convert, original_donors = CC.convert_place, W4_city.scene_donors
    CC.convert_place = lambda refs, encoder=None, swap=False: (list(payloads), report)

    def donors(paths, budget, with_collision=False):
        blocks, files, stats, refs = original_donors(paths, budget, True)
        return blocks, files, stats, refs + [('hy', [])]
    W4_city.scene_donors = donors
    try:
        built = S.build([TILE], area=AREA + 's', part=True, sky=False, terrain=False, scenes=(SERVED,))
    finally:
        CC.convert_place, W4_city.scene_donors = original_convert, original_donors
    files = {}
    logical, numbered, literal = L.part_names('p1_wrld', STEM)
    files[logical] = files[numbered] = built['scene']
    for cp, body, _ in built['colliders']:
        files[cp] = body
    files.update(built['render_files'])
    stats = dict(triangles=int(len(tris)), encode=erep, blocks=len(payloads), colliders=len(built['colliders']),
                 render_files=len(built['render_files']), place_roots=built['place_roots'], literal=literal,
                 by_suffix=dict(Counter(Path(p).suffix for p in files)),
                 mib=round(sum(map(len, files.values())) / 2 ** 20, 2))
    stats['anim_readback'] = T.anim_readback(files)
    box = course['invisible_box']
    stats['mount'] = dict(part_scene=logical, block_literal=literal, area_centre_xz=[box['centre'][0], box['centre'][2]],
                          area_half_xz=[max(box['half']) + 5.0] * 2, band='s',
                          note='block in p1_wrld via W4Town.block_scene(stock, "hyc", "s", box, literal) form')
    return files, stats


BASELINE = 'fk-poco'      # a loaded W4 run: its scene-string misses (W4 donor template strings) are benign


def verdict(res):
    """0 strict (model chain) misses and 0 scene misses beyond the loaded baseline (FO_refcheck --baseline rule)."""
    from FO_refcheck import apply_baseline, load_baseline
    res = apply_baseline(res, load_baseline(BASELINE))
    out = {k: res.get(k) for k in ('scanned', 'references', 'missing_refs', 'strict_missing',
                                    'baseline_new_scene_refs')}
    require(res['strict_missing'] == 0 and res['baseline_new_scene_refs'] == 0, f'FO_refcheck: {out}')
    return out


def refcheck_mem(files):
    """FO_refcheck.check on in-memory files (written to a scratch copy under HY/r1/dry)."""
    from FO_refcheck import check, default_stock
    tmp = HY / 'dry'
    paths = {}
    for k, v in files.items():
        p = tmp / k
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(v)
        paths[k] = p
    res = check(paths, default_stock())
    return {k: res[k] for k in ('layer_files', 'scanned', 'references', 'missing_refs', 'strict_missing', 'by_kind')} | \
        {'rows': res['rows'][:8]}


def stage():
    files, stats = build()
    root = STAGE / 'romfs'
    rows = []
    for k, v in sorted(files.items()):
        p = root / k
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(v)
        rows.append({'path': k, 'bytes': len(v), 'sha256': sha(v)})
    from FO_refcheck import check as refcheck, default_stock
    res = refcheck({k: root / k for k in files}, default_stock())
    stats['refcheck'] = verdict(res)
    (STAGE / 'manifest.json').write_text(json.dumps({'files': rows, 'stats': stats}, indent=1, default=str))
    return stats


def check_stage():
    m = json.loads((STAGE / 'manifest.json').read_text())
    for r in m['files']:
        require(sha((STAGE / 'romfs' / r['path']).read_bytes()) == r['sha256'], f'{r["path"]} changed')
    from FO_refcheck import check as refcheck, default_stock
    res = refcheck({r['path']: STAGE / 'romfs' / r['path'] for r in m['files']}, default_stock())
    return {'files': len(m['files']), 'refcheck': verdict(res), 'check': 'ok'}


if __name__ == '__main__':
    a = sys.argv[1:]
    if a == ['--dry']:
        files, stats = build()
        stats['refcheck'] = refcheck_mem(files)
        print(json.dumps({k: v for k, v in stats.items() if k != 'anim_readback'}, indent=1, default=str))
    elif a == ['--stage']:
        print(json.dumps({k: v for k, v in stage().items() if k != 'anim_readback'}, indent=1, default=str))
    elif a == ['--check']:
        print(json.dumps(check_stage()))
    else:
        raise SystemExit(__doc__)
