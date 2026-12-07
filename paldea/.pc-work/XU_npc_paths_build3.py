"""XU: Academy room walkers (xu-npc-paths-03): SV room traffic -> stock patrol walkers, checked on the room ground.

SV rooms with npc_traffic sheets: a_sch_entrance01 (Z-A area p1_acad, 3 paths) and a_sch_ground01 (p1_eh09, 3 paths),
read from <room>_traffic_daytime_0.trscn (night = a subset of day). Room-local frame, same as the KN room import.
Pattern = XU_npc_paths_build2 (stock template 16570 self re-arm + looping walk path_move cloned from 3434), new ids
from 32101 (clear of xu-npc-paths-02b's 31953..). Looks: SV's hall/grounds students are tr0630_00_01 / tr0680_00_01
(the npc_daytime scenes use exactly these appearances); donors are the candidate group's DT rows with those assets
(npc_pld_w6_asset_4125 / 4147), alternating.
Ground: room index from kn-03/<area> colliders (D:/Games/Paldea/temp/xu/col-index-<area>.json, XU_ground_regions
API); every 0.5 m walkable, nothing at body height, step <= 0.45 m.
Layer: per area a leaf world/ik_scene/field/area/<area>/sub_scene/xu_walkers_/xu_walkers(.trscn,_0) (spawners + path
points) and the four tables, each = the stack's effective copy (base sha recorded) + our rows. XU_acad_run.py links
the leaf into the room root that XA_room_proof composes.
    XU_npc_paths_build3.py index            -> room ground indexes
    XU_npc_paths_build3.py build NAME       -> private/NAME
"""
import copy, hashlib, json, math, sys
from collections import Counter
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import W4_scene_write as W  # noqa: E402
import W6C_build as za  # noqa: E402
import W6C_scene as S  # noqa: E402
import XU_ground_regions as R  # noqa: E402
import XU_npc_paths as P  # noqa: E402
import XU_npc_paths_build as B  # noqa: E402
import XU_npc_paths_build2 as B2  # noqa: E402

PRIV = B.PRIV
KN = PRIV / 'kn-03'
ROOMS = {'p1_acad': 'a_sch_entrance01', 'p1_eh09': 'a_sch_ground01'}
GROUP = Path('D:/Games/Paldea/shared-build/store/cgroup@9e7492fbac/romfs')   # the Academy proof's candidate group
DT = PRIV / 'chatgpt/DT/dt-combined-a01'
ASSETS = ['npc_pld_w6_asset_4125', 'npc_pld_w6_asset_4147']                    # tr0630_00_01 youth m, tr0680_00_01 f
FIRST_ID = 32101
STEP = 0.45


def index():
    import XA_col_attr as A
    for area in ROOMS:
        out = {}
        for f in sorted((KN / area / 'romfs').glob('field_graphic/**/*.trcol')):
            v = np.array(A.block_verts(f.read_bytes()))
            out[f.as_posix()] = [round(float(x), 3) for x in (*v.min(0), *v.max(0))]
        R.index_path(area).write_text(json.dumps(out))
        print(area, len(out))


def snap(area, x, z, y):
    walk = [h for h, ny in R.surfaces(area, x, z, y - 2.0, y + 1.5) if ny >= R.COS_WALK]
    near = [h for h in walk if h <= y + 0.5] or walk
    return (round(float(min(near, key=lambda h: abs(h - y))), 3), True) if near else (y, False)


def leg_bad(area, a, b, bad):
    n = max(1, int(math.dist(a, b) / 0.5))
    prev = a[1]
    for k in range(1, n + 1):
        f = k / n
        px, pz = a[0] + (b[0] - a[0]) * f, a[2] + (b[2] - a[2]) * f
        hs = [h for h, ny in R.surfaces(area, px, pz, prev - 1.0, prev + STEP) if ny >= R.COS_WALK]
        if not hs:
            bad['off_walkable'] += 1
            continue
        h = max(hs)
        bad['blocked'] += bool(R.surfaces(area, px, pz, h + STEP, h + 1.8))
        bad['step'] += abs(h - prev) > STEP
        prev = h


