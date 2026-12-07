"""Check whether the two known wild startup dispatches enter named creation."""

from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
import re

import za_compass_stock_royale_named_create as named
import za_wild_startup_handle_scope as scope
import za_wild_startup_named_scope_probe as probe
from za_native_station_profile_diff import FINISH, MAX_PROFILE_BYTES, bounded_bytes, load_control, parse_profile


startup = scope.startup
RUN = 'stock-wild-named-scope-01'
JOB = f'paldea-unified-za-{RUN}'
BUILD_JOB = f'{JOB}-build'
BUILD = scope.PRIVATE / f'za-{RUN}'
CONTROL = scope.WORK / f'unified-za-{RUN}.json'
CONTROL_SHA = 'bd4532a2cc6b0a269ee5880746b57e93b426ab267fae292edf4f0bfbbe895999'
FLAG = 'wild_startup_named_scope'
ENV, SEED = scope.ENV, scope.SEED
PRIOR_NATIVE = 'b46a97568887bdc87301977690ccd87c02d715daa0204cfad4292c96cc30945c'
PRIOR_RELEASE = '9292c914e9fdf238338f729e83c2dee95716bd171ca39bd5ea01c9a983f84b58'
PROBE_SHA = '0361bdbd6cd264df4f393862013aa12cd40cfe2f8037502df947f79f63ae88a0'
PATCHED_SHA = {probe.DISPATCH: '853a39f5a936606c7920a3f0c00236103c37d2b05273737c37d91961e66e8128',
               probe.PROFILE: 'c29dc5d4ffcd09a57fd7d7469b47c59ff3055b87067b3f7ab4dbdd0a8b3b377b'}


def check_control(control):
    adm, _ = load_control(scope.CONTROL)
    scope.check_control(adm)
    del adm[scope.FLAG]
    actual, pin = load_control(CONTROL)
    if not re.fullmatch(r'[a-z0-9-]{1,32}', RUN) or control != actual or pin != CONTROL_SHA or control != adm | {'label': RUN, FLAG: True}:
        raise ValueError('Expected the exact signed A-only startup and original profile window')


def admission():
    named.row58.sealed(Path(probe.__file__).resolve(), PROBE_SHA)
    prior = named.closed(scope.RUN, PRIOR_NATIVE, PRIOR_RELEASE)[scope.FLAG]
    if (prior['selected_scopes'], prior['normal_scope_returns'], prior['scopes_entering_handle_owner'],
        prior['handle_owner_entries_inside_scope'], prior['handle_owner_entries_outside_scope']) != (5, 5, 5, 5, 0):
        raise ValueError('The exact balanced native startup handle scopes changed')
    first = scope.admission()
    cohorts, _ = scope.roles.admission()
    if len(cohorts) != 2 or cohorts[0][0] != first or [count for _, count in cohorts] != [5, 15]:
        raise ValueError('Expected the exact two independent wild startup dispatch targets')
    return tuple(row[0] for row in cohorts)


def fields():
    return scope.fields() | {'kind': FLAG, 'observer_adapter_sha256': sha256(Path(__file__).read_bytes()).hexdigest(),
                             'control_sha256': CONTROL_SHA, 'prior_handle_scope_native_sha256': PRIOR_NATIVE,
                             'prior_handle_scope_release_sha256': PRIOR_RELEASE, 'probe_source_sha256': PROBE_SHA,
                             'combined_host_source_sha256': PATCHED_SHA, 'selected_private_target_ordinals': [0, 1],
                             'original_cohort_dispatches': [5, 15]}


def build():
    check_control(load_control(CONTROL)[0])
    targets = admission()
    originals = {path: named.row58.sealed(scope.REPO / path, pin, 256 << 10) for path, pin in probe.SOURCES.items()}
    transformed = probe.patch(originals, targets)
    if {path: sha256(raw).hexdigest() for path, raw in transformed.items()} != PATCHED_SHA:
        raise ValueError('The exact count-only host transforms changed')
    scope.relink(BUILD, originals, transformed, fields(),
                 private_symbols=(startup.OPEN, startup.CLOSE, startup.PHASE_SYMBOL, scope.TARGETS_CLOSE, *probe.EXTERNALS))


select_host = named.bound(scope.select_host, check_control=check_control, admission=admission, BUILD=BUILD,
                          BUILD_JOB=BUILD_JOB, fields=fields)


