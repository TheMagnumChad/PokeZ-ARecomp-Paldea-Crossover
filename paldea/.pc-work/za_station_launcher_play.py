"""Run the released first-Adieu route through the launcher with a new private save."""

from argparse import ArgumentParser
import json
from pathlib import Path
from shutil import copyfile, copytree
from unittest.mock import patch

import crossover
import za_station_choice_route as choice
from run_unified_za_qa import BUILT, GAME, P, REPO
from za_academy_area_registry import verify_save
from za_native_trace_packs import trace_rows


REFERENCE = choice.QA / choice.RUN
OUT = choice.PRIVATE / 'station-launcher-01'
REF_SHA = '41b6994ffb8e0d39d074aad440cfc3799d7a4b92991e195d9c4512c11b24358e'
REF_LOG_SHA = '2cde1139d30d68ba65ac31bcdf7065067bc4c5eb3dbd39a0c8f983e7a20436f7'
MAIN = Path('save/save_0/main')


def preflight():
    plan, seed, library_sha = choice.control()
    require, digest = choice.require, choice.digest
    require(digest(REFERENCE / 'receipt.json') == REF_SHA, 'The released Station replay changed')
    proof = choice.station.released_report(f'paldea-unified-za-{choice.RUN}', REF_LOG_SHA)
    saved = proof['save']
    require(proof['complete_route_reads'] and proof['patched_station_event'] and saved['native_area_id_retained']
            and saved['final_native_authentication_verified'] and saved['same_ordered_party'],
            'Expected the released independent Academy arrival')
    native = json.loads((REFERENCE / 'receipt.json').read_text(encoding='utf-8'))
    identity = native['profile_identity']
    source = choice.QA / plan['qa_save_seed']
    host = choice.OUT / 'lasrecomp.exe'
    library = BUILT / 'data/extracted/lasgame.dll'
    require(digest(host) == identity['host_sha256'] and digest(library) == library_sha == identity['library_sha256']
            and digest(source / MAIN) == seed == identity['seed_main_sha256'],
            'The host, native library or private Station seed differs from the accepted run')
    data = REFERENCE / 'data'
    expected = {
        name: (digest(data / name), (data / name).stat().st_size)
        for name in crossover.STATION_FILES
    }
    with (REFERENCE / 'romfs-reads.log').open('rb') as stream:
        reads = {row[:3] for row in trace_rows(stream)}
    require(all((name.split('/romfs/', 1)[1].encode('ascii'), 0, size) in reads
                for name, (_, size) in expected.items()), 'The released runtime must have read every route file')
    return plan, source, host, library, identity, expected


