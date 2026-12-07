"""W4 (Claude-2): one Z-A area registry holding every staged W4 area at once.

Each W4 overlay carries its own registry (the original 125 rows + its one area), so two areas
cannot be mounted together. This builds one registry: the original 125 rows + one outdoor row per
staged area, each cloned from the stock Lumiose field row t1 (row 29) exactly as
`za_poco_outdoor_area_registry.append_outdoor` does (outdoor, not a room, canRide), with only
areaName, scenePath, subAreaName and defaultStartPosition replaced.

Usage: python -B W4_registry_all.py [area ...]   (default: the release areas, see RELEASE_AREAS)
       python -B W4_registry_all.py --legacy       (rollback: every staged area with an overlay, as before HB)
       python -B W4_registry_all.py --self-test    (static: release selection and legacy-area filter, no game reads)
W21_LEGACY_WORLD=1 also selects the legacy set. Output: D:/.../w4-staging/_registry-all/<registry file>
+ registry-all.json (records the mode). Read-only inputs.

HB (2026-12-01, GY_seamless.md item 8): the release registry holds ONE outdoor Paldea area, the composed p1_wrlv
world (W4V lod,water,clod,detail,wmat,w4t,w4c,town,grass), plus Mesagoza p1_msc1, Area Zero p1_az0b and the DLC
fields. The split test areas (p1_rg*, p1_reg1, p1_0501/p1_poco, p1_t* tiles, p1_vg*, p1_mesa, p1_wrld-monolith,
p1_wrld) stay out, and so does the W4_region_cross.c border watcher (a QA host module only).
"""
import os
import re
from hashlib import sha256
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from W4_area_import import STAGING


def build(areas):
    from probe_world_resources import _Budget, _Reader
    from add_delibird_form_data import FB, Front, clone, new_root
    from build_delibird_native_assets import redirect, string
    from violet_encounter_named_selectors import field_value, object_fields, object_type
    from za_academy_area_registry import FILE as REGISTRY_FILE, XYZ, info_name, original_registry, pointer_fields
    from za_poco_outdoor_area_registry import DONOR, DONOR_INDEX, DONOR_SCENE, EXPECTED_FLAGS
    from tools.compare_trinity_schemas import Schema

    specs = []
    for area in areas:
        report = json.loads((STAGING / area / 'overlay' / 'overlay-manifest.json').read_text())
        specs.append((report['area_id'], report['scene'], report['subarea'], tuple(report['start_position'])))
    if len({s[0] for s in specs}) != len(specs):
        raise ValueError('duplicate area ids')

    data, reflection = original_registry()
    schema = Schema(reflection)
    values = object_fields(schema, schema.root_name)['values']
    row_fields = object_fields(schema, object_type(schema, values, 14, 15))
    area_field = row_fields['areaInfo']
    fields = object_fields(schema, object_type(schema, area_field, 15))
    names = ('areaName', 'scenePath', 'subAreaName')
    slots = tuple(fields[n]['id'] for n in names)
    location_slot = fields['defaultStartPosition']['id']
    reader = _Reader(memoryview(data), _Budget())
    rows = reader.root.vector(0, 125, required=True)
    source = reader.table(rows[DONOR_INDEX])
    source_info = source.child(area_field['id'], required=True)
    if (len(rows) != 125 or tuple(info_name(source_info, s) for s in slots[:2]) != (DONOR, DONOR_SCENE)
            or {n: field_value(source_info, fields[n])['value'] for n in EXPECTED_FLAGS} != EXPECTED_FLAGS):
        raise ValueError('stock outdoor donor row changed')
    existing = {info_name(reader.table(r).child(area_field['id'], required=True), slots[0]) for r in rows}
    if existing & {s[0] for s in specs}:
        raise ValueError('an area id already exists in the stock registry')
    row_ptr = pointer_fields(schema, row_fields, source)
    info_ptr = pointer_fields(schema, fields, source_info)

    front, fb, labels = Front(data), FB(data), {}
    new_labels = [f'w4_{i}' for i in range(len(specs))]
    new_root(fb, front, labels, [*rows, *new_labels])
    for i, (area, scene, subarea, start) in enumerate(specs):
        row, info = new_labels[i], f'{new_labels[i]}_info'
        labels[row] = clone(front, fb, source.at, pointers=row_ptr)
        redirect(front, fb, labels[row], source.at, area_field['id'], info)
        labels[info] = clone(front, fb, source_info.at, pointers=info_ptr, replacements={location_slot: XYZ.pack(*start)})
        for name, slot, value in zip(names, slots, (area, scene, subarea), strict=True):
            redirect(front, fb, labels[info], source_info.at, slot, f'{info}_{name}')
            string(front, labels, f'{info}_{name}', value)
    result = front.done(labels, 'root')

    check = _Reader(memoryview(result), _Budget())
    new_rows = check.root.vector(0, 125 + len(specs), required=True)
    if len(new_rows) != 125 + len(specs):
        raise ValueError('row count readback failed')
    for at, (area, scene, subarea, start) in zip(new_rows[125:], specs, strict=True):
        info = check.table(at).child(area_field['id'], required=True)
        loc = info.field(location_slot, XYZ.size, required=True)
        if (tuple(info_name(info, s) for s in slots) != (area, scene, subarea)
                or XYZ.unpack_from(result, loc) != XYZ.unpack(XYZ.pack(*start))
                or {n: field_value(info, fields[n])['value'] for n in EXPECTED_FLAGS} != EXPECTED_FLAGS):
            raise ValueError(f'row readback failed for {area}')
    for at in new_rows[:125]:
        if info_name(check.table(at).child(area_field['id'], required=True), slots[0]) in {s[0] for s in specs}:
            raise ValueError('stock row changed identity')
    out = STAGING / '_registry-all'
    target = out / REGISTRY_FILE
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(result)
    report = {'areas': [s[0] for s in specs], 'rows': 125 + len(specs), 'registry_file': REGISTRY_FILE.as_posix(),
              'sha256': sha256(result).hexdigest(), 'bytes': len(result), 'policies': EXPECTED_FLAGS}
    (out / 'registry-all.json').write_text(json.dumps(report, indent=1))
    return report


