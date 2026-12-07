"""W4 (Claude-2): read-only inventory of Violet 4.0.0 pack names that belong to field areas.

Reads only the pack directory (arc/data.trpfd names + arc/data.trpfs offsets) of the private
Violet romfs image. Writes the full name list to the private D: area; prints only counts.
No game launch, no lock, no saves.
"""
from collections import Counter, defaultdict
import json
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from probe_world_resources import DATA, read_metadata, _Budget

from sv_source import fixture_or_selected

SOURCE = fixture_or_selected()
OUT = SOURCE.workspace(Path(r'D:\Games\Paldea\pc-agent-20261114\private\claude2')) / f'W4-{SOURCE.edition}-area-inventory-01.json'
FIELDISH = re.compile(r'world|field|scene|area|terrain|collision|navmesh|placement|encount', re.I)


def area_key(name):
    # Group by the first path-like token that looks like an SV area/town/room code.
    stem = name.removeprefix('arc/').removesuffix('.trpak')
    m = re.search(r'(?:^|[/_])((?:a|c|d|t|p|su|ex|b)\d{1,2}(?:_[a-z]\d{2,3})*)(?=[/_.]|$)', stem)
    return m.group(1) if m else '(other)'


def main():
    budget = _Budget()
    report = read_metadata(SOURCE.romfs, budget, select_packs=lambda name: bool(FIELDISH.search(name)))
    rows = report['selected_pack_metadata']
    groups = defaultdict(list)
    for name, at, width in rows:
        groups[area_key(name)].append((name, at, width))
    kinds = Counter(Path(n.removesuffix('.trpak')).suffix or '(none)' for n, _, _ in rows)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps({
        'image_size': report['stat'].st_size, 'named_pack_count': report['named_pack_count'],
        'fieldish_pack_count': len(rows), 'kinds': dict(kinds),
        'groups': {k: sorted(v) for k, v in sorted(groups.items())},
    }, indent=1), encoding='utf-8')
    print(json.dumps({'named_packs': report['named_pack_count'], 'fieldish': len(rows),
                      'groups': len(groups), 'top_kinds': kinds.most_common(12),
                      'largest_groups': [(k, len(v)) for k, v in sorted(groups.items(), key=lambda kv: -len(kv[1]))[:40]],
                      'out': str(OUT)}, indent=1))


if __name__ == '__main__':
    main()
