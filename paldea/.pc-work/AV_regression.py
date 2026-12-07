"""W15 Lumiose regression. Use check for static preflight; submit native specs via Claude's slot."""

import argparse
import ast
from hashlib import file_digest, sha256
import json
import os
from pathlib import Path, PurePosixPath
import re
from unittest.mock import patch


HERE = Path(__file__).resolve().parent
PRIVATE = Path(r'D:\Games\Paldea\pc-agent-20261114\private')
QA = PRIVATE / 'unified-za-qa'
STOCK = PRIVATE / 'unified-za-host-01'
RUNNER = HERE / 'run_unified_za_qa.py'
LAYER = 'av_regression_ingredient'
MAIN = Path('save/save_0/main')
LAYERS = ('w18-assets', 'w12', 'w18-encounter-probe', 'w16', 'w17')
MANIFESTS = {
    'w12': 'w12/mods/w12-sv-pokemon',
    'w18-encounter-probe': 'w12/mods/w18-custom-probe',
    'w16': 'w16/overlay',
    'w17': 'w17/overlay',
}
DEX_CONTENTS = 'world/exl/pokedex_contents_data/pokedex_contents_data/pokedex_contents_data.bin'
BUTTON = r'(?:A|B|X|Y|L|R|ZL|ZR|PLUS|MINUS|(?:R?STICK_)?(?:UP|DOWN|LEFT|RIGHT))'


def require(condition, message):
    if not condition:
        raise ValueError(message)


def read(path):
    return json.loads(path.read_bytes())


def digest(path):
    with path.open('rb') as stream:
        return file_digest(stream, 'sha256').hexdigest()


def pinned(path, expected):
    require(digest(path) == expected, f'Pin changed for {path.name}')
    return read(path)


def label(value):
    return isinstance(value, str) and re.fullmatch(r'[a-z0-9][a-z0-9-]{0,17}', value)


def check_release(job):
    # 2026-12-01 lead: a build can pass under a fresh slot label (job + 1-2 letters, e.g. mh-17u); accept that proof.
    names = [job] + sorted(p.name for p in (PRIVATE / 'runs').glob(job + '*')
                           if re.fullmatch(re.escape(job) + r'[a-z]{1,2}', p.name))
    for name in names:
        path = PRIVATE / 'runs' / name / 'profile.json'
        if not path.is_file():
            continue
        proof = read(path)
        if (proof['label'] == name and proof['status'] == 'passed' and proof['exit_code'] == 0
                and proof['all_children_exited'] and proof['lease_released']):
            return
    require(False, f'{job} did not pass and release (checked {names})')


def selected_host(config, stock):
    host = config.get('host')
    if host is None:
        return STOCK / 'host/lasrecomp.exe', stock['host_sha256']
    check_release(host['job'])
    root = PRIVATE / host['directory']
    receipt = pinned(root / 'receipt.json', host['receipt_sha256'])
    exe = root / 'lasrecomp.exe'
    require(receipt['kind'] == host['kind'] and receipt['passed'] is True
            and receipt['stock_host_sha256'] == stock['host_sha256']
            and receipt['expected_unchanged_library_sha256'] == stock['library_sha256']
            and receipt['stock_import_symbol_set_matched'] is True
            and digest(exe) == receipt['host_sha256'], 'Host does not match its closed Z-A build receipt')
    if 'w17-views' in host['features']:
        require(receipt['base_section'] == ('lumiose', 'hyperspace').index(config['w17_section']),
                'W17 host and data sections differ')
    return exe, receipt['host_sha256']


