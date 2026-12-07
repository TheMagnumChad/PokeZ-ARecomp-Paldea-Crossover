"""XU: fallback town walkers as Lumiose spot hoppers (stock templates 13540-13548), spots at SV's path points.

Stock chain (no AI table is added or changed): tag にぎやかしNPC_移動用N runs template 1353x, which walks
(action_point_move, walk, rate 1.0, 27 m search) to the nearest spot of one type, then of the next, then set_tag N+1.
Types in walk order: NPC_SPOT(21), NPC_SPOT2..10(35..43), then back 9..2, then tag 1 again -> an out-and-back over a
chain of 10 typed spots, the same shape as SV's open traffic paths.
Per SV path: the one-way vertex list (XU_npc_paths_build2.route), kept whole when it has <= 10 points (longest legs
split at the middle until 10), else thinned to the 10 that keep the shape (least-deviation vertex dropped first);
spots snapped to the walkable collider (XU_ground). A path is built only if every spot-to-spot leg passes leg_bad
(walkable, nothing at body height, step <= STEP), is <= 25 m (search 27 m), and from every spot the nearest spot of the
next and previous type (over all built spots) is its own.
Spawner: DT town donor clone (as XU_npc_paths_build2) with tagInfoList [通行人NPCチーム, にぎやかしNPC_移動用１,
PlacementNpcTeam] and aiInfo {13540, TrafficNpcTeam}. Spots: clones of stock A01_z01_06_npc_spot_NN (ScenePoint +
action_point sheet) in the town's DT leaf.
    XU_npc_hop_build.py build NAME DT_RELEASE TOWN_PREFIX...   (e.g. xu-npc-paths-01c dt-los-platos-a01 T02)
"""
import copy, hashlib, json, math, sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import W4_scene_write as W  # noqa: E402
import W6C_build as za  # noqa: E402
import W6C_scene as S  # noqa: E402
import XU_npc_paths as P  # noqa: E402
import XU_npc_paths_build as B  # noqa: E402
import XU_npc_paths_build2 as B2  # noqa: E402

PRIV = B.PRIV
TEMPLATE, ACTOR = 13540, 'TrafficNpcTeam'
TAGS = ['通行人NPCチーム', 'にぎやかしNPC_移動用１', B.NPC_TEAM]
N_SPOTS, MAX_LEG, SEARCH = 10, 25.0, 27.0
SPOT_DONOR = 'A01_z01_06_npc_spot_{:02}'            # stock spot k = type NPC_SPOT / NPC_SPOT2..10


def ten(v):
    v = [list(p) for p in v]
    while len(v) > N_SPOTS:                          # drop the interior vertex whose removal moves the line least
        def dev(i):
            a, b, c = v[i - 1], v[i], v[i + 1]
            ax, az, bx, bz = c[0] - a[0], c[2] - a[2], b[0] - a[0], b[2] - a[2]
            return abs(ax * bz - az * bx) / max(math.hypot(ax, az), 1e-9)
        del v[min(range(1, len(v) - 1), key=dev)]
    parts = [1] * (len(v) - 1)                       # extra spots go where they shorten the longest piece
    for _ in range(N_SPOTS - len(v)):
        i = max(range(len(parts)), key=lambda i: math.dist(v[i], v[i + 1]) / parts[i])
        parts[i] += 1
    out = []
    for i, n in enumerate(parts):
        out += [[v[i][k] + (v[i + 1][k] - v[i][k]) * j / n for k in range(3)] for j in range(n)]
    return out + [v[-1]], parts


def arc(v):
    """10 points at equal arc length along the polyline (used when keeping the vertices leaves a leg > MAX_LEG)."""
    d = [0.0]
    for a, b in zip(v, v[1:]):
        d.append(d[-1] + math.dist(a, b))
    out = []
    for k in range(N_SPOTS):
        t = d[-1] * k / (N_SPOTS - 1)
        i = max(j for j in range(len(v) - 1) if d[j] <= t) if t < d[-1] else len(v) - 2
        f = (t - d[i]) / max(d[i + 1] - d[i], 1e-9)
        out.append([v[i][c] + (v[i + 1][c] - v[i][c]) * f for c in range(3)])
    return out


def plan(prefixes):
    import XU_ground as G
    out = []
    for p in P.paths():
        name = p['name'] or ''
        if not name.startswith(tuple(prefixes)) or not p['waypoints']:
            continue
        w = p['waypoints']
        seq, closed = B2.route(w)
        one = []
        for i in seq:
            if w[i]['xyz'] not in [x for x in one]:
                one.append(w[i]['xyz'])
        pick, parts = ten(one)
        trimmed = 0.0
        for end, nb, i in ((-1, -2, -1), (0, 1, 0)):   # an over-long END leg: cut it to what its pieces can span
            L = math.dist(one[nb], one[end])
            if len(one) <= N_SPOTS and L / parts[i] > MAX_LEG:
                keep = parts[i] * MAX_LEG
                one[end] = [one[nb][k] + (one[end][k] - one[nb][k]) * keep / L for k in range(3)]
                trimmed += L - keep
                pick, parts = ten(one)
        if max(math.dist(a, b) for a, b in zip(pick, pick[1:])) > MAX_LEG:
            pick = arc(one)
        spots, bad = [], Counter()
        for x, y, z in pick:
            yy, st = G.snap(x, z, y)
            bad['spot_no_collider'] += st != 'collider'
            spots.append([round(x, 3), yy, round(z, 3)])
        for a, b in zip(spots, spots[1:]):
            bad['leg_over_25m'] += math.dist(a, b) > MAX_LEG
            B2.leg_bad(a, b, bad)
            B2.leg_bad(b, a, bad)
        out.append(dict(name=name, town=name[:3].lower(), spots=spots, trimmed_m=round(trimmed, 1), closed=closed, sv_points=len(one), bad=bad))
    for r in out:
        r['bad'] = +r['bad']                         # drop zero counts (a Counter of zeros is truthy)
    every = [(k, s, r['name']) for r in out if not r['bad'] for k, s in enumerate(r['spots'])]
    for r in out:      # the nearest next/previous-type spot may be another walker's (stock hoppers mix chains too):
        if r['bad']:   # then that hop must itself be a clean leg, and its length <= the 27 m search
            continue
        for k, s in enumerate(r['spots']):
            for j in (k - 1, k + 1):
                if not 0 <= j < N_SPOTS:
                    continue
                cand = [(math.dist(s, t), n, t) for kk, t, n in every if kk == j and math.dist(s, t) <= SEARCH]
                if not cand:
                    r['bad']['no_spot_in_27m'] += 1
                    continue
                dist, owner, t = min(cand)
                if owner != r['name']:
                    r['cross_hops'] = r.get('cross_hops', 0) + 1
                    B2.leg_bad(s, t, r['bad'])
    for r in out:
        r['bad'] = {k: v for k, v in r['bad'].items() if v}
    return out


