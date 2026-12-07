"""Static preflight and ordinary-slot entry point for the W15 mh-21 matrix."""
import argparse
from hashlib import sha256
import json
from pathlib import Path, PurePosixPath
import tempfile
from unittest.mock import patch

import AV_regression as av
import MH_smoke
import W21_launch

HOST = 'mh-21'
HOST_DIR = av.PRIVATE / f'za-{HOST}'
HOST_PLAN = av.HERE / f'MH_{HOST}-manifest.json'
MOVES = av.PRIVATE / 'w20/moves-05'
PERSONAL = 'avalon/data/personal_array.bin'
MANIFEST = 'overlay-manifest.json'
BASE_MOUNT = av.mount


def release_switches():
    modules = av.read(HOST_PLAN)['module_switches']
    return {key: value for key, (module, value, _) in W21_launch.RELEASE.items()
            if key in modules.get(module, [])}


def world_root():
    import W4_area_mount

    return W4_area_mount.STAGING / 'p1_wrlv/overlay'


def compose_personal(move_rows):
    import W20_moves03 as moves

    source = av.PRIVATE / av.MANIFESTS['w12'] / 'romfs' / PERSONAL
    upstream = av.PRIVATE / 'w12/mods/w12-sv-pokemon-02/romfs' / PERSONAL
    before = av.read(MOVES / MANIFEST)['w12_personal_sha256']
    av.require(av.digest(upstream) == before, 'Moves personal composition base drift')
    raw = source.read_bytes()
    target = moves.za_personal(raw)
    donor = moves.za_personal(upstream.read_bytes())
    ported = moves.za_personal((MOVES / move_rows[PERSONAL]['relative_file']).read_bytes())
    changes = {}
    for key, row in ported.items():
        for slot, field in enumerate(('tm', 'egg', 'reminder', 'learnset'), 22):
            if key not in target or row[field] == donor[key][field]:
                continue
            old, new, current = donor[key][field], row[field], target[key][field]
            if current == old or current == new:
                merged = new
            else:
                av.require(all(values is not None for values in (old, new, current)),
                           f'W12/moves missing vector: {key}, {field}')
                removed = set(old) - set(new)
                merged = [item for item in current if item not in removed]
                merged.extend(item for item in new if item not in old and item not in merged)
            if merged != current:
                changes.setdefault(key, {})[slot] = merged
    return moves.write_personal(raw, changes)


def inputs(config):
    world = av.pinned(world_root() / MANIFEST, config['world_sha256'])
    moves = av.pinned(MOVES / MANIFEST, config['moves_sha256'])
    rows = {row['logical_path']: row for row in moves['files']}
    av.require(av.digest(MOVES / rows[PERSONAL]['relative_file']) == rows[PERSONAL]['sha256'],
               'Moves personal table changed')
    av.require(world['area_id'] == 'p1_wrlv', 'Wrong world area')
    return rows


def mount(config, data):
    import FT_light
    import W17_mount

    rows = inputs(config)
    with tempfile.TemporaryDirectory(dir=data, prefix='w') as scratch:
        work = Path(scratch)
        FT_light.mount({'area': 'p1_wrlv'}, work, link_readonly_assets=True)
        # AV checks that its own mod directory is fresh.
        original_w17 = W17_mount.mount

        def mount_w17(path, section):
            personal = next((path / 'mods').glob(f'*/romfs/{PERSONAL}'))
            personal.write_bytes(compose_personal(rows))
            return original_w17(path, section)

        with patch.object(W17_mount, 'mount', mount_w17):
            report = BASE_MOUNT(config, data)
        for entry in (work / 'mods').iterdir():
            entry.rename(data / 'mods' / entry.name)
    occupied = {p.relative_to(mod / 'romfs').as_posix().casefold()
                for mod in (data / 'mods').iterdir()
                for p in (mod / 'romfs').rglob('*') if p.is_file()}
    mod = data / 'mods/ld-moves'
    mod.mkdir()
    (mod / 'mod.json').write_text(json.dumps({'name': 'ld-moves', 'version': '1', 'author': 'Paldea QA'}))
    for name, row in rows.items():
        if name == PERSONAL:
            continue
        av.require(name.casefold() not in occupied, f'Moves ROMFS collision: {name}')
        payload = (MOVES / row['relative_file']).read_bytes()
        av.require(sha256(payload).hexdigest() == row['sha256'] and len(payload) == row['size'],
                   f'Moves staged file changed: {name}')
        target = mod / 'romfs' / Path(PurePosixPath(name))
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(payload)
    report.update(moves=config['moves_sha256'], world=config['world_sha256'])
    if 'battle' in config:
        import W6C_ctl
        report['battle'] = W6C_ctl.mount(config['battle'], data)
    (data / 'AV_mount.json').write_text(json.dumps(report, sort_keys=True, indent=2), encoding='utf-8')
    return report


def main():
    import sys

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode', choices=('check', 'play', 'continue', 'battle'))
    parser.add_argument('cases', type=Path)
    args = parser.parse_args()
    cases = av.read(args.cases)
    config = cases['stack']
    switches = config['switches']
    reference = av.read(av.HERE / 'W6C_w6c-yng1-a16c.json')
    av.require(cases['battle'] == dict(reference, label=cases['battle']['label']),
               'Battle control differs from the retained a16c route')
    av.require(switches == (release_switches() if cases['enabled'] else {}), 'MH release switches drifted')
    if args.mode == 'check':
        compose_personal(inputs(config))
        import W6C_ctl
        W6C_ctl.dry_check(cases['battle']['w6c_ingredient'])
        battle = cases['battle']['label']
        av.require(av.label(battle) and not (av.QA / battle).exists()
                   and not (av.PRIVATE / 'runs' / battle).exists(), 'Battle label is already used')
    if args.mode == 'battle':
        import os

        scratch = Path(os.environ.get('TEMP', '')).resolve()
        av.require(scratch.is_relative_to(av.PRIVATE.parent / 'scratch/runs') and scratch.name == 'tmp'
                   and os.environ.get('PYTHONDONTWRITEBYTECODE') == '1', 'Use the ordinary isolated lead slot')
        control = cases['battle'].copy()
        config['battle'] = control.pop('w6c_ingredient')
        scope = {'__file__': str(av.RUNNER), '__name__': 'ld_native_runner',
                 '_av_host': lambda receipt: av.selected_host(config, receipt),
                 '_av_env': lambda data: switches}
        exec(compile(av.runner_source(), str(av.RUNNER), 'exec'), scope)
        scope['LAYERS'][av.LAYER] = 'LD_regression'
        control[av.LAYER] = config
        path = scratch / f'{control["label"]}.json'
        with path.open('x', encoding='utf-8') as stream:
            json.dump(control, stream)
        result = scope['main'](path)
    else:
        with patch.object(av, 'mount', mount), patch.object(av, 'native_env', lambda cfg, data: switches):
            sys.argv[1:] = [args.mode, str(args.cases)]
            result = av.main()
    if result == 0 and args.mode != 'check':
        label = cases[args.mode]['label']
        if not switches:
            MH_smoke.log_checks(label, HOST)
        else:
            log = (av.QA / label / 'game.log').read_text(encoding='utf-8', errors='replace')
            av.require(f'[mh-gate] {HOST} merged host, {len(switches)} module switches set, stack ' in log,
                       'Enabled switch count missing from MH gate log')
            for switch in switches:
                av.require(f'[mh-gate] module switch {switch}={switches[switch]}' in log, f'Missing gate entry for {switch}')
    return result


if __name__ == '__main__':
    raise SystemExit(main())



