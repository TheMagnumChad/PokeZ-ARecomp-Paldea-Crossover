"""Lead-only TM replays, with authenticated private-save readback."""
import json
import re
import struct
import sys
from pathlib import Path

import IJ_tms as ij
import MH_module_run as mh
from AS_run_w18_mega import inventory, pokemon_codec, read_source
from NE_seed import bag
from verify_violet_academy_party_persistence import PREFIX, STRIDE, party_block
from za_academy_area_registry import SAVE_MAIN, save_context

TRIGGER = 'ik_event/bin/trigger/map/trigger_map_t2.bin'
CALM_MIND, MUD_SLAP, GRASS_KNOT = 331, 2863, 2896
TARGETS = {'qo-tm-reuse-a01': (CALM_MIND, 1), 'qo-tm-shop-a01': (MUD_SLAP, 0),
           'qo-tm-pickup-a01': (GRASS_KNOT, 0)}


def mount(value, data):
    report = ij.mount(value, data)
    # Isolate the two routes with direct arrivals and the production trigger.
    ij.put(Path(data) / ij.MOD / TRIGGER, ij.long(ij.MOUNT_OUT / 'romfs' / TRIGGER).read_bytes(), new=False)
    return report


def quantity(raw, layout, item):
    return struct.unpack_from('<I', bag(raw, layout), item * 16 + 4)[0]


def taught(raw, layout):
    party = party_block(raw, layout, complete_slots=True)
    decode = pokemon_codec()[0]
    # Calm Mind (347) must appear on both Hoopa and Eternal Floette.
    result = []
    for slot, species in enumerate((719, 670)):
        record = decode(party[slot * STRIDE:slot * STRIDE + PREFIX])
        ij.require(record is not None and struct.unpack_from('<H', record, 8)[0] == species,
                   'The first two party members changed')
        result.append(347 in struct.unpack_from('<4H', record, 0x72))
    return result


def main(path):
    plan = json.loads(Path(path).read_bytes())
    label = plan['label']
    item, starting = TARGETS[label]
    output = mh.QA / label
    ij.require(not output.exists(), f'{label} already used')
    before = read_source()
    _, _, layout, authenticate = save_context()
    ij.require(authenticate(before[:-32]) == before[-32:] and quantity(before, layout, item) == starting,
               'TM seed failed authentication or initial quantity check')
    if starting:
        ij.require(taught(before, layout) == [False, False], 'The Calm Mind seed already knows the move')
        import run_unified_za_qa as qa
        run = qa.main
    else:
        mh.HOST_JOB, mh.HOST_DIR = 'mh-22', 'za-mh-22'
        if item == GRASS_KNOT:
            schema = Path(plan['qo_host_schema']).read_bytes()
            ij.require(ij.digest(schema) == plan['qo_host_schema_sha256'], 'Host alias schema changed')
            index = json.loads(schema)['aliases'].index('HU_TM081_GOT')
            env = {'LARECOMP_CV_SIDECAR': '1'}
        else:
            env = json.loads((ij.MOUNT_PRICE / 'manifest.json').read_bytes())['env']
        ij.PLAN = plan
        scope = mh.runner(env)
        scope['LAYERS']['w4_area_ingredient'] = 'QO_tm_run'
        sys.modules['QO_tm_run'] = sys.modules[__name__]
        run = scope['main']

    status = run(str(path))
    if status:
        return status
    saved = (output / SAVE_MAIN).read_bytes()
    ij.require(saved != before and authenticate(saved[:-32]) == saved[-32:],
               'No new authenticated in-game save')
    ij.require(quantity(saved, layout, item) == 1, f'Expected one copy of item {item} in the saved Bag')
    if starting:
        ij.require(taught(saved, layout) == [True, True], 'Both party members must learn Calm Mind')
    else:
        log = (output / 'game.log').read_text(encoding='utf-8', errors='replace')
        if item == GRASS_KNOT:
            ij.require(re.search(r'\[cv-sidecar\] installed 1 .* aliases=203\b', log),
                       'Expected the JO ds-02 cv-sidecar host')
            ij.require(re.search(rf'\[cv-sidecar\] latch alias={index} was=0\b', log),
                       'The world-pickup flag did not latch')
            ij.require(output.joinpath(SAVE_MAIN).with_suffix('.cvx').is_file(),
                       'The world-pickup sidecar was not saved')
        else:
            prices = re.findall(rf'\[shop-price\] buy .*? item={item} quantity=1 unit=(\d+)', log)
            ij.require(len(prices) == 1 and int(prices[0]) > 0
                       and inventory(before, layout)[2] - inventory(saved, layout)[2] == int(prices[0]),
                       'Expected one priced purchase and its matching wallet debit')
    print(f'{label}: authenticated save checks passed. Apply the spec’s capture checks before closing.')
    return 0


if __name__ == '__main__':
    raise SystemExit(main(Path(sys.argv[1])))
