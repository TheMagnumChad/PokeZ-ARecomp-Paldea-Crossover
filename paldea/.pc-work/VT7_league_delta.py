"""VT7: the DK League as a DELTA on the proven build (unblocks w6t-league-02-tf7's content). DK and VX are not edited.

Why: w6t-league-02-tf7 was built by DK_league.py on the W6T tf7 stage overlay, so its tables carry the whole W6T tf7
route set (stale copies, old trids) plus the League. VX sees those stale copies as 2151 transform + 255 spawner
"conflicts" and an undeclared ek5 btl. The League's own content is only the dk_*/dkl rows.

  python -B VT7_league_delta.py            dry: per table, league-own rows split League (dk/dkl) vs stale route copies
  python -B VT7_league_delta.py --build    write private/vt7-league-delta-01/{vxpatch,romfs,manifest.json}
     vxpatch: trdata (48 League rows, VT6 repairs applied), placement transform/spawner/asset (League rows),
              flags (League-own names), trigger_trainer_battle_global + trigger_map_t2 (League rows, append)
     romfs:   the League scene files proven does not have (hardlinks)
     romfs also: trainer_btl_data_global (no VX codec) and npc_talk_data (no patch format) as whole files =
     ek5's + the League rows only (rule: over_files ek5 btl; talk merges by TalkUnion as new rows).
"""
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import VX_candidates as vx  # noqa: E402

P = vx.VX.PRIVATE
LEAGUE = P / 'chatgpt/DK/release/w6t-league-02-tf7/compass/romfs'
SRC = [Path('D:/Games/Paldea/shared-build/store/ek5@c87b927395/romfs'),
       Path('D:/Games/Paldea/shared-build/store/w6t-paldea-trainers@d7f3290cfd/romfs'),
       P / 'vx-proven-merge-02/romfs', vx.ZA]
REPAIR = P / 'vt6-league-repair-01/vxpatch/world/ik_data/trainer/trdata/trdata_array.bin.json'
OUT = P / 'vt7-league-delta-01'
TRDATA = 'world/ik_data/trainer/trdata/trdata_array.bin'
NPC = list(vx._tables().NPC_TABLES)[:3]          # spawner data, transform, asset
FLAGS = list(vx.FLAGS)
TRIG = [vx.TRAINER_TRIG, vx.UNIONS[0]]
NO_FORMAT = ['ik_event/bin/event_trainer_battle_data/trainer_btl_data_global.bin', vx.UNIONS[1]]


def league_name(s):
    s = json.dumps(s, default=str)
    return '_dk_' in s or 'dkl' in s or '_dk"' in s


def own(rel):
    c = vx.codec_for(rel)
    lr = c.rows((LEAGUE / rel).read_bytes())
    seen = {}
    for s in SRC:
        if (s / rel).is_file():
            seen.update(c.rows((s / rel).read_bytes()))
    return c, {k: v for k, v in lr.items() if k not in seen}


