"""Stage the sealed original-coordinate 36-primitive courtyard block 1."""

from hashlib import sha256
import json
from pathlib import Path
import re
import struct
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from violet_courtyard_block1_leaf_preflight import prepare_assignment
from violet_courtyard_block5_count127_preflight import PRIVATE, ingredient, require, sealed_json
from violet_courtyard_block6_stage import check_fixed_body, encode_candidate, publish_candidate


NAME = 'violet-courtyard-block1-36-01'
OUTPUT = 'block1-36.trcol'
PREFLIGHT_SHA = 'ca89bb427fbec46aa2e80728c469e1d840d15dbc9496fdfa1b642ed6a666b4b6'


def stage():
    destination = ingredient(NAME)
    require(not destination.exists(), 'courtyard_block1_stage_private_destination_exists')
    preflight = sealed_json(PRIVATE / 'runs/paldea-violet-courtyard-block1-leaf-preflight-01/child.log', PREFLIGHT_SHA)
    report, inputs = prepare_assignment()
    assignment = report['assignment']
    counts = report['typed_storage']['proposed_counts']
    require(report == preflight and len(assignment['reference_moves']) == assignment['minimum_relocations'] == 24
            and assignment['exact_leaf_coverage'] == assignment['leaf_count'] == 36 and assignment['checked_parent_boxes'] == 82
            and assignment['exactly_one_distinct_source_face_per_leaf'] and report['seams']['external_original_perimeters_verified'] == 12
            and counts == {'11': {'data_offset': 2036, 'count': 36}, '13': {'data_offset': 3624, 'count': 9}},
            'courtyard_block1_stage_exact_sealed_assignment_changed')
    payload, changed = encode_candidate(inputs, assignment)
    files = [{'role': 'candidate_36', 'relative_file': OUTPUT, 'size': len(payload),
              'sha256': sha256(payload).hexdigest(), 'primitive_count': 36}]
    manifest = {**{key: value for key, value in report.items() if key != 'payload_output_bytes'},
                'kind': 'violet_courtyard_block1_36', 'leaf_preflight_sha256': PREFLIGHT_SHA, 'files': files,
                'typed_items': counts, 'verified_exact_native_readback': True, 'scoped_reverse_verified': True,
                'changed_byte_count': changed}
    publish_candidate(destination, OUTPUT, payload, manifest)
    print(json.dumps(manifest, allow_nan=False), flush=True)


if __name__ == '__main__':
    try:
        if sys.argv[1:] == ['--self-test']:
            check_fixed_body(36, 28)
        else:
            require(not sys.argv[1:], 'courtyard_block1_stage_no_arguments_expected')
            stage()
    except (AssertionError, IndexError, KeyError, OSError, TypeError, ValueError, struct.error) as error:
        reason = str(error) if isinstance(error, ValueError) and re.fullmatch(r'[a-z0-9_]{4,100}', str(error)) else None
        print(json.dumps({'courtyard_block1_stage_failed': type(error).__name__, 'reason': reason}), flush=True)
        sys.exit(1)
