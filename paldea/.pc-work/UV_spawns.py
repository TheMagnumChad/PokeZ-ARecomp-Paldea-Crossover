"""Project the separately packed Violet Area Zero points through W5 and W16."""
import argparse
from collections import Counter
from functools import lru_cache
from hashlib import sha256
from math import ceil, floor
from time import monotonic

import AO_build_spawns as ao
import W5D_build_spawns as w5
from UF_doors import ce, oy
from sv_source import fixture_or_selected

STAGE = fixture_or_selected().workspace(oy.PRIVATE) / 'uv-az-spawns-01'
POINTS = 'world/data/encount/point_data/point_data/encount_data_atlantis'


def project():
    donor = fixture_or_selected()
    if donor.edition != 'violet':
        raise ValueError('UV encounter projection requires Violet')
    with w5.source_game(donor) as game:
        raw, schema = (game.read_required(POINTS + ext) for ext in ('.bin', '.bfbs'))
        source, provenance = ao.regions(game, ['paldea'], with_owners=True)
    budget = ao._Budget()
    budget.deadline = monotonic() + 30
    points = ao.point_rows(raw, budget, ao.parser_contract(ao.PointSchema(schema)))
    w12 = w5.w12_inputs()
    admit = w5.admission(w12['remap'], w12['catalog_forms'], w12['remap_forms'])
    roster = source['paldea'][1]
    index = ao.roster_index(roster, {}, w12['remap'], w12['catalog_forms'], donor.edition, admit)
    stems = w5.w16_stems()
    pick = lru_cache(maxsize=None)(lambda *args: ao.pool_at(index, *args))
    rows, pools, misses = [], {}, Counter()
    keys = set()
    count = 0
    for ordinal, (xyz, levels, selectors) in enumerate(points):
        count += 1
        if selectors[0] != 23:
            raise ValueError(f'Unexpected Area Zero selector {selectors}')
        pool, withheld = pick(*selectors, max(1, ceil(levels[0])), min(100, floor(levels[1])))
        misses.update(reason for reason, _ in withheld)
        admitted = tuple(row for row in pool if f'{row[1]:04d}_{row[2]:02d}_00' in stems)
        misses['w16_stem_unavailable'] += len(pool) - len(admitted)
        if admitted:
            keys.update((row[1], row[2]) for row in admitted)
            rows.append((ordinal, *xyz, selectors, pools.setdefault(admitted, len(pools))))
    if not rows or not keys:
        raise ValueError('No admitted Violet Area Zero encounters')
    projection = ce.json_bytes(dict(area='p1_az0b', pools=list(pools), points=rows))
    report = dict(kind='uv_az_spawn_projection', edition=donor.edition, area='p1_az0b',
                  source=donor.identity(), point_sha256=sha256(raw).hexdigest(),
                  point_schema_sha256=sha256(schema).hexdigest(), roster_sources=provenance,
                  w12=w12['receipts'], w16=w5.w16_coverage(keys, stems), source_points=count,
                  projected_points=len(rows), pools=len(pools), withheld=dict(misses),
                  native_enabled=False, files={'projection.json': {
                      'sha256': sha256(projection).hexdigest(), 'size': len(projection)}})
    return projection, report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode', choices=('stage', 'check'))
    args = parser.parse_args()
    projection, report = project()
    from UF_replay import write_once

    files = {'projection.json': projection, 'manifest.json': ce.json_bytes(report)}
    if args.mode == 'stage':
        STAGE.mkdir(parents=True, exist_ok=True)
        for name, body in files.items():
            write_once(STAGE / name, body)
    if any((STAGE / name).read_bytes() != body for name, body in files.items()):
        raise ValueError('The Area Zero W5 projection changed')
    print(f'{report["projected_points"]}/{report["source_points"]} points, '
          f'{report["pools"]} pools, {report["w16"]["covered"]} W16 species/forms')


if __name__ == '__main__':
    main()
