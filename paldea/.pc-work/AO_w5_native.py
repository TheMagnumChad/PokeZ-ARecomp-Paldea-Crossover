"""Lead-owned native delivery check for AO. --check only verifies sealed data."""

from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path, PurePosixPath
import json
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from AC_w5_native import AREA, TABLES, TRAVEL, checked
from AC_build_spawns import OUTPUT, STAGING


ROOT = OUTPUT / 'ao-spawn-01'
MANIFEST_SHA = '8a1f431d138a0135a471eb4ad750a993f7b77d7ffb33c888b391b8a993e10fe4'
W4_MANIFEST_SHA = '184e47ec1d173c20cb89a23a48cc5f333d93ef9aed41d1b95d06e4c52c7c9dfe'
MOD = 'ao-w5-violet-0501'
LABEL = 'w5-ao-violet-0501-read-01'
LAYER = 'ao_w5_0501_ingredient'
CONTROL = HERE / 'AO_w5_native_control.json'


def preflight():
    overlay = STAGING / AREA / 'overlay'
    w4 = json.loads(checked(overlay / 'overlay-manifest.json', W4_MANIFEST_SHA))
    if w4['area_id'] != AREA or w4['start_position'] != TRAVEL:
        raise ValueError('Unexpected W4 scene or arrival')
    numbered = w4['scene'].removesuffix('.trscn') + '_0.trscn'
    scene, = (row for row in w4['files'] if row['logical_path'] == numbered)
    if scene['sha256'] != w4['scene_sha256']:
        raise ValueError('W4 numbered scene changed')
    checked(overlay / scene['relative_file'], scene['sha256'], scene['size'])

    root = ROOT / MOD
    manifest = json.loads(checked(root / 'overlay-manifest.json', MANIFEST_SHA))
    rows = manifest['files']
    if (manifest['name'] != MOD or manifest['native_registration_verified'] is not False
            or len(rows) != len(TABLES) or {r['logical_path'] for r in rows} != TABLES):
        raise ValueError('Unexpected AO delivery manifest')
    files = {}
    for row in rows:
        relative = PurePosixPath('mods', MOD, 'romfs', row['logical_path'])
        if row['relative_file'] != relative.as_posix():
            raise ValueError(f'Unexpected AO payload path: {row["relative_file"]}')
        files[relative] = checked(root / relative, row['sha256'], row['size'])
    return manifest, scene, files


def mount(value, data):
    from za_w4_area_layer import mount as mount_w4

    if value != AREA:
        raise ValueError('Expected the sealed p1_0501 area')
    manifest, _, files = preflight()
    result = mount_w4({'area': AREA, 'travel_position': TRAVEL}, data)
    for relative, body in files.items():
        out = data / relative
        out.parent.mkdir(parents=True, exist_ok=True)
        with out.open('xb') as stream:
            stream.write(body)
    return {'w4': result, 'w5_files': len(files), 'w5_points': manifest['points']}


def delivery(run, manifest, scene):
    from verify_violet_academy_walk_runtime import TRACE_LIMIT, bounded, cover, trace_path
    from za_native_scene_delivery import contiguous_coverage

    native_raw = (run / 'receipt.json').read_bytes()
    native = json.loads(native_raw)
    if (native['exit_code'] != 0 or native['global_input_or_desktop_switch'] is not False
            or not all(native[k] is True for k in ('known_host_and_game_library', 'fresh_private_save',
                'supplied_seed_verified', 'staged_romfs_mounted', 'game_render_series_complete',
                'source_romfs_unchanged'))):
        raise ValueError('Expected hidden AO run and native safety receipts')
    sizes = {row['logical_path'].encode('ascii'): row['size'] for row in [*manifest['files'], scene]}
    trace, _ = bounded(trace_path(run / 'romfs-reads.log'), TRACE_LIMIT)
    ranges, _ = cover(trace, sizes, None)
    reads = {}
    for name, size in sizes.items():
        read = contiguous_coverage((lo, min(lo + count, size)) for lo, count in ranges[name] if lo < size)
        reads[name.decode('ascii')] = {'bytes_read': read, 'size': size, 'complete': read == size}
    complete = all(row['complete'] for row in reads.values())
    report = {'label': LABEL, 'native_receipt_sha256': sha256(native_raw).hexdigest(),
              'trace_sha256': sha256(trace).hexdigest(), 'overlay_manifest_sha256': MANIFEST_SHA,
              'all_payloads_read': complete, 'reads': reads, 'field_visual_review_pending': True,
              'provider_publication_observed': False, 'capture_observed': False}
    with (run / 'AO_w5_delivery.json').open('x', encoding='utf-8') as stream:
        json.dump(report, stream, indent=2)
        stream.write('\n')
    print(json.dumps(report), flush=True)
    return 0 if complete else 1


def main():
    cli = ArgumentParser(description=__doc__)
    cli.add_argument('control', type=Path, nargs='?')
    cli.add_argument('--check', action='store_true')
    args = cli.parse_args()
    manifest, scene, _ = preflight()
    if args.check:
        print(json.dumps({'layer': MOD, 'manifest_sha256': MANIFEST_SHA,
                          'verified_tables': len(TABLES), 'points': manifest['points'],
                          'scene_sha256': scene['sha256']}))
        return 0
    if args.control is None or args.control.resolve() != CONTROL:
        cli.error('use the lead-owned control from AO_w5_native_spec.json')
    control = json.loads(CONTROL.read_bytes())
    if control['label'] != LABEL or control[LAYER] != AREA or control['trace_reads'] is not True:
        raise ValueError('Unexpected AO native control')

    import run_unified_za_qa as qa

    qa.LAYERS[LAYER] = 'AO_w5_native'
    status = qa.main(CONTROL)
    return status or delivery(qa.P / 'private/unified-za-qa' / LABEL, manifest, scene)


if __name__ == '__main__':
    raise SystemExit(main())
