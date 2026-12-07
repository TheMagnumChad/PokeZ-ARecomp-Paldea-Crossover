"""Stage the sealed original-coordinate 58-primitive courtyard block 0."""

from hashlib import sha256
import json
from pathlib import Path
import re
import struct
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from violet_courtyard_block0_leaf_preflight import prepare_assignment
from violet_courtyard_block5_count127_preflight import PRIVATE, ingredient, require, sealed_json
from violet_courtyard_block6_stage import check_fixed_body, encode_candidate, publish_candidate


NAME = 'violet-courtyard-block0-58-01'
OUTPUT = 'block0-58.trcol'
PREFLIGHT_SHA = 'e3414f2408a7c0cbb47ce8aa4a57fc6b2b9fb76c22278b1f8541ef605b78ac61'


def require_distinct_triangles(vertices, faces):
    require(all(len(row) == 4 and row[2] == row[3] for row in faces)
            and len({tuple(sorted(vertices[index] for index in face[:3])) for face in faces}) == len(faces),
            'courtyard_block0_stage_duplicate_or_noncanonical_triangle')


def stage():
    destination = ingredient(NAME)
    require(not destination.exists(), 'courtyard_block0_stage_private_destination_exists')
    preflight = sealed_json(PRIVATE / 'runs/paldea-violet-courtyard-block0-leaf-preflight-01/child.log', PREFLIGHT_SHA)
    report, inputs = prepare_assignment()
    assignment = report['assignment']
    require(report == preflight and len(assignment['reference_moves']) == 17 and assignment['exact_leaf_coverage'] == 58
            and assignment['leaf_count'] == 36 and assignment['checked_parent_boxes'] == 104
            and report['seams']['external_original_perimeters_verified'] == 26,
            'courtyard_block0_stage_exact_sealed_assignment_changed')
    require_distinct_triangles(inputs.vertices, inputs.faces)
    payload, changed = encode_candidate(inputs, assignment)
    files = [{'role': 'candidate_58', 'relative_file': OUTPUT, 'size': len(payload),
              'sha256': sha256(payload).hexdigest(), 'primitive_count': 58}]
    report = {**{key: value for key, value in report.items() if key != 'payload_output_bytes'},
              'kind': 'violet_courtyard_block0_58', 'leaf_preflight_sha256': PREFLIGHT_SHA, 'files': files,
              'typed_items': report['typed_storage']['proposed_counts'], 'verified_exact_native_readback': True,
              'scoped_reverse_verified': True, 'changed_byte_count': changed}
    publish_candidate(destination, OUTPUT, payload, report)
    print(json.dumps(report, allow_nan=False), flush=True)


def self_test():
    check_fixed_body(58, 48)
    points = ((0, 0, 0), (1, 0, 0), (0, 0, 1), (1, 0, 1))
    faces = ((0, 1, 2, 2), (2, 1, 3, 3))
    require_distinct_triangles(points, faces)
    try:
        require_distinct_triangles(points, (*faces, (1, 2, 0, 0)))
    except ValueError as error:
        assert str(error) == 'courtyard_block0_stage_duplicate_or_noncanonical_triangle'
    else:
        raise AssertionError('A reordered duplicate triangle passed the stage gate')


if __name__ == '__main__':
    try:
        if sys.argv[1:] == ['--self-test']:
            self_test()
        else:
            require(not sys.argv[1:], 'courtyard_block0_stage_no_arguments_expected')
            stage()
    except (AssertionError, IndexError, KeyError, OSError, TypeError, ValueError, struct.error) as error:
        reason = str(error) if isinstance(error, ValueError) and re.fullmatch(r'[a-z0-9_]{4,100}', str(error)) else None
        print(json.dumps({'courtyard_block0_stage_failed': type(error).__name__, 'reason': reason}), flush=True)
        sys.exit(1)
