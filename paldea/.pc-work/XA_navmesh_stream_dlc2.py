"""XA: per-section streaming navmesh for Kitakami / Blueberry WITH block linking (static).

Same files as XA_navmesh_stream_all.py tiles (one trnm per SV section, SV streaming sets, uid = SV ordinal,
userData = ordinal + 1, renamed resident), plus the link: the DLC maps are staged by W4D as p1_dlc1 / p1_dlc2 (the
sealed bases of p1_dk1b / p1_db2b, w4-staging) with streamed blocks
world/ik_scene/field/area/p1_dlcN/sub_scene/p1_bk<N><i><jj>_ (ConditionalStreamingGroup centred at
(250 + 500 i, -250 - 500 j), i, j = 0..3, the DLC map's own frame, which is SV's DLC navmesh frame). Each section's
resident goes into the block holding its centre as a 'Streaming' SubScene; blocks are written as base + links.
Sections whose centre falls outside the 4 x 4 block grid go to the nearest block (listed as 'clamped').
  XA_navmesh_stream_dlc.py --area p1_dk1b|p1_db2b [--out DIR]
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

PRIV = Path(__import__('os').environ.get('W21_PRIVATE_ROOT', 'D:/Games/Paldea/pc-agent-20261114/private'))  # r19 twin: follows the install
DLC = {'p1_dk1b': ('p1_dlc1', '1'), 'p1_db2b': ('p1_dlc2', '2')}


def main(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument('--area', required=True, choices=sorted(DLC))
    ap.add_argument('--out')
    a = ap.parse_args(argv)
    import W4_scene_write as sw
    stage, prefix = DLC[a.area]
    base = PRIV / f'claude2/w4-staging/{stage}/overlay/mods/violet-station-assets/romfs'
    out = Path(a.out or PRIV / f'xa-nav-tiles-{a.area}-02')
    if out.exists():
        raise SystemExit(f'{out} exists')
    sv_tg, navs = A.sv_open(a.area)
    uids = A.nonempty(sv_tg, navs)
    allu = set(range(len(navs)))
    rows, blocks, report, unlinked = {}, {}, [], []

    def put(rel, body):
        p = out / 'romfs' / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(body)
        rows[rel] = {'sha256': hashlib.sha256(body).hexdigest(), 'bytes': len(body)}
    sub = f'world/ik_scene/field/area/{stage}/sub_scene'
    for u in uids:
        name = f'{a.area}_xs_{u:03d}'.ljust(17, '_')[:17]
        trnm, nsets = A.encode(sv_tg, navs, [u], {x: x for x in allu}, allu)
        put(f'field/navmesh/navmesh/{name}_navmesh.trnm', trnm)
        res = U.rename(U.za_member(U.ZA_SCENES['resident']), name)
        for n in ('', '_0'):
            put(f'{sub}/{name}_resident_/{name}_resident{n}.trscn', res)
        r = sv_tg.decode_item(navs[u], depth=3)[0]
        cx = (r['aabb']['min'][0] + r['aabb']['max'][0]) / 2
        cz = (r['aabb']['min'][2] + r['aabb']['max'][2]) / 2
        i, j = int(cx // 500), int(-cz // 500)
        if not (0 <= i <= 3 and 0 <= j <= 3):            # edge section outside W4D's 4 x 4 grid: nearest block
            unlinked.append(u)
            i, j = min(max(i, 0), 3), min(max(j, 0), 3)
        block = f'p1_bk{prefix}{i}{j:02d}'
        blocks.setdefault(block, []).append(f'../{name}_resident_/{name}_resident.trscn')
        report.append({'uid': u, 'name': name, 'block': block, 'sets': nsets, 'bytes': len(trnm)})
    for block, links in sorted(blocks.items()):
        for n in ('', '_0'):
            rel = f'{sub}/{block}_/{block}{n}.trscn'
            s = sw.parse((base / rel).read_bytes())
            grp = next(o for o in s['objects'] if o['type'] == 'trinity_ConditionalStreamingGroup')
            for lit in links:
                grp['children'].append(sw.subscene(lit, 'Streaming'))
                s['deps'].append(lit)
            body = sw.write(s)
            assert sw.parse(body) == s
            put(rel, body)
    (out / 'xa-overlay.json').write_text(json.dumps({'src': 'XA_navmesh_stream_dlc', 'area': a.area, 'base_stage': stage,
                                                     'files': rows, 'sections': report, 'clamped_sections': unlinked},
                                                    indent=1), encoding='utf-8')
    # check: every trnm reads back with its streaming sets, every block names each of its residents
    bad = 0
    for s in report:
        blob = (out / 'romfs' / f'field/navmesh/navmesh/{s["name"]}_navmesh.trnm').read_bytes()
        bad += bool(U.check_mesh_blob(blob)[1])
    for block, links in blocks.items():
        deps = sw.parse((out / 'romfs' / f'{sub}/{block}_/{block}.trscn').read_bytes())['deps']
        bad += any(l not in deps for l in links)
    print(json.dumps({'stage': str(out), 'sections': len(uids), 'blocks_linked': len(blocks), 'clamped': unlinked,
                      'files': len(rows), 'errors': bad}))
    return 1 if bad else 0


if __name__ == '__main__':
    raise SystemExit(main(sys.argv[1:]))
