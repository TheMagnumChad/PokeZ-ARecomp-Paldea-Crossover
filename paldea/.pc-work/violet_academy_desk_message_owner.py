"""Attribute the exact first Violet Academy counter conversation read."""

from hashlib import sha256
import json

from violet_estate_cinematic_owner import one_owner
from violet_scene_academy_fieldnpc_template import DESK_PIN, reviewed_reads
from violet_scene_academy_return_anchor import INDEX_SHA, verify_academy_source_index
from violet_scene_enrollment_attribution import IMAGE, bounded, require
from violet_scene_stage import source_stamp
from za_native_trace_packs import load_archive_index


DESK_READ = (603, 7_512_270_640, 7808, 76044)


def probe():
    slices, cuts, traces = reviewed_reads()
    ordinal, start, width, millis = DESK_READ
    exact = (ordinal, start, start + width, millis)
    require(traces['desk'] == DESK_PIN[1] and exact in slices['desk_f04080_to_f04680_bracket']
            and not any(lo < start + width and start < hi
                        for label in ('continue_through_f03780', 'desk_prefix_through_f04080')
                        for _, lo, hi, _ in slices[label]),
            'The exact desk interaction no longer contributes the isolated archive read')
    verify_academy_source_index()
    index, _ = bounded(IMAGE.parent / 'index.json', 64 << 20)
    require(sha256(index).hexdigest() == INDEX_SHA, 'The exact Violet source index changed')
    stamp = source_stamp(IMAGE)
    starts, names, archive_width, _ = load_archive_index(IMAGE)
    result = one_owner(starts, names, archive_width, DESK_READ)
    require(source_stamp(IMAGE) == stamp, 'The original Violet source changed')
    return {'kind': 'violet_academy_desk_message_owner', 'fixed_read': DESK_READ,
            'source_index_sha256': INDEX_SHA, 'desk_trace_sha256': DESK_PIN[1],
            'reviewed_capture_cuts_ms': cuts, 'pack_payloads_opened': 0,
            'live_dialogue_dispatch_verified': False, **result}


if __name__ == '__main__':
    print(json.dumps(probe(), separators=(',', ':')), flush=True)
