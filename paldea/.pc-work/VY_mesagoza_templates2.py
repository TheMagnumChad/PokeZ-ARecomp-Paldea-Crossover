"""VY: vy71-mesagoza-templates, open-world variant (VY_mesagoza_templates.py's p1_msc1 compose is blocked: re-reading the
7.4 MB staged area scene trips the readers' decode limit (tools.trinity_resource_metadata decoded_byte_limit) that W4
itself never hits because it only writes that scene). These roadside Centers stand outside the city, on the seamless
p1_wrlv side (area01_02 at the south approach, tile 04_02; area02_01/02 at 05_03/04_03), so they are restored there:
one part scene built by W4_area_scene.build (part=True, terrain off) from the c01_both_01 place scenes reduced to the 7
wanted templates (promoted, visual only, no collision), linked as a SubScene at the root of tile 04_02's always-loaded
bk block scene (world-space roots; a 500 m tile's bk is loaded everywhere). p1_msc1 (city stage) not touched.
Usage: VY_mesagoza_templates2.py --check | --build OUT
"""
import hashlib, json, os, sys
from pathlib import Path
os.environ.setdefault('W4_SRT_VERSION', '2'); os.environ.setdefault('W4_ANIM_COMPANIONS', '1'); os.environ.setdefault('W4_PLACE_COL', 'none')
import VY_mesagoza_templates as M

STEM, TILE = 'p1_vwrc01t', '0402'


def build(write_to=None):
    import W4_city, W4_area_scene as A, W4V_layers as L, W4_scene_write as W, VY_stream_variants as SV
    import VY_templates as T, VY_templates_build as TB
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
                if o['type'] == 'trinity_ObjectTemplate' and M.wanted(T.S6.name(o), T.models(o)) and T.embedded(o):
                    v = T.visual(dict(o, type='trinity_SceneObject', payload=T.embedded(o), id=W.object_id('vy71', p, i)))
                    if v:
                        roots.append(TB.no_collision(v)); kept.append(T.S6.name(o))
            s['objects'] = roots; got[p] = (pack, W.write(s), why)
        return got
    W4_city.w.resolve = resolve
    paths_with = [p for p in paths if 'clod' not in p]
    built = A.build(['04_02'], area='p1_c01t', scenes=tuple(paths_with), part=True, sky=False, terrain=False)
    logical, numbered, literal = L.part_names('p1_wrld', STEM)
    out = {logical: built['scene'], numbered: built['scene'], **built['render_files']}
    s = SV._read(SV.BK.format(b=TILE, s='{s}'))
    s['objects'] = [*s['objects'], W.subscene(literal)]; s['deps'] = [*s['deps'], literal]
    bk = W.write(s); assert W.parse(bk) == s
    out.update({SV.BK.format(b=TILE, s=x): bk for x in ('', '_0')})
    rep = {'kept_templates': kept, 'place_roots': built['place_roots'], 'files': len(out), 'mb': round(sum(map(len, out.values())) / 2 ** 20, 1)}
    if write_to:
        root = Path(write_to); rows = {}
        for rel, body in out.items():
            d = root / 'romfs' / rel; d.parent.mkdir(parents=True, exist_ok=True); d.write_bytes(body)
            rows[rel] = {'sha256': hashlib.sha256(body).hexdigest(), 'bytes': len(body)}
        (root / f'{root.name}.json').write_text(json.dumps({'src': 'VY_mesagoza_templates2.py', 'report': rep, 'files': rows}, indent=1))
    return rep


if __name__ == '__main__':
    if sys.argv[1] == '--check':
        print(build())
    else:
        o = Path(sys.argv[2])
        print('done already' if (o / f'{o.name}.json').exists() else build(o))
