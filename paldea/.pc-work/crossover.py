"""Offline build and play commands for the native crossover launcher on Windows."""
import argparse
from contextlib import contextmanager
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import uuid

REPO = Path(__file__).resolve().parents[1]
DEFAULT_CONFIG = REPO / 'crossover.local.json'
HOST = REPO / 'build' / 'lasrecomp.exe'
JOBS = 4
STATION_FILES = (
    'mods/paldea-station-prompt/romfs/ik_message/dat/English/script/byebye.tbl',
    'mods/paldea-station-prompt/romfs/ik_message/dat/English/script/byebye.dat',
    'mods/paldea-station-prompt/romfs/ik_event/bin/event_taxi_data/taxi_destination_data.bin',
    'mods/paldea-station-prompt/romfs/world/exl/map_building_data/map_building_data/map_building_data.bin',
    'mods/paldea-station-prompt/romfs/world/ik_data/field/area_jump/field_area_jump_point/field_area_jump_point_array.bin',
    'mods/academy-area-registry/romfs/world/ik_data/field/area/field_scene_area/field_scene_area_array.bin',
    'mods/violet-station-assets/romfs/world/ik_scene/field/area/p1_acad_/p1_acad_0.trscn',
)


def configured_path(config, name):
    value = config.get(name)
    if not isinstance(value, str) or not Path(value).is_absolute():
        raise ValueError(f'Set {name} to an absolute local path in the launcher configuration.')
    path = Path(value).resolve()
    if path.anchor.startswith('\\\\'):
        raise ValueError(f'{name} must be on a local drive.')
    return path


def require_files(*paths):
    for path in paths:
        if not path.is_file() or not path.stat().st_size:
            raise FileNotFoundError(f'Missing local file: {path}')


