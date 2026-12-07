"""Private station opening and departure controls for the packed event_ik diagnostic."""

from hashlib import sha256
import json
import os
from pathlib import Path

from za_native_station_blua_pack_preflight import SNAPSHOT, delivery


NAME = 'za-station-blua-event-plus2-01'
RUN = 'station-opening-plus2-01'
DEPARTURE_RUN = 'station-train-outcome-plus2-01'
KEY = 'station_event_constant_ingredient'
OPENING_CONTROL_SHA = '5eda140a976b1ed16d3da2315f7aaeb1dd8209dd44fe0bfed659a9d7fd268f2f'
DEPARTURE_CONTROL_SHA = 'f709456dd1689ca4d2d796f5c51e0a169a45eb2d5d60b700d5ab4d725255f0ee'
DEPARTURE_MAIN_SHA = 'eb0676210d0e02202d7f0ac3e7709955f95db053b95f0b97f66abe0dffaf3d09'
STAGE_JOB = 'paldea-unified-za-station-blua-event-stage-01'
STAGE_LOG_SHA = '0daf21a3d7ebcd2691ec6d3b280873002406020f7857f39dd250595edbddae39'
STAGE_RECEIPT_SHA = 'ff139cbebb12e337eb0eab56bbbb7ccb14f569c12a12c9a7bd24d7b576eb5b03'
ARCHIVE_SHA = '85a91ea7e743fd1debc1c282d32da52bd1f2b7c240ba0ef8dc30505b2c5d62dc'
PATCH_SHA = 'dd7a8b10c53d7434608fe03060ceea474aa66e135dbb855b55d9f6a8d1d85569'


def check_control(control):
    label = control['label']
    if label == RUN:
        stock, digest = 'unified-za-open-05.json', OPENING_CONTROL_SHA
    elif label == DEPARTURE_RUN:
        stock, digest = 'unified-za-station-train-outcome-01.json', DEPARTURE_CONTROL_SHA
    else:
        raise ValueError('Expected one exact station replay')
    original = Path(__file__).resolve().with_name(stock).read_bytes()
    if sha256(original).hexdigest() != digest:
        raise ValueError('The exact stock comparison control changed')
    baseline = json.loads(original)
    if control != (baseline | {'label': label, KEY: NAME, 'fs_read_ordinal': SNAPSHOT}):
        raise ValueError('Expected the exact stock replay with the packed layer and read snapshot')


def stage_files(root):
    from story_avatar_uniform_trace import bounded, pinned
    from za_native_station_blua_event_stage import (
        ARCHIVE_FILE, CANARY_RECEIPT_SHA, DIRECTORY_SHA, FOOTER_SHA, KIND, OWNER_PROOF, PATCH, PREFLIGHT_SHA,
        STOCK_OWNER_SHA, TOTAL_BYTES,
    )
    from za_native_trace_packs import PACK_ARCHIVE, PRIVATE

    job = PRIVATE / 'runs' / STAGE_JOB
    result = pinned(job / 'child.log', STAGE_LOG_SHA)
    released = json.loads(bounded(job / 'profile.json', 64 << 10)[0])
    if ((released['label'], released['status'], released['exit_code']) != (STAGE_JOB, 'passed', 0)
            or not all(released[key] is True for key in ('all_children_exited', 'lease_released'))
            or result != {'ingredient': NAME, 'archive_bytes': TOTAL_BYTES, 'guarded_trpfd_records': 1, 'native_started': False}):
        raise ValueError('Expected the exact completed private event stage')
    stage = pinned(root / 'receipt.json', STAGE_RECEIPT_SHA)
    archive, patch = stage['files']
    expected = {'kind': KIND, 'ingredient': NAME, 'packed_preflight_sha256': PREFLIGHT_SHA,
                'canary_receipt_sha256': CANARY_RECEIPT_SHA, 'original_owner_sha256': STOCK_OWNER_SHA,
                'source_directory_sha256': DIRECTORY_SHA, 'source_footer_sha256': FOOTER_SHA,
                'source_romfs_unchanged': True, 'new_owner': OWNER_PROOF, 'native_started': False,
                'files': [{'relative_file': ARCHIVE_FILE.as_posix(), 'logical_path': PACK_ARCHIVE,
                           'size': TOTAL_BYTES, 'sha256': ARCHIVE_SHA},
                          {'relative_file': PATCH.as_posix(), 'size': 61, 'sha256': PATCH_SHA}]}
    if stage != expected:
        raise ValueError('The sealed event archive, owner or single directory patch changed')
    return archive, patch