def layer_inventory(config):
    """Check ordered layer selection and sealed logical paths without mounting."""
    layers = config['layers']
    require(layers == [name for name in LAYERS if name in layers], 'Unknown, duplicate or unordered layer')
    require('w18-assets' not in layers or 'w12' in layers, 'W18 assets require their W12 table rows')
    require('w18-encounter-probe' not in layers or {'w18-assets', 'w16', 'w17'} <= set(layers),
            'W18 probe requires the W18, W16 and W17 stack')
    require(set(config['manifest_sha256']) == set(layers) - {'w18-assets'}, 'Pin every selected manifest')
    require(config['w17_section'] in ('lumiose', 'hyperspace'), 'Unknown native Pokédex section')
    host = config.get('host')
    if host is not None:
        require(all(re.fullmatch(r'[a-z0-9][a-z0-9-]{0,95}', host[k]) for k in ('directory', 'job')),
                'Host paths must be private basenames')
        features = host['features']
        require(len(features) == len(set(features)) and set(features) <= {'driver-clerk', 'w17-views'},
                'Unknown or duplicate host feature')
        require('w17-views' not in features or 'w17' in layers, 'W17 views require the W17 data mount')
    seen = {}
    counts = {}

    def add(name, path):
        key = path.as_posix().casefold()
        require(key not in seen, f'Conflicting ROMFS providers: {seen.get(key)} and {name} for {key}')
        seen[key] = name

    for name in layers:
        if name == 'w18-assets':
            import run_w18_custom_lead_qa as w18

            files = [p for part in w18.DELIBIRD_PARTS for p in sorted((w18.DELIBIRD / part).rglob('*'))
                     if p.is_file()]
            require(all(any(p.is_relative_to(w18.DELIBIRD / part) for p in files)
                        for part in w18.DELIBIRD_PARTS), 'W18 model folder or item icon is missing')
            stamp = sha256()
            for path in files:
                relative = path.relative_to(w18.DELIBIRD)
                add(name, relative)
                stamp.update(f'{relative.as_posix()} {digest(path)}\n'.encode())
            require(stamp.hexdigest() == config['w18_assets_sha256'], 'W18 asset inventory changed')
            counts[name] = len(files)
            continue
        manifest = pinned(PRIVATE / MANIFESTS[name] / 'overlay-manifest.json',
                          config['manifest_sha256'][name])
        counts[name] = len(manifest['files'])
        require(counts[name] > 0, f'Empty layer {name}')
        for row in manifest['files']:
            relative = PurePosixPath(row['relative_file'])
            require(not relative.is_absolute() and '..' not in relative.parts
                    and not any(':' in part or '\\' in part for part in relative.parts),
                    f'Unsafe manifest path in {name}')
            if 'romfs' in relative.parts:
                add(name, PurePosixPath(*relative.parts[relative.parts.index('romfs') + 1:]))
        if name == 'w17':
            add(name, PurePosixPath(DEX_CONTENTS))
    return counts


def mount(config, data):
    import W12_mount
    import W16_mount
    import W17_mount
    import run_w18_custom_lead_qa as w18

    require(data.resolve(strict=True) == data and data.parent.parent == QA and data.name == 'data'
            and not (data / 'mods').exists(), 'Expected a fresh private QA data directory')
    mounted = {}
    for name in config['layers']:
        if name == 'w18-assets':
            mounted[name] = w18.mount_delibird_parts(data)
        elif name in ('w12', 'w18-encounter-probe'):
            # W17 patches the W12 personal table in place. The verified-copy helper isolates it.
            mounted[name] = W12_mount.mount(data, (Path(MANIFESTS[name]).name,))
        elif name == 'w16':
            _, mounted[name] = W16_mount.mount(data)
        elif name == 'w17':
            dex = W17_mount.mount(data, config['w17_section'])
            mounted[name] = {
                'contents_sha256': digest(data / 'mods' / dex['mod'] / 'romfs' / DEX_CONTENTS),
                'personal_sha256': digest(Path(dex['personal_written'])) if dex['listed_new_species'] else None,
                'views_sha256': digest(data / W17_mount.VIEWS_FILE),
            }
    if 'driver-clerk' in (config.get('host') or {}).get('features', []):
        import za_station_clerk_unpause_scope as driver

        root = data / 'mods/av-scoped-driver'
        with patch.object(driver, 'STOCK_DIR', data / 'AV_taxi_stock'):
            files = driver.overlay_and_stock()
        for path, raw in files.items():
            target = root / 'romfs' / path
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(raw)
        (root / 'mod.json').write_text(
            json.dumps({'name': 'av-scoped-driver', 'author': 'Paldea QA', 'version': '1'}), encoding='utf-8')
        mounted['driver-clerk'] = {
            **{path: sha256(raw).hexdigest() for path, raw in files.items()},
            **{p.name: digest(p) for p in sorted((data / 'AV_taxi_stock').iterdir())},
        }
    (data / 'AV_mount.json').write_text(json.dumps(mounted, sort_keys=True, indent=2), encoding='utf-8')
    return mounted


