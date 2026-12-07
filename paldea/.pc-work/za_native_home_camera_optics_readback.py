"""Read the exact retained bedroom camera sample using its verified matrix order."""

from hashlib import sha256
from itertools import product
import json
from math import atan2, degrees, hypot
from pathlib import Path
from struct import pack, unpack
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))

from za_native_home_camera_optics import FRAME, MARK, RECEIPT_KEY, SAMPLE, dot, optical_agreement, pitch, project, require


RUN = 'p1-home-camera-optics-02'
RECEIPT_SHA = '67c5bd5083466aa41bd943f61088ade7bfe765d9940f03c6ee5d05faaac9f5e6'
LOG_SHA = '47a9601c9aefb481748a49f149c818517fa050a5fa6fa52be1e68a7f0d8aa22a'


def correct_order(words, width, height):
    transpose = tuple(i + 4 * j for i in range(4) for j in range(4))
    candidates = {}
    for vertex, lighting in product((False, True), repeat=2):
        v = tuple(words[i] for i in transpose) if vertex else words[:16]
        light = tuple(words[16 + i] for i in transpose) if lighting else words[16:32]
        data = pack('<37I', *v, *light, *words[32:])
        try:
            candidates[vertex, lighting] = (optical_agreement(data, width, height), data)
        except ValueError:
            continue
    require(list(candidates) == [(True, False)], 'Expected independent agreement only with original vertex columns')
    return candidates[True, False]


def inverse_depth_check(data):
    values = unpack('<37f', data)
    vp = tuple(values[i:i + 4] for i in range(0, 16, 4))
    columns = tuple(values[i:i + 4] for i in range(16, 32, 4))
    residual = 0.
    for probe in ((0., 0., .25, 1.), (.7, 0., .75, 1.), (0., -.7, .25, 1.), (-.4, .4, .75, 1.)):
        world = tuple(dot(probe, world_axis) for world_axis in zip(*columns, strict=True))
        clip_z, clip_w = (dot(row, world) for row in vp[2:])
        require(abs(clip_w) > 1e-8, 'The lighting depth sample has no finite geometry projection')
        residual = max(residual, abs(clip_z / clip_w - probe[2]))
    require(residual < .004, 'The lighting inverse does not reproduce native geometry depth')
    return residual


def audit():
    observe = pitch.observe
    path = observe.QA / RUN
    native = json.loads(observe.seal(path / 'receipt.json', RECEIPT_SHA))
    observe.room_receipt(native)
    old = native[RECEIPT_KEY]
    require(native['exit_code'] == 0 and native['game_render_series_complete'] is True
            and old['frame'] == FRAME and old['completed_probe'] is True and old['pitch_s1'] == .625
            and (old['geometry_samples'], old['lighting_samples'], old['same_depth_viewport_pairs'], old['distinct_lighting_keys'])
            == (161, 1, 1, 1) and old['sample_cap_reached'] is False
            and old['status'] == 'withheld_optical_disagreement' and old['reason'] == 'projection_basis_not_orthogonal',
            'The exact retained per-frame optics receipt changed')
    log = observe.seal(path / 'game.log', LOG_SHA, 128 << 10).decode('utf-8', errors='replace')
    require(all(old.get(key) == value for key, value in project(log).items()), 'The original row interpretation did not reproduce')
    rows = [line.removeprefix(MARK) for line in log.splitlines() if line.startswith(MARK)]
    require(rows[0] == 'finish 162 1 161 1 1 1 0 1' and len(rows) == 2, 'The exact frame completion changed')
    sample = SAMPLE.fullmatch(rows[1])
    require(sample and tuple(map(int, sample.groups()[:4])) == (1920, 1080, 161, 1), 'The exact viewport or duplicate count changed')
    words = tuple(int(sample[5][i:i + 8], 16) for i in range(0, len(sample[5]), 8))
    optics, oriented = correct_order(words, 1920, 1080)
    x, y, z = optics['forward_xyz']
    return {'kind': 'za_p1_home_retained_camera_optics_readback', 'source_native_receipt_sha256': RECEIPT_SHA,
            'source_frame_log_sha256': LOG_SHA, 'sample_sha256': sha256(pack('<37I', *words)).hexdigest(),
            'frame': FRAME, 'geometry_binds': 161, 'lighting_binds': 1,
            'vertex_storage': 'column_major', 'lighting_inverse_storage': 'unchanged_columns',
            'only_one_storage_interpretation_verified': True,
            'pitch_degrees': degrees(atan2(y, hypot(x, z))), 'depth_reprojection_residual': inverse_depth_check(oriented),
            **optics}


if __name__ == '__main__':
    result = audit()
    print(json.dumps({key: value for key, value in result.items() if key not in ('eye_xyz', 'forward_xyz')}, allow_nan=False))