def checked_patch(path, row):
    from story_avatar_uniform_trace import bounded
    from za_native_station_blua_event_stage import verified_patch

    body, _ = bounded(path, row['size'])
    verified_patch(body)
    if sha256(body).hexdigest() != row['sha256']:
        raise ValueError('Private event directory patch differs from its staged digest')
    return body


def check_layer(data, root, archive, patch, before):
    from story_avatar_stock_lwb_pack_growth_qa import archive_stamp

    rel_archive, rel_patch = (Path(row['relative_file']) for row in (archive, patch))
    if ({file.relative_to(data) for file in (data / 'mods').rglob('*') if file.is_file()} != {rel_archive}
            or {file.relative_to(data) for file in (data / 'textures').rglob('*') if file.is_file()} != {rel_patch}
            or archive_stamp(root / rel_archive, archive['size']) != before
            or archive_stamp(data / rel_archive, archive['size']) != before):
        raise ValueError('Expected the sole event archive hardlink and one guarded directory record')
    checked_patch(root / rel_patch, patch)
    checked_patch(data / rel_patch, patch)


def mount(name, data):
    from story_avatar_stock_lwb_pack_growth_qa import archive_stamp, checked_archive
    from story_avatar_uniform_trace import bounded
    from za_native_scene_delivery import QA, ingredient

    if (name != NAME or data not in (QA / RUN / 'data', QA / DEPARTURE_RUN / 'data') or data.resolve(strict=True) != data
            or any((data / directory).exists() for directory in ('mods', 'textures'))):
        raise ValueError('Expected only the exact empty private event overlay root')
    if data == QA / DEPARTURE_RUN / 'data':
        main, _ = bounded(data.parent / 'save/save_0/main', 3_186_611)
        if len(main) != 3_186_611 or sha256(main).hexdigest() != DEPARTURE_MAIN_SHA:
            raise ValueError('The exact private departure seed changed')
    root = ingredient(NAME)
    archive, patch = stage_files(root)
    rel_archive, rel_patch = (Path(row['relative_file']) for row in (archive, patch))
    before = archive_stamp(root / rel_archive, archive['size'])
    checked_archive(root / rel_archive, before, archive)
    patch_bytes = checked_patch(root / rel_patch, patch)
    destination, mounted_patch = data / rel_archive, data / rel_patch
    destination.parent.mkdir(parents=True)
    mounted_patch.parent.mkdir(parents=True)
    os.link(root / rel_archive, destination)
    with mounted_patch.open('xb') as stream:
        if stream.write(patch_bytes) != len(patch_bytes):
            raise OSError('Short private event directory patch write')
    check_layer(data, root, archive, patch, before)
    return before


def verify_run(run, normalized_log, state):
    from story_avatar_stock_lwb_pack_growth_qa import checked_archive
    from story_avatar_uniform_trace import bounded
    from za_native_scene_delivery import QA, ingredient
    from za_native_station_blua_event_stage import OWNER_FNV

    if run not in (QA / RUN, QA / DEPARTURE_RUN) or run.resolve(strict=True) != run:
        raise ValueError('Expected the exact private event replay root')
    data, root = run / 'data', ingredient(NAME)
    archive, patch = stage_files(root)
    check_layer(data, root, archive, patch, state)
    checked_archive(data / archive['relative_file'], state, archive)
    check_layer(data, root, archive, patch, state)
    trace, _ = bounded(run / 'romfs-reads.log', 512 << 10)
    observed = delivery(normalized_log, trace, OWNER_FNV)
    return observed | {'passed': observed['delivery_passed'], 'staged_file_digests_match_before_and_after': True}
