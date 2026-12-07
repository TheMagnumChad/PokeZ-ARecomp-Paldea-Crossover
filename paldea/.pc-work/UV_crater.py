"""Stage W4Z geometry and collision with the original material bytes for static QA."""
import argparse
import json
import subprocess
import sys
from pathlib import Path

import W4Z_area_zero as crater

from W4_area_import import STAGING

STAGE = STAGING / 'p1_az0b-uv01'
NAMES = STAGE / 'placenames-01'
RECEIPT = STAGE / 'overlay/overlay-manifest.json'


def is_sealed():
    return RECEIPT.exists() and not json.loads(RECEIPT.read_bytes())['failed_parts']


def check():
    from W21_inventory import digest, fit

    root = STAGE / 'overlay'
    report = json.loads(RECEIPT.read_bytes())
    if (report['kind'] != 'w4z_area_zero' or report['area_id'] != crater.AREA
            or report['failed_parts'] or report['jewel'] != 'keep'
            or report['subarea'] != f'PLACENAME_{crater.AREA}'):
        raise ValueError('Incomplete UV crater stage')
    for row in report['files']:
        if digest(fit(root / row['relative_file'])) != row['sha256']:
            raise ValueError(f'Changed UV crater member: {row["logical_path"]}')
    if digest(root / report['registry_file']) != report['registry_sha256']:
        raise ValueError('Changed UV crater registry')
    return report


def placenames(build):
    import BB_stage as map_data
    from DU_interiors import checked_files, publish

    if build and not NAMES.exists():
        _, localized, _ = map_data.inputs()
        rows = {'p1_az0b': 'a_w23_field_1_01', 'p1_uvg1': 'a_w23_i01_01',
                'p1_uvg2': 'a_w23_i02_01', **{f'p1_ei{i}': f'a_w23_i{i}_01' for i in (11, 12, 13, 14, 21)},
                'p1_um14': 'a_w23_i21_01'}
        original, _ = map_data.names.payloads()
        dat, tbl = original.values()
        for area, source in rows.items():
            dat, tbl, _ = map_data.names.append_place_label(
                dat, tbl, map_data.names.single.SENTINEL, f'PLACENAME_{area}', localized[f'PLACENAME_{source}'])
        publish(NAMES, dict(zip(original, (dat, tbl), strict=True)), dict(labels=rows, language='English'))
    return checked_files(NAMES)


def configure():
    import W4_streamed_world as streamed
    import violet_scene_compose as compose
    import tools.trinity_resource_metadata as metadata
    from W21_inventory import fit
    from violet_scene_bedroom_additive_collision import metadata as row_for

    def write_rows(rows, files):
        for logical, body in files.items():
            row = row_for(logical, body)
            target = fit(STAGE / 'overlay' / row['relative_file'])
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(body)
            rows.append(row)

    streamed.AREA, streamed.OUT = crater.AREA, STAGE
    streamed.write_rows = write_rows
    compose.OBJECT_LIMIT, compose.NODE_LIMIT = 1 << 18, 1 << 21
    metadata.MAX_OBJECTS = 1 << 18
    return streamed


def part(key):
    import W4D_fixes

    if is_sealed():
        raise ValueError('Cannot replace a sealed UV crater part')
    crater.no_children()
    crater.JEWEL = 'keep'
    W4D_fixes.render_fix = lambda files: ({}, {'mode': 'source-materials'})
    crater.part(key)


def stage():
    def run_part(args, env):
        _, option, key = args
        if option != '--part':
            raise ValueError(f'Unexpected W4Z operation: {option}')
        result = subprocess.run([sys.executable, '-B', str(Path(__file__).resolve()), 'part', key],
                                env=env, capture_output=True, text=True, timeout=1800)
        if result.returncode:
            raise SystemExit(result.stderr or result.stdout)
        return result.stdout, 0

    crater.watched = run_part
    if is_sealed():
        return
    crater.stage('za', summary_path=STAGE / 'summary.json', emit_specs=False)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode', choices=('stage', 'check', 'part'))
    parser.add_argument('key', nargs='?')
    args = parser.parse_args()
    crater.configure = configure
    crater.REPORTS = STAGE / 'reports'
    crater.JEWEL = 'keep'
    if args.mode == 'part':
        part(args.key)
    elif args.mode == 'stage':
        stage()
    if args.mode != 'part':
        report = check()
        placenames(args.mode == 'stage')
        print(f'{report["blocks"]} blocks, {report["colliders"]} colliders, {len(report["files"])} files')


if __name__ == '__main__':
    main()
