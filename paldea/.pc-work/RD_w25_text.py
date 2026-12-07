"""Build and mount a private QM text variant of an exact sealed W25 stage."""
import json
import os
from pathlib import Path
import runpy
import sys
from tempfile import TemporaryDirectory
from traceback import print_exc


def read_stage(root, expected):
    import W25_gym_tests as gym

    raw = gym._long(root / 'manifest.json').read_bytes()
    if gym.w.sha(raw) != expected:
        raise ValueError(f'W25 manifest identity changed: {root}')
    return json.loads(raw)


def build(source, expected, destination):
    import QM_verify
    import W25_gym_tests as gym
    from W25b_tests import AUTHORED_B2, _bank_values
    from W7S_convert import LIVE_VERIFIED, za_census
    from W9_archive import Game
    from sv_source import fixture_or_selected

    if os.environ.get('QM_TEXT') != '1':
        raise ValueError('Set QM_TEXT=1 to build the RD variant')
    stage = read_stage(source, expected)
    if stage['bank'] != gym.BANK:
        raise ValueError('Expected the W25 gym bank')
    prefix = f'ik_message/dat/English/script/{gym.BANK}'
    old = gym.Msg(*(gym._long(source / 'romfs' / (prefix + ext)).read_bytes()
                    for ext in ('.dat', '.tbl')))
    census, _ = za_census()
    gym.AUTHORED.update(AUTHORED_B2)
    if 'script/sub_003' not in gym.SV_BANKS:
        gym.SV_BANKS.extend(('script/sub_003', 'script/sub_001'))
        _bank_values(gym)
    with Game('sv', source=fixture_or_selected()) as game:
        bank = gym.Bank(game, set(census) | LIVE_VERIFIED)
        bank.rows = {key: stage['bank_rows'][key] for key in old.labels}
        # Require the same authored/source rows and ordering before applying QM.
        os.environ['QM_TEXT'] = '0'
        try:
            baseline = bank.build()
        finally:
            os.environ['QM_TEXT'] = '1'
        files = bank.build()

    entries = {}
    for name, body in files.items():
        prior = stage['files'].get(name)
        before = gym.w.sha(baseline[name]) if name in baseline else None
        if (prior and prior['sha256']) != before:
            raise ValueError(f'Original bank cannot be reproduced: {name}')
        entries[name] = dict(sha256=gym.w.sha(body), before=before)
    variant = dict(source_sha256=expected, base_mod=stage['base_mod'], files=entries)
    destination.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=destination.parent, prefix='rd-') as tmp:
        root = Path(tmp) / 'variant'
        for name, body in files.items():
            path = root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(body)
        (root / 'manifest.json').write_bytes(gym.cl.json_bytes(variant))
        _, problems = QM_verify.check(root)
        if problems:
            raise ValueError(f'QM readback failed: {problems[:3]}')
        if destination.exists():
            checked, _ = load(destination, expected)
            if checked != variant:
                raise ValueError(f'Existing RD variant differs: {destination}')
        else:
            root.rename(destination)


def load(root, expected, manifest_sha=None):
    import W25_gym_tests as gym

    raw = (root / 'manifest.json').read_bytes()
    if manifest_sha and gym.w.sha(raw) != manifest_sha:
        raise ValueError('RD text manifest identity changed')
    variant = json.loads(raw)
    if variant['source_sha256'] != expected:
        raise ValueError('RD text variant belongs to a different W25 stage')
    payload = {name: (root / name).read_bytes() for name in variant['files']}
    for name, body in payload.items():
        if gym.w.sha(body) != variant['files'][name]['sha256']:
            raise ValueError(f'RD text member changed: {name}')
    return variant, payload


def check(source, expected, root):
    import QM_verify
    import W25_gym_tests as gym

    stage = read_stage(source, expected)
    variant, payload = load(root, expected)
    if variant['base_mod'] != stage['base_mod']:
        raise ValueError('RD variant points at a different mod')
    for name, proof in stage['files'].items():
        raw = gym._long(source / 'romfs' / name).read_bytes()
        if (len(raw), gym.w.sha(raw)) != (proof['bytes'], proof['sha256']):
            raise ValueError(f'Original W25 stage member changed: {name}')
    if len(payload) != 44:
        raise ValueError('Expected 11 W25 banks and 11 namelists')
    speakers, problems = QM_verify.check(root)
    if problems or not speakers:
        raise ValueError(f'QM readback failed: {problems[:3]}')


def run(script, args):
    sys.argv = [script, *args]  # W6T reads talk/profile flags at import time.
    if os.environ.get('QM_TEXT') != '1':
        raise ValueError('Set QM_TEXT=1 to mount the RD variant')
    import W25_run as runner
    from DN_terarium import atomic_file

    original_mount = runner.mount
    root = Path(os.environ['RD_W25_TEXT'])

    def mount(value, data):
        variant, payload = load(root, value['w25_sha256'], os.environ['RD_W25_SHA256'])
        report = original_mount(value, data)
        romfs = runner.g._long(Path(data) / 'mods' / variant['base_mod'] / 'romfs')
        for name in payload:
            target = romfs / name
            prior = runner.w.sha(target.read_bytes()) if target.is_file() else None
            if prior != variant['files'][name]['before']:
                raise ValueError(f'Unexpected mounted W25 text member: {name}')
        for name, body in payload.items():
            target = romfs / name
            target.parent.mkdir(parents=True, exist_ok=True)
            atomic_file(target, body)
        return dict(report, qm_w25_text=str(root))

    runner.mount = mount
    runpy.run_path(script, run_name='__main__')


if __name__ == '__main__':
    action, *args = sys.argv[1:]
    if action in ('--build', '--check'):
        sources, output = map(Path, args)
        operation = build if action == '--build' else check
        failed = False
        for expected, source in json.loads(sources.read_bytes()).items():
            try:
                operation(Path(source), expected, output / expected[:12])
                print(f'{expected[:12]} checked', flush=True)
            except (OSError, ValueError, KeyError):
                print(f'{expected[:12]} failed', flush=True)
                print_exc()
                failed = True
        sys.exit(failed)
    else:
        run(action, args)
