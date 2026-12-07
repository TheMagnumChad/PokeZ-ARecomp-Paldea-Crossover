"""Conservative clip-volume check for the cached map vertex stage 1ac017b0e3010587."""

from math import ceil, floor, inf, isfinite, nextafter
from struct import error as StructError, pack, unpack, unpack_from


CB3_BYTES = 0x220
MIN_NORMAL = 2.0 ** -126
CLIP_MARGIN = 2.0 ** -12


def _f32(value):
    return unpack('<f', pack('<f', value))[0]


def _normal(value):
    if not isfinite(value) or 0 < abs(value) < MIN_NORMAL:
        raise ValueError('Non-finite or subnormal binary32 lane.')
    return value


def _fma(a, b, c):
    # Two binary32 significands multiply exactly in binary64. Bracket the one binary64
    # addition to withhold any result whose correctly rounded binary32 is ambiguous.
    value = _normal(a * b + c)
    lower, upper = _f32(nextafter(value, -inf)), _f32(nextafter(value, inf))
    if lower != upper:
        raise ValueError('Binary32 rounding was not uniquely resolved.')
    return _normal(lower)


def _row(x, y, z, row):
    a, b, c, d = row
    xy = _fma(y, b, _fma(x, a, 0.0))
    return _fma(1.0, d, _fma(z, c, xy))


def _viewport_rect(clip, viewport):
    if any(w <= CLIP_MARGIN * max(map(abs, point)) for point in clip for w in (point[3],)):
        return None  # Projection across or too close to w=0 is indeterminate.
    x, y, width, height = viewport
    nx, ny = zip(*((px / w, py / w) for px, py, _, w in clip))
    left, right = max(-1.0, min(nx)), min(1.0, max(nx))
    top, bottom = max(-1.0, min(ny)), min(1.0, max(ny))
    if left >= right or top >= bottom:
        return None
    low_y, high_y = sorted((y + (n + 1.0) * height / 2.0 for n in (top, bottom)))
    return (floor(x + (left + 1.0) * width / 2.0), floor(low_y),
            ceil(x + (right + 1.0) * width / 2.0), ceil(high_y))


def classify_quad(xy, indices, cb3, viewport, *, flip_x=False, flip_y=False, depth_minus_one=False):
    """Return (status, prospective pixel rectangle), with four XY pairs and six local indices.

    The viewport is (x, y, width, height). Input flags must describe the final shader epilogue.
    Clip-volume results assume native triangles and canonical Vulkan clipping, with depth clamp off.
    The rectangle is an outward integer bound on XY projection against the viewport. Mixed-plane
    geometry remains ambiguous. Coverage, culling, scissor, and final color are separate checks.
    """
    ambiguous = 'ambiguous', None
    try:
        vertices, triangles = tuple(xy), tuple(indices)
        if (len(vertices) != 4 or len(triangles) != 6 or any(type(i) is not int for i in triangles)
                or set(triangles) != {0, 1, 2, 3}
                or len(set(triangles[:3])) != 3 or len(set(triangles[3:])) != 3):
            return ambiguous
        viewport = tuple(_normal(_f32(lane)) for lane in viewport)
        if len(viewport) != 4 or viewport[2] <= 0 or viewport[3] == 0:
            return ambiguous
        cb3 = memoryview(cb3)
        if cb3.nbytes < CB3_BYTES:
            return ambiguous
        scales = tuple(map(_normal, unpack_from('<4f', cb3, 0x210)))
        rows = [tuple(map(_normal, unpack_from('<4f', cb3, offset))) for offset in range(0, 0x70, 0x10)]
        sx, sy, ox, oy = scales
        clip = []
        for pair in vertices:
            ax, ay = (_normal(_f32(lane)) for lane in pair)
            u, v = _fma(ax, sx, ox), _fma(ay, -sy, oy)
            xyz = tuple(_row(u, v, 0.0, row) for row in rows[4:])
            x, y, z, w = (_row(*xyz, row) for row in rows[:4])
            if depth_minus_one:
                z = _fma(0.5, _fma(1.0, z, w), 0.0)
            clip.append((-x if flip_x else x, -y if flip_y else y, z, w))
    except (BufferError, OverflowError, StructError, TypeError, ValueError):
        return ambiguous

    margins = [CLIP_MARGIN * max(map(abs, point)) for point in clip]
    distances = [(w + x, w - x, w + y, w - y, z, w - z) for x, y, z, w in clip]
    if any(all(plane[i] < -margins[i] for i in triangles) for plane in zip(*distances)):
        return 'all_triangles_outside_shared_clip_plane', None
    rect = _viewport_rect(clip, viewport)
    if all(min(lanes) > margin for lanes, margin in zip(distances, margins)):
        return 'all_vertices_safely_inside', rect
    return 'ambiguous', rect


def self_test():
    from struct import pack_into

    cb3 = bytearray(CB3_BYTES)
    rows = ((1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 0.5), (0, 0, 0, 1),
            (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 1, 0))
    for i, row in enumerate(rows):
        pack_into('<4f', cb3, 0x10 * i, *row)
    pack_into('<4f', cb3, 0x210, 1, -1, 0, 0)
    quad = ((-0.5, -0.5), (0.5, -0.5), (0.5, 0.5), (-0.5, 0.5))
    indices = (0, 1, 2, 0, 2, 3)
    viewport = (0, 0, 1920, 1080)
    assert classify_quad(quad, indices, cb3, viewport) == ('all_vertices_safely_inside', (480, 270, 1440, 810))
    assert classify_quad([(x + 2, y) for x, y in quad], indices, cb3, viewport) == (
        'all_triangles_outside_shared_clip_plane', None)
    assert classify_quad([(x + 0.75, y) for x, y in quad], indices, cb3, viewport) == (
        'ambiguous', (1200, 270, 1920, 810))
    assert classify_quad([(x + 0.5, y) for x, y in quad], indices, cb3, viewport) == (
        'ambiguous', (960, 270, 1920, 810))
    assert classify_quad(quad, (0, 1, 2, 0, 2, 4), cb3, viewport) == ('ambiguous', None)
    assert classify_quad(quad, indices, cb3[:-1], viewport) == ('ambiguous', None)
    pack_into('<f', cb3, 0x210, inf)
    assert classify_quad(quad, indices, cb3, viewport) == ('ambiguous', None)
    print('Synthetic inside, outside, crossing, boundary and invalid-input quad checks passed.')


if __name__ == '__main__':
    self_test()
