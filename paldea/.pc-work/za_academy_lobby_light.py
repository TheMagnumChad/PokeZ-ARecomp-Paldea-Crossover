"""Compare a verified stock 2F point-light reference in the opted-in Academy lobby."""

from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from struct import pack_into

from probe_world_resources import _Budget, _Reader
from tools.compare_trinity_schemas import Schema
from verify_violet_academy_walk_runtime import completed_run
from violet_encounter_named_selectors import field_value, object_fields, object_type
from za_native_scene_delivery import QA
from za_native_station_profile_diff import MAX_FRAME_BYTES, WORK, bounded_bytes, load_control


RUN = 'academy-lobby-light-04'
BASE = 'academy-jump-gare-reload-01'
BASE_CONTROL_SHA = '64a27e2c0bedc3450df1691436504f4e765308d0bb0ff4e68fd10c73c92d5ef5'
BASE_RECEIPT_SHA = '9537bf401bb89121a4347eeb2886d2363e9af81fbe648cca5074d9b552657af9'
BASE_REGISTRY = (52204, 'f498a1e875088e869f5919164841ef72081bd1b1469b9e22cc086da2185b60aa')
BASE_MAIN_SHA = '7fde57d00bd4e93eadcf85daacb16d5298ec90b703efa0b08339bc8efbfff2af'
BASE_FRAMES = {2180: 'e04ecd5bc54d3f37bb622c90581d72e5a8d15cecdc93d0a571f5fa6e0426a7ba',
               2850: 'ddc39cb36a673b2c38c167a3d75d0b11a8a43675eeeef170105f4698a4ce876d'}
LIGHT_FIELDS = ('lightFile_p1', 'lightFile_p2', 'lightFile_p3', 'weatherTable')
HOTEL_LIGHT = ('env_interior_24h', 'env_t1_i001', 'env_t1_i001_pointlight', 'room')
PEER_ORDINAL = 40
PEER_ID = 't1_i001_4'
PEER_SCENE = 'world/ik_scene/field/area/t1_i001_4_/t1_i001_4.trscn'
PEER_LIGHT = ('env_interior_24h', 'env_t1_i001', 'env_t1_i001_4', 'room')
P3 = 'lightFile_p3'


def require(ok, message):
    if not ok:
        raise ValueError(message)


def frame(run, number):
    return run / f'data/build/frames/frame_{number:05d}.png'


def check_control(path):
    base, sha = load_control(WORK / f'unified-za-{BASE}.json')
    actual, _ = load_control(path)
    require(sha == BASE_CONTROL_SHA and base['input'] == '900:A:10'
            and base['capture_frames'] == list(BASE_FRAMES) and actual == (base | {'label': RUN}),
            'Expected only the exact matched Academy fresh Continue input and frames')


def admitted_baseline():
    run = QA / BASE
    completed_run(run, f'paldea-unified-za-{BASE}', BASE_FRAMES)
    raw = bounded_bytes(run / 'receipt.json', 64 << 10)
    require(sha256(raw).hexdigest() == BASE_RECEIPT_SHA, 'The matched Academy Continue receipt changed')
    registry = json.loads(raw)['academy_area_registry']
    save = registry['save']
    require((registry['size'], registry['sha256']) == BASE_REGISTRY and registry['complete_loose_registry_read'] is True
            and (save['initial_private_main_sha256'], save['final_private_main_sha256']) == (BASE_MAIN_SHA,) * 2
            and save['same_ordered_party'] is True and save['native_area_id_retained'] is True
            and all(sha256(bounded_bytes(frame(run, n), MAX_FRAME_BYTES)).hexdigest() == pin for n, pin in BASE_FRAMES.items()),
            'The prior Academy input, frame, lighting registry or party evidence changed')


def patch_slot(data, reader, row, peer, slot, stop):
    at = row.field(slot, 4, required=True)
    target = peer.pointer(slot, required=True)
    require(4 <= at < at + 4 <= stop <= target and reader.raw_string(target) == PEER_LIGHT[2].encode('ascii'),
            'The Academy light pointer escaped its expected range or lost its exact nonempty native 2F target')
    out = bytearray(data)
    pack_into('<I', out, at, target - at)
    return bytes(out), at


