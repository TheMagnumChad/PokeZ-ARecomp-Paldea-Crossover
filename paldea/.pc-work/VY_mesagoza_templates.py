"""VY: vy71-mesagoza-templates. Mesagoza's area stage p1_msc1 (W4_area_scene, places c01_both_01) lost 20 SV template
placements through W4_city's static-root filter. This job restores the visual of 7: the 3 roadside Pokemon Centers
(objects_un_pokemoncenter01 + pokecen01_machine01/02: area01_02 (2417.8, 99.1, -1384.5), area02_02 (2326.6, 128.1,
-1711.4), area02_01 (2620.3, 119.2, -1679.5)) and the 4 gimmicks' models (Academy door etc.); the 13 combined-LOD roots
stay with the clod layer. W4 is not edited: W4_city's resolver is wrapped so the c01_both_01 place scenes it reads hold
ONLY those templates, promoted to SceneObjects (VY_templates rule), collision removed (XU), scripts/talk/doors not
expanded; W4_city.scene_donors gives the donor blocks + file closure, and violet_scene_compose.compose_scene_batch
appends them to the staged p1_msc1 scene (the same composer W4 used). The stage itself is only read.
Stacking: vy48 touches the open-world ground scenes p1_g*, not p1_msc1 (no overlap). HC's Center staff: nurse at each
template origin (0.0 m), clerk 2.0-2.1 m beside it, both from SV's own NPC rows (DY city-02), i.e. where SV stands them
at the same building: no offset needed (inference: SV's actors and model already coexist there).
Usage: VY_mesagoza_templates.py --check | --build OUT   (resumable: --build skips if OUT/<name>.json exists)
"""
import hashlib, json, os, sys
from pathlib import Path

os.environ.setdefault('W4_SRT_VERSION', '2')
os.environ.setdefault('W4_ANIM_COMPANIONS', '1')
STAGE = Path('D:/Games/Paldea/pc-agent-20261114/private/claude2/w4-staging/p1_msc1/overlay')
AREA = 'world/ik_scene/field/area/p1_msc1_/p1_msc1.trscn'
WANT = ('objects_un_pokemoncenter01_area01_02', 'objects_un_pokemoncenter01_area02_02', 'objects_un_pokemoncenter01_area02_01')
GIMMICK_MODEL = ('door01', 'gate01')        # the 4 gimmicks are door/gate templates (visual only)


def wanted(name, models):
    return name in WANT or any(g in m for m in models for g in GIMMICK_MODEL)


def build(write_to=None):
    import W4_city
    import W4_scene_write as W
    import VY_templates as T
    import VY_templates_build as TB
    from probe_world_resources import _Budget
    import violet_scene_compose as VC
    VC.MAX_BYTES = 64 << 20; VC.OBJECT_LIMIT, VC.NODE_LIMIT = 1 << 16, 1 << 20   # as W4_streaming_tree (msc1 is 7.4 MB)
    compose_scene_batch = VC.compose_scene_batch
    from sv_source import fixture_or_selected
    from W4_violet_streaming_census import find_scenes
    src = fixture_or_selected(); known, _ = find_scenes(src, ['c01'])
    paths = [W4_city.scene_path(n) for n in W4_city.place_scene_names('c01_both_01', known)]
    real = W4_city.w.resolve; kept = []

    def resolve(ps, **kw):
        got = real(ps, **kw)
        for p in ps:
            pack, data, why = got[p]
            if data is None or p not in paths:
                continue
            s = W.parse(bytes(data)); roots = []
            for i, o in enumerate(s['objects']):
                if o['type'] != 'trinity_ObjectTemplate':
                    continue
                name = T.S6.name(o); ms = T.models(o)
                emb = T.embedded(o)
                if emb is None or not wanted(name, ms):
                    continue
                v = T.visual(dict(o, type='trinity_SceneObject', payload=emb, id=W.object_id('vy71', p, i)))
                if v:
                    roots.append(TB.no_collision(v)); kept.append(name)
            s['objects'] = roots
            got[p] = (pack, W.write(s), why)
        return got
    W4_city.w.resolve = resolve
    blocks, files, stats = W4_city.scene_donors(paths, _Budget())
    man = json.loads((STAGE / 'overlay-manifest.json').read_text())
    row = next(r for r in man['files'] if r['logical_path'] == AREA)
    native = (STAGE / row['relative_file']).read_bytes()
    combined, _ = compose_scene_batch(native, tuple(blocks), budget=_Budget())
    out = {AREA: combined, AREA.replace('.trscn', '_0.trscn'): combined}
    out.update({p: bytes(b) for p, b in files.items()})
    rep = {'kept_templates': kept, 'donor_blocks': len(blocks), 'files': len(out),
           'mb': round(sum(map(len, out.values())) / 2 ** 20, 1), 'area_bytes': [len(native), len(combined)]}
    if write_to:
        root = Path(write_to); rows = {}
        for rel, body in out.items():
            d = root / 'romfs' / rel; d.parent.mkdir(parents=True, exist_ok=True); d.write_bytes(body)
            rows[rel] = {'sha256': hashlib.sha256(body).hexdigest(), 'bytes': len(body)}
        (root / f'{root.name}.json').write_text(json.dumps({'src': 'VY_mesagoza_templates.py', 'report': rep, 'files': rows}, indent=1))
    return rep


if __name__ == '__main__':
    if sys.argv[1] == '--check':
        print(build())
    else:
        o = Path(sys.argv[2])
        if (o / f'{o.name}.json').exists():
            print('done already'); sys.exit()
        print(build(o))
