"""XU: SV world_traffic walkers -> Z-A placed path-walkers on the STOCK PATROL PATTERN (static build, no game).

Copied stock pattern (the only stock looping path-walkers, e.g. template 16570 Delibird sub027):
  template T: actor <walker> (aiInfo actorName + unique tag), target1 = PointName==<path start>;
              act1 = looping path_move to target1, act2 = T itself (the template re-arms itself)
  path_move:  clone of stock looping row 3434 (isLoop true) with moveType 1 (walk, as Lumiose pedestrians 13512
              and placed walker 1438) and moveSpeedRate 1.0 (every stock walk-pedestrian row; speed comes from the
              character's walk clip root motion, as in SV, whose traffic sheets carry no speed).
Route per SV path: from waypoint 0 along each point's first (most probable) next link; closed loops kept as is,
open lines walked out and back (SV's own legs only). Check: every 0.5 m of every walked leg on walkable collider
ground (XU_npc_heights4 index), nothing at body height (0.4-1.8 m), no step > 0.4 m. Failing paths are not built.
Walker look: the town's DT townspeople (one distinct cast per walker, standing/talking rows only).
    XU_npc_paths_build2.py build NAME DT_RELEASE TOWN_PREFIX...   (e.g. xu-npc-paths-02 dt-combined-a01 T C)
Writes private/NAME (refuses an existing one) + D:/Games/Paldea/temp/xu/NAME-paths.tsv (per-path pass/fail,
tiles, navmesh job needed).
"""
import copy, hashlib, json, math, os, sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import W4_scene_write as W  # noqa: E402
import W6C_build as za  # noqa: E402
import W6C_scene as S  # noqa: E402
import XU_npc_paths as P  # noqa: E402
import XU_npc_paths_build as B  # noqa: E402

PRIV = B.PRIV
LOOP_DONOR, TEMPLATE_DONOR = 3434, 16570
WALK, SPEED = 1, 1.0
# 0.45 (r40): SV's navmesh is continuous where the coarse W4 colliders show 0.41-0.42 m lips (XU_path_fails.py)
STEP = float(os.environ.get('XU_STEP', '0.45'))
ROUTE_TILES = {'04_01', '05_01', '04_02', '05_02', '06_02', '04_03', '05_03'}


def nav_job(tile):
    if os.environ.get('XU_NAV_SPLIT') != '1':
        return 'xa-nav-paldea-01'                 # lead r40: one joined Paldea navmesh
    if tile in ROUTE_TILES:
        return 'xa-nav-route-02'
    xx, yy = (int(v) for v in tile.split('_'))
    return f'xa-nav-r{xx // 3}{yy // 3}'


def tile_of(x, z):
    return f'{int(x // 500):02}_{int(-z // 500):02}'


def route(wps):
    """Waypoint indices walked: first-next chain from 0; closed -> cycle, open -> out and back."""
    idx = {w.get('index', i): i for i, w in enumerate(wps)}
    seq, i = [0], 0
    while wps[i]['next']:
        j = idx.get(wps[i]['next'][0][0])
        if j is None or j in seq:
            return seq, j == 0
        seq.append(j)
        i = j
    return seq + seq[-2:0:-1], False


def leg_bad(a, b, bad):
    import XU_npc_heights4 as N4
    n = max(1, int(math.dist(a, b) / 0.5))
    prev = a[1]
    for k in range(1, n + 1):
        f = k / n
        px, pz = a[0] + (b[0] - a[0]) * f, a[2] + (b[2] - a[2]) * f
        hs = [h for h, ny in N4.hits(px, pz, prev - 1.0, prev + STEP) if ny >= N4.COS_WALK]
        if not hs:
            bad['off_walkable'] += 1
            continue
        h = max(hs)
        bad['blocked'] += bool(N4.hits(px, pz, h + STEP, h + 1.8))
        bad['step'] += abs(h - prev) > STEP
        prev = h