RELEASE_AREAS = ('p1_wrlv', 'p1_msc1', 'p1_az0b', 'p1_dlc1', 'p1_dlc2')
LEGACY_TEST_AREA = re.compile(r'^p1_(rg\d\d|reg\d|0501|poco|t\d\d_\d\d|tc\d\d|tt\d\d|vg[a-z]\d|mesa|wrld)(-.*)?$')


def legacy_mode(argv=()):
    return '--legacy' in argv or os.environ.get('W21_LEGACY_WORLD') == '1'


def staged_areas():
    return sorted(p.name for p in STAGING.iterdir() if (p / 'overlay' / 'overlay-manifest.json').exists())


def select(argv, staged):
    """(mode, areas, missing). Explicit area arguments win; release mode never takes a legacy test area."""
    names = [a for a in argv if not a.startswith('--')]
    if legacy_mode(argv):
        return 'legacy', names or list(staged), []
    wanted = names or list(RELEASE_AREAS)
    bad = [a for a in wanted if LEGACY_TEST_AREA.match(a)]
    if bad:
        raise SystemExit(f'legacy split test areas are not release areas: {bad} (use --legacy for QA mounts)')
    return 'release', [a for a in wanted if a in staged], [a for a in wanted if a not in staged]


def self_test():
    staged = ['p1_0501', 'p1_dlc1', 'p1_dlc2', 'p1_mesa', 'p1_msc1', 'p1_reg1', 'p1_t03_04', 'p1_tt01',
              'p1_vga1', 'p1_wrld', 'p1_wrld-monolith-01', 'p1_wrlv']
    mode, areas, missing = select([], staged)
    assert (mode, areas, missing) == ('release', ['p1_wrlv', 'p1_msc1', 'p1_dlc1', 'p1_dlc2'], ['p1_az0b']), areas
    assert select(['--legacy'], staged)[1] == staged
    for legacy in ('p1_mesa', 'p1_wrld', 'p1_rg03', 'p1_t03_04', 'p1_wrld-monolith-01', 'p1_vga1', 'p1_0501'):
        assert LEGACY_TEST_AREA.match(legacy), legacy
        try:
            select([legacy], staged)
        except SystemExit:
            continue
        raise AssertionError(f'release accepted {legacy}')
    for keep in RELEASE_AREAS + ('p1_msa1', 'p1_dlv1'):
        assert not LEGACY_TEST_AREA.match(keep), keep
    return 'W4 release registry selection self-test passed'


if __name__ == '__main__':
    argv = sys.argv[1:]
    if argv[:1] == ['--self-test']:
        print(self_test())
        raise SystemExit(0)
    mode, areas, missing = select(argv, staged_areas())
    if not areas:
        raise SystemExit(f'no staged areas for the {mode} registry (missing {missing})')
    report = build(areas)
    report.update(mode=mode, missing_release_areas=missing)
    (STAGING / '_registry-all' / 'registry-all.json').write_text(json.dumps(report, indent=1))
    print(json.dumps(report, indent=1))
