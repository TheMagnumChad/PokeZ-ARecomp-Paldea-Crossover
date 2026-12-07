"""Expose the verified Station route as a separate profile in the local launcher."""

from argparse import ArgumentParser
import importlib.util
import json
from pathlib import Path
from shutil import copyfile, copytree
import sys
from unittest.mock import patch

import crossover
import za_station_launcher_play as smoke


REPO = smoke.REPO
PREVIEW = smoke.OUT.parent / 'adieu-preview'
CONFIG = PREVIEW / 'crossover.local.json'
SHORTCUT = REPO.parent / 'Open Paldea Station Preview.cmd'
INSTALLED = REPO / 'tools/crossover.py'
STOCK_SHA = '394588ba1f16f8da4fa3ea2015b27f8ccf23014590bc5553b83d85796a4df62e'
STOCK_CONFIG = REPO / 'crossover.local.json'
AUTHORED = Path(crossover.__file__)
SAVE_SHA = 'd90f0da1c72536701cb746ac2e314ff6d8b2fc43e241edb4484b35fd67754218'
digest, require = smoke.choice.digest, smoke.choice.require


def verify_launcher(module, config):
    data = PREVIEW / 'za'
    game = data / 'extracted'
    executable = data / 'station-return/lasrecomp.exe'
    with patch.object(module, 'run', return_value=0) as called:
        require(module.launch_host(config, CONFIG, PREVIEW) == 0, 'Preview launcher could not be routed')
        args, cwd, env = called.call_args.args
        require(args == [module.HOST] and cwd == REPO and env['PALDEA_CROSSOVER_CONFIG'] == str(CONFIG),
                'The installed launcher screen must hand off the preview config')
        require(module.main(['--config', str(CONFIG), 'play', 'za']) == 0, 'Preview Play failed validation')
        args, cwd, env = called.call_args.args
        require(args == [executable, '--play', game] and cwd == REPO
                and env['LARECOMP_DATA_ROOT'] == str(data) and env['LARECOMP_STATION_RETURN'] == '1'
                and 'LARECOMP_SAVE_DIR' not in env, 'Play must select the private host and normal private save')


def install():
    original_config = STOCK_CONFIG.read_bytes()
    source_config = json.loads(original_config.decode('utf-8-sig'))
    authored_sha = digest(AUTHORED)
    require(digest(INSTALLED) in (STOCK_SHA, authored_sha), 'The installed launcher has additional local changes')
    require(not source_config.get('za_station_return') and source_config['data_root'] != str(PREVIEW),
            'Expected a distinct default launcher profile')
    plan, seed, _, _, identity, expected = smoke.preflight()
    actual = smoke.readback(plan, seed, identity, expected)
    require(actual['save']['final_private_main_sha256'] == SAVE_SHA, 'The verified launcher replay changed')
    require(not PREVIEW.exists() and not SHORTCUT.exists(), 'A preview was already staged. Keep its current save.')
    original_game = smoke.OUT / 'za'
    data = PREVIEW / 'za'
    data.mkdir(parents=True)
    for folder in ('extracted', 'mods', 'station-return'):
        copytree(original_game / folder, data / folder)
    copyfile(original_game / 'larecomp.ini', data / 'larecomp.ini')
    copytree(seed / 'save', data / 'save')
    for prior in (seed, original_game):
        require(not (data / smoke.MAIN).samefile(prior / smoke.MAIN), 'The preview save must be independent')
    require(digest(data / smoke.MAIN) == identity['seed_main_sha256']
            and (data / 'extracted/romfs.bin').stat().st_size == (original_game / 'extracted/romfs.bin').stat().st_size,
            'The preview must start from the verified Station save and game')
    config = {'data_root': str(PREVIEW), 'za_ucrt': source_config['za_ucrt'], 'za_station_return': True}
    CONFIG.write_text(json.dumps(config, indent=2) + '\n', encoding='utf-8')
    with patch.multiple(crossover, REPO=REPO, HOST=REPO / 'build/lasrecomp.exe'):
        verify_launcher(crossover, config)

    temporary = INSTALLED.with_name('crossover.station-preview.tmp')
    require(digest(INSTALLED) in (STOCK_SHA, authored_sha), 'The installed launcher changed during staging')
    with temporary.open('xb') as stream:
        stream.write(AUTHORED.read_bytes())
    temporary.replace(INSTALLED)
    spec = importlib.util.spec_from_file_location('installed_crossover', INSTALLED)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    verify_launcher(module, config)
    require(STOCK_CONFIG.read_bytes() == original_config and digest(INSTALLED) == authored_sha,
            'The normal launcher config must remain unchanged')
    with SHORTCUT.open('x', encoding='utf-8', newline='\r\n') as command:
        command.write(f'@echo off\nsetlocal\n"{sys.executable}" "{INSTALLED}" --config "{CONFIG}" open\n'
                      'if errorlevel 1 pause\n')
    print(json.dumps({'shortcut': str(SHORTCUT), 'preview_config': str(CONFIG),
                      'initial_save_sha256': identity['seed_main_sha256'], 'launcher_sha256': authored_sha,
                      'default_config_preserved': True}), flush=True)


if __name__ == '__main__':
    cli = ArgumentParser(description=__doc__)
    cli.add_argument('mode', choices=('install',))
    cli.parse_args()
    install()