def run():
    plan, source, host, library, identity, expected = preflight()
    require, digest = choice.require, choice.digest
    helper = P / 'mailbox/run_za_judge_observation.py'
    bindings = {}
    source_text = helper.read_text(encoding='utf-8')
    exec(compile(source_text[:source_text.index('\nresume=OUT.exists()')], str(helper), 'exec'), bindings)
    inventory = bindings['inventory']
    seed_before = inventory(source / 'save')
    data = OUT / 'za'
    game = data / 'extracted'
    station_dir = data / 'station-return'
    OUT.mkdir()
    for folder in (game / 'exefs', data / 'build', station_dir, OUT / 'data-home'):
        folder.mkdir(parents=True)
    romfs = GAME / 'romfs.bin'
    inputs = {'romfs.bin': romfs, 'lasgame.dll': library, 'lasgame.dll.id': library.with_suffix('.dll.id')}
    inputs.update({f'exefs/{name}': GAME / 'exefs' / name for name in ('main', 'sdk', 'rtld', 'main.npdm')})
    stamps = {name: (path.stat().st_size, path.stat().st_mtime_ns) for name, path in inputs.items()}
    for name, path in inputs.items():
        copyfile(path, game / name)
    copytree(REFERENCE / 'data/mods', data / 'mods')
    copytree(source / 'save', data / 'save')
    copyfile(REFERENCE / 'settings.ini', data / 'larecomp.ini')
    private_host = station_dir / 'lasrecomp.exe'
    copyfile(host, private_host)
    require(inventory(data / 'save') == seed_before and not (data / MAIN).samefile(source / MAIN),
            'Launcher Play requires an independent copy of the exact Station checkpoint')
    manifest = {'kind': 'station-return', 'host_sha256': identity['host_sha256'],
                'library_sha256': identity['library_sha256'], 'assets': {name: item[0] for name, item in expected.items()}}
    (station_dir / 'profile.json').write_text(json.dumps(manifest), encoding='utf-8')
    config = json.loads((REPO / 'crossover.local.json').read_text(encoding='utf-8-sig'))
    config_path = OUT / 'crossover.local.json'
    config_path.write_text(json.dumps({'data_root': str(OUT), 'za_ucrt': config['za_ucrt'], 'za_station_return': True}),
                           encoding='utf-8')
    frames, stop = plan['capture_frames'], plan['stop_frame']
    outcome = None

    def run_hidden(args, cwd, env):
        nonlocal outcome
        require(outcome is None and args == [private_host, '--play', game] and cwd == REPO
                and env['LARECOMP_DATA_ROOT'] == str(data) and env['LARECOMP_GAME_LIB'] == str(game / 'lasgame.dll')
                and env['LARECOMP_STATION_RETURN'] == env['LARECOMP_NO_UPDATE_CHECK'] == '1'
                and 'LARECOMP_SAVE_DIR' not in env, 'Play did not select the exact isolated Station profile')
        env = {key: value for key, value in env.items() if not key.upper().startswith('SDL_')}
        env.update(LARECOMP_HIDDEN='1', LARECOMP_NO_USER_INPUT='1', LARECOMP_MG_OFFLINE='1',
                   LARECOMP_NO_AUDIO='1', LARECOMP_NO_MOVIE_AUDIO='1', SDL_AUDIODRIVER='dummy',
                   LARECOMP_WINDOW='960x540', LARECOMP_INPUT=plan['input'], LARECOMP_DATA_HOME=str(OUT / 'data-home'),
                   LARECOMP_SHOT_AT=','.join(map(str, frames)), LARECOMP_SCREENSHOT_EVERY='0',
                   LARECOMP_WINDOW_SHOT=str(stop), LARECOMP_EXIT_AFTER_SHOT='1',
                   LARECOMP_LOG_READS=str(OUT / 'romfs-reads.log'))
        outcome = bindings['isolated_run']([str(arg) for arg in args], cwd, env, OUT / 'game.log', 225)
        return outcome['exit_code']

    with patch.multiple(crossover, REPO=REPO, HOST=REPO / 'build/lasrecomp.exe', run=run_hidden):
        result = crossover.main(['--config', str(config_path), 'play', 'za'])
    print(json.dumps({'launcher_exit': result, 'native_runtime': outcome}), flush=True)
    require(result == 0 and outcome and outcome['explicit_private_desktop_requested']
            and not outcome['global_input_or_desktop_switch'], 'The hidden launcher Play run did not finish')
    require(inventory(source / 'save') == seed_before
            and all((p.stat().st_size, p.stat().st_mtime_ns) == stamps[name] for name, p in inputs.items()),
            'The original private inputs changed during the test')
    receipt = readback(plan, source, identity, expected) | {'runtime': outcome}
    (OUT / 'receipt.json').write_text(json.dumps(receipt, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(receipt), flush=True)


def readback(plan, source, identity, expected):
    require, digest = choice.require, choice.digest
    data = OUT / 'za'
    game = data / 'extracted'
    require(crossover.station_return_host(data, game / 'lasgame.dll') == data / 'station-return/lasrecomp.exe'
            and not (data / MAIN).samefile(source / MAIN), 'Expected the exact independent launcher profile')
    log = (OUT / 'game.log').read_text(encoding='utf-8', errors='replace')
    frame = choice.choice_readback(log)
    normalized = log.replace('\\', '/').casefold()
    require(f"[gamelib] {(game / 'lasgame.dll').as_posix().casefold()} (" in normalized
            and f"[fs] romfs: {(game / 'romfs.bin').as_posix().casefold()}, " in normalized
            and log.splitlines().count(choice.direct.departure.MARK) == 1, 'Expected the native game and scoped event')
    with (OUT / 'romfs-reads.log').open('rb') as stream:
        reads = {row[:3] for row in trace_rows(stream)}
    require(all((name.split('/romfs/', 1)[1].encode('ascii'), 0, size) in reads
                for name, (_, size) in expected.items()), 'The native run did not read every Station route file')
    captures = [data / f'build/frames/frame_{number:05}.png' for number in plan['capture_frames']]
    require(all(path.is_file() and path.stat().st_size > 0 for path in captures), 'Missing native captures')
    save = verify_save(data, identity['seed_main_sha256'], party_seed=source / MAIN)
    require(save['native_area_id_retained'] and save['final_native_authentication_verified'] and save['same_ordered_party']
            and not save['final_main_matches_input'], 'Expected a new authenticated Academy Save with the same party')
    return {'native_choice_frame': frame, 'complete_route_reads': True, 'save': save,
            'captures': {path.name: digest(path) for path in captures}}


if __name__ == '__main__':
    cli = ArgumentParser(description=__doc__)
    cli.add_argument('mode', choices=('check', 'run', 'readback'))
    mode = cli.parse_args().mode
    if mode == 'check':
        assert len(preflight()[-1]) == len(crossover.STATION_FILES)
    elif mode == 'readback':
        plan, source, _, _, identity, expected = preflight()
        print(json.dumps(readback(plan, source, identity, expected)))
    else:
        run()