def route(w):
    """Walk the chain from 0 never stepping back to a visited point (SV room chains link both ways, 50/50);
    (seq, closed): closed when the last point links back to 0."""
    seq = [0]
    while True:
        nxt = [i for i, _ in w[seq[-1]]['next'] if i not in seq]
        if not nxt:
            return seq, len(seq) > 2 and any(i == 0 for i, _ in w[seq[-1]]['next'])
        seq.append(nxt[0])


def plan():
    out = []
    for area, room in ROOMS.items():
        P.SCENE = f'world/scene/parts/field/room/{room}/{room}_traffic_daytime_/{room}_traffic_daytime_0.trscn'
        for p in P.paths():
            w = p['waypoints']
            seq, closed = route(w)
            pts, bad = [], Counter()
            for i in seq:
                x, y, z = w[i]['xyz']
                yy, ok = snap(area, x, z, y)
                bad['waypoint_no_collider'] += not ok
                pts.append([x, yy, z])
            if not closed:                    # the looping path_move closes last -> first in a straight line:
                pts = pts + pts[-2:0:-1]      # walk SV's legs back instead (out and back)
            for a, b in zip(pts, pts[1:] + [pts[0]]):
                leg_bad(area, a, b, bad)
            out.append(dict(name=p['name'], area=area, points=pts, closed=closed, waypoints=len(w),
                            branches=sum(len(x['next']) > 1 for x in w), bad={k: v for k, v in bad.items() if v}))
    return out


def sha(b):
    return hashlib.sha256(b).hexdigest()


