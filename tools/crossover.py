"""Offline build and play commands for the native crossover launcher on Windows."""
import argparse
from contextlib import contextmanager
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import uuid

from BH_stack import compose as compose_unified_stack
from crossover_game_paths import (configured_path, file_hash, source_folder, validate_pair, validate_sv, validate_za)

REPO = Path(__file__).resolve().parents[1]
DEFAULT_CONFIG = REPO / 'crossover.local.json'
HOST = REPO / 'build' / 'lasrecomp.exe'
JOBS = 4
TERA_SIDECARS = ('SDL3.dll', 'libopus-0.dll', 'totk_xlate.exe', 'totk_xlate.id')
STATION_FILES = (
    'mods/paldea-station-prompt/romfs/ik_message/dat/English/script/byebye.tbl',
    'mods/paldea-station-prompt/romfs/ik_message/dat/English/script/byebye.dat',
    'mods/paldea-station-prompt/romfs/ik_event/bin/event_taxi_data/taxi_destination_data.bin',
    'mods/paldea-station-prompt/romfs/world/exl/map_building_data/map_building_data/map_building_data.bin',
    'mods/paldea-station-prompt/romfs/world/ik_data/field/area_jump/field_area_jump_point/field_area_jump_point_array.bin',
    'mods/academy-area-registry/romfs/world/ik_data/field/area/field_scene_area/field_scene_area_array.bin',
    'mods/violet-station-assets/romfs/world/ik_scene/field/area/p1_acad_/p1_acad_0.trscn',
)


def require_files(*paths):
    for path in paths:
        if not path.is_file() or not path.stat().st_size:
            raise FileNotFoundError(f'Missing local file: {path}')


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
        ('LARECOMP_', 'LUMIOSE_', 'LP_', 'TOTK_', 'PALDEA_CROSSOVER_', 'GIT_CONFIG_', 'PYTHONPATH', 'PYTHONHOME'))}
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


def station_return_host(data, library, sv):
    host = safe_output(data, 'station-return/lasrecomp.exe')
    record = safe_output(data, 'station-return/profile.json')
    assets = [safe_output(data, name) for name in STATION_FILES]
    require_files(host, record, *assets)
    info = json.loads(record.read_text(encoding='utf-8'))
    if not isinstance(info, dict) or info.get('kind') != 'station-return':
        raise ValueError('Expected a locally prepared Station return profile.')
    if info.get('sv_source') != sv.identity():
        raise ValueError('The Station return profile needs to be built locally from the selected SV folder.')
    if (info.get('host_sha256') != file_hash(host) or info.get('library_sha256') != file_hash(library)
            or info.get('assets') != {name: file_hash(path) for name, path in zip(STATION_FILES, assets, strict=True)}):
        raise ValueError('The Station return host, game or route files changed. Prepare the local profile again.')
    return host