def checked(prefixes):
    import XU_ground as G
    out = []
    for p in P.paths():
        name = p['name'] or ''
        if not name.startswith(tuple(prefixes)) or not p['waypoints']:
            continue
        w = p['waypoints']
        seq, closed = route(w)
        pts, bad = [], Counter()
        for i in seq:
            x, y, z = w[i]['xyz']
            yy, st = G.snap(x, z, y)
            bad['waypoint_no_collider'] += st != 'collider'
            pts.append([x, yy, z])
        legs = list(zip(pts, pts[1:] + ([pts[0]] if closed or len(seq) > 1 else [])))
        for a, b in legs:
            leg_bad(a, b, bad)
        tiles = sorted({tile_of(x, z) for x, _, z in pts})
        out.append(dict(name=name, town=name[:3].lower(), points=pts, closed=closed, waypoints=len(w),
                        branches=sum(len(x['next']) > 1 for x in w), bad={k: v for k, v in bad.items() if v},
                        tiles=tiles, nav=sorted({nav_job(t) for t in tiles})))
    return out


def donors(mapped, town):
    rows = [r for r in mapped if r['town'] == town and r['area'] == 'p1_wrlv'
            and not any(s in str(r.get('motion', '')).lower() for s in ('sit', 'bench', 'lean', 'sleep', 'lie'))]
    seen, out = set(), []
    for r in sorted(rows, key=lambda r: r['id']):
        if r['key'] not in seen:
            seen.add(r['key'])
            out.append(r)
    return out or sorted(rows, key=lambda r: r['id'])