def file_hash(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def state_root(config):
    root = configured_path(config, 'data_root')
    if REPO.is_relative_to(root) or root.is_relative_to(REPO) or root == Path(root.anchor):
        raise ValueError('Choose a separate data folder outside the source checkout.')
    karpur = config.get('karpur_root')
    if karpur:
        install = configured_path(config, 'karpur_root')
        if root.is_relative_to(install) or install.is_relative_to(root):
            raise ValueError('The crossover data folder must be separate from the KarPur installation.')
    return root


def safe_output(root, relative):
    path = root / relative
    if path.resolve() != path:
        raise ValueError(f'Output path must not link to another location: {path}')
    return path


def offline_environment(bin_dir):
    env = {key: value for key, value in os.environ.items() if not key.upper().startswith(
        ('LARECOMP_', 'LUMIOSE_', 'LP_', 'TOTK_', 'GIT_CONFIG_', 'PYTHONPATH', 'PYTHONHOME'))}
    env.update(PATH=str(bin_dir) + os.pathsep + env.get('PATH', ''), PYTHONDONTWRITEBYTECODE='1',
               GIT_NO_LAZY_FETCH='1', GIT_TERMINAL_PROMPT='0', GIT_CONFIG_COUNT='1',
               GIT_CONFIG_KEY_0='protocol.allow', GIT_CONFIG_VALUE_0='never',
               LARECOMP_NO_UPDATE_CHECK='1')
    return env


def run(argv, cwd, env):
    return subprocess.run([str(arg) for arg in argv], cwd=cwd, env=env, check=False).returncode


@contextmanager
def owned_operation(root):
    import msvcrt
    root.mkdir(parents=True, exist_ok=True)
    with safe_output(root, 'operation.lock').open('a+b') as lock:
        lock.seek(0)
        try:
            msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
        except OSError as error:
            raise RuntimeError('Another crossover build or game is running.') from error
        try:
            yield
        finally:
            lock.seek(0)
            msvcrt.locking(lock.fileno(), msvcrt.LK_UNLCK, 1)


def station_return_host(data, library):
    host = safe_output(data, 'station-return/lasrecomp.exe')
    record = safe_output(data, 'station-return/profile.json')
    assets = [safe_output(data, name) for name in STATION_FILES]
    require_files(host, record, *assets)
    info = json.loads(record.read_text(encoding='utf-8'))
    if not isinstance(info, dict) or info.get('kind') != 'station-return':
        raise ValueError('Expected a locally prepared Station return profile.')
    if (info.get('host_sha256') != file_hash(host) or info.get('library_sha256') != file_hash(library)
            or info.get('assets') != {name: file_hash(path) for name, path in zip(STATION_FILES, assets, strict=True)}):
        raise ValueError('The Station return host, game or route files changed. Prepare the local profile again.')
    return host


def za_action(config, root, action, *, check_only=False):
    data = safe_output(root, 'za')
    game = safe_output(root, 'za/extracted')
    require_files(HOST, game / 'exefs/main', game / 'exefs/sdk')
    if not (game / 'romfs').is_dir():
        require_files(game / 'romfs.bin')
    for relative in ('.gamebuild', 'lasgame.dll', 'lasgame.dll.id'):
        safe_output(game, relative)
    bin_dir = configured_path(config, 'za_ucrt') / 'bin'
    env = offline_environment(bin_dir)
    env.update(LARECOMP_DATA_ROOT=str(data), LARECOMP_NO_LAUNCHER='1')
    if action == 'build':
        compiler = bin_dir / 'clang.exe'
        require_files(compiler, HOST.with_name('lasrecomp.dll.a'))
        env.update(LARECOMP_CC=str(compiler), LARECOMP_GEN=sys.executable,
                   LARECOMP_GEN_SCRIPT=str(REPO / 'tools/gen.py'),
                   PYTHONPATH=str(configured_path(config, 'za_python_packages')))
        if check_only:
            return 0
        return run([HOST, '--build-game', game], REPO, env)
    library = game / 'lasgame.dll'
    require_files(library, game / 'lasgame.dll.id')
    env['LARECOMP_GAME_LIB'] = str(library)
    station_return = config.get('za_station_return', False)
    if type(station_return) is not bool:
        raise ValueError('Set za_station_return to true or false.')
    host = HOST
    if station_return:
        host = station_return_host(data, library)
        env['LARECOMP_STATION_RETURN'] = '1'
    return run([host, '--play', game], REPO, env)


def violet_action(config, root, action, *, check_only=False):
    install = configured_path(config, 'karpur_root')
    toolchain = configured_path(config, 'karpur_ucrt')
    python = install / 'python/python.exe'
    exefs = install / 'game/extracted/update/exefs'
    romfs = install / 'game/romfs'
    runtime = configured_path(config, 'violet_runtime') if config.get('violet_runtime') else install / 'runtime'
    lua = configured_path(config, 'violet_integration_lua') if config.get('violet_integration_lua') else None
    require_files(python, exefs / 'main', exefs / 'main.npdm', romfs / 'romfs.bin', romfs / 'index.json')
    env = offline_environment(toolchain / 'bin')
    env['KARPUR_UCRT'] = str(toolchain)
    profile = safe_output(root, 'violet/profile')
    work = safe_output(root, 'violet')
    active = safe_output(root, 'violet/active-build.json')
    paths = ['--exefs', exefs, '--romfs', romfs, '--profile', profile]
    if lua is not None:
        require_files(lua)
    inputs = {'install': str(install), 'runtime': str(runtime),
              'exefs': {file.name: file_hash(file) for file in sorted(exefs.iterdir()) if file.is_file()},
              'romfs_index': file_hash(romfs / 'index.json'), 'lua': file_hash(lua) if lua else None}
    if action == 'play':
        if lua is None:
            raise ValueError('Configure a compatible Violet integration before playing the crossover route.')
        require_files(active, install / 'build/xlate/totk_xlate.exe')
        try:
            receipt = json.loads(active.read_text(encoding='utf-8'))
            if not isinstance(receipt, dict) or not isinstance(receipt.get('build'), str):
                raise ValueError('Invalid build record')
            build_id = uuid.UUID(receipt['build']).hex
        except ValueError as error:
            raise ValueError('The Violet build record is damaged. Build Violet again before playing.') from error
        if receipt.get('inputs') != inputs:
            raise ValueError('Violet files or the integration changed. Build Violet again before playing.')
        executable = safe_output(work, f'{build_id}/build/karpur.exe')
        require_files(executable)
        env.update(TOTK_LUA_MOD='1', TOTK_LUA_MOD_FILE=str(lua),
                   TOTK_XLATE=str(install / 'build/xlate/totk_xlate.exe'))
        return run([executable, *paths], work, env)

    builder = install / 'tools/build_game.py'
    generator = install / 'recomp/gen.py'
    require_files(builder, generator, runtime / 'cpu.h', toolchain / 'bin/clang.exe', toolchain / 'bin/ninja.exe')
    if not any(path.is_file() for path in (toolchain / 'include/vma/vk_mem_alloc.h',
                                            install / 'toolchain/vma/vk_mem_alloc.h')):
        raise FileNotFoundError('Install the cached VMA header before compiling offline.')
    if check_only:
        return 0
    build_id = uuid.uuid4().hex
    stage = safe_output(work, build_id)
    stage.mkdir(parents=True)
    generated, output = stage / 'generated', stage / 'build'
    result = run([python, generator, '--exefs', exefs, '--out', generated, '--jobs', JOBS], install, env)
    if result:
        return result
    result = run([python, builder, '--full-build', '--runtime', runtime, '--gen', generated,
                  '--out', output, '--jobs', JOBS, *paths], install, env)
    if result:
        return result
    require_files(output / 'karpur.exe')
    receipt = stage / 'build.json'
    receipt.write_text(json.dumps({'build': build_id, 'inputs': inputs}), encoding='utf-8')
    os.replace(receipt, active)
    return 0


def launch_host(config, filename, root):
    require_files(HOST)
    env = offline_environment(configured_path(config, 'za_ucrt') / 'bin')
    data = safe_output(root, 'za')
    env.update(LARECOMP_DATA_ROOT=str(data), PALDEA_CROSSOVER_CONFIG=str(filename),
               PALDEA_CROSSOVER_PYTHON=sys.executable)
    return run([HOST], REPO, env)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config', type=Path, default=DEFAULT_CONFIG)
    commands = parser.add_subparsers(dest='action', required=True)
    commands.add_parser('open')
    for action in ('build', 'play'):
        commands.add_parser(action).add_argument('game', choices=('za', 'violet', 'all') if action == 'build' else ('za', 'violet'))
    args = parser.parse_args(argv)
    try:
        filename = args.config.resolve()
        if not filename.is_file():
            raise FileNotFoundError(f'Create {filename} from crossover.example.json and set your local paths.')
        try:
            config = json.loads(filename.read_text(encoding='utf-8-sig'))
        except json.JSONDecodeError as error:
            raise ValueError(f'Fix {filename}: {error.msg} (line {error.lineno}, column {error.colno}).') from error
        if not isinstance(config, dict):
            raise ValueError(f'{filename} must contain a JSON object with your local paths.')
        root = state_root(config)
        if args.action == 'open':
            return launch_host(config, filename, root)
        with owned_operation(root):
            games = ('za', 'violet') if args.game == 'all' else (args.game,)
            if args.game == 'all':
                for action in (za_action, violet_action):
                    action(config, root, 'build', check_only=True)
            for game in games:
                print(f'[crossover] {args.action.capitalize()} {game}', flush=True)
                action = za_action if game == 'za' else violet_action
                result = action(config, root, args.action)
                if result:
                    return result
            return 0
    except (KeyError, OSError, ValueError, RuntimeError) as error:
        print(f'Crossover: {error}', file=sys.stderr, flush=True)
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