def za_action(config, root, action, za, sv, *, check_only=False, launch_env=None):
    data = safe_output(root, 'za')
    code = za.exefs_hashes
    code_id = hashlib.sha256(''.join(code.values()).encode('ascii')).hexdigest()
    game = safe_output(data, f'game-code/{code_id}')
    for relative in ('.gamebuild', 'lasgame.dll', 'lasgame.dll.id'):
        safe_output(game, relative)
    bin_dir = configured_path(config, 'za_ucrt') / 'bin'
    env = offline_environment(bin_dir)
    env.update(LARECOMP_DATA_ROOT=str(data), LARECOMP_NO_LAUNCHER='1')
    if action == 'build':
        compiler = bin_dir / 'clang.exe'
        require_files(HOST, compiler, HOST.with_name('lasrecomp.dll.a'))
        env.update(LARECOMP_CC=str(compiler), LARECOMP_GEN=sys.executable,
                   LARECOMP_GEN_SCRIPT=str(REPO / 'tools/gen.py'),
                   PYTHONPATH=str(configured_path(config, 'za_python_packages')))
        if check_only:
            return 0
        safe_output(game, 'exefs').mkdir(parents=True, exist_ok=True)
        for name, digest in code.items():
            target = safe_output(game, f'exefs/{name}')
            if not target.is_file() or file_hash(target) != digest:
                shutil.copyfile(za.exefs / name, target)
                if file_hash(target) != digest:
                    raise ValueError('The selected Z-A ExeFS changed during preparation. Try the build again.')
        return run([HOST, '--build-game', game], REPO, env)
    library = game / 'lasgame.dll'
    if not library.is_file() or not (game / 'lasgame.dll.id').is_file():
        raise ValueError('Recompile Z-A for the selected game folder before playing.')
    require_files(library, game / 'lasgame.dll.id')
    env['LARECOMP_GAME_LIB'] = str(library)
    station_return = config.get('za_station_return', False)
    if type(station_return) is not bool:
        raise ValueError('Set za_station_return to true or false.')
    unified = config.get('za_unified_stack', False)
    if type(unified) is not bool:
        raise ValueError('Set za_unified_stack to true or false.')
    if unified:
        if station_return:
            raise ValueError('Choose either the unified stack or the Station return profile.')
        compass = config.get('compass_profile')
        if compass is not None and type(compass) is not bool:
            raise ValueError('Set compass_profile to true or false.')
        host, stack_env = compose_unified_stack(data, za, sv, library, compass=compass)
        env.update(stack_env)
        env.update(release_switches(launch_env))
        return run([host, '--play', za.root], host.parent, env)
    host = HOST
    if station_return:
        host = station_return_host(data, library, sv)
        env['LARECOMP_STATION_RETURN'] = '1'
    elif (data / 'mods/violet-station-assets').exists():
        raise ValueError('The installed Station assets require a locally rebuilt Station return profile.')
    require_files(host)
    env.update(release_switches(launch_env))
    return run([host, '--play', za.root], REPO, env)


def release_switches(launch_env):
    """JO: the module switches sealed in the production receipt (W21 host/launch-env.json), LARECOMP_ only."""
    if not launch_env:
        return {}
    if not isinstance(launch_env, dict) or not all(
            isinstance(k, str) and k.startswith('LARECOMP_') and isinstance(v, str) and '\0' not in v
            for k, v in launch_env.items()):
        raise ValueError('The production receipt has an invalid launch_env.')
    return dict(launch_env)


