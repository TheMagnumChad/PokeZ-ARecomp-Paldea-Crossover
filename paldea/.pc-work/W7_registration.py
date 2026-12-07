"""Stage one name-only system-flag row without changing the original rows."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

from W9_archive import Game, fnv
from W9_flat_write import Builder, encode_guess
from probe_world_resources import _Budget, _Reader


MEMBER = 'ik_event/bin/flag/system_flag.bin'
OWNER = 'arc/ik_eventbindimension_task_point_ratedimension_task_point_rate.bin.trpak'
ORIGINAL_SHA = '769bc39ac76bb483b8b839af629966403be8cf964eb7f5ce98ea48d78ab9a3cb'
NEW_NAME = 'FSYS_RIDE_ENABLE'
STOCK_NAME = 'SYS_FLAG_TRAVEL_BAG'
STAGE = Path('D:/Games/Paldea/pc-agent-20261114/private/chatgpt/W7/registration-01')


def rows(data):
    reader = _Reader(memoryview(data), _Budget())
    if reader.root.slots != [4]:
        raise ValueError('Unexpected system flag table shape')
    positions = reader.root.vector(0, 688, required=True)
    names = []
    for position in positions:
        row = reader.table(position)
        if row.slots != [4]:
            raise ValueError('Unexpected system flag record shape')
        names.append(reader.raw_string(row.pointer(0, required=True)).decode('ascii'))
    if len(set(names)) != len(names):
        raise ValueError('Duplicate system flag name')
    return positions, names


def append_row(original):
    positions, names = rows(original)
    if NEW_NAME in names or len(original) % 4:
        raise ValueError('Cannot append the system flag')

    # The new root points straight into the untouched original table bytes.
    builder = Builder()
    builder.prepend_raw(original, 4)
    name = builder.string(NEW_NAME)
    added = builder.table(1, [(0, 'offset', name)])
    vector = builder.vector_of_offsets([len(original) - at for at in positions] + [added])
    result = builder.finish(builder.table(1, [(0, 'offset', vector)]))

    new_positions, new_names = rows(result)
    offset = len(result) - len(original)
    if (result[offset:] != original or new_positions[:-1] != [at + offset for at in positions]
            or new_names != names + [NEW_NAME]):
        raise ValueError('Original system flag rows changed')
    return result


def write_exact(path, payload):
    if path.resolve() != path or not path.is_relative_to(STAGE):
        raise ValueError('Private stage path did not resolve exactly')
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        with path.open('xb') as stream:
            stream.write(payload)
    except FileExistsError:
        pass
    if path.read_bytes() != payload:
        raise ValueError(f'Private stage mismatch at {path.name}')


def self_test():
    fixture = encode_guess({'s0': {'_vector_of_tables': 2, 'items': [
        {'s0': 'SYS_FLAG_FIRST'}, {'s0': STOCK_NAME},
    ]}})
    result = append_row(fixture)
    assert rows(result)[1] == ['SYS_FLAG_FIRST', STOCK_NAME, NEW_NAME]
    try:
        append_row(result)
    except ValueError as error:
        assert str(error) == 'Cannot append the system flag'
    else:
        raise AssertionError('Duplicate registration passed')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--stage', action='store_true')
    parser.add_argument('--self-test', action='store_true')
    args = parser.parse_args()
    self_test()
    if args.self_test:
        print('System flag append and duplicate checks passed')
        return

    with Game('za') as source:
        if source.owners([MEMBER]).get(MEMBER) != [OWNER]:
            raise ValueError('Unexpected original flag table owner')
        original = source.read(MEMBER, OWNER)
    if len(original) != 28412 or sha256(original).hexdigest() != ORIGINAL_SHA:
        raise ValueError('Unexpected original flag table bytes')
    positions, names = rows(original)
    if len(positions) != 687 or names[2] != STOCK_NAME:
        raise ValueError('Unexpected original flag inventory')
    result = append_row(original)
    relative = f'mods/w7-registration/romfs/{MEMBER}'
    manifest = {
        'member': MEMBER, 'original_owner': OWNER, 'layer_file': relative,
        'original_bytes': len(original), 'original_sha256': ORIGINAL_SHA,
        'overlay_bytes': len(result), 'overlay_sha256': sha256(result).hexdigest(),
        'original_rows': len(positions), 'overlay_rows': len(positions) + 1,
        'original_block_preserved': True, 'original_row_offsets_preserved_in_block': True,
        'entries': {STOCK_NAME: {'ordinal': 2, 'fnv1a64': f'{fnv(STOCK_NAME):016x}'},
                    NEW_NAME: {'ordinal': len(positions), 'fnv1a64': f'{fnv(NEW_NAME):016x}'}},
        'new_row_fields': ['name'], 'value_written': False,
        'native_default_verified': False, 'save_capacity_verified': False,
    }
    encoded = (json.dumps(manifest, sort_keys=True, indent=2) + '\n').encode('ascii')
    if args.stage:
        write_exact(STAGE / relative, result)
        write_exact(STAGE / 'manifest.json', encoded)
    print(json.dumps({'manifest_sha256': sha256(encoded).hexdigest(), **manifest}, sort_keys=True))


if __name__ == '__main__':
    main()
