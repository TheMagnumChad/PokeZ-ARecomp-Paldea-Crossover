"""W12: read-only probe of one species' asset closure in both games (default Pikachu pm0025_00_00).

Finds the packs owning the catalogue paths, decodes every member of those packs and names members
whose hash matches a catalogue path. Writes only under D:/.../private/w12/<game>/packs.
Usage: W12_closure_probe.py [stem]
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import W9_archive  # noqa: E402
from W9_archive import Game  # noqa: E402

OUT = Path(r'D:\Games\Paldea\pc-agent-20261114\private\w12')
W9_archive.OUT = OUT
ROOT = {'za': 'ik_pokemon/data/', 'violet': 'pokemon/data/'}


def entry_paths(key, stem):
    cat = json.loads((OUT / f'{key}-catalog-walk.json').read_text(encoding='utf-8'))
    for row in cat['f1']:
        if isinstance(row.get('f1'), str) and row['f1'].endswith(stem + '.trmdl'):
            vals = []
            for v in row.values():
                if isinstance(v, str):
                    vals.append(v)
                elif isinstance(v, list):
                    vals += [x for item in v if isinstance(item, dict) for x in item.values() if isinstance(x, str)]
            return [ROOT[key] + v for v in vals]
    return []


def main(argv):
    stem = argv[1] if len(argv) > 1 else 'pm0025_00_00'
    report = {}
    for key in ROOT:
        paths = entry_paths(key, stem)
        with Game(key) as game:
            owners = game.owners(paths)
            packs = sorted({p for v in owners.values() for p in v})
            report[key] = {'paths': {p: owners[p] for p in paths}, 'packs': {}}
            for pack in packs:
                members = game.dump_pack(pack, paths)
                report[key]['packs'][pack] = {n: (v['bytes'] if v else None) for n, v in members.items()}
    (OUT / f'closure-{stem}.json').write_text(json.dumps(report, indent=1), encoding='utf-8')
    for key, r in report.items():
        print(key, 'packs', len(r['packs']), 'members', sum(len(m) for m in r['packs'].values()))
        for pack, m in r['packs'].items():
            print('  ', pack, len(m), sum(v or 0 for v in m.values()))


if __name__ == '__main__':
    main(sys.argv)