def sv_action(config, root, action, sv, *, check_only=False):
    install = configured_path(config, 'karpur_root')
    toolchain = configured_path(config, 'karpur_ucrt')
    edition = sv.edition
    title = edition.title()
    python = install / 'python/python.exe'
    runtime_key, lua_key = f'{edition}_runtime', f'{edition}_integration_lua'
    runtime = configured_path(config, runtime_key) if config.get(runtime_key) else install / 'runtime'
    lua = configured_path(config, lua_key) if config.get(lua_key) else None
    env = offline_environment(toolchain / 'bin')
    env['KARPUR_UCRT'] = str(toolchain)
    work = safe_output(root, edition)
    profile = safe_output(work, 'profile')
    active = safe_output(work, 'active-build.json')
    paths = ['--exefs', sv.exefs, '--romfs', sv.romfs, '--profile', profile]
    if lua is not None:
        require_files(lua)
    inputs = {'source': sv.identity(), 'install': str(install), 'runtime': str(runtime),
              'lua': file_hash(lua) if lua else None}
    dlc_relative = f'aoc/{sv.dlc.parent.name}/keyfile.dat'
    if action == 'play':
        if lua is None:
            raise ValueError(f'Configure a compatible {title} integration ({lua_key}) before playing the crossover route.')
        require_files(active)
        try:
            receipt = json.loads(active.read_text(encoding='utf-8'))
            if not isinstance(receipt, dict) or not isinstance(receipt.get('build'), str):
                raise ValueError('Invalid build record')
            build_id = uuid.UUID(receipt['build']).hex
        except ValueError as error:
            raise ValueError(f'The {title} build record is damaged. Build {title} again before playing.') from error
        if receipt.get('inputs') != inputs:
            raise ValueError(f'{title} files or the integration changed. Build {title} again before playing.')
        output = safe_output(work, f'{build_id}/build')
        executable = safe_output(output, 'totk.exe')
        dlc = safe_output(output, dlc_relative)
        if not dlc.is_file() or file_hash(dlc) != sv.dlc_hash:
            raise ValueError(f'The private {title} build is missing its matching DLC. Build {title} again.')
        require_files(executable, safe_output(output, 'romfs-index.bin'),
                      *(safe_output(output, name) for name in TERA_SIDECARS))
        env.update(TOTK_LUA_MOD='1', TOTK_LUA_MOD_FILE=str(lua),
                   TOTK_XLATE=str(output / 'totk_xlate.exe'))
        return run([executable, *paths], work, env)

    builder = install / 'tools/build_game.py'
    generator = install / 'recomp/gen.py'
    patches = install / 'recomp/patches-v400.txt'
    ninja, llvm = install / 'bin/ninja.exe', install / 'llvm'
    deps, rt_lib = runtime / 'deps', runtime / 'libtotkrt.a'
    require_files(python, builder, generator, patches, ninja, llvm / 'bin/clang.exe', runtime / 'cpu.h', rt_lib,
                  deps / 'include/vma/vk_mem_alloc.h', *(install / 'bin' / name for name in TERA_SIDECARS))
    if check_only:
        return 0
    build_id = uuid.uuid4().hex
    stage = safe_output(work, build_id)
    stage.mkdir(parents=True)
    generated, output = stage / 'generated', stage / 'build'
    result = run([python, '-B', generator, '--exefs', sv.exefs, '--out', generated, '--jobs', JOBS,
                  '--patches', patches], install, env)
    if result:
        return result
    result = run([python, '-B', builder, '--full-build', '--runtime', runtime, '--gen', generated,
                  '--out', output, '--jobs', JOBS, '--version', 'v400', '--title', edition,
                  '--expected', sv.expected, '--toolchain', llvm, '--ninja', ninja,
                  '--deps', deps, '--runtime-lib', rt_lib, *paths], install, env)
    if result:
        return result
    require_files(output / 'totk.exe', output / 'romfs-index.bin')
    for name in TERA_SIDECARS:
        shutil.copyfile(install / 'bin' / name, safe_output(output, name))
    dlc = safe_output(output, dlc_relative)
    dlc.parent.mkdir(parents=True)
    shutil.copyfile(sv.dlc, dlc)
    if file_hash(dlc) != sv.dlc_hash:
        raise ValueError(f'The selected {title} DLC changed during preparation. Try the build again.')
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
    env['PALDEA_STATION_RETURN_GUI'] = '1' if config.get('za_station_return') is True else '0'
    for key in ('za_game_folder', 'sv_game_folder'):
        if isinstance(config.get(key), str) and '\0' not in config[key]:
            env[f'PALDEA_CROSSOVER_{key.upper()}'] = config[key]
    return run([HOST], REPO, env)


def read_config(filename):
    if not filename.is_file():
        raise FileNotFoundError(f'Create {filename} from crossover.example.json and set your local paths.')
    try:
        config = json.loads(filename.read_text(encoding='utf-8-sig'))
    except json.JSONDecodeError as error:
        raise ValueError(f'Fix {filename}: {error.msg} (line {error.lineno}, column {error.colno}).') from error
    if not isinstance(config, dict):
        raise ValueError(f'{filename} must contain a JSON object with your local paths.')
    return config


def set_folder(filename, config, root, game, value):
    key = f'{game}_game_folder'
    config[key] = value
    other_key = 'sv_game_folder' if game == 'za' else 'za_game_folder'
    try:
        other = (configured_path(config, other_key),)
    except ValueError:
        other = ()
    folder = source_folder(config, key, root, REPO, *other)
    if game == 'za':
        validate_za(folder)
    else:
        validate_sv(folder, configured_path(config, 'karpur_root'))
    config[key] = str(folder)
    temp = None
    try:
        with tempfile.NamedTemporaryFile(dir=filename.parent, prefix=f'.{filename.name}.',
                                         mode='w', encoding='utf-8', delete=False) as stream:
            temp = Path(stream.name)
            json.dump(config, stream, indent=2, ensure_ascii=False)
            stream.write('\n')
        os.replace(temp, filename)
    finally:
        if temp is not None:
            temp.unlink(missing_ok=True)
    return 0


def pipeline_path(config, override=None):
    path = override or config.get('install_pipeline') or os.environ.get('PALDEA_INSTALL_PIPELINE')
    if not path:
        raise ValueError('Set install_pipeline to the local W21_install.py path.')
    return Path(path).resolve(strict=True)


