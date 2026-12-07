"""Stage TM town gates over IJ tm-04, preserving the rest of the layer."""
import json
import sys

import CH_native as ch
import IJ_tms as ij
import W6C_flat as flat
import W6C_trigger as trigger
from DD_progress_flags import BADGES, STORY
from W9_flat_write import Builder

SOURCE = ij.ROOT / 'tm-04'
STAGE = ij.ROOT / 'tm-05'
MEMBER = 'romfs/' + ch.LINEUP
SORT_TAG = 0x51400000


def town_flag(town):
    kind = ij.STORE_TOWNS[town]
    if kind is None:
        return STORY['treasure_hunt']
    flag, = (name for name in BADGES if name.endswith('_' + kind.upper()))
    return flag


def gated_lineups(raw, stores):
    gates = {site['shop'] + '_lineup': town_flag(town) for town, site in stores.items()}
    positions = flat._rows(raw)
    original = list(ch.lineup_rows(raw))
    ij.require(set(gates) <= {name for name, _ in original}, 'TM lineup missing')
    builder = Builder()
    builder.prepend_raw(raw, 8)
    base = builder.offset()
    rows, expected = [], []
    for position, (name, items) in zip(positions, original, strict=True):
        ij.require(all(sort < SORT_TAG for _, sort, _ in items), f'Stock row uses QU sort range: {name}')
        if name not in gates:
            rows.append(base - position)
            expected.append((name, items))
            continue
        flag = gates[name]
        predicate = builder.table(3, [
            (0, 'offset', builder.string('flag_condition')),
            (1, 'I', 1),
            (2, 'offset', builder.vector_of_offsets([builder.string(flag)])),
        ])
        for _ in range(2):
            predicate = builder.table(1, [(0, 'offset', builder.vector_of_offsets([predicate]))])
        condition = builder.vector_of_offsets([predicate])
        ij.require(all(item and 900 < sort < 1200 and not flags for item, sort, flags in items),
                   f'Unexpected source TM row in {name}')
        marked = [(item, sort | SORT_TAG, [flag]) for item, sort, _ in items]
        entries = [builder.table(3, [(0, 'I', item), (1, 'I', sort), (2, 'offset', condition)])
                   for item, sort, _ in marked]
        rows.append(builder.table(2, [(0, 'offset', builder.string(name)),
                                      (1, 'offset', builder.vector_of_offsets(entries))]))
        expected.append((name, marked))
    output = builder.finish(builder.table(1, [(0, 'offset', builder.vector_of_offsets(rows))]))
    ij.require(list(ch.lineup_rows(output)) == expected, 'TM lineup readback differs')
    buf = ch.Buf(output)
    for pos, (name, _) in zip(flat._rows(output), expected, strict=True):
        if name in gates:
            for item in trigger._vec(buf, buf.table(pos), 1):
                group, = trigger._vec(buf, buf.table(item), 2)
                element, = trigger._vec(buf, buf.table(group), 0)
                predicate, = trigger._vec(buf, buf.table(element), 0)
                ij.require(trigger._u32(buf, buf.table(predicate), 1) == 1, 'TM gate must require true')
    return output


def build():
    manifest = ij.checked(SOURCE)
    lineup = gated_lineups(ij.long(SOURCE / MEMBER).read_bytes(), manifest['stores'])
    manifest['files'][MEMBER] = ij.digest(lineup)
    manifest.update(revision=STAGE.name, tm_town_gates={t: town_flag(t) for t in manifest['stores']},
                    tm_stock_host='mh-41')
    return manifest, lineup


def stage():
    ij.require(not STAGE.exists(), 'QU stage already exists')
    manifest, lineup = build()
    for rel in manifest['files']:
        body = lineup if rel == MEMBER else ij.long(SOURCE / rel).read_bytes()
        ij.put(STAGE / rel, body)
    ij.put(STAGE / 'manifest.json', ij.encode_json(manifest))
    check()


def check():
    manifest, lineup = build()
    ij.require(ij.checked(STAGE) == manifest and ij.long(STAGE / MEMBER).read_bytes() == lineup,
               'Staged TM gates differ')
    count = sum(len(row['tms']) for row in manifest['stores'].values())
    print(f'{STAGE.name}: {count} listings across {len(manifest["stores"])} gated stores')


if __name__ == '__main__':
    {'stage': stage, 'check': check}[sys.argv[1]]()
