"""Compare the five original numeric Area One candidates to a stationary sample pair."""

from math import atan2, degrees, dist, hypot, isfinite


def finite_tuple(values, width):
    try:
        return (isinstance(values, tuple) and len(values) == width
                and all(type(value) in (int, float) and isfinite(value) for value in values))
    except OverflowError:
        return False


def rounded_range(values):
    return [round(min(values), 3), round(max(values), 3)]


def rank(points, stationary_samples):
    """Rank by sample 1 using source order to break ties. Ordinals index the 18 numeric rows."""
    samples = tuple(stationary_samples)
    if (len(samples) != 2 or not all(finite_tuple(sample, 3) for sample in samples)
            or dist(*samples) > 0.1):
        raise ValueError('Expected two finite XYZ tuples within 0.1 world unit')

    selected = 0
    ranked = []
    for position, levels, selectors in points:
        if selectors != (1, 15, 17):
            continue
        selected += 1
        if not finite_tuple(position, 3) or not finite_tuple(levels, 2):
            raise ValueError('Expected finite typed Area One position and level fields')
        low, high = levels
        if not (low <= high and low <= 20 and 8 <= high):
            continue

        distances = [dist(position, sample) for sample in samples]
        if not all(map(isfinite, distances)):
            raise ValueError('Area One distance was outside finite numeric range')
        horizontal, vertical, bearings = [], [], []
        for x, y, z in samples:
            dx, dz = position[0] - x, position[2] - z
            horizontal.append(hypot(dx, dz))
            vertical.append(abs(position[1] - y))
            angle = degrees(atan2(dx, dz)) % 360 if dx or dz else None
            bearings.append(round(angle, 1) % 360 if angle is not None else None)

        within = sum(distance <= 200 for distance in distances)
        ranked.append((distances[0], {
            'source_selection_ordinal': selected,
            'distance_3d_range': rounded_range(distances),
            'horizontal_distance_range': rounded_range(horizontal),
            'vertical_separation_range': rounded_range(vertical),
            'xz_relative_bearing_degrees_by_sample': bearings,
            'radius_200': ('outside', 'cross', 'within')[within],
        }))

    if selected != 18 or len(ranked) != 5:
        raise ValueError('Expected 18 numeric Area One rows and five within the level band')
    ranked.sort(key=lambda item: item[0])
    return {
        'ranking_reference_sample': 1,
        'bearing_basis': 'positive Z toward positive X',
        'points': [row for _, row in ranked],
    }


def self_test():
    selectors = (1, 15, 17)
    points = [
        ((0, 0, 1), (8, 20), (1, 15, 6)),
        ((0, 0, 200.05), (8, 20), selectors),
        ((3, 4, 0), (1, 8), selectors),
        ((0, 0, -220), (8, 20), selectors),
        ((0, 0, 0), (8, 20), selectors),
        ((3, 4, 0), (20, 25), selectors),
    ] + [((0, 0, -1), (1, 7), selectors)] * 13
    samples = ((0, 0, 0), (0, 0, 0.1))
    result = rank(iter(points), samples)['points']
    assert [row['source_selection_ordinal'] for row in result] == [4, 2, 5, 1, 3]
    assert [row['radius_200'] for row in result] == ['within', 'within', 'within', 'cross', 'outside']
    assert result[0]['xz_relative_bearing_degrees_by_sample'] == [None, 180.0]
    assert result[1]['horizontal_distance_range'] == [3.0, 3.002]
    assert result[1]['vertical_separation_range'] == [4, 4]
    assert result[3]['distance_3d_range'] == [199.95, 200.05]
    for rows, anchors in ((points[:-1], samples), (points, ((0, 0, 0), (0, 0, 0.11))),
                          (points, ((0, 0, 0), (0, 0, float('nan'))))):
        try:
            rank(rows, anchors)
        except ValueError:
            continue
        raise AssertionError('Incomplete source census or invalid stationary sample passed')
    print('Synthetic Area One ranking, crossing and refusal checks passed.')


if __name__ == '__main__':
    self_test()
