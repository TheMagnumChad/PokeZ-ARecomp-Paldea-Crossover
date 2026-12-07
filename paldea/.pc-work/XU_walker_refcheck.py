"""XU: static reference check of a walker layer (xu-npc-paths-* path walkers or xu-npc-paths-01c spot hoppers).

    XU_walker_refcheck.py LAYER
For every xu spawner in the layer's placement table: its aiInfo template exists in the layer's template table; that
template's actor tags name the spawner's own tag; every action it calls exists (layer or stock tables); the spawner
object is in a leaf scene and in the transform table; path walkers' start point (or hoppers' spots) exist in a leaf.
Prints problems (0 = pass). Static only.
"""
import json, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import W4_scene_write as W  # noqa: E402
import W6C_build as za  # noqa: E402
import W6C_scene as S  # noqa: E402
import XU_npc_paths_build as B  # noqa: E402

PRIV = B.PRIV


def ids(rel, raw):
    _, v = B.table(rel, raw)
    return {r['actionId']: r for g in v['values'] for r in g['root']}


def tables(lay, rel):
    p = lay / 'romfs' / (rel + '.bin')
    return ids(rel, p.read_bytes() if p.exists() else (B.ZA / (rel + '.bin')).read_bytes())


def main(name):
    lay = PRIV / name
    prob = []
    tpl = tables(lay, B.TPL)
    acts = {}
    for f in (lay / 'romfs').glob('param_ai/**/*.bin'):
        rel = f.relative_to(lay / 'romfs').as_posix()[:-4]
        try:
            acts.update(ids(rel, f.read_bytes()))
        except Exception:
            pass
    _, pv = B.table(za.L['placement'], (lay / 'romfs' / (za.L['placement'] + '.bin')).read_bytes())
    traw = (lay / 'romfs' / (za.L['transform'] + '.bin')).read_bytes()
    objs, points = set(), set()
    for leaf in (lay / 'romfs').glob('world/**/*.trscn'):
        if leaf.stem.endswith('_0'):
            continue
        doc = W.parse(leaf.read_bytes())
        stack = list(doc['objects'])
        while stack:
            o = stack.pop()
            objs.add(S.name(o))
            stack.extend(o.get('children') or [])
    n = 0
    for g in pv['values']:
        for r in g['root']:
            if not str(r['id']).startswith('npc_xu_'):
                continue
            for cond in r['appearingConditionList']:
                for s in cond['spawnerObjectInfoList']:
                    if not s['objectName'].startswith('spawner_xu_'):
                        continue
                    n += 1
                    sp, tid = s['objectName'], s['aiInfo']['actionId']
                    tags = {t['tag'] for t in s['tagInfoList']}
                    t = tpl.get(tid)
                    if t is None:
                        prob.append(f'{sp}: template {tid} missing'); continue
                    want = {tp['tag'] for a in t['actorSettings'] if a['actorName'] == s['aiInfo']['actorName']
                            for at in a['actorTags'] for tp in at['tagParams']}
                    if not (want - {B.NORMAL_TAG}) & tags:
                        prob.append(f'{sp}: template {tid} actor tags {sorted(want)} not on spawner {sorted(tags)}')
                    for ad in t['actionDatas']:
                        for ap in (ad.get('actParam1s') or []) + (ad.get('actParam2s') or []):
                            a = ap['actionId']
                            if a and a >= 31000 and a not in acts and a not in tpl:   # new ids must ship in the layer
                                prob.append(f'{sp}: action {a} missing')
                    for a in t['actorSettings']:
                        for at in a['actorTags']:
                            for tp in at['tagParams']:
                                if tp['tag'].startswith(B.POINT_TAG):
                                    pt = tp['tag'][len(B.POINT_TAG):]
                                    if pt not in objs:
                                        prob.append(f'{sp}: point {pt} not in any leaf')
                    if sp not in objs:
                        prob.append(f'{sp}: spawner object not in any leaf')
                    if sp.encode() not in traw:
                        prob.append(f'{sp}: not in transform table')
    print(json.dumps({'layer': name, 'spawners': n, 'problems': len(prob), 'first': prob[:10]}))
    return 1 if prob or not n else 0


if __name__ == '__main__':
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    raise SystemExit(main(sys.argv[1]))
