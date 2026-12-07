"""Check the existing native clock/weather observer after a separate Poco Continue."""

from hashlib import sha256
import json

import za_native_world_clock_weather as stock_clock
from build_za_hotel_host_clock import require
from verify_violet_academy_walk_runtime import completed_run
from za_native_scene_delivery import QA
from za_native_station_profile_diff import MAX_LOG_BYTES, MAX_ROWS, WORK, bounded_bytes, load_control, profile_identity, read_profile
from za_poco_independent_scene import COLLIDER, NUMBERED, OUTDOOR_PROFILE_RUN, OUTDOOR_WORLD_CLOCK_RUN as RUN
from za_poco_spawner_owner_profile import checked_delivery
from za_poco_terrain_contact_qa import CONTACT_MAIN as SEED, OUTDOOR_PROFILE_CONTROL, OUTDOOR_WORLD_CLOCK_CONTROL
from za_poco_terrain_contact_qa import WORLD_CLOCK_FLAG as FLAG, WORLD_CLOCK_WINDOW as WINDOW


ENV = stock_clock.ENV
STOCK_RUN_SHA = 'f5293c00755d7517e16014c0ce3020b6f1322e031c6c689cf54faf00936d68ff'
STOCK_LOG_SHA = '2bad66dc4b398da3020077398164d08459bc73bfd01afdf18b806e8512ceec57'
BUILD_RECEIPT_SHA = 'dec0abcc9ca02763d708b5b12f88cd8d41072596072d14ff2ca7c1d02fd1e939'
POCO_RUN_SHA = '8e55c54e1e8298467a0228232476620c167cb617502939322573fb210e561334'
POCO_LOG_SHA = 'a35745e748067ad76471d34941a73e278ce466ec46aab840fe4085203bdc7caf'
RESOLVE = stock_clock.BASE + stock_clock.TARGETS['resolve']
FIELD_BUCKETS = (2230, 2310)
PREFIX = f'[fnprof] on at frame {WINDOW[0]}'
POCO_FRAMES = OUTDOOR_WORLD_CLOCK_CONTROL['capture_frames']
POCO_DIGESTS = (f'[fs]   {NUMBERED} +0 5fec 511abbe6d2e383b5', f'[fs]   {COLLIDER} +0 19bc 20a0424754c07506')


def checked_bytes(path, sha, max_bytes):
    raw = bounded_bytes(path, max_bytes)
    require(sha256(raw).hexdigest() == sha, 'A sealed stock or Poco reference changed')
    return raw


def check_control(control):
    require(control == OUTDOOR_WORLD_CLOCK_CONTROL and control.get(FLAG) is True,
            'Expected only the exact independent Poco terrain layer, private seed and A-only Continue')


def prove_delivery_before(log, boundary):
    rows = log.splitlines()
    positions = [[i for i, row in enumerate(rows) if row == marker] for marker in (*POCO_DIGESTS, boundary)]
    require(all(len(pos) == 1 for pos in positions) and positions[0][0] < positions[1][0] < positions[2][0],
            'The matched numbered scene and collider digest lines do not both precede the field boundary')


def retained_poco():
    path = QA / OUTDOOR_PROFILE_RUN
    prior = json.loads(checked_bytes(path / 'receipt.json', POCO_RUN_SHA, 64 << 10))
    raw = checked_bytes(path / 'game.log', POCO_LOG_SHA, MAX_LOG_BYTES)
    frames = OUTDOOR_PROFILE_CONTROL['capture_frames']
    completed_run(path, f'paldea-unified-za-{OUTDOOR_PROFILE_RUN}', frames)
    prior_control, sha = load_control(WORK / f'unified-za-{OUTDOOR_PROFILE_RUN}.json')
    require(prior_control == OUTDOOR_PROFILE_CONTROL and profile_identity(prior, prior_control, sha, (0, 4150))[0] == SEED,
            'The authored predecessor no longer matches the exact authenticated Poco checkpoint')
    checked_delivery(prior, prior)
    prove_delivery_before(raw.decode('utf-8', errors='replace'), '[vk] saved build/frames/frame_02180.png (1920x1080)')
    return prior


def retained_stock():
    path = QA / stock_clock.RUN
    stock = json.loads(checked_bytes(path / 'receipt.json', STOCK_RUN_SHA, 64 << 10))
    log = checked_bytes(path / 'game.log', STOCK_LOG_SHA, MAX_LOG_BYTES).decode('utf-8', errors='replace')
    completed_run(path, f'paldea-unified-za-{stock_clock.RUN}', stock_clock.SAMPLES)
    receipt = stock[stock_clock.FLAG]
    require(stock['global_input_or_desktop_switch'] is False and receipt == stock_clock.readback(log, None)
            and receipt['coherent_clock_weather_samples'] == 5 and receipt['progressing_minute_pairs'] == 4
            and receipt['distinct_valid_weather_count'] == 1 and not any(receipt['snapshot_refusals'].values()),
            'The proven stock observer no longer reports the exact five coherent native snapshots')
    return json.loads(checked_bytes(stock_clock.OUT / 'receipt.json', BUILD_RECEIPT_SHA, 16 << 10))