def build(name):
    out = PRIV / name
    if out.exists():
        raise SystemExit(f'{out} exists: layers are new revisions')
    base = {rel: (GROUP / (rel + '.bin')).read_bytes() for rel in (za.L['placement'], za.L['transform'])}
    base.update({rel: (B.ZA / (rel + '.bin')).read_bytes() for rel in (B.TPL, B.PM)})
    assert not set(range(FIRST_ID, FIRST_ID + 50)) & set(B.all_ids())
    sch, v = B.table(B.PM, base[B.PM])
    donor, = [r for g in v['values'] for r in g['root'] if r['actionId'] == B2.LOOP_DONOR]
    pm_id, next_id = FIRST_ID, FIRST_ID + 1
    v['values'][0]['root'].append(dict(copy.deepcopy(donor), actionId=pm_id, moveType=B2.WALK, moveSpeedRate=B2.SPEED))
    files = {B.PM + '.bin': B.write_table(sch, v)}
    tsch, tv = B.table(B.TPL, base[B.TPL])
    tgroup, tdonor = next((g, r) for g in tv['values'] for r in g['root'] if r['actionId'] == B2.TEMPLATE_DONOR)
    psch, pv = B.table(za.L['placement'], base[za.L['placement']])
    rows_by_asset = {a: next(r for g in pv['values'] for r in g['root'] if r['assetId'] == a) for a in ASSETS}
    dleaf = W.parse((DT / 'p1_wrlv' / 'world/ik_scene/field/area/p1_wrlv/sub_scene/p1_wrlv_dt_npc/p1_wrlv_dt_t02_/'
                     'p1_wrlv_dt_t02.trscn').read_bytes())
    dsp = next(o for o in dleaf['objects'] if S.name(o).startswith('spawner_dt_'))
    stock_doc = W.parse(B.TRAFFIC.read_bytes())
    leaves, trows, report, k = {}, [], [], 0
    for p in plan():
        ok = not p['bad']
        row = dict(path=p['name'], area=p['area'], waypoints=p['waypoints'], branch_points=p['branches'],
                   walked=len(p['points']), closed=p['closed'], result='pass' if ok else 'fail',
                   problems=json.dumps(p['bad']), asset='', npc='', template='')
        if ok:
            leaf = leaves.setdefault(p['area'], dict(copy.deepcopy(dleaf), objects=[], label='xu_walkers'))
            asset = ASSETS[k % 2]
            k += 1
            tid, next_id = next_id, next_id + 1
            tail = p['name'].lower()
            tag, start = f'xu_walker_{tail}', f'xu_{tail}_start'
            key = sha(('room:' + p['name']).encode())[:13]
            npc, spawner = 'npc_xu_' + key, 'spawner_xu_' + key
            t = copy.deepcopy(tdonor)
            t['actionId'] = tid
            t['actorSettings'] = [
                {'actorName': B.NPC_TEAM, 'actorTags': [
                    {'operatorType': 6, 'tagParams': [{'tag': B.NORMAL_TAG, 'isNot': False}]},
                    {'operatorType': 6, 'tagParams': [{'tag': tag, 'isNot': False}]}], 'desireSettings': None, 'attachTags': None},
                {'actorName': 'target1', 'actorTags': [{'operatorType': 6, 'tagParams': [{'tag': B.POINT_TAG + start, 'isNot': False}]}],
                 'desireSettings': None, 'attachTags': None}]
            ad = t['actionDatas'][0]
            ad['actorNames'] = [B.NPC_TEAM]
            ad['actParam1s'] = [{'probability': 100, 'actionId': pm_id, 'actorName': 'target1'}]
            ad['actParam2s'] = [{'probability': 100, 'actionId': tid, 'actorName': None}]
            tgroup['root'].append(t)
            src = rows_by_asset[asset]
            c = copy.deepcopy(src)
            c['id'] = npc
            cond = c['appearingConditionList'][0]
            c['appearingConditionList'] = [cond]
            s = next(s for s in cond['spawnerObjectInfoList'] if s['objectName'].startswith('spawner_'))
            cond['spawnerObjectInfoList'] = [s]
            s['objectName'] = spawner
            s['tagInfoList'] = [{'tag': tag}, {'tag': B.NPC_TEAM}]
            s['aiInfo'] = dict(s['aiInfo'], actionId=tid, actorName=B.NPC_TEAM)
            pv['values'][0]['root'].append(c)
            pts = p['points']
            yaw = math.atan2(pts[1][0] - pts[0][0], pts[1][2] - pts[0][2])
            leaf['objects'].append(za.spawner_clone(dsp, spawner, pts[0], spawner, [0., yaw, 0.]))
            leaf['objects'].append(B.path_points(stock_doc, start, pts, tag))
            trows.append((spawner, list(pts[0]), [0.0, math.degrees(yaw), 0.0]))
            row.update(asset=asset, npc=npc, template=tid)
        report.append(row)
    files[B.TPL + '.bin'] = B.write_table(tsch, tv)
    files[za.L['placement'] + '.bin'] = B.write_table(psch, pv)
    files[za.L['transform'] + '.bin'], _ = za.build_transform(trows, base=base[za.L['transform']])
    for area, leaf in leaves.items():
        raw = W.write(leaf)
        assert W.parse(raw) == leaf
        rel = f'world/ik_scene/field/area/{area}/sub_scene/xu_walkers_/xu_walkers'
        files[rel + '.trscn'] = files[rel + '_0.trscn'] = raw
    for rel, b in files.items():
        (out / 'romfs' / rel).parent.mkdir(parents=True, exist_ok=True)
        (out / 'romfs' / rel).write_bytes(b)
    tsv = Path(f'D:/Games/Paldea/temp/xu/{name}-paths.tsv')
    cols = list(report[0])
    tsv.write_text('\t'.join(cols) + '\n' + '\n'.join('\t'.join(str(r[c]) for c in cols) for r in report) + '\n',
                   encoding='utf-8')
    man = {'name': name, 'rooms': ROOMS, 'path_move': pm_id, 'native_verified': False,
           'base_sha256': {rel + '.bin': sha(b) for rel, b in base.items()},
           'links': {area: f'../{area}/sub_scene/xu_walkers_/xu_walkers.trscn' for area in leaves},
           'mount': 'XU_acad_run.py (XA_room_proof + this leaf linked into the composed room root); room navmesh '
                    'xa-roomnav-p1_acad-03 (p1_eh09 has no room navmesh job yet)',
           'paths': len(report), 'built': sum(1 for r in report if r['npc']), 'table': tsv.as_posix(),
           'files': {f'romfs/{r}': {'bytes': len(b), 'sha256': sha(b)} for r, b in sorted(files.items())}}
    (out / f'{name}.json').write_text(json.dumps(man, indent=1, ensure_ascii=False), encoding='utf-8')
    print(json.dumps({k: man[k] for k in ('paths', 'built', 'links')}), Counter(r['result'] for r in report))


if __name__ == '__main__':
    a = sys.argv[1:]
    if a == ['index']:
        index()
    elif len(a) == 2 and a[0] == 'build':
        build(a[1])
    else:
        raise SystemExit(__doc__)