def verify_production(config):
    import runpy
    receipt = json.loads(configured_path(config, 'production_receipt').read_text(encoding='utf-8'))
    for key in ('za_game_folder', 'sv_game_folder'):
        if Path(receipt[key]).resolve(strict=True) != configured_path(config, key).resolve(strict=True):
            raise ValueError('The production installation uses different game folders.')
    if receipt['compass_profile'] is not config.get('compass_profile', False):
        raise ValueError('The production installation uses a different Compass setting.')
    verifier = pipeline_path(config).with_name('W21_inventory.py')
    runpy.run_path(str(verifier))['verify'](Path(receipt['install']), receipt['seal'])
    return receipt


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config', type=Path, default=DEFAULT_CONFIG)
    commands = parser.add_subparsers(dest='action', required=True)
    commands.add_parser('open')
    commands.add_parser('validate')
    install = commands.add_parser('install')
    commands.add_parser('verify-production')
    install.add_argument('--pipeline', type=Path)
    install.add_argument('--check', action='store_true')
    setter = commands.add_parser('set-folder')
    setter.add_argument('game', choices=('za', 'sv'))
    setter.add_argument('folder')
    for action in ('build', 'play', 'production-play'):
        games = ('za', 'sv', 'violet', 'scarlet')
        commands.add_parser(action).add_argument('game', choices=(*games, 'all') if action == 'build' else games)
    args = parser.parse_args(argv)
    try:
        if args.action == 'install' and args.check and args.pipeline:
            return subprocess.call([sys.executable, '-B', str(args.pipeline.resolve(strict=True)), '--check'])
        filename = args.config.resolve()
        config = read_config(filename)
        root = state_root(config)
        if args.action == 'verify-production':
            verify_production(config)
            return 0
        if args.action == 'open':
            return launch_host(config, filename, root)
        if args.action == 'validate':
            _, sv = validate_pair(config, root, REPO)
            print(f'Z-A 2.0.2 with Mega Dimension and {sv.edition.title()} 4.0.0 with both DLC expansions are ready.')
            return 0
        with owned_operation(root):
            config = read_config(filename)
            if state_root(config) != root:
                raise ValueError('The crossover data folder changed. Start the action again.')
            if args.action == 'set-folder':
                return set_folder(filename, config, root, args.game, args.folder)
            launch_env = None
            if args.action == 'production-play':
                launch_env = verify_production(config).get('launch_env')
                args.action = 'play'
            za, sv = validate_pair(config, root, REPO)
            if args.action == 'install':
                pipeline = pipeline_path(config, args.pipeline)
                if args.check:
                    return subprocess.call([sys.executable, '-B', str(pipeline), '--check'])
                argv = [sys.executable, '-B', str(pipeline)]
                argv.extend(['install', '--launcher-root', str(REPO), '--config', str(filename)])
                compass = config.get('compass_profile')
                if compass is not None:
                    if type(compass) is not bool:
                        raise ValueError('Set compass_profile to true or false.')
                    argv.extend(['--compass', 'on' if compass else 'off'])
                return subprocess.call(argv)
            if args.game in ('scarlet', 'violet') and args.game != sv.edition:
                raise ValueError(f'Settings select {sv.edition.title()}. Use {args.action} sv or select {args.game.title()}.')
            if args.game == 'all':
                za_action(config, root, 'build', za, sv, check_only=True)
                sv_action(config, root, 'build', sv, check_only=True)
            if args.game in ('all', 'za'):
                print(f'[crossover] {args.action.capitalize()} Z-A', flush=True)
                result = za_action(config, root, args.action, za, sv, launch_env=launch_env)
                if result:
                    return result
            if args.game != 'za':
                if args.game == 'all':
                    sv_folder = source_folder(config, 'sv_game_folder', root, REPO)
                    if validate_sv(sv_folder, configured_path(config, 'karpur_root')).identity() != sv.identity():
                        raise ValueError('The selected SV files changed during the Z-A build. Start the build again.')
                print(f'[crossover] {args.action.capitalize()} {sv.edition.title()}', flush=True)
                return sv_action(config, root, args.action, sv)
            return 0
    except (KeyError, OSError, ValueError, RuntimeError) as error:
        print(f'Crossover: {error}', file=sys.stderr, flush=True)
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