def select_host(control, stock):
    check_control(control)
    retained_poco()
    build = retained_stock()
    original, _ = load_control(WORK / f'unified-za-{stock_clock.RUN}.json')
    exe, digest = stock_clock.select_host(original, stock)
    require(digest == build['host_sha256'], 'The Poco observer must use the exact already-proven stock host')
    return exe, digest


def classify(observation, resolver_entries):
    accepted = set(FIELD_BUCKETS) & set(observation['successful_buckets'])
    require(resolver_entries >= len(accepted), 'The post-delivery profile has fewer original calls than accepted buckets')
    if not resolver_entries:
        return 'no_original_resolver_entries_after_poco_delivery'
    if len(accepted) != len(FIELD_BUCKETS):
        return 'incomplete_coherent_returns_in_the_two_after_delivery_buckets'
    if observation['progressing_minute_pairs'] != observation['coherent_clock_weather_samples'] - 1:
        return 'aggregate_progression_insufficient_to_prove_the_post_delivery_pair'
    return 'native_minute_progression_and_weather_observed_in_active_poco'


def readback(run, log, native):
    require(run == QA / RUN and run.resolve(strict=True) == run, 'Expected the exact fresh private Poco run')
    control, control_sha = load_control(WORK / f'unified-za-{RUN}.json')
    check_control(control)
    require('poco_terrain_scene' in native and 'poco_terrain_reload' in native,
            'The Poco terrain and authenticated Continue readback must pass before interpreting a clock observation')
    checked_delivery(native, retained_poco(), label=RUN)
    build = retained_stock()
    require(profile_identity(native, control, control_sha, WINDOW) ==
            (SEED, build['host_sha256'], build['expected_unchanged_library_sha256']),
            'The scoped field profiler does not use the exact admitted private save and observer host')
    prove_delivery_before(log, PREFIX)
    profile = read_profile(run, WINDOW)
    require(0 < len(profile) < MAX_ROWS, 'The exact post-delivery profile reached its entry-table bound')
    count = profile.get(RESOLVE, 0)
    observation = stock_clock.observations(log)
    status = classify(observation, count)
    return observation | {'passed': status == 'native_minute_progression_and_weather_observed_in_active_poco',
                          'status': status, 'exact_numbered_scene_and_collider_digests_before_field_profile': True,
                          'private_poco_checkpoint_reloaded_unchanged': True, 'profile_present_bounds': list(WINDOW),
                          'original_resolver_count_after_area_delivery': count,
                          'stock_observer_native_receipt_sha256': STOCK_RUN_SHA, 'matched_poco_reference_receipt_sha256': POCO_RUN_SHA,
                          'weather_distinguished_between_regions_or_applied_to_lighting': False}


def self_test():
    check_control(load_control(WORK / f'unified-za-{RUN}.json')[0])
    prove_delivery_before('\n'.join((*POCO_DIGESTS, PREFIX)), PREFIX)
    for lines in ((PREFIX, *POCO_DIGESTS), (POCO_DIGESTS[0], PREFIX), (*POCO_DIGESTS, POCO_DIGESTS[0], PREFIX)):
        try:
            prove_delivery_before('\n'.join(lines), PREFIX)
        except ValueError:
            continue
        raise AssertionError('Late, absent, or ambiguous area delivery was admitted')
    raw = stock_clock.PREFIX + 'installed\n' + stock_clock.PREFIX + 'complete '
    strong = stock_clock.observations(raw + '2365 24 2 0 0 0 0 1 0 0 1')
    missing = stock_clock.observations(raw + '2365 0 0 0 0 0 0 0 0 0 0')
    early = stock_clock.observations(raw + '2365 3 2 0 0 0 0 1 0 0 1')
    uncertain = stock_clock.observations(raw + '2365 25 3 0 0 0 0 1 1 0 1')
    assert classify(strong, 2).startswith('native_minute_progression')
    assert classify(missing, 0).startswith('no_original_resolver_entries')
    assert classify(early, 7).startswith('incomplete_coherent_returns')
    assert classify(uncertain, 7).startswith('aggregate_progression_insufficient')
    print('Exact control, before-profile delivery order, scoped negatives and post-load progress fixtures passed.')


if __name__ == '__main__':
    self_test()
