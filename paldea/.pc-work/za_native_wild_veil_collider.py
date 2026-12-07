"""Classify the exact preloaded Wild Zone 1 veil mesh in its local codec frame."""

from collections import Counter
from hashlib import sha256
import json
from math import hypot, isfinite
import struct
from time import monotonic

from violet_scene_collision_convert import normal, planar_quad
from violet_scene_dependencies import Archive, _Budget, archive_members, fnv
from violet_scene_stage import source_stamp
from za_native_field_members import receipt
from za_native_hotel_collision_bounds import inspect
from za_native_hotel_saved_pose_compare import released_report
from za_native_trace_packs import INPUT
from za_native_wild_roster_trace import ARRIVAL_COUNT, ENTRY, GEOMETRY, GEOMETRY_SPAN, HOLD, MAP, ROSTER_JOB, ROSTER_REPORT_SHA, TRAVEL


ARRIVAL_JOB = 'paldea-unified-za-stock-wild-field-arrival-index-01'
ARRIVAL_SHA = '076ee65539e64d0e1cd66ee3e1626173c4a2111d762ff833815bbb7895e001e2'
PATH = 'field/model/t1/t1_wildzone/t1_veil_wildzone_01/t1_veil_wildzone_01_col.trcol'
DECODED_LIMIT = 32 << 10


def require_prior(roster, arrival):
    prior = arrival['preloaded_veil_negative']
    reads = roster['preloaded_geometry_control_whole_reads']
    if (roster['pack_payloads_read'] != 0 or roster['later_travel_only_range_count'] != ARRIVAL_COUNT
            or roster['live_species_identity_or_spawn_schedule_verified'] is not False
            or arrival['whole_named_field_arrival_rows'] != [] or set(reads) != {MAP, TRAVEL, HOLD, ENTRY}
            or (prior['owner'], prior['archive_offset'], prior['indexed_bytes']) != (GEOMETRY, *GEOMETRY_SPAN)
            or [prior[f'{role}_ordinal_and_ms'] for role in ('map_hold', 'arrival', 'target')] !=
            [reads[label] for label in (MAP, TRAVEL, ENTRY)]):
        raise ValueError('The exact named veil preload and missing field-owner witnesses changed')


def native_triangle_counts(points, faces):
    counts = Counter()
    for a, b, c, d in faces:
        if len({a, b, c}) != 3 or (d != c and len({a, b, c, d}) != 4):
            raise ValueError('The exact native primitive has an unsupported index form')
        if d != c and not planar_quad(points, (a, b, c, d)):
            raise ValueError('The native quad has no supported planar and coherent winding')
        for tri in ((a, b, c),) if d == c else ((a, b, c), (a, c, d)):
            x, y, z = normal(*(points[index] for index in tri))
            size = hypot(x, y, z)
            if not isfinite(size) or size <= 0:
                raise ValueError('The admitted triangle has an unsupported finite normal')
            up = y / size
            role = ('near_horizontal_upward' if up >= .98 else 'near_vertical' if abs(up) <= .02
                    else 'upward_inclined' if up > 0 else 'downward_or_other')
            counts[role] += 1
    return counts


def classify_mesh(payload):
    observed = []

    def observe(points, faces):
        observed.append((len(faces), native_triangle_counts(points, faces)))

    try:
        proof = inspect(payload, observe_section=observe)
    except (AssertionError, IndexError, StopIteration, ValueError, struct.error):
        return {'status': 'unsupported_native_mesh_or_coordinate_codec'}
    typed = proof['typed_counts']
    if (not observed or len(observed) != typed['geometry_sections']
            or sum(width for width, _ in observed) != typed['primitive_records']):
        return {'status': 'incomplete_section_or_independent_coordinate_witness'}
    counts = Counter()
    for _, section in observed:
        counts.update(section)
    if not counts:
        return {'status': 'no_proved_finite_triangles'}
    return {'status': 'verified_local_mesh_winding', 'fully_corroborated_sections': len(observed),
            'proved_native_primitive_count': typed['primitive_records'], 'finite_triangle_count': sum(counts.values()),
            'local_orientation_counts': dict(counts), 'near_horizontal_upward_candidate_present': bool(counts['near_horizontal_upward']),
            'upward_inclined_candidate_present': bool(counts['upward_inclined']),
            'all_proved_faces_near_vertical': sum(counts.values()) == counts['near_vertical']}


def member_payload(archive, key):
    if archive.packs.get(fnv(GEOMETRY)) != GEOMETRY_SPAN:
        raise ValueError('The exact 6,544-byte physical owner span changed')
    _, _, members = archive.read_pack(GEOMETRY, maximum_width=GEOMETRY_SPAN[1])
    if key not in members:
        raise ValueError('The exact canonical collider key has no member in the physical owner')
    declared, _ = archive.member(GEOMETRY, key, decode=False)
    if (declared is None or (declared['pack'], declared['member_hash']) != (GEOMETRY, f'{key:016x}')
            or declared['encoding'] not in ('stored', 'oodle') or not 0 < declared['encoded_bytes'] < GEOMETRY_SPAN[1]
            or not 0 < declared['decoded_size_declared'] <= DECODED_LIMIT):
        raise ValueError('The exact canonical collider exceeds the admitted codec or size bounds')
    decoded, payload = archive.member(GEOMETRY, key, decode=True)
    if (payload is None or len(payload) != declared['decoded_size_declared']
            or decoded != dict(declared, decoded_sha256=sha256(payload).hexdigest())
            or set(archive.opened) != {GEOMETRY} or archive.total_read != GEOMETRY_SPAN[1]):
        raise ValueError('The exact canonical collider or one-pack read did not reproduce')
    return payload, decoded['decoded_sha256']


def main():
    require_prior(released_report(ROSTER_JOB, ROSTER_REPORT_SHA), released_report(ARRIVAL_JOB, ARRIVAL_SHA))
    setup = receipt(INPUT / 'input-receipt.json')
    if ('arc/' + PATH.replace('/', '') + '.trpak' != GEOMETRY
            or not all(setup[key] is True for key in ('offline', 'both_inputs_ready', 'source_files_unchanged'))):
        raise ValueError('Expected the exact stock model grammar and local input')
    image = INPUT / 'za/romfs.bin'
    stamp, budget, key = source_stamp(image), _Budget(), fnv(PATH)
    budget.deadline = monotonic() + 14
    if archive_members(image, stamp[0], {key}, budget)[key] != [GEOMETRY]:
        raise ValueError('The exact canonical veil collider does not have the single previously observed owner')
    with image.open('rb') as stream:
        payload, digest = member_payload(Archive(image, stream, budget), key)
    report = classify_mesh(payload)
    if source_stamp(image) != stamp:
        raise ValueError('The original archive changed during the read-only veil inspection')
    print(json.dumps({'logical_path': PATH, 'member_sha256': digest, 'owner_bytes_read': GEOMETRY_SPAN[1],
                      'roster_report_sha256': ROSTER_REPORT_SHA, 'field_owner_report_sha256': ARRIVAL_SHA,
                      'result': report, 'active_world_floor_or_spawn_registration_verified': False}), flush=True)


if __name__ == '__main__':
    main()