def check_routes(cases):
    seed = cases['play']['supplied_save_seed']
    require(label(seed), 'Use a short, authenticated supplied Lumiose seed')
    require(label(cases['play']['label']) and label(cases['continue']['label'])
            and len({cases['play']['label'], cases['continue']['label'], seed}) == 3, 'Run labels must be fresh and distinct')
    require(cases['continue']['qa_save_seed'] == cases['play']['label'], 'Continue must use this run’s Save')
    for leg, seed_key in (('play', 'supplied_save_seed'), ('continue', 'qa_save_seed')):
        control = cases[leg]
        require(set(control) == {'label', 'input', 'stop_frame', 'capture_frames', seed_key},
                f'Unexpected native control field in {leg}')
        stop, frames = control['stop_frame'], control['capture_frames']
        require(type(stop) is int and 30 <= stop <= 17200 and 1 <= len(frames) <= 18
                and frames == sorted(set(frames)) and all(type(f) is int and 0 < f < stop - 1 for f in frames),
                f'Invalid frame bounds in {leg}')
        last = {}
        previous = -1
        for event in control['input'].split(','):
            match = re.fullmatch(rf'(\d+):({BUTTON}):(\d+)', event)
            require(match is not None, f'Invalid internal input in {leg}: {event}')
            frame, button, duration = int(match[1]), match[2], int(match[3])
            require(frame >= previous and frame >= last.get(button, 0) and duration > 0 and frame + duration < stop,
                    f'Input overlaps or exceeds stop in {leg}: {event}')
            last[button] = frame + duration
            previous = frame
        require(control['input'].startswith('900:A:10,'), f'Expected native Continue input in {leg}')


def runner_source():
    raw = RUNNER.read_text(encoding='utf-8')
    anchors = {
        "    assert sha256(library) == receipt['library_sha256']\n":
            "    exe, host_sha = _av_host(receipt)\n",
        '    timeout = 375 if stop > 14500 else 320\n':
            '    env.update(_av_env(data))\n',
    }
    for anchor, line in anchors.items():
        require(raw.count(anchor) == 1, 'Shared native runner changed; review the AV integration')
        raw = raw.replace(anchor, line + anchor if anchor.startswith('    timeout') else anchor + line, 1)
    return raw


def native_env(config, data):
    features = (config.get('host') or {}).get('features', [])
    env = {}
    if 'driver-clerk' in features:
        env.update(LARECOMP_QA_TAXI_RIDE='1', LARECOMP_QA_TAXI_STOCK_DIR=str(data / 'AV_taxi_stock'),
                   LARECOMP_QA_CLERK_UNPAUSE='1')
    if 'w17-views' in features:
        import W17_mount
        env['LARECOMP_W17_DEX_VIEWS'] = str(data / W17_mount.VIEWS_FILE)
    return env