def adjust(data, reflection, stock):
    from za_academy_area_registry import AREA_ID, DATA_SHA, HOTEL_ID, SCHEMA_SHA
    from za_academy_independent_scene import SCENE

    require((len(data), sha256(data).hexdigest()) == BASE_REGISTRY and sha256(stock).hexdigest() == DATA_SHA
            and sha256(reflection).hexdigest() == SCHEMA_SHA,
            'The generated Academy registry does not reproduce the exact matched control')
    schema = Schema(reflection)
    root = object_fields(schema, schema.root_name)
    row_fields = object_fields(schema, object_type(schema, root['values'], 14, 15))
    fields = object_fields(schema, object_type(schema, row_fields['areaInfo'], 15))
    require(schema.root_name == 'ik.FieldSceneAreaArray' and tuple(root) == ('values',) and root['values']['id'] == 0
            and tuple(fields[key]['id'] for key in LIGHT_FIELDS) == (17, 18, 19, 20)
            and all(fields[key]['type']['base_type'] == 13 for key in LIGHT_FIELDS),
            'The native lighting slots do not match the sealed reflection')

    def rows(payload, count):
        reader = _Reader(memoryview(payload), _Budget())
        roots = reader.root.vector(0, count, required=True)
        require(len(roots) == len(set(roots)) == count, 'The exact Academy registry row count changed')
        return reader, roots, [reader.table(at).child(row_fields['areaInfo']['id'], required=True) for at in roots]

    def val(row, key):
        return field_value(row, fields[key])['value']

    reader, roots, info = rows(data, 126)
    _, original_roots, _ = rows(stock, 125)
    hotel, peer, academy = info[37], info[PEER_ORDINAL], info[-1]
    growth = len(data) - len(stock)
    require(roots[:-1] == [at + growth for at in original_roots] and data[growth + 4:] == stock[4:]
            and tuple(val(row, 'areaName') for row in (hotel, peer, academy)) == (HOTEL_ID, PEER_ID, AREA_ID)
            and val(academy, 'scenePath') == SCENE and val(peer, 'scenePath') == PEER_SCENE,
            'The exact Academy and original Hotel room rows changed')
    require(tuple(val(hotel, key) for key in LIGHT_FIELDS) == tuple(val(academy, key) for key in LIGHT_FIELDS) == HOTEL_LIGHT
            and tuple(val(peer, key) for key in LIGHT_FIELDS) == PEER_LIGHT
            and all(tuple(val(row, key) for key in ('areaCategory', 'areaType', 'isRoom')) == ('room', 4, True)
                    for row in (hotel, peer, academy)),
            'The stock Hotel 2F nonempty point-light policy changed')
    changed, at = patch_slot(data, reader, academy, peer, fields[P3]['id'], growth + 4)
    _, after_roots, after = rows(changed, 126)
    require(after_roots == roots and changed[:at] == data[:at] and changed[at + 4:] == data[at + 4:]
            and changed != data and changed[growth + 4:] == stock[4:]
            and after[-1].pointer(fields[P3]['id'], required=True) == peer.pointer(fields[P3]['id'], required=True)
            and tuple(val(after[-1], key) for key in LIGHT_FIELDS) == PEER_LIGHT,
            'The room-local light changed more than one typed Academy field')
    return changed, {'area': AREA_ID, 'field': P3, 'before': HOTEL_LIGHT[2], 'after': val(peer, P3),
                     'stock_peer_area': PEER_ID, 'stock_peer_ordinal': PEER_ORDINAL, 'stock_peer_policy': 'exact_nonempty_reference',
                     'exact_unchanged_stock_rows': 125, 'only_academy_light_field_changed': True,
                     'retained_ambient_scene_light_and_weather': [*HOTEL_LIGHT[:2], HOTEL_LIGHT[3]],
                     'base_runtime_receipt_sha256': BASE_RECEIPT_SHA, 'baseline_registry_sha256': BASE_REGISTRY[1]}


def run_control():
    path = Path(__file__).with_name(f'unified-za-{RUN}.json')
    check_control(path)
    admitted_baseline()
    from run_unified_za_qa import main

    return main(path)


if __name__ == '__main__':
    cli = ArgumentParser(description=__doc__)
    cli.parse_args()
    raise SystemExit(run_control())