def build(name, release, prefixes):
    out = PRIV / name
    if out.exists():
        raise SystemExit(f'{out} exists: layers are new revisions')
    dt = PRIV / 'chatgpt/DT' / release
    root = dt / 'p1_wrlv'
    mapped = json.loads((dt / 'placements.json').read_text())
    stock_doc = W.parse(B.TRAFFIC.read_bytes())
    donors = [next(o for o in stock_doc['objects'] if S.name(o) == SPOT_DONOR.format(k)) for k in range(1, N_SPOTS + 1)]
    psch, pv = B.table(za.L['placement'], (root / (za.L['placement'] + '.bin')).read_bytes())
    files, report, trows, leaves, cast_i = {}, [], [], {}, Counter()
    for p in plan(prefixes):
        town_donors = B2.donors(mapped, p['town'])
        ok = not p['bad'] and bool(town_donors)
        row = dict(path=p['name'], town=p['town'], sv_points=p['sv_points'], closed=p['closed'],
                   result='pass' if ok else 'fail', cross_hops=p.get('cross_hops', 0), trimmed_m=p['trimmed_m'], problems=json.dumps(p['bad']) if p['bad'] else
                   ('' if town_donors else 'no DT townsperson'), look='', npc='')
        if ok:
            drow = town_donors[cast_i[p['town']] % len(town_donors)]
            cast_i[p['town']] += 1
            leaf_rel = f'world/ik_scene/field/area/p1_wrlv/sub_scene/p1_wrlv_dt_npc/p1_wrlv_dt_{p["town"]}_/p1_wrlv_dt_{p["town"]}'
            if leaf_rel not in leaves:
                leaves[leaf_rel] = W.parse((root / (leaf_rel + '.trscn')).read_bytes())
            leaf = leaves[leaf_rel]
            key = hashlib.sha256(('hop:' + p['name']).encode()).hexdigest()[:13]
            npc, spawner = 'npc_xu_' + key, 'spawner_xu_' + key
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
                                s['tagInfoList'] = [{'tag': t} for t in TAGS]
                                s['aiInfo'] = dict(s['aiInfo'], actionId=TEMPLATE, actorName=ACTOR)
                            elif s['objectName'] == drow['id']:
                                s['objectName'] = npc
                    g['root'].append(c)
                    added += 1
            assert added, p['name']
            pts = p['spots']
            dsp = next(o for o in leaf['objects'] if S.name(o) == drow['spawner'])
            yaw = math.atan2(pts[1][0] - pts[0][0], pts[1][2] - pts[0][2])
            leaf['objects'].append(za.spawner_clone(dsp, spawner, pts[0], spawner, [0., yaw, 0.]))
            tail = p['name'].lower()
            for k, (d, xyz) in enumerate(zip(donors, pts), 1):
                o = copy.deepcopy(d)
                o['payload'] = B.point_payload(bytes(d['payload']), f'xu_{tail}_spot_{k:02}', xyz)
                for i, x in enumerate([o] + za._walk(o)):
                    if x['id'] is not None:
                        x['id'] = W.object_id('xu', f'hop_{tail}_{k}', i)
                leaf['objects'].append(o)
            trows.append((spawner, list(pts[0]), [0.0, math.degrees(yaw), 0.0]))
            row.update(look=drow['key'], npc=npc)
        report.append(row)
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
    man = {'name': name, 'base': dt.as_posix(), 'pattern': f'stock Lumiose spot hoppers {TEMPLATE}-13548 (tags '
           f'{TAGS[:2]}), {N_SPOTS} typed spots NPC_SPOT..NPC_SPOT10 per walker at SV path points',
           'mount': f'after {release}; then the navmesh xa-nav-paldea-01; XA_root_compose output last',
           'native_verified': False, 'paths': len(report), 'built': len(built), 'table': tsv.as_posix(),
           'files': {f'romfs/{r}': {'bytes': len(b), 'sha256': hashlib.sha256(b).hexdigest()} for r, b in sorted(files.items())}}
    (out / f'{name}.json').write_text(json.dumps(man, indent=1, ensure_ascii=False), encoding='utf-8')
    print(json.dumps({k: man[k] for k in ('paths', 'built', 'mount')}), Counter(r['result'] for r in report))


if __name__ == '__main__':
    a = sys.argv[1:]
    if len(a) >= 4 and a[0] == 'build':
        build(a[1], a[2], a[3:])
    else:
        raise SystemExit(__doc__)
