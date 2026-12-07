"""Build the W21 edition's production gyms and badge progression together."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys

import ET_stage as et


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--ch', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--gate', choices=['production'], required=True)
    parser.add_argument('--tf7', action='store_true', required=True)
    parser.add_argument('--check', action='store_true')
    parser.add_argument('--compass', action='store_true')
    parser.add_argument('--stock', action='store_true')
    parser.add_argument('--w12', choices=['03b'], required=True)
    parser.add_argument('--doubles', choices=['skip', 'singles'], required=True)
    args = parser.parse_args()
    profile = 'compass' if args.compass else 'stock'
    root = args.out.parent.parent
    if root.resolve().drive.upper() != 'D:' or args.out != root / 'effective' / f'{profile}-{args.gate}':
        raise ValueError('Expected the selected private effective stage')
    os.environ['PG_ET_ROOT'] = str(root)
    event = args.ch / 'mods/ch-paldea-services/romfs' / et.gyms.menu.EVENT
    if not args.check:
        flags = sys.argv[1:]
        flags[flags.index('--out') + 1] = str(root / args.out.name)
        subprocess.run([sys.executable, '-B', et.gyms.__file__, *flags], check=True)
        et.pg.stage(profile, args.gate, 1)
        et.assemble(root, profile, args.gate, event)
    et.pg.check(profile, args.gate, 1)
    et.gyms.check(args.out, event, profile)
    manifest = json.loads((args.out / 'manifest.json').read_bytes())
    pg = json.loads((root / 'pg' / args.out.name / 'manifest.json').read_bytes())
    if manifest['progression'] != pg or not manifest['final_build_ready']:
        raise ValueError('Production progression manifest mismatch')
    for prefix, rows in [('romfs', pg['files']), ('boss/romfs', pg['boss']['files'])]:
        for member, row in rows.items():
            if et.pg.w.sha(et.pg.g._long(args.out / prefix / member).read_bytes()) != row['sha256']:
                raise ValueError(f'Changed progression member {member}')


if __name__ == '__main__':
    main()
