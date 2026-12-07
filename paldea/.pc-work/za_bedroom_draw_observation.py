"""Bind one bedroom debug draw log and intersect a visible-foot ray with a test plane."""

from hashlib import sha256
import json
from math import hypot, isfinite
from pathlib import Path
import re


CONTROL_KEY = 'bedroom_draw_log_frame'
CALIBRATION = 'unified-violet-bedroom-calibration-01.json'
LIGHTING_HASH = 'fe18220311c32b2e'
MARKER = re.compile(r'^===== debug frame ([0-9]+) =====$', re.MULTILINE)
FINGERPRINT = re.compile(r'^\[fshash\] fs=([0-9a-f]+) hash ([0-9a-f]{16})$')
DRAW = re.compile(r'^\[draw\] [ae] inst [0-9]+ mode [0-9]+ count [0-9]+ prog vs=[0-9a-f]+ fs=([0-9a-f]+) \|')
VIEWPORT = re.compile(r'\| vp (-?[0-9]+) (-?[0-9]+) (-?[0-9]+) (-?[0-9]+) \|')
FCB2 = re.compile(r'^\[draw\]   fcb2 [0-9a-f]+ size ([0-9]+): (.{1,2400})$')


def requested_frame(control):
    if 'bedroom_full_capture_frame' in control:
        raise ValueError('The bedroom full GPU capture is disabled following the driver failure')
    if CONTROL_KEY not in control:
        return None
    base = json.loads(Path(__file__).with_name(CALIBRATION).read_text(encoding='utf-8'))
    frame = control[CONTROL_KEY]
    changed = {k: v for k, v in control.items() if k not in ('label', CONTROL_KEY)}
    known = {k: v for k, v in base.items() if k != 'label'}
    if (type(frame) is not int or frame not in base['capture_frames'] or changed != known
            or control['label'] == base['label']):
        raise ValueError('Bedroom renderer log requires the exact known door and floor calibration replay')
    return frame


def read_lighting_log(data, frame, log):
    root_line = '[paths] data: ' + str(data).replace('\\', '/').casefold()
    if root_line not in log.splitlines() or any((data / 'build').glob('fullcap_*.bin')):
        raise ValueError('Expected a private renderer log with the full capture disabled')
    markers = list(MARKER.finditer(log))
    if len(markers) != 1 or int(markers[0][1]) != frame:
        raise ValueError('Expected the exact single completed native debug frame')

    active, draw, viewport = None, None, None
    sources = {}
    for line in log[:markers[0].start()].splitlines():
        if hit := FINGERPRINT.fullmatch(line):
            active = hit[1] if hit[2] == LIGHTING_HASH else None
            draw, viewport = None, None
        elif hit := DRAW.match(line):
            draw = active if hit[1] == active else None
            region = VIEWPORT.search(line) if draw else None
            viewport = tuple(map(int, region.groups())) if region else None
        elif draw and viewport and (hit := FCB2.fullmatch(line)) and int(hit[1]) >= 22 * 16:
            values = [float(word) for word in hit[2].split()]
            if not 88 <= len(values) <= 96:
                continue
            columns, eye = tuple(values[48:64]), tuple(values[76:79])
            if not all(isfinite(value) and abs(value) <= 1e6 for value in (*columns, *eye)):
                continue
            key = draw, viewport, columns, eye
            sources[key] = {'lighting_fs_code': draw, 'lighting_fs_hash': LIGHTING_HASH, 'viewport': viewport,
                            'inverse_columns': [columns[i:i + 4] for i in range(0, 16, 4)], 'camera_xyz': eye,
                            'fcb2_log_line_sha256': sha256(line.encode('ascii')).hexdigest()}
            if len(sources) > 8:
                raise ValueError('Too many distinct lighting witnesses for one debug frame')
    if not sources:
        raise ValueError('Completed frame has no exact lighting shader and fragment CB2 pair in the log')
    return {'requested_debug_frame': frame, 'native_debug_frame_completed': True, 'draw_log_sealed': True,
            'lighting_witnesses': list(sources.values()), 'matrix_values_rounded_by_native_log': True}


def unproject(pixel_x, pixel_y, width, height, depth, columns):
    screen = (2 * (pixel_x + .5) / width - 1, 1 - 2 * (pixel_y + .5) / height, depth, 1)
    homogeneous = tuple(sum(weight * column[i] for weight, column in zip(screen, columns)) for i in range(4))
    if not all(isfinite(value) for value in homogeneous) or abs(homogeneous[3]) <= 1e-9:
        raise ValueError('Camera sample does not project to finite coordinates')
    return tuple(value / homogeneous[3] for value in homogeneous[:3])


def floor_ray(pixel_x, pixel_y, width, height, witness, height_y):
    """Intersect one same-viewport pixel and its bound lighting witness with Y=0 or Y=4.25."""
    columns, eye = witness['inverse_columns'], witness['camera_xyz']
    if (witness['lighting_fs_hash'] != LIGHTING_HASH or tuple(witness['viewport']) != (0, 0, width, height)
            or any(type(n) is not int for n in (pixel_x, pixel_y, width, height))
            or not 1 <= width <= 16384 or not 1 <= height <= 16384
            or not 0 <= pixel_x < width or not 0 <= pixel_y < height
            or type(height_y) not in (int, float) or height_y not in (0.0, 4.25)
            or len(columns) != 4 or any(len(c) != 4 for c in columns) or len(eye) != 3
            or not all(isfinite(value) for value in (*eye, *(v for c in columns for v in c)))):
        raise ValueError('Expected a verified lighting witness and pixel from the same full-size viewport')
    rays = [tuple(p - c for p, c in zip(unproject(pixel_x, pixel_y, width, height, depth, columns), eye))
            for depth in (.25, .75)]
    a, b = rays
    cross = tuple(a[(i + 1) % 3] * b[(i + 2) % 3] - a[(i + 2) % 3] * b[(i + 1) % 3]
                  for i in range(3))
    lengths = hypot(*a), hypot(*b)
    angular_residual = hypot(*cross) / (lengths[0] * lengths[1]) if min(lengths) > 1e-7 else 1
    if angular_residual > .002 or sum(x * y for x, y in zip(a, b)) <= 0:
        raise ValueError('Same-pixel sample depths do not align with the logged camera origin')
    ray = a if lengths[0] > lengths[1] else b
    if abs(ray[1]) <= 1e-8 * hypot(*ray):
        raise ValueError('Camera ray is parallel to the diagnostic plane')
    distance = (height_y - eye[1]) / ray[1]
    if distance <= 0:
        raise ValueError('Diagnostic plane intersection does not lie in front of the camera')
    xyz = tuple(c + distance * d for c, d in zip(eye, ray))
    if any(not isfinite(v) or abs(v) > 1e6 for v in xyz):
        raise ValueError('Diagnostic plane intersection exceeds supported coordinates')
    return {'world_xyz_if_on_plane': xyz, 'plane_y_assumption': height_y,
            'camera_ray_angular_residual': angular_residual, 'player_physics_origin_verified': False}
