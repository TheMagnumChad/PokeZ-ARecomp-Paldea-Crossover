"""Keep the exact ordinary dawn wake capture armed through the observed read drift."""

from argparse import ArgumentParser
from hashlib import sha256
import json

import za_native_dawn_directed_wake as prior
from za_native_dawn_storage_stack import FRAMES, OFFSET, PACK_BYTES, SEED


FLAG = 'dawn_directed_wake_retry'
RUN = 'stock-ordinary-dawn-wake-03'
JOB = 'paldea-unified-za-stock-ordinary-dawn-wake-02-build-01'
OUT = prior.PRIVATE / 'za-stock-ordinary-dawn-wake-02'
ENV = 'LARECOMP_QA_DAWN_DIRECTED_WAKE_RETRY'
WINDOW = (prior.WINDOW[0], 2480)
FIRST_CHILD_SHA = '9eb951199fa2456fc99163a604b8e3ecdc4d56a809735f67f9dfd3dd5747261c'
FIRST_LOG_SHA = '496b8a27b735b6758e9ca9ed0244517dfe053276eaadb7f3954f5a89daae1e16'


def control_check(control):
    original, _ = prior.load_control(prior.WORK / f'unified-za-{prior.RUN}.json')
    prior.control_check(original)
    del original[prior.FLAG]
    prior.require(control == original | {'label': RUN, FLAG: True} and control.get(FLAG) is True,
                  'Expected the unchanged Continue replay with just the revised directed-wait observer')


def first_window_miss():
    label = f'paldea-unified-za-{prior.RUN}'
    run = prior.RUN_ROOT / 'runs' / label
    status = json.loads(prior.bounded_bytes(run / 'profile.json', 16 << 10))
    raw = prior.bounded_bytes(run / 'child.log', 32 << 10)
    log = prior.bounded_bytes(prior.QA / prior.RUN / 'game.log', prior.MAX_LOG_BYTES)
    prior.require(sha256(raw).hexdigest() == FIRST_CHILD_SHA and sha256(log).hexdigest() == FIRST_LOG_SHA
                  and (status['label'], status['status'], status['exit_code']) == (label, 'failed', 1)
                  and status['all_children_exited'] is True and status['lease_released'] is True,
                  'The released first directed-wait failure evidence changed')
    child = json.loads(raw.splitlines()[-1])
    prior.require(child['exit_code'] == 0 and child['source_romfs_unchanged'] is True
                  and child['game_render_series_complete'] is True and child['global_input_or_desktop_switch'] is False
                  and child[f'{prior.FLAG}_error'] == 'The one exact directed wait was absent, capped or incomplete',
                  'The original native failure was not limited to the wake verifier')
    lines = log.decode('utf-8').splitlines()
    reads = [line.removeprefix(prior.READ_PREFIX) for line in lines if line.startswith(prior.READ_PREFIX)]
    presents = {int(hit[1]): int(hit[2]) for line in reads if (hit := prior.PRESENT.fullmatch(line))}
    (start, finish), = [(int(hit[1]), int(hit[2])) for line in reads if (hit := prior.BEGIN.fullmatch(line))]
    prior.require(tuple(presents) == FRAMES and start - presents[prior.WINDOW[1]] == 1_375_900
                  and start <= finish < presents[WINDOW[1]]
                  and [line for line in lines if line.startswith(prior.PREFIX)] == [prior.PREFIX + 'absent'],
                  'The previously observed exact read no longer falls after the old cutoff and inside the new one')


def fields():
    return prior.fields() | {'enabled_by': ENV + '=1', 'wait_capture_window': list(WINDOW),
                             'first_window_miss_child_sha256': FIRST_CHILD_SHA,
                             'first_window_miss_game_log_sha256': FIRST_LOG_SHA}


def build():
    prior.admission()
    first_window_miss()
    control_check(prior.load_control(prior.WORK / f'unified-za-{RUN}.json')[0])
    sources = {name: prior.bounded_bytes(prior.REPO / name, 512 << 10) for name in prior.SOURCE_PINS}
    prior.require(all(sha256(raw).hexdigest() == prior.SOURCE_PINS[name] for name, raw in sources.items()),
                  'An exact cached host source changed')
    prior.relink(OUT, sources, prior.patched(sources, window=WINDOW, env=ENV), fields(),
                 private_symbols=(prior.CONTROL_SYMBOL, prior.COPY_SYMBOL))


def select_host(control, stock):
    control_check(control)
    return prior.verified_host(stock, out=OUT, job=JOB, expected=fields())


def readback(log, trace):
    result = prior.readback(log, trace, window=WINDOW)
    return result | {'wait_capture_window': list(WINDOW), 'first_window_miss_child_sha256': FIRST_CHILD_SHA}


def self_test():
    control_check(prior.load_control(prior.WORK / f'unified-za-{RUN}.json')[0])
    frames = [f'{prior.READ_PREFIX}present {frame} {frame * 100}' for frame in FRAMES]
    rows = [f'{prior.READ_PREFIX}begin 224100 224108 18', f'{prior.READ_PREFIX}frame 4 main 1a9b644',
            f'{prior.READ_PREFIX}end 1', f'{prior.PREFIX}join 224100 220000 224000 224020 200000 223000 223500 20',
            f'{prior.PREFIX}frame 5 main 1b161f0', f'{prior.PREFIX}end 1']
    trace = [f'arc/data.trpfs {OFFSET:x} {PACK_BYTES:x} 41500 9']
    log = '\n'.join(frames + rows)
    result = readback(log, trace)
    assert (result['prior_present_before_exact_read'], result['following_present_after_exact_read']) == (2240, 2300)
    for check, bad in ((prior.readback, log), (readback, log.replace('224108', '248000')),
                       (readback, log.replace('223000', '217900'))):
        try:
            check(bad, trace)
        except ValueError:
            continue
        raise AssertionError('An out-of-window read or wake was admitted')
    print('Late exact read admitted by the revised guard only. Late completion and early wakes refused.')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--build', action='store_true')
    if parser.parse_args().build:
        build()
    else:
        self_test()
