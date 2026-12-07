"""W12: Scarlet/Violet time-of-day spawn rules per species, translated to Z-A spawn conditions.

Source: the selected SV wild encounter tables with their shipped schema (Paldea `pokedata`, Kitakami
`pokedata_su1`, Blueberry `pokedata_su2`; each row has a TimeTable {morning, noon, evening, night}, an
EnableTable {land, up_water, underwater, air1, air2}, biomes and version flags). Scarlet/Violet has no
per-species weather rule in these tables, so weather stays a Z-A design choice.
Z-A side: spawner rows gate on `time_noon_condition` / `time_night_condition` (op 0, no params) and
`weather_condition` (op 1 = is, 2 = is not; sunny, clear_sunny, rainbow, rain), read from
pokemon_spawner_data. Translation per species (union over all its SV rows):
  appears at night but never by day      -> time_night_condition
  appears by day but never at night       -> time_noon_condition
  both, or no SV wild rows                -> no time condition
Species past #1010 are keyed by their Z-A slot (species-remap-01.json), as the spawn tables need.
Edition-aware (ChatGPT AZ): each row's versiontable {A: Scarlet, B: Violet} is checked BEFORE the union, so the
time and movement (media) summary only uses rows the selected edition spawns; rows of the other edition only
are counted in `other_edition_rows`. -01 unioned both editions.
The configured source determines the edition and is recorded in the receipt. --edition checks that selection.
An explicit --fixture permits testing either edition's masks against the retained Violet image.
Writes D:/Games/Paldea/pc-agent-20261114/private/w12/spawn-conditions-02-<edition>.json.
Tera Python. Usage: W12_spawn_conditions.py [--edition violet|scarlet | --config C --launcher-root L]
"""
import argparse
import collections
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from W9_archive import Game  # noqa: E402
from W9_flat import Schema  # noqa: E402
from sv_source import VERSION_KEY, fixture_or_selected, selected

PRIVATE = Path(r'D:\Games\Paldea\pc-agent-20261114\private\w12')
TABLES = {'paldea': 'pokedata', 'kitakami': 'pokedata_su1', 'blueberry': 'pokedata_su2'}
DAY = ('morning', 'noon', 'evening')


def out_path(edition, source=None):
    source = source or fixture_or_selected()
    return source.workspace(PRIVATE) / ('spawn-conditions-02-%s.json' % edition)


def edition_arg(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('--edition', choices=sorted(VERSION_KEY))
    ap.add_argument('--config')
    ap.add_argument('--launcher-root')
    ap.add_argument('--fixture', action='store_true')
    a = ap.parse_args(argv)
    source = (selected(a.config, a.launcher_root, fixture=a.fixture)
              if a.config or a.launcher_root or a.fixture else fixture_or_selected())
    edition = a.edition or source.edition
    if edition != source.edition and not (a.fixture and not source.game):
        ap.error(f'SV source is {source.edition}, expected {edition}')
    return edition, source


def main(argv=None):
    edition, source = edition_arg(argv)
    vkey = VERSION_KEY[edition]
    other = 0
    remap = json.loads((source.workspace(PRIVATE) / 'species-remap-01.json').read_text(encoding='utf-8'))['map']
    per = collections.defaultdict(lambda: {'times': set(), 'regions': set(), 'media': set(), 'rows': 0})
    with Game('sv', source=source) as game:
        for region, stem in TABLES.items():
            base = 'world/data/encount/pokedata/%s/%s_array' % (stem, stem)
            schema = Schema(game.read(base + '.bfbs'))
            rows = schema.decode(game.read(base + '.bin'), enum_names=False)['values']
            for r in rows:
                if not (r.get('versiontable') or {}).get(vkey):
                    other += 1
                    continue
                key = (int(r['devid']), int(r.get('formno') or 0))
                p = per[key]
                p['rows'] += 1
                p['regions'].add(region)
                p['times'].update(t for t, on in (r.get('timetable') or {}).items() if on)
                p['media'].update(m for m, on in (r.get('enabletable') or {}).items() if on)
    out = {}
    counts = collections.Counter()
    for (dev, form), p in sorted(per.items()):
        night = 'night' in p['times']
        day = any(t in p['times'] for t in DAY)
        cond = 'time_night_condition' if night and not day else 'time_noon_condition' if day and not night else None
        counts[cond] += 1
        za_dev = remap.get(str(dev), dev)
        out['%d-%d' % (za_dev, form)] = {'sv_dev': dev, 'form': form, 'sv_times': sorted(p['times']),
                                         'za_time_condition': cond, 'regions': sorted(p['regions']),
                                         'media': sorted(p['media']), 'sv_rows': p['rows']}
    dest = out_path(edition, source)
    dest.write_text(json.dumps({'about': __doc__.strip().splitlines()[0],
                                'edition': edition, 'versiontable_key': vkey, 'source_image': source.edition,
                                'sv_identity': source.identity(), 'other_edition_rows': other,
                                'za_condition_format': {'time_noon_condition': {'condition': 'time_noon_condition', 'op': 0, 'param': None},
                                                        'time_night_condition': {'condition': 'time_night_condition', 'op': 0, 'param': None}},
                                'species': out}, indent=1), encoding='utf-8')
    print(json.dumps({'edition': edition, 'other_edition_rows': other, 'species_forms': len(out), 'conditions': {str(k): v for k, v in counts.items()}, 'file': str(dest)}))


if __name__ == '__main__':
    main()
