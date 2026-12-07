"""Classify sealed Academy P1 row labels and only the ten previously nominated child cells."""

from hashlib import sha256
import json
import re
import sys
from time import monotonic

from probe_world_resources import _Budget, _Reader, fnv
from violet_scene_dependencies import Archive
from violet_scene_stage import source_stamp
from za_academy_p1_time_source import (
    DESCRIPTOR_SHA, HOURS, IMAGE, OWNER_SPAN, P1_DESCRIPTOR, P1_SLOT, PRIVATE, WIDTH, authority, describe,
)
from za_native_hotel_pose import pointer_view, storage_widths
from za_native_station_profile_diff import bounded_bytes


PRIOR_JOB = 'paldea-unified-za-academy-p1-time-source-01'
PRIOR_SHA = 'b7d669b0adc5c4046f3e8d42cc282cd0a4e2b3815164c01f2070d47f31c74980'
CHILD_ROWS = {3: [1, 6, 13, 16, 17, 18, 19], 4: [2, 3], 6: [0]}
ROLE_TERMS = {
    'clock': 'clock|time of day|timeofday|day night|daynight|hour|hours|dawn|dusk|sunrise|sunset|day time|daytime|night time|nighttime|night|noon',
    'curve': 'curve|keyframe|key frame|spline|interpolation',
    'ambient_or_probe': 'ambient|irradiance|probe|light probe|ibl|image based lighting|diffuse|specular|environment map|envmap',
    'direct_light': 'directional|point light|pointlight|spot light|spotlight|sun light|sunlight|moon light|moonlight|shadow',
    'exposure_or_grade': 'exposure|auto exposure|autoexposure|tone map|tonemap|white point|white balance|gamma|adaptation',
    'fog_or_scattering': 'fog|mist|haze|volumetric|scattering|airlight|air light',
    'bloom_or_emission': 'bloom|glare|emission|emissive|glow',
    'light_value': 'intensity|luminance|luminosity|brightness|lux|light color|light colour',
}
WORD_START = re.compile(r'(?<=[a-z0-9])(?=[A-Z])|(?<=[A-Z])(?=[A-Z][a-z])')
WORDS = re.compile(r'[a-z]+')
CLOCK_AXIS_TERMS = {'clock', 'time of day', 'timeofday', 'day night', 'daynight', 'hour', 'hours'}


def prior_projection():
    run = PRIVATE / 'runs' / PRIOR_JOB
    body = bounded_bytes(run / 'child.log', 32 << 10)
    profile = json.loads(bounded_bytes(run / 'profile.json', 16 << 10))
    if (sha256(body).hexdigest(), profile['label'], profile['status'], profile['exit_code'],
            profile['all_children_exited'], profile['lease_released']) != (PRIOR_SHA, PRIOR_JOB, 'passed', 0, True, True):
        raise ValueError('academy_p1_prior_projection_seal_changed')
    prior = json.loads(body)
    columns = prior['direct_row_columns']
    labels = [(row['slot'], row['ascii_string_rows'], row.get('distinct_string_values'))
              for row in columns if row['ascii_string_rows']]
    children = {row['slot']: row['candidate_pointer_rows'] for row in columns if row.get('candidate_pointer_rows')}
    if (prior['descriptor_sha256'] != DESCRIPTOR_SHA or children != CHILD_ROWS
            or labels != [(0, list(range(HOURS)), 24), (1, list(range(HOURS)), 10)]):
        raise ValueError('academy_p1_prior_labels_or_candidates_changed')
    return columns


def matched_roles(label):
    words = ' ' + ' '.join(WORDS.findall(WORD_START.sub(' ', label).lower())) + ' '
    return {role: terms for role, names in ROLE_TERMS.items()
            if (terms := [term for term in names.split('|') if f' {term} ' in words])}


def table_spans(table):
    at = table.at - table.reader.unpack('i', table.at)
    return [(table.at, table.at + table.byte_size), (at, at + table.reader.unpack('H', at))]


def overlaps(spans, protected):
    return any(lo < stop and start < hi for lo, hi in spans for start, stop in protected)


def child_shape(row, slot, protected, clock_tagged):
    reader = row.reader
    kind, child = pointer_view(row, slot, 4)
    at = row.pointer(slot, required=True)
    if kind == 'table':
        spans = table_spans(child)
        shape = {'kind': 'table_shaped', 'table_bytes': child.byte_size, 'field_storage_bytes': storage_widths(child)}
    elif kind == 'candidate_float_vector' and child is not None:
        floats = child['values']
        spans = [(at, at + 4 + 4 * len(floats))]
        shape = {'kind': 'finite_float_vector_shaped', 'element_count': len(floats)}
        if clock_tagged and all(a < b for a, b in zip(floats, floats[1:])) and floats[0] == 0:
            endpoint = {1: 'normalized', 24: 'hours', 1440: 'minutes', 86400: 'seconds'}.get(floats[-1])
            if endpoint:
                shape['candidate_full_day_axis_scale'] = endpoint
    else:
        return {'status': 'prior_pointer_heuristic_has_no_qualified_shape'}
    for lo, hi in spans:
        reader.check(lo, hi - lo)
    if overlaps(spans, protected):
        return {'status': 'aliases_root_row_vtable_or_label'}
    return {'status': 'bounded_shape_only', **shape}


