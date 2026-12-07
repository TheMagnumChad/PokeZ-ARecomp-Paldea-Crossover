"""Run one private English Academy place-label trial from the real evolved save."""

from hashlib import sha256
from pathlib import Path

from verify_violet_academy_walk_runtime import completed_run
from violet_scene_dependencies import Archive, _Budget, archive_members, fnv
from violet_scene_room_family import read_member
from violet_scene_stage import source_stamp
from za_academy_area_registry import SAVE_MAIN, verify_save
from za_academy_evolution_qa import COMMIT, SCENE, require
from za_academy_independent_scene import MODE, PLACE_LABEL_RUN
from za_academy_place_label import ACADEMY_SAVE_PINS, ACADEMY_SUBAREA, ACADEMY_TEXT, IMAGE, LEAF_LIMIT, append_academy
from za_native_hotel_saved_pose_compare import released_report
from za_native_scene_delivery import QA, recent_digest_coverage
from za_native_station_profile_diff import MAX_FRAME_BYTES, MAX_LOG_BYTES, WORK, bounded_bytes, load_control
from za_native_trace_packs import PACK_ARCHIVE, trace_path, trace_rows


PREFLIGHT = 'paldea-za-academy-place-label-01'
PREFLIGHT_SHA = '26220928accd222f952112dafa2b77862961c54047be9a414f806fa71ff52898'
COMMIT_MAIN_SHA = '3dc989f3d51757fbcca7792082d60bcb17e82ba2260059e5f9cfc9e353dc9a40'
WALK_CONTROL_SHA = 'cb26892eb360aaab9586baa6534f374d80d269903bed9bb47c76f86c1c0da3fc'
OWNER = 'arc/ik_messagedatEnglishcommonplace_name.tbl.trpak'
OWNER_RANGE = (2_654_000_896, 12_784)
STEM = 'ik_message/dat/English/common/place_name'
LAYER = Path('mods/academy-place-label/romfs')
FRAMES = [2180, 3260, 3650, 3900, 4230]
EXPECTED = {
    STEM + '.dat': ('8c89e02178ea38f65fd23b113e671b421c789260d7bf2420a540466ad600e2ee',
                    '303594668c94b97530b61a2f5206095be9a64e0c8aaaa332421995f49a88a9ef', 10772),
    STEM + '.tbl': ('0b580b8b20833cc24903321f970f10be4f18ae91cdfe8cd77b18071c62d0131c',
                    '2701c14604d85a1f0012ea730685c736375bc0a2d5fd8ae1bfbfca1bbb88fa2a', 9036),
}


def check_control(control):
    walk, pin = load_control(WORK / 'unified-za-academy-own-scene-walk-01.json')
    require(pin == WALK_CONTROL_SHA and walk['input'] == '900:A:10,2460:STICK_LEFT:20,2990:X:10,3360:R:10,3710:A:10',
            'Expected the verified Academy Save-menu route')
    expected = walk | {'label': PLACE_LABEL_RUN, 'qa_save_seed': COMMIT, 'capture_frames': FRAMES,
                       'input': '900:A:10,2990:X:10,3360:R:10', 'fs_read_ordinal': 715}
    require(control == expected, 'Expected exactly the isolated Academy label preview without Save confirmation')


def checked_copy(run, source, prior):
    require(run == QA / PLACE_LABEL_RUN, 'Expected only the isolated label preview directory')
    control, _ = load_control(WORK / f'unified-za-{COMMIT}.json')
    completed_run(QA / COMMIT, f'paldea-unified-za-{COMMIT}', control['capture_frames'])
    p = QA / COMMIT / 'receipt.json'
    outcome = prior.get('academy_evolution', {})
    require(sha256(bounded_bytes(p, 64 << 10)).hexdigest() == ACADEMY_SAVE_PINS[1]
            and outcome.get('passed') is True and outcome.get('native_commit_verified') is True
            and outcome.get('independent_scene_and_native_area_verified') is True
            and outcome.get('lead_after') == [362, 0, 42] and outcome.get('final_main_sha256') == COMMIT_MAIN_SHA,
            'Expected the exact progression-bearing original Academy commit')
    _, seed = exact_copy_for_label(run, source)
    require(sha256(seed).hexdigest() == COMMIT_MAIN_SHA, 'The independent progressed seed differs from the sealed source')
    return COMMIT_MAIN_SHA


def exact_copy_for_label(run, source):
    require(source == QA / COMMIT / 'save', 'Expected only the exact prior Academy commit')
    original, copied = source / 'save_0/main', run / SAVE_MAIN
    require(all(path.resolve(strict=True) == path for path in (original, copied)) and not copied.samefile(original),
            'Expected an independent private main copy')
    seed = bounded_bytes(original, 4 << 20)
    require(bounded_bytes(copied, 4 << 20) == seed, 'The independent progressed main differs from its original')
    return copied, seed