def read_counts(log, dispatches, named_total):
    rows = [line for line in log.splitlines() if line.startswith(probe.PREFIX)]
    match = re.fullmatch(re.escape(probe.PREFIX) + r'end 1271 ' + r'([0-9]{1,3}) ' * 9 + r'([01])', rows[0]) if len(rows) == 1 else None
    if not match:
        raise ValueError('Expected one closed named-entry scope record')
    opened0, ended0, positive0, hits0, opened1, ended1, positive1, hits1, outside, invalid = map(int, match.groups())
    cohorts = ((opened0, ended0, positive0, hits0), (opened1, ended1, positive1, hits1))
    if (invalid or hits0 + hits1 + outside != named_total or outside > probe.HIT_CAP or any(
        not (began == ended == expected <= probe.CAP and 0 <= positive <= min(began, hits) <= probe.HIT_CAP)
        or hits > probe.HIT_CAP or (positive == 0) != (hits == 0)
        for (began, ended, positive, hits), expected in zip(cohorts, dispatches, strict=True))):
        raise ValueError('The synchronous target scopes, unknowns, caps or independent entry histogram disagree')
    return {'cohorts': [{'dispatches': began, 'completed': ended, 'scopes_entering_named': positive, 'named_entries': hits}
                        for began, ended, positive, hits in cohorts], 'named_entries_outside_both_scopes': outside,
            'same_run_independent_named_histogram_entries': named_total,
            'any_named_entry_in_either_original_synchronous_dispatch': bool(hits0 or hits1),
            'wild_actor_identity_or_registration_verified': False}


def readback(log, trace):
    home = scope.QA / RUN
    baseline = startup.readback(log, trace, home=home)
    observed, _ = startup.observation(log)
    targets = admission()
    counts = {entry: early + late for entry, early, late in observed}
    if tuple(counts) != targets or list(counts.values()) != [5, 15]:
        raise ValueError('The same run did not reproduce both proven startup dispatch cohorts')
    finish, = FINISH.finditer(log)
    histogram = parse_profile(bounded_bytes(home / 'fnprof.txt', MAX_PROFILE_BYTES), int(finish[1]))
    if any(histogram.get(scope.roles.BASE + entry, 0) < width for entry, width in counts.items()):
        raise ValueError('One of the original two target bodies was not observed')
    exact = read_counts(log, tuple(counts.values()), histogram.get(probe.NAMED_ENTRY, 0))
    return fields() | exact | {'startup_observer': baseline, 'same_thread_and_cpu_scope': True}


def adapted_runner():
    original = named.zone.RUNNER.read_bytes()
    old = f"'{scope.FLAG}': '{Path(scope.__file__).stem}'".encode()
    new = f"'{FLAG}': '{Path(__file__).stem}'".encode()
    return startup.patch_exact(original, old, new)


def run():
    admission()
    check_control(load_control(CONTROL)[0])
    runner = named.zone.RUNNER
    namespace = {'__name__': 'isolated_stock_startup_named_scope', '__file__': str(runner)}
    exec(compile(adapted_runner(), str(runner), 'exec'), namespace)
    return namespace['main'](CONTROL)


def self_test():
    admission()
    check_control(load_control(CONTROL)[0])
    compile(adapted_runner(), str(named.zone.RUNNER), 'exec')
    prefix = probe.PREFIX + 'end 1271 '
    assert read_counts(prefix + '5 5 0 0 15 15 0 0 10 0', (5, 15), 10)['named_entries_outside_both_scopes'] == 10
    assert read_counts(prefix + '5 5 1 2 15 15 2 2 6 0', (5, 15), 10)['any_named_entry_in_either_original_synchronous_dispatch']
    for bad in ('5 4 1 2 15 15 2 2 6 0', '5 5 0 2 15 15 2 2 6 0', '5 5 1 2 15 15 2 2 7 0', '5 5 1 2 15 15 2 2 6 1'):
        try:
            read_counts(prefix + bad, (5, 15), 10)
        except ValueError:
            continue
        raise AssertionError('An invalid or incomplete named entry census passed')
    print('Exact startup replay, runner adapter and positive/negative synchronous census checks passed.')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('mode', choices=('build', 'run', 'self-test'))
    raise SystemExit({'build': build, 'run': run, 'self-test': self_test}[parser.parse_args().mode]())