def native_run(cases, leg, stamp):
    scratch = Path(os.environ.get('TEMP', '')).resolve()
    require(scratch.is_relative_to(PRIVATE.parent / 'scratch/runs') and scratch.name == 'tmp'
            and os.environ.get('PYTHONDONTWRITEBYTECODE') == '1',
            'Submit the spec through the ordinary Claude slot runner')
    require(__debug__, 'The shared native runner requires Python assertions')
    config = cases['stack']
    control = cases[leg].copy()
    out = QA / control['label']
    require(not out.exists(), 'Use a fresh QA label')
    if leg == 'play':
        source = QA / '_supplied-saves' / control['supplied_save_seed']
        expected = cases['seed_main_sha256']
    else:
        source = QA / control['qa_save_seed']
        check_release(source.name)
        saved = read(source / 'AV_receipt.json')
        require(saved['leg'] == 'play' and saved['stack_stamp'] == stamp,
                'Play must pass its technical checks on the identical build and stack')
        expected = saved['output_main_sha256']
    require(digest(source / MAIN) == expected, 'Seed main changed')
    scope = {'__file__': str(RUNNER), '__name__': 'av_native_runner',
             '_av_host': lambda receipt: selected_host(config, receipt),
             '_av_env': lambda data: native_env(config, data)}
    exec(compile(runner_source(), str(RUNNER), 'exec'), scope)
    scope['LAYERS'][LAYER] = __name__
    control.update({LAYER: config, 'render_at_1x': True, 'trace_reads': True})
    # The shared runner accepts a control file. Keep this copy in the slot's D: scratch dir.
    path = scratch / f'AV_{control["label"]}.json'
    with path.open('x', encoding='utf-8') as stream:
        json.dump(control, stream)
    if scope['main'](path) != 0:
        return 1
    receipt = read(out / 'receipt.json')
    require(all(receipt[k] is True for k in ('explicit_private_desktop_requested', 'fresh_private_save',
                                            'game_render_series_complete', 'source_romfs_unchanged',
                                            'known_host_and_game_library', 'staged_romfs_mounted'))
            and receipt['global_input_or_desktop_switch'] is False, 'Incomplete or non-isolated native receipt')
    if 'w17-views' in (config.get('host') or {}).get('features', []):
        log = (out / 'game.log').read_text(encoding='utf-8', errors='replace')
        require(re.search(r'\[w17-dex-views\] installed .* forced 0(?: set 0)?\s*$', log, re.M),
                'W17 native views did not install without QA unlocks')
    output_main = digest(out / MAIN)
    require(digest(source / MAIN) == expected, 'Source main changed')
    require(leg != 'play' or output_main != expected, 'Gameplay produced no new private main')
    mount_stamp = digest(out / 'data/AV_mount.json')
    require(leg == 'play' or mount_stamp == saved['mount_stamp'], 'Effective mounts changed between launches')
    result = {'leg': leg, 'stack_stamp': stamp, 'input_main_sha256': expected,
              'output_main_sha256': output_main, 'mount_stamp': mount_stamp, 'visual_review_required': True}
    (out / 'AV_receipt.json').write_text(json.dumps(result, indent=2), encoding='utf-8')
    print(json.dumps(result))
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode', choices=('check', 'play', 'continue'))
    parser.add_argument('cases', type=Path)
    args = parser.parse_args()
    cases = read(args.cases)
    check_routes(cases)
    config = cases['stack']
    counts = layer_inventory(config)
    stock = pinned(STOCK / 'build-receipt.json', config['stock_receipt_sha256'])
    _, host_sha = selected_host(config, stock)
    seed = pinned(QA / '_supplied-saves' / cases['play']['supplied_save_seed'] / 'receipt.json',
                  cases['seed_receipt_sha256'])
    require(seed['kind'] == 'user_supplied_za_save' and seed['source_archive_unchanged']
            and seed['main_sha256'] == cases['seed_main_sha256'], 'Supplied seed receipt changed')
    stamp_inputs = [config, host_sha, stock['library_sha256'], cases['play'], seed['main_sha256']]
    stamp = sha256(json.dumps(stamp_inputs, sort_keys=True).encode()).hexdigest()
    if args.mode == 'check':
        ast.parse(runner_source())
        for leg in ('play', 'continue'):
            run = cases[leg]['label']
            require(not (QA / run).exists() and not (PRIVATE / 'runs' / run).exists(), f'Run label in use: {run}')
        print(json.dumps({'static_check': 'passed', 'layers': counts, 'host_sha256': host_sha,
                          'stack_stamp': stamp, 'captures': {k: len(cases[k]['capture_frames'])
                                                           for k in ('play', 'continue')}}))
        return 0
    return native_run(cases, args.mode, stamp)


if __name__ == '__main__':
    raise SystemExit(main())
