"""Compose the eight gym tests on the selected CH service event."""
import argparse
import json
from pathlib import Path
import tempfile

import W25_glaseado as dz
import W25_gym_tests as g
import W25b_fixture
import W25b_tests
import W25C_menu as menu


def check(root, event, profile):
    manifest = json.loads((root / 'manifest.json').read_bytes())
    if manifest['profile'] != profile or manifest['pending_tests'] or manifest['choice_backend'] != 'menu':
        raise ValueError('Expected a complete combined gym stage for the selected profile')
    files = {key: g._long(root / 'romfs' / key).read_bytes() for key in manifest['files']}
    for key, data in files.items():
        if g.w.sha(data) != manifest['files'][key]['sha256']:
            raise ValueError(f'Combined stage digest mismatch: {key}')
    if manifest['ch_event_sha256'] != g.w.sha(event.read_bytes()):
        raise ValueError('CH service event has changed')
    dz.fixture(manifest, files)
    W25b_fixture.main(root)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--ch', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--check', action='store_true')
    parser.add_argument('--stock', action='store_true')
    parser.add_argument('--compass', action='store_true')
    parser.add_argument('--tf7', action='store_true')
    parser.add_argument('--tf20', action='store_true')
    parser.add_argument('--tf21', action='store_true')
    parser.add_argument('--tf22', action='store_true')
    parser.add_argument('--gate', choices=('production', 'qa-open'), default='production')
    parser.add_argument('--doubles', choices=('skip', 'singles'))
    parser.add_argument('--w12', choices=('03b',))
    args = parser.parse_args()
    if args.out.resolve().drive.upper() != 'D:':
        raise ValueError('Combined gym output must use private D: staging')
    event = args.ch / 'mods/ch-paldea-services/romfs' / menu.EVENT
    profile = 'compass' if args.compass else 'stock'
    if args.check:
        return check(args.out, event, profile)
    W25b_tests.install(g, choice='menu', event_base=event)
    base = g.build(profile, args.gate, 'field')
    manifest, files = dz.build(profile, combined_base=base)
    manifest['ch_event_sha256'] = manifest['w25c']['event_check']['base_sha256']
    manifest['stage'] = 'w25-combined'
    manifest['final_build_ready'] = args.gate == 'production' and not manifest['pending_tests']
    manifest['composition'] = dict(base=base[1]['stage'], overlay=dz.LAYOUT,
                                   appended_tables=[dz.ATH, dz.REG], menu_base='ch-paldea-services')
    if args.out.exists():
        if (args.out / 'manifest.json').read_bytes() != g.cl.json_bytes(manifest):
            raise ValueError('Existing combined stage differs from the selected inputs')
        return check(args.out, event, profile)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=args.out.parent) as scratch:
        root = Path(scratch) / 'stage'
        for key, data in files.items():
            dest = g._long(root / 'romfs' / key)
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(data)
        (root / 'manifest.json').write_bytes(g.cl.json_bytes(manifest))
        check(root, event, profile)
        root.rename(args.out)


if __name__ == '__main__':
    main()
