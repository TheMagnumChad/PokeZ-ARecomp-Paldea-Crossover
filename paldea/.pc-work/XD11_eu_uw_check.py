"""XD11 item 2: fail if a spec stacks EU's victory writer with UW's Arven/Herba route (read-only).

Why: EU_boss_progression replaces the Titan result rows so ONE victory sets clear work + FOOD_GET + ride flag +
EVENT_END together. UW's Arven appears only while EVENT_END is FALSE and sets FOOD_GET / ride / EVENT_END itself, so
with EU underneath Arven never appears and Herba, the picnic and the fed flag are skipped (XD10_titans.md item 4).

EU signals (any): command runs EU_boss_progression.py, or FA_w16_run.py with an EU_* spec; plan key
  w9_boss_ingredient = w9-titan-chain-cr02-qa / w9-boss-cu01-dg01 under EU; a served kind-20 Titan row that sets
  FEVT_NUSHI_*_FOOD_GET (EU's signature) in the run's candidate group.
UW signals (any): a candidate layer un-titans-06* / uw-*; a served kind-1 row for npc_un_arven_*; plan key naming
  uw/un_titans/xd (the XD/UN runners overlay UW's rows).
Usage: XD11_eu_uw_check.py [spec ...]   (default: every spec in D:/Games/Paldea/temp/lead-q2.txt; never edits it)
Exit 1 when any spec has both."""
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True
QUEUE = Path('D:/Games/Paldea/temp/lead-q2.txt')
STORE = Path('D:/Games/Paldea/shared-build/store')
EU_MODES = {'w9-titan-chain-cr02-qa', 'w9-boss-cu01-dg01'}
RESULT = 'ik_event/bin/trigger/boss_battle/trigger_boss_battle_global.bin'
TALK = 'ik_event/bin/trigger/map/trigger_map_t2.bin'
_groups = None


def groups():
    global _groups
    if _groups is None:
        _groups = {}
        for g in STORE.glob('cgroup@*/group.json'):
            names = tuple(sorted(x.split('@')[0] for x in json.loads(g.read_text(encoding='utf-8'))['layers']))
            _groups.setdefault(names, []).append(g.parent)
    return _groups


def served_signals(layers):
    import W6C_trigger as T
    eu = uw = False
    for d in groups().get(tuple(sorted(layers)), [])[:1]:
        r, t = d / 'romfs' / RESULT, d / 'romfs' / TALK
        if r.exists():
            eu = any(row['kind'] == 20 and re.search(r'titan', ' '.join(row['params'] or ()))
                     and any(re.fullmatch(r'FEVT_NUSHI_\w+_FOOD_GET', p) for b in row['branches']
                             for g in b['cmds'] for c in g for p in (c['params'] or ()))
                     for row in T.rows(r.read_bytes()))
        if t.exists():
            uw = any(row['kind'] == 1 and (row['params'] or [''])[0].startswith('npc_un_arven_')
                     for row in T.rows(t.read_bytes()))
    return eu, uw


def classify(spec_path):
    spec = json.loads(Path(spec_path).read_text(encoding='utf-8'))
    cmd = [str(c) for c in spec.get('command', [])]
    text = ' '.join(cmd)
    plans = [Path(c) for c in cmd if c.endswith('.json') and Path(c).exists()]
    plan = json.loads(plans[-1].read_text(encoding='utf-8')) if plans else {}
    layers = plan.get('candidate_layers') or []
    eu = bool(re.search(r'EU_boss_progression\.py', text) or re.search(r'FA_w16_run\.py.*\bEU_', text))
    eu |= plan.get('w9_boss_ingredient') in EU_MODES and 'EU_' in text
    uw = any(re.match(r'(un-titans-06|uw-)', x) for x in layers)
    uw |= any(re.match(r'(uw|un_titans|xd)', k) for k in plan)
    s_eu, s_uw = served_signals(layers) if layers else (False, False)
    return dict(spec=str(spec_path), label=spec.get('label'), eu=eu or s_eu, uw=uw or s_uw,
                served=dict(eu=s_eu, uw=s_uw), layers=layers)


def main():
    specs = sys.argv[1:] or [l.strip() for l in QUEUE.read_text(encoding='utf-8').splitlines() if l.strip()]
    bad, seen = [], 0
    for s in specs:
        if not Path(s).exists():
            continue
        seen += 1
        try:
            c = classify(s)
        except (ValueError, KeyError, json.JSONDecodeError) as e:
            print('SKIP', s, type(e).__name__)
            continue
        if c['eu'] or c['uw']:
            print(('CONFLICT ' if c['eu'] and c['uw'] else 'ok       ') + json.dumps(c))
        if c['eu'] and c['uw']:
            bad.append(c['label'])
    print(f'{seen} specs read; {len(bad)} stack EU with UW: {bad}')
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
