"""Verify a staged packed Hotel image and its exact read in the stock host."""

from hashlib import sha256
from io import BytesIO
import json

from story_avatar_stock_lwb_pack_growth_stage import stamp
from story_avatar_uniform_trace import bounded
from violet_scene_dependencies import span
from za_hotel_packed_image import NAMED, PACK_ARCHIVE, START, STOCK, entries
from za_native_named_hotel_child import KEY as LOOSE_KEY, NAME as LOOSE_NAME, check_control
from za_native_scene_delivery import QA, contiguous_coverage, fnv_words, ingredient, trace_rows
from za_native_station_blua_pack_preflight import DIRECTORY_PATH


KEY = 'packed_hotel_image'
MODE = {STOCK: 'stock_child_control', NAMED: 'named_child'}


def control_image(control):
    label = control.get(KEY)
    if label not in MODE or control.get('label') != label or LOOSE_KEY in control:
        raise ValueError('Expected only one exact packed Hotel replay')
    stock = dict(control)
    del stock[KEY]
    stock.update(label=LOOSE_NAME)
    stock[LOOSE_KEY] = LOOSE_NAME
    check_control(stock)
    return label


def verified_files(control):
    label = control_image(control)
    root = ingredient(label)
    receipt, _ = bounded(root / 'receipt.json', 16 << 10)
    row = json.loads(receipt)
    job = f"paldea-unified-za-{label.removesuffix('-01')}-stage-02"
    profile, _ = bounded(QA.parent / 'runs' / job / 'profile.json', 64 << 10)
    latest, _ = bounded(QA.parent / 'runs' / job / 'child.log', 64 << 10)
    profile, latest = json.loads(profile), json.loads(latest)
    if (profile.get('label') != job or profile.get('status') != 'passed' or profile.get('exit_code') != 0
            or not all(profile.get(key) is True for key in ('all_children_exited', 'lease_released'))
            or latest != row | {'image_staged': True, 'native_activation_verified': False}
            or row.get('kind') != 'za_private_packed_hotel_image'
            or row['pack']['mode'] != MODE[label] or row['original_source_unchanged'] is not True):
        raise ValueError('The exact completed private image stage is required')
    image = root / 'romfs.bin'
    original = stamp(image.stat())
    if (image.resolve(strict=True) != image or original[2:] != (row['image_bytes'], row['image_mtime_ns'])
            or any((root / name).exists() for name in ('romfs', 'mods'))):
        raise ValueError('The exact direct packed image changed')
    file_map = entries(image)
    for path in (DIRECTORY_PATH, PACK_ARCHIVE):
        if file_map[path] != tuple(row['resolved_files'][path]):
            raise ValueError('The private image file offset or size changed')
    archive_at, _ = file_map[PACK_ARCHIVE]
    directory_at, directory_size = file_map[DIRECTORY_PATH]
    pack_size = row['pack']['new_padded_pack_bytes']
    with image.open('rb') as stream:
        catalogue = span(stream, directory_at, directory_size, 0, original[2])
        payload = span(stream, archive_at + START, pack_size, 0, original[2])
    if (sha256(catalogue).hexdigest() != row['catalogue']['sha256']
            or sha256(payload).hexdigest() != row['pack']['new_pack_sha256']
            or fnv_words(payload) != row['room_pack_fnv_words'] or stamp(image.stat()) != original):
        raise ValueError('The catalogue or packed Hotel member changed before boot')
    return root, (image, original, row)


def verify_run(run, log, state):
    image, original, stage = state
    if stamp(image.stat()) != original or any((run / 'data' / folder).exists() for folder in ('mods', 'textures')):
        raise ValueError('The exact private image or sole direct delivery changed')
    trace, _ = bounded(run / 'romfs-reads.log', 512 << 10)
    rows = list(trace_rows(BytesIO(trace)))
    pack_size = stage['pack']['new_padded_pack_bytes']
    catalogue_size = stage['catalogue']['bytes']
    directory_ranges = [(at, at + count) for path, at, count, _ in rows
                        if path == DIRECTORY_PATH.encode('ascii') and count and at + count <= catalogue_size]
    pack_range = (PACK_ARCHIVE.encode('ascii'), START, pack_size)
    pack_ordinals = [i for i, rec in enumerate(rows, 1) if rec[:3] == pack_range]
    marker = f'[fs]   {PACK_ARCHIVE} +{START:x} {pack_size:x} {stage["room_pack_fnv_words"]}'
    return {'catalogue_exact_extent_read': contiguous_coverage(directory_ranges) == catalogue_size,
            'full_packed_room_ordinals': pack_ordinals, 'native_room_fingerprint_verified': marker in log.splitlines(),
            'original_unlist_absent': "files the mods have taken out of the packs' list" not in log,
            'native_scene_change_requires_render_review': True, 'independent_region_activation_verified': False}