def build(name, release, prefixes):
    out = PRIV / name
    if out.exists():
        raise SystemExit(f'{out} exists: layers are new revisions')
    dt = PRIV / 'chatgpt/DT' / release
    root = dt / 'p1_wrlv'
    mapped = json.loads((dt / 'placements.json').read_text())
    paths = checked(prefixes)
    used = B.all_ids()
    pm_id = max(i for i in used if i) + 1
    files, report, trows = {}, [], []
    sch, v = B.table(B.PM, (B.ZA / (B.PM + '.bin')).read_bytes())
    donor, = [r for g in v['values'] for r in g['root'] if r['actionId'] == LOOP_DONOR]
    v['values'][0]['root'].append(dict(copy.deepcopy(donor), actionId=pm_id, moveType=WALK, moveSpeedRate=SPEED))
    files[B.PM + '.bin'] = B.write_table(sch, v)
    tsch, tv = B.table(B.TPL, (B.ZA / (B.TPL + '.bin')).read_bytes())
    tgroup, tdonor = next((g, r) for g in tv['values'] for r in g['root'] if r['actionId'] == TEMPLATE_DONOR)
    psch, pv = B.table(za.L['placement'], (root / (za.L['placement'] + '.bin')).read_bytes())
    stock_doc = W.parse(B.TRAFFIC.read_bytes())
    leaves, next_id, cast_i = {}, pm_id + 1, Counter()
    for p in paths:
        ok = not p['bad']
        town_donors = donors(mapped, p['town'])
        row = dict(path=p['name'], town=p['town'], waypoints=p['waypoints'], branch_points=p['branches'],
                   walked_points=len(p['points']), closed=p['closed'], result='pass' if ok else 'fail',
                   problems=json.dumps(p['bad']), tiles=' '.join(p['tiles']), navmesh_job=' '.join(p['nav']),
                   look='', npc='', template='')
        if not town_donors:
            row.update(result='fail' if not ok else 'no-look', look='GAP: no DT townsperson for ' + p['town'])
        if ok and town_donors:
            drow = town_donors[cast_i[p['town']] % len(town_donors)]
            cast_i[p['town']] += 1
            leaf_rel = f'world/ik_scene/field/area/p1_wrlv/sub_scene/p1_wrlv_dt_npc/p1_wrlv_dt_{p["town"]}_/p1_wrlv_dt_{p["town"]}'
            if leaf_rel not in leaves:
                leaves[leaf_rel] = W.parse((root / (leaf_rel + '.trscn')).read_bytes())
            leaf = leaves[leaf_rel]
            tid, next_id = next_id, next_id + 1
            tail = p['name'].lower()                                # e.g. t02path03 / c02path12
            tag, start = f'xu_walker_{tail}', f'xu_{tail}_start'
            key = hashlib.sha256(p['name'].encode()).hexdigest()[:13]   # DT-style fixed width (npc_dt_/spawner_dt_ + 13)
            npc, spawner = 'npc_xu_' + key, 'spawner_xu_' + key
            assert len(npc) == 20 and len(spawner) == 24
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
            added = 0
            for g in pv['values']:
                for r in list(g['root']):
                    if r['id'] != drow['id']:
                        continue
                    c = copy.deepcopy(r)
                    c['id'] = npc
                    for cond in c['appearingConditionList']:
                        for s in cond['spawnerObjectInfoList']:
                            if s['objectName'] == drow['spawner']:
                                s['objectName'] = spawner
                                s['tagInfoList'] = [{'tag': tag}, {'tag': B.NPC_TEAM}]
                                s['aiInfo'] = dict(s['aiInfo'], actionId=tid, actorName=B.NPC_TEAM)
                            elif s['objectName'] == drow['id']:
                                s['objectName'] = npc
                    g['root'].append(c)
                    added += 1
            assert added, p['name']
            pts = p['points']
            dsp = next(o for o in leaf['objects'] if S.name(o) == drow['spawner'])
            yaw = math.atan2(pts[1][0] - pts[0][0], pts[1][2] - pts[0][2])
            leaf['objects'].append(za.spawner_clone(dsp, spawner, pts[0], spawner, [0., yaw, 0.]))
            leaf['objects'].append(B.path_points(stock_doc, start, pts, tag))
            trows.append((spawner, list(pts[0]), [0.0, math.degrees(yaw), 0.0]))
            row.update(look=drow['key'], npc=npc, template=tid)
        report.append(row)
    files[B.TPL + '.bin'] = B.write_table(tsch, tv)
    files[za.L['placement'] + '.bin'] = B.write_table(psch, pv)
    if trows:
        traw, _ = za.build_transform(trows, base=(root / (za.L['transform'] + '.bin')).read_bytes())
        files[za.L['transform'] + '.bin'] = traw
    for rel, leaf in leaves.items():
        raw = W.write(leaf)
        assert W.parse(raw) == leaf
        files[rel + '.trscn'] = files[rel + '_0.trscn'] = raw
    for rel, b in files.items():
        (out / 'romfs' / rel).parent.mkdir(parents=True, exist_ok=True)
        (out / 'romfs' / rel).write_bytes(b)
    tsv = Path(f'D:/Games/Paldea/temp/xu/{name}-paths.tsv')
    cols = list(report[0])
    tsv.write_text('\t'.join(cols) + '\n' + '\n'.join('\t'.join(str(r[c]) for c in cols) for r in report) + '\n',
                   encoding='utf-8')
    built = [r for r in report if r['npc']]
    man = {'name': name, 'base': dt.as_posix(), 'pattern': f'stock template {TEMPLATE_DONOR} (self re-arm) + looping '
           f'path_move clone of {LOOP_DONOR} (moveType {WALK}, speed {SPEED})', 'path_move': pm_id,
           'mount': f'after {release}; then the navmesh jobs {sorted({j for r in built for j in r["navmesh_job"].split()})}; '
                    'XA_root_compose output last', 'native_verified': False,
           'paths': len(report), 'built': len(built), 'table': tsv.as_posix(),
           'files': {f'romfs/{r}': {'bytes': len(b), 'sha256': hashlib.sha256(b).hexdigest()} for r, b in sorted(files.items())}}
    (out / f'{name}.json').write_text(json.dumps(man, indent=1, ensure_ascii=False), encoding='utf-8')
    print(json.dumps({k: man[k] for k in ('path_move', 'paths', 'built', 'mount')}),
          Counter(r['result'] for r in report))


if __name__ == '__main__':
    a = sys.argv[1:]
    if len(a) >= 4 and a[0] == 'build':
        build(a[1], a[2], a[3:])
    else:
        raise SystemExit(__doc__)
