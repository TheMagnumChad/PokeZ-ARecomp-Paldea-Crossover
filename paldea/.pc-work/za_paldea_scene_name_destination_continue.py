"""Requalify the settled Poco SceneRoot on a fresh Continue from native destination row 195."""

from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import sys
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import za_paldea_scene_name_registry as registry
import za_poco_private_destination_qa as destination
from verify_violet_academy_walk_runtime import scoped_readback


arrival, draw, replay, require, scene = (destination.arrival, destination.draw, destination.replay,
                                         destination.require, destination.scene)
RUN = 'poco-dest-continue-01'
SEED = destination.observer.RETRY_RUN
SOURCE = replay.QA / SEED
MAIN_SHA = destination.ARRIVAL_MAIN_SHA
NATIVE, CHILD, PROFILE = (destination.ARRIVAL_NATIVE_SHA, destination.ARRIVAL_CHILD_SHA,
                          destination.ARRIVAL_PROFILE_SHA)
FRAMES = registry.player.FRAMES


def admission():
    child = destination.admitted_native_arrival()
    chosen, saved = child['native_selection'], child['save']
    require((chosen['original_index'], chosen['runtime_rows'], chosen['classification']) == (195, 196, 'poco')
            and chosen['native_accepted'] is chosen['selected_private_poco'] is True
            and all(saved[name] is True for name in ('native_save_changed', 'saved_poco_area', 'same_ordered_party',
                                                    'numbered_scene_and_collider_delivered', 'verified_committed_poco_arrival')),
            'The released unforced and authenticated Poco arrival changed.')
    travel, layout, labels, witness = destination.admitted_inputs(True, english_label=False)
    require(travel['label'] == SEED and not labels and witness is None
            and len(layout) == len(child['private_file_delivery']) == 11
            and all((name, size, digest) == (row['logical_path'], row['expected_bytes'], row['mounted_sha256'])
                    for (name, _, _, size, digest), row in zip(layout, child['private_file_delivery'], strict=True)),
            'The exact closed destination fixture no longer agrees with the sealed route layout.')
    offsets = tuple((logical, relative, size, digest) for logical, relative, _, size, digest in layout)
    worlds, overrides = offsets[:9], offsets[9:]
    require({name for name, *_ in overrides} == {destination.observer.fixture.jump.PATH,
                                               destination.observer.fixture.building.MAP_BUILDING}
            and len({name for name, *_ in worlds}) == 9
            and {scene.REGISTRY, scene.SCENE, scene.NUMBERED, scene.COLLIDER} <= {name for name, *_ in worlds}
            and all(relative.parts[0] == 'mods' and len(str(replay.QA / RUN / 'data' / relative)) < 248
                    for _, relative, *_ in worlds)
            and all(row['complete_native_read_range'] or row['logical_path'] == scene.SCENE
                    for row in child['private_file_delivery'][:9]), 'The sealed nine-file world-only boundary changed.')
    return worlds, tuple(relative for _, relative, *_ in overrides)


def plan():
    saved = registry.plan()
    require(saved.pop('poco_gare_continue') is True and saved.pop('poco_terrain_ingredient') == scene.OUTDOOR_MODE
            and saved['input'] == '900:A:10', 'The exact A-only scene equality control changed.')
    return saved | {'label': RUN, 'qa_save_seed': SEED}


def adapt(candidate, stage):
    require(candidate == plan(), 'Expected the exact A-only private destination Continue.')
    exact = draw.patch_exact

    def activate(source, anchor, replacement):
        if anchor == draw.START_CHILD:
            baseline = f"    env[{draw.ENV!r}] = '1'\n".encode('ascii') + anchor
            require(replacement == baseline, 'The exact ordinary runner child environment splice changed.')
            replacement = (f"    _scene_continue_stage(out, data)\n"
                           f"    env[{registry.player.ENV!r}] = '1'\n"
                           f"    env.pop({registry.player.EXPECTED_ENV!r}, None)\n").encode('ascii') + anchor
        return exact(source, anchor, replacement)

    with patch.object(draw, 'patch_exact', activate):
        runner, control_sha = draw.adapt(candidate, registry.select_host)
    runner.__globals__['_scene_continue_stage'] = stage
    return runner, control_sha


def stage_inputs(out, data, worlds, rows):
    require(out == replay.QA / RUN and data == out / 'data' and data.resolve(strict=True) == data
            and not (data / 'mods').exists(), 'Expected only a fresh private Continue profile.')
    private_main = out / arrival.SAVE_MAIN
    source_main = SOURCE / arrival.SAVE_MAIN
    seed = draw.pinned(source_main, arrival.SAVE_BYTES, MAIN_SHA)
    require(len(seed) == arrival.SAVE_BYTES and not private_main.samefile(source_main)
            and draw.pinned(private_main, arrival.SAVE_BYTES, MAIN_SHA) == seed,
            'The initial copied Continue main is not the exact independent authenticated destination save.')
    for logical, relative, size, digest in worlds:
        source = SOURCE / 'data' / relative
        target = data / relative
        require(target.resolve() == target, 'A world-only file escaped the clean private mount.')
        payload = draw.pinned(source, size, digest)
        require(len(payload) == size, 'A closed world-only file changed size.')
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open('xb') as stream:
            stream.write(payload)
        rows.append({'logical_path': logical, 'relative_file': relative.as_posix(), 'size': size, 'sha256': digest})


