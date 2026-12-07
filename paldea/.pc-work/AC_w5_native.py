"""Lead-only native W5 delivery check. --check reads manifests and validates payloads only."""

from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path, PurePosixPath
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from W4_area_import import STAGING
from W9_boss_build import T


ROOT = STAGING.parent.parent / 'w5' / 'ac-spawn-02'
PLAN_SHA = '495bbe8bc0c74272d664cddc24e5bfb2fba477f1f8e516909e739e57e9162141'
CONTROL = HERE / 'AC_w5_native_control.json'
LABEL = 'w5-ac-poco-table-read-01'
SMOKE = 'ac-w5-spawn-smoke'
LAYER_KEY = 'ac_w5_poco_ingredient'
AREA = 'p1_0501'
TRAVEL = [2750, 2.862, -750]
TABLES = {T[key] + '.bin' for key in ('encount', 'spawner', 'transform')}


def checked(path, digest, size=None):
    body = path.read_bytes()
    if (size is not None and len(body) != size) or sha256(body).hexdigest() != digest:
        raise ValueError(f'W5 input changed: {path}')
    return body


def fixture(name, plan):
    manifest = json.loads(checked(ROOT / name / 'overlay-manifest.json', plan['layers'][name]))
    rows = manifest['files']
    if (manifest['name'] != name or manifest['native_registration_verified'] is not False
            or len(rows) != len(TABLES) or {r['logical_path'] for r in rows} != TABLES):
        raise ValueError('Unexpected W5 fixture manifest')
    files = {}
    for row in rows:
        logical = row['logical_path']
        relative = PurePosixPath('mods', name, 'romfs', logical)
        if row['relative_file'] != relative.as_posix():
            raise ValueError('Unexpected W5 fixture output path')
        files[relative] = checked(ROOT / name / relative, row['sha256'], row['size'])
    return manifest, files


def preflight():
    plan = json.loads(checked(ROOT / 'AC_spawn_plan.json', PLAN_SHA))
    area, = (a for a in plan['areas'] if a['area'] == AREA)
    point, = area['points']
    if SMOKE == 'ac-w5-form-probe':
        point, = plan['separate_form_probe']
    entry, = point['entries']
    dev, form = (665, 18) if SMOKE == 'ac-w5-form-probe' else (661, 0)
    if (entry['dev'], entry['form'], entry['weight'], entry['time']) != (dev, form, 100, None):
        raise ValueError('Expected the signed any-time delivery control')
    overlay = STAGING / AREA / 'overlay'
    w4 = json.loads(checked(overlay / 'overlay-manifest.json', area['area_manifest_sha256']))
    if w4['start_position'] != TRAVEL or w4['scene_sha256'] != area['scene_sha256']:
        raise ValueError('W4 arrival or scene changed')
    scene = area['scene'].removesuffix('.trscn') + '_0.trscn'
    scene_row, = (r for r in w4['files'] if r['logical_path'] == scene)
    if scene_row['sha256'] != area['scene_sha256']:
        raise ValueError('W4 numbered scene changed')
    checked(overlay / scene_row['relative_file'], scene_row['sha256'], scene_row['size'])
    return plan, scene_row


def mount(value, data):
    from za_w4_area_layer import mount as mount_w4

    if value != AREA:
        raise ValueError('Expected the one signed W5 test area')
    plan, _ = preflight()
    manifest, files = fixture(SMOKE, plan)
    forms = {}
    if 'w12_03b' in plan:
        from DI_form_slots import mount as mount_forms

        forms = mount_forms(data, plan['w12_03b'])
    result = mount_w4({'area': AREA, 'travel_position': TRAVEL}, data)
    for relative, body in files.items():
        output = data / relative
        output.parent.mkdir(parents=True, exist_ok=True)
        with output.open('xb') as stream:
            stream.write(body)
    return {'w4': result, 'w5_files': len(files), 'w5_points': manifest['points'], **forms}


def delivery_receipt(run):
    from verify_violet_academy_walk_runtime import TRACE_LIMIT, bounded, cover, trace_path
    from za_native_scene_delivery import contiguous_coverage

    plan, scene = preflight()
    manifest, _ = fixture(SMOKE, plan)
    native_raw = (run / 'receipt.json').read_bytes()
    native = json.loads(native_raw)
    if (native['exit_code'] != 0 or native['global_input_or_desktop_switch'] is not False
            or not all(native[k] is True for k in ('known_host_and_game_library', 'fresh_private_save',
                'supplied_seed_verified', 'staged_romfs_mounted', 'game_render_series_complete',
                'source_romfs_unchanged'))):
        raise ValueError('Hidden W5 run did not close with the expected native and safety receipts')
    sizes = {row['logical_path'].encode('ascii'): row['size'] for row in [*manifest['files'], scene]}
    trace, _ = bounded(trace_path(run / 'romfs-reads.log'), TRACE_LIMIT)
    ranges, _ = cover(trace, sizes, None)
    reached = {}
    for name, size in sizes.items():
        read_bytes = contiguous_coverage((lo, min(lo + length, size)) for lo, length in ranges[name] if lo < size)
        reached[name.decode('ascii')] = {'bytes_read': read_bytes, 'size': size, 'complete': read_bytes == size}
    complete = all(row['complete'] for row in reached.values())
    report = {'label': LABEL, 'native_receipt_sha256': sha256(native_raw).hexdigest(),
              'trace_sha256': sha256(trace).hexdigest(), 'all_payloads_read': complete, 'reads': reached,
              'field_visual_review_pending': True, 'provider_publication_observed': False, 'capture_observed': False}
    with (run / 'AC_w5_delivery.json').open('x', encoding='utf-8') as stream:
        json.dump(report, stream, indent=2)
        stream.write('\n')
    print(json.dumps(report), flush=True)
    return 0 if complete else 1


def main():
    global ROOT, PLAN_SHA, CONTROL, LABEL, SMOKE

    cli = ArgumentParser(description=__doc__)
    cli.add_argument('control', type=Path, nargs='?')
    cli.add_argument('--check', action='store_true')
    cli.add_argument('--forms', action='store_true')
    args = cli.parse_args()
    if args.forms:
        CONTROL = HERE / 'DI_ac-w5-form-read-f3.json'
        LABEL = 'ac-w5-form-read-f3'
        ROOT = ROOT.with_name('ac-spawn-02-f3')
        SMOKE = 'ac-w5-form-probe'
        PLAN_SHA = json.loads(CONTROL.read_bytes())['form_plan_sha256']
    if args.check:
        plan, _ = preflight()
        totals = {name: fixture(name, plan)[0]['points'] for name in plan['layers']}
        print(json.dumps({'plan_sha256': PLAN_SHA, 'fixtures_with_verified_files': totals}))
        return 0
    if args.control is None or args.control.resolve() != CONTROL:
        cli.error('use the lead-only control from AC_w5_native_spec.json')
    control = json.loads(CONTROL.read_bytes())
    if control['label'] != LABEL or control[LAYER_KEY] != AREA or control['trace_reads'] is not True:
        raise ValueError('Unexpected W5 native control')
    plan, _ = preflight()
    fixture(SMOKE, plan)
    import run_unified_za_qa as qa

    if args.forms:
        sys.modules['AC_w5_native'] = sys.modules[__name__]
    qa.LAYERS[LAYER_KEY] = 'AC_w5_native'
    status = qa.main(CONTROL)
    return status or delivery_receipt(qa.P / 'private/unified-za-qa' / LABEL)


if __name__ == '__main__':
    raise SystemExit(main())
