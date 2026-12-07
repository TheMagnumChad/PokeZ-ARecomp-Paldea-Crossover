"""XA: Area Zero navmeshes for an install: both SV files, one streamed trnm per map, resident + area-root links.

  ti_world/ter_navmesh_a_w23.trnm          (1 section)            -> area p1_az0b  (W4Z Area Zero field)
  ti_world_dlc_2/ter_navmesh_a_w23_d10.trnm (6 sections, 8 sets)   -> area p1_ed10  (KN room a_w23_d10)
Each goes to OUT/<area>/ with its own xa-overlay.json {area, root_links, files}; XA_root_compose3 --area <area>
adds the link to that area's root (p1_ed10's root is staged by kn-rooms; p1_az0b's root is composed by W4Z at
mount time, so its link is applied by the release composer from root_links).
  XA_nav_areazero.py --out DIR
"""
import argparse
import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True
import UI_navmesh as U  # noqa: E402
import XA_navmesh_stream_all as A  # noqa: E402

MAPS = (('p1_az0b', 'p1_az0b', 'p1_az0b_xanav_01'), ('p1_azd10', 'p1_ed10', 'p1_ed10_xanav_01'))


def main(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', required=True)
    a = ap.parse_args(argv)
    res_all = []
    for sv_area, area, name in MAPS:
        assert len(name) == 16 or len(name) == 17
        name = name.ljust(17, '_')
        out = Path(a.out) / area
        if out.exists():
            raise SystemExit(f'{out} exists')
        tg, navs = A.sv_open(sv_area)
        uids = A.nonempty(tg, navs)
        umap = {u: k for k, u in enumerate(uids)}
        trnm, nsets = A.encode(tg, navs, uids, umap, set(uids))
        bad, nerr = A.compare(trnm, tg, navs, uids, umap)
        rows = {}

        def put(rel, body):
            p = out / 'romfs' / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(body)
            rows[rel] = {'sha256': hashlib.sha256(body).hexdigest(), 'bytes': len(body)}
        put(f'field/navmesh/navmesh/{name}_navmesh.trnm', trnm)
        res = U.rename(U.za_member(U.ZA_SCENES['resident']), name)
        for n in ('', '_0'):
            put(f'world/ik_scene/field/area/{area}/sub_scene/{name}_resident_/{name}_resident{n}.trscn', res)
        links = [f'../{area}/sub_scene/{name}_resident_/{name}_resident.trscn']
        (out / 'xa-overlay.json').write_text(json.dumps({'src': 'XA_nav_areazero', 'area': area, 'sv': sv_area,
                                                         'root_links': links, 'files': rows}, indent=1), encoding='utf-8')
        res_all.append({'area': area, 'sections': len(uids), 'sets': nsets, 'bytes': len(trnm),
                        'mismatches': len(bad), 'validator_errors': nerr})
    print(json.dumps(res_all))
    return 0 if all(r['mismatches'] == 0 and r['validator_errors'] == 0 for r in res_all) else 1


if __name__ == '__main__':
    raise SystemExit(main(sys.argv[1:]))