def save_readback(out):
    _, key, packed, authenticate = arrival.save_context()
    original, copy = SOURCE / arrival.SAVE_MAIN, out / arrival.SAVE_MAIN
    first, final = (arrival.authenticated_main(path, authenticate) for path in (original, copy))
    require(not copy.samefile(original) and sha256(first).hexdigest() == MAIN_SHA and first == final,
            'Fresh Continue failed to preserve the exact authenticated destination main bytes.')
    site = arrival.area_record(final, key, packed)[1]
    same_party = (arrival.party_block(first, packed, complete_slots=True) ==
                  arrival.party_block(final, packed, complete_slots=True))
    require(site[slice(*arrival.AREA_FIELD)] == arrival.AREA_BYTES and same_party,
            'The fresh native Continue lost the exact Poco area or ordered party.')
    return {'native_saved_area': scene.AREA, 'independent_main_byte_identical': True,
            'authenticated_main_sha256': MAIN_SHA, 'same_ordered_complete_party': True}


def run():
    worlds, overrides = admission()
    library = registry.admission()
    candidate = plan()
    rows = []
    runner, control_sha = adapt(candidate, lambda out, data: stage_inputs(out, data, worlds, rows))
    status = runner()
    if status:
        return status
    out = replay.QA / RUN
    data = out / 'data'
    native_raw = draw.bounded_bytes(out / 'receipt.json', 64 << 10)
    native = json.loads(native_raw)
    window = tuple(candidate['function_profile']['frames'])
    identity = replay.profile_identity(native, candidate, control_sha, window)
    stock = json.loads(draw.pinned(registry.player.host.STOCK / 'build-receipt.json',
                                   32 << 10, registry.player.host.STOCK_RECEIPT_SHA))
    require(identity == (MAIN_SHA, registry.select_host(stock)[1], library)
            and native['staged_romfs_mounted'] is True and native['screenshots'] == len(candidate['capture_frames']),
            'The fresh Continue did not preserve its exact source save, group of captures and private host.')
    log = draw.bounded_bytes(out / 'game.log', draw.MAX_LOG_BYTES).decode('utf-8', errors='replace')
    replay.controller(log, registry.ARM)
    edges = [(int(value, 16), int(sample)) for value, sample in replay.CONTROLLER.findall(log)]
    require(edges == [(1, 1803), (0, 1823)], 'The fresh Continue did not deliver the exact A900 pulse.')
    actual = {path.relative_to(data).as_posix() for path in (data / 'mods').rglob('*') if path.is_file()}
    require(len(rows) == 9 and actual == {row['relative_file'] for row in rows}
            and all(not (data / relative).exists() for relative in overrides),
            'A destination override or unrelated file was mounted on the fresh Continue.')
    delivery = scoped_readback(out, rows)
    by_path = {row['logical_path']: row['complete_native_read_range'] for row in delivery['files']}
    require(all(reached for path, reached in by_path.items() if path != scene.SCENE),
            'The native Continue missed an exact numbered scene, collider, registry or encounter table read.')
    save = save_readback(out)
    scene_check = registry.readback(log)
    stable = scene_check['live_player']['typed_scene_root_continuity_verified']
    print(json.dumps({'kind': 'za_poco_fresh_native_destination_continue_scene_name_check', 'run': RUN,
                      'native_receipt_sha256': sha256(native_raw).hexdigest(), 'seed_native_receipt_sha256': NATIVE,
                      'seed_child_sha256': CHILD, 'seed_release_sha256': PROFILE, 'exact_world_only_delivery': delivery,
                      'destination_or_place_label_override_mounted': False, 'save': save,
                      'scene_name_observation': scene_check, 'stable_typed_scene_root_verified': stable,
                      'native_map_region_override': False}), flush=True)
    return 0 if stable else 1


def self_test():
    worlds, overrides = admission()
    registry.admission()
    candidate = plan()
    runner, control_sha = adapt(candidate, None)
    assert candidate['qa_save_seed'] == SEED and candidate['input'] == '900:A:10'
    assert len(worlds) == 9 and len(overrides) == 2 and not ({item[1] for item in worlds} & set(overrides))
    assert runner.__globals__['_map_draw_host'] is registry.select_host and len(control_sha) == 64
    assert registry.player.ENV in runner.__code__.co_consts and draw.ENV not in runner.__code__.co_consts
    assert all(frame < candidate['stop_frame'] for frame in FRAMES)
    print('Closed row 195 seed, exactly nine world files, unchanged SceneRoot host adapter, and A900 control passed dry checks.')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--run', action='store_true')
    mode.add_argument('--self-test', action='store_true')
    args = parser.parse_args()
    raise SystemExit(run() if args.run else self_test())