def payloads():
    prior = released_report(PREFLIGHT, PREFLIGHT_SHA)
    require(prior['status'] == 'exact_hotel_label_and_isolated_append_verified_in_memory'
            and prior['stock_message_records_preserved'] == 284 and prior['hotel_message_ordinal'] == 219
            and prior['optional_tail_preserved'] is True and prior['academy_message_ordinal'] == 284
            and prior['academy_label'] == ACADEMY_SUBAREA and prior['academy_english_name'] == ACADEMY_TEXT
            and prior['place_name_owner_candidates'] == [{'owner': OWNER, 'offset': OWNER_RANGE[0], 'width': OWNER_RANGE[1],
                'path_stem': STEM, 'whole_reads': {COMMIT: [703], 'supplied-hotel-enter-01': [702]}}]
            and prior['files'] == [{'path': path, 'stock_sha256': old, 'candidate_sha256': new, 'candidate_bytes': size}
                                   for path, (old, new, size) in EXPECTED.items()],
            'The exact real place-name preflight changed')
    stamp = source_stamp(IMAGE)
    budget = _Budget()
    keys = {fnv(path): [OWNER] for path in EXPECTED}
    require(len(keys) == 2 and archive_members(IMAGE, stamp[0], keys, budget) == keys,
            'Expected exactly one original owner for both place-name leaves')
    with IMAGE.open('rb') as stream:
        archive = Archive(IMAGE, stream, budget)
        require(archive.packs.get(fnv(OWNER)) == OWNER_RANGE, 'The original place-name owner extent changed')
        archive.read_pack(OWNER, maximum_width=OWNER_RANGE[1])
        old = []
        for path, (old_sha, _, _) in EXPECTED.items():
            _, data, reason = read_member(archive, OWNER, fnv(path), LEAF_LIMIT)
            require(not reason and data is not None and sha256(data).hexdigest() == old_sha,
                    'The original place-name leaf changed')
            old.append(data)
    require(set(archive.opened) == {OWNER} and archive.total_read == OWNER_RANGE[1] and source_stamp(IMAGE) == stamp,
            'The original place-name input changed or source scope grew')
    dat, tbl, proof = append_academy(*old, 'msg_place_name_max')
    result = dict(zip(EXPECTED, (dat, tbl), strict=True))
    require(all((sha256(data).hexdigest(), len(data)) == EXPECTED[path][1:] for path, data in result.items())
            and all(proof[key] == prior[key] for key in proof), 'The isolated candidate did not reproduce its sealed preflight')
    return result


def mount(data):
    require(data == QA / PLACE_LABEL_RUN / 'data' and data.resolve(strict=True) == data and not (data / LAYER.parent).exists(),
            'Expected only a fresh private English label overlay')
    staged = payloads()
    for name, raw in staged.items():
        dest = data / LAYER / name
        dest.parent.mkdir(parents=True, exist_ok=True)
        with dest.open('xb') as file:
            file.write(raw)
    return {name: {'sha256': sha256(raw).hexdigest(), 'size': len(raw)} for name, raw in staged.items()}


def verify_run(run, registry, seed, messages):
    require(run == QA / PLACE_LABEL_RUN and registry['mode'] == MODE and registry['complete_loose_registry_read'] is True
            and registry['independent_scene'] == SCENE and set(messages) == set(EXPECTED),
            'Expected the exact independent Academy render, collision and registry')
    check = verify_save(run, seed, party_seed=QA / COMMIT / SAVE_MAIN)
    require(all(check[key] is True for key in ('native_area_id_retained', 'same_ordered_party',
                'final_native_authentication_verified', 'final_main_matches_input')), 'The progressed Academy seed changed')
    with trace_path(run / 'romfs-reads.log').open('rb') as stream:
        reads = list(trace_rows(stream))
    log = bounded_bytes(run / 'game.log', MAX_LOG_BYTES).decode('utf-8', errors='replace').replace('\r\n', '\n')
    delivery = {}
    for logical, witness in messages.items():
        target = run / 'data' / LAYER / logical
        raw = bounded_bytes(target, LEAF_LIMIT)
        require(target.resolve(strict=True) == target
                and (sha256(raw).hexdigest(), len(raw)) == (witness['sha256'], witness['size']) == EXPECTED[logical][1:],
                'A private staged message leaf changed')
        ordinals = [i for i, (path, at, size, _) in enumerate(reads, 1)
                    if (path, at, size) == (logical.encode('ascii'), 0, len(raw))]
        matched, mismatch = recent_digest_coverage(log, logical, raw, {(0, len(raw))})
        require(ordinals and not mismatch and matched == len(raw), 'A complete exact label-leaf runtime read/digest was not observed')
        delivery[logical] = {'whole_reads': ordinals, 'runtime_digest_verified': True, **witness}
    frames = {str(frame): sha256(bounded_bytes(run / f'data/build/frames/frame_{frame:05d}.png', MAX_FRAME_BYTES)).hexdigest()
              for frame in FRAMES}
    return {**check, 'passed': True, 'delivery': delivery, 'screenshots_sha256': frames, 'visual_label_review_required': True,
            'original_message_records_preserved': 284,
            'original_archive_owner_whole_reads': [i for i, (path, at, count, _) in enumerate(reads, 1)
                                                    if (path, at, count) == (PACK_ARCHIVE.encode('ascii'), *OWNER_RANGE)]}