def project(body, shape, budget, prior):
    if describe(body, shape, budget) != prior:
        raise ValueError('academy_p1_prior_projection_did_not_reproduce')
    reader = _Reader(memoryview(body), budget)
    roots = reader.root.vector(1, HOURS, required=True)
    rows = [reader.table(at) for at in roots]
    vector = reader.root.pointer(1, required=True)
    protected = [(0, 4), (vector, vector + 4 + 4 * HOURS), *table_spans(reader.root)]
    for row in rows:
        protected.extend(table_spans(row))
    labels = []
    clock_rows = set()
    label_spans = []
    for i, row in enumerate(rows):
        for slot in (0, 1):
            kind, label = pointer_view(row, slot, 4)
            at = row.pointer(slot, required=True)
            if kind != 'ascii_string' or not label:
                raise ValueError('academy_p1_validated_direct_label_changed')
            span = (at, at + 4 + len(label) + 1)
            if overlaps([span], protected):
                raise ValueError('academy_p1_direct_label_overlaps_table_or_vector')
            label_spans.append(span)
            roles = matched_roles(label)
            if CLOCK_AXIS_TERMS.intersection(roles.get('clock', ())):
                clock_rows.add(i)
            labels.append({'row': i, 'slot': slot, 'label_sha256': sha256(label.encode('ascii')).hexdigest(), 'roles': roles})
    protected.extend(label_spans)
    children = [{'row': i, 'slot': slot, **child_shape(rows[i], slot, protected, i in clock_rows)}
                for slot, ordinals in CHILD_ROWS.items() for i in ordinals]
    return labels, children


def main():
    prior = prior_projection()
    entry, shape, ordinal = authority()
    budget = _Budget()
    budget.deadline = monotonic() + .80
    stamp, key = source_stamp(IMAGE), fnv(P1_DESCRIPTOR)
    owner = entry['pack']
    with IMAGE.open('rb') as stream:
        archive = Archive(IMAGE, stream, budget)
        if archive.packs.get(fnv(owner)) != OWNER_SPAN or entry['member_hash'] != f'{key:016x}':
            raise ValueError('academy_p1_exact_archive_owner_changed')
        archive.read_pack(owner, maximum_width=OWNER_SPAN[1])
        member, _ = archive.member(owner, key, decode=False)
        if member != {k: v for k, v in entry.items() if k != 'decoded_sha256'}:
            raise ValueError('academy_p1_sealed_descriptor_header_changed')
        member, body = archive.member(owner, key, decode=True)
    if (member != entry or body is None or len(body) != WIDTH or archive.total_read != OWNER_SPAN[1]
            or source_stamp(IMAGE) != stamp):
        raise ValueError('academy_p1_descriptor_digest_or_scope_changed')
    labels, children = project(body, shape, budget, prior)
    return {'kind': 'academy_p1_row_label_and_immediate_child_shapes', 'field_slot': P1_SLOT,
            'descriptor_sha256': DESCRIPTOR_SHA, 'prior_projection_sha256': PRIOR_SHA, 'packed_owner_ordinal': ordinal,
            'direct_label_metadata': labels, 'immediate_child_metadata': children, 'native_consumer_verified': False,
            'asset_bytes_emitted': 0}


def self_test():
    from struct import pack

    assert matched_roles('NightTime_AutoExposureCurve09') == {
        'clock': ['night time', 'night'], 'curve': ['curve'], 'exposure_or_grade': ['exposure', 'auto exposure']}
    assert matched_roles('FogOfDay_DirectionalLight01') == {'direct_light': ['directional'], 'fog_or_scattering': ['fog']}
    assert matched_roles('underexposure catalogue Nightingale Duskier') == {}
    parent = pack('<I4HiI', 12, 8, 8, 4, 0, 8, 4)
    reader = _Reader(memoryview(parent + pack('<I4f', 4, 0, .25, .75, 1)), _Budget())
    root = reader.root
    assert child_shape(root, 0, table_spans(root), True) == {'status': 'bounded_shape_only',
        'kind': 'finite_float_vector_shaped', 'element_count': 4, 'candidate_full_day_axis_scale': 'normalized'}
    assert 'candidate_full_day_axis_scale' not in child_shape(root, 0, table_spans(root), False)
    assert child_shape(root, 0, [(39, 40)], True) == {'status': 'aliases_root_row_vtable_or_label'}
    parent = parent[:-4] + pack('<I', 12)
    root = _Reader(memoryview(parent + pack('<4HiI', 8, 8, 4, 0, 8, 0)), _Budget()).root
    assert child_shape(root, 0, table_spans(root), False) == {'status': 'bounded_shape_only',
        'kind': 'table_shaped', 'table_bytes': 8, 'field_storage_bytes': {0: 4}}
    print('Exact role tokens, immediate shapes, overlap refusal and named clock vector controls passed.')


if __name__ == '__main__':
    if sys.argv[1:] == ['--self-test']:
        self_test()
    elif sys.argv[1:] == ['--sealed-only']:
        prior_projection()
        _, _, ordinal = authority()
        print(json.dumps({'prior_projection_sha256': PRIOR_SHA, 'packed_owner_ordinal': ordinal, 'candidate_cells': CHILD_ROWS}))
    elif not sys.argv[1:]:
        print(json.dumps(main(), allow_nan=False), flush=True)
    else:
        raise SystemExit('Expected no arguments, --self-test or --sealed-only')
