"""W6C (Claude, T3 child): read-only analysis of Z-A 2.0.2 trainer-battle event tables
(W9's private extraction under private/w9/za/files). Prints compact summaries; --row ID prints all rows
in all tables whose strings contain ID. Observation only; writes nothing except the --out JSON on D:."""
import json, sys
from argparse import ArgumentParser
from collections import Counter
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from W9_flat import guess

ZA = Path(r'D:\Games\Paldea\pc-agent-20261114\private\w9\za\files')
OUT = Path(r'D:\Games\Paldea\pc-agent-20261114\private\w6c')
TABLES = {
    'trigger': 'ik_event/bin/trigger/trainer_battle/trigger_trainer_battle_global.bin',
    'btl': 'ik_event/bin/event_trainer_battle_data/trainer_btl_data_global.bin',
    'za_btl': 'ik_event/bin/event_trainer_battle_data/za_trainer_btl_data_global.bin',
    'talk': 'ik_event/bin/npc_talk_data/za_trainer_talk_data.bin',
    'npc_talk': 'ik_event/bin/npc_talk_data/npc_talk_data.bin',
    'battle_type': 'ik_event/bin/event_battle_type/event_battle_type.bin',
}


def items(key):
    g = guess((ZA / TABLES[key]).read_bytes(), depth=10)
    s0 = g.get('s0')
    return s0.get('items', []) if isinstance(s0, dict) else []


def strings(o):
    if isinstance(o, str):
        yield o
    elif isinstance(o, dict):
        for v in o.values():
            yield from strings(v)
    elif isinstance(o, list):
        for v in o:
            yield from strings(v)


def ints(o, slot):
    """Collect scalar values found under key `slot` at any depth (command / condition codes)."""
    if isinstance(o, dict):
        for k, v in o.items():
            if k == slot and isinstance(v, int):
                yield v
            else:
                yield from ints(v, slot)
    elif isinstance(o, list):
        for v in o:
            yield from ints(v, slot)


def main():
    cli = ArgumentParser()
    cli.add_argument('--row', action='append', default=[])
    cli.add_argument('--summary', action='store_true')
    cli.add_argument('--tables', default='trigger,btl,talk')
    cli.add_argument('--width', type=int, default=1500)
    cli.add_argument('--out')
    a = cli.parse_args()
    keep = {}
    for key in a.tables.split(','):
        rows = items(key)
        if a.summary:
            first = Counter(type(r.get('s0')).__name__ for r in rows)
            names = [r.get('s0') for r in rows if isinstance(r.get('s0'), str)]
            print(key, len(rows), dict(first), names[:12])
            if key == 'trigger':
                kinds = Counter(str(r['s0']['_table'].get('s0'))[:20] for r in rows if isinstance(r.get('s0'), dict) and '_table' in r['s0'])
                print('  trigger kinds', kinds.most_common(20))
            conds = Counter(s for r in rows for s in strings(r) if s.endswith('_condition'))
            print('  conditions', conds.most_common(25))
        for needle in a.row:
            hit = [r for r in rows if any(needle in s for s in strings(r))]
            keep.setdefault(needle, {})[key] = hit
            print(f'{key} {needle}: {len(hit)}')
            for r in hit[:4]:
                print('   ', json.dumps(r)[:a.width])
    if a.out:
        OUT.mkdir(parents=True, exist_ok=True)
        (OUT / a.out).write_text(json.dumps(keep, indent=1))


if __name__ == '__main__':
    main()