def main(argv):
    patches, report = {}, {}
    c, rows = own(TRDATA)
    lg = {k: v for k, v in rows.items() if league_name(k)}
    rep = {r['trid']: r for r in json.loads(REPAIR.read_text(encoding='utf-8'))['upsert']} if REPAIR.is_file() else {}
    raw = c.decode((LEAGUE / TRDATA).read_bytes())['root']
    want = {r['trid'] for r in raw if '_dk_' in r['trid']}
    up = [rep.get(r['trid'], {k: v for k, v in r.items() if k != '_k'}) for r in raw if r['trid'] in want]
    patches[TRDATA] = {'upsert': up, 'delete': []}
    report[TRDATA] = dict(own=len(rows), league=len(lg), repaired=sum(t in rep for t in lg), stale_route=len(rows) - len(lg))
    for rel in NPC:
        c, rows = own(rel)
        lg = {k: v for k, v in rows.items() if league_name(k)}
        patches[rel] = {'upsert': [{'group': k[0], 'row': v[0]} for k, v in lg.items()], 'delete': []}
        report[rel] = dict(own=len(rows), league=len(lg), stale_route=len(rows) - len(lg),
                           sample_other=[str(k) for k in rows if k not in lg][:3])
    for rel in FLAGS:
        c = vx.codec_for(rel)
        have = set()
        for s in SRC:
            if (s / rel).is_file():
                have |= set(c.names((s / rel).read_bytes()))
        add = [n for n in c.names((LEAGUE / rel).read_bytes()) if n not in have and '_AREA' not in n]   # route WON flags are stale tf7
        patches[rel] = {'add': add}
        report[rel] = dict(league_own=len(add), sample=add[:5])
    import W6C_trigger as t
    for rel in TRIG:
        base = t.rows((SRC[0] / rel).read_bytes())
        mine = [r for r in t.rows((LEAGUE / rel).read_bytes()) if r not in base]
        lg = [r for r in mine if league_name(r)]
        patches[rel] = {'append': lg}
        report[rel] = dict(own=len(mine), league=len(lg))
    scenes = [r for r in vx.VX.walk(LEAGUE) if r.endswith('.trscn')]
    new_scenes = [r for r in scenes if not any((s / r).is_file() for s in SRC)]
    import VT6_ingest_one as O
    prov = O.CaseProven(json.loads((vx.VX.ROOT / 'current.json').read_text(encoding='utf-8')))
    scene_bad = []
    for r in scenes:
        if r in new_scenes:
            continue
        hit = prov.get(r.lower())
        if hit is None:          # held only by merge-02 / stock: ship the file itself
            new_scenes.append(r)
            continue
        c = vx.codec_for(r.lower())
        a, b = c.parse(Path(hit[1]).read_bytes()), c.parse((LEAGUE / r).read_bytes())
        add = [d for d in b['deps'] if d not in a['deps']]
        if b['deps'] == a['deps'] + add and len(b['objects']) == len(a['objects']) + len(add):
            if add:
                patches[r.lower()] = {'append_subscenes': add}
        else:
            scene_bad.append(r)
    report['scenes'] = dict(total=len(scenes), new=len(new_scenes), patched=sum(r.lower() in patches for r in scenes),
                            not_subscene_appends=scene_bad[:10], n_bad=len(scene_bad))
    # whole files: btl (no VX codec) = ek5's + the 48 League rows; talk (no patch format) = ek5's + League rows,
    # so TalkUnion sees only League rows as new (the stale npc_pld_w6_nemona row is left out)
    import W6C_flat as FL
    from W9_flat import Buf
    whole = {}
    for rel, key_of in ((NO_FORMAT[0], lambda b, at: b.string(b.table(at).field_at(1)) if b.table(at).off(1) else ''),
                        (NO_FORMAT[1], lambda b, at: b.string(b.table(at).field_at(0)))):
        lb = (LEAGUE / rel).read_bytes()
        base = (SRC[0] / rel).read_bytes()
        buf = Buf(lb)
        have = {key_of(Buf(base), at) for at in FL._rows(base)}
        idx = [i for i, at in enumerate(FL._rows(lb)) if league_name(key_of(buf, at)) and key_of(buf, at) not in have]
        whole[rel] = FL.append(base, [FL.row_tree(lb, i) for i in idx])
        report[rel] = dict(base='ek5', league_rows=len(idx))
    print(json.dumps(report, indent=1, default=str)[:3000])
    if '--build' not in argv:
        return
    if OUT.exists():
        raise SystemExit(f'{OUT} exists; new label instead')
    for rel, p in patches.items():
        f = OUT / 'vxpatch' / (rel + '.json')
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(json.dumps(p, default=str), encoding='utf-8')
    for rel, body in whole.items():
        f = OUT / 'romfs' / rel
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_bytes(body)
    for r in new_scenes:
        d = OUT / 'romfs' / r
        d.parent.mkdir(parents=True, exist_ok=True)
        os.link(LEAGUE / r, d)
    (OUT / 'manifest.json').write_text(json.dumps({'kind': 'vt7-league-delta', 'source': str(LEAGUE), 'report': report},
                                                  indent=1, default=str), encoding='utf-8')
    print(OUT)


if __name__ == '__main__':
    main(sys.argv[1:])
