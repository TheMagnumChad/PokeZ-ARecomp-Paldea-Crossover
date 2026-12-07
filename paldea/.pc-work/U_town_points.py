"""Read only exact Violet town landmark scene members for Fly/center point names."""

from hashlib import sha256
import json
import re

from O_catalogue import read_pinned
from O_closed_anchors import write_private
from W4_area_import import resolve
from W4_scene_points import points


def build():
    names = read_pinned('claude2/W4-violet-streaming-census-02.json',
                        'af888feaee09f652f3a2de38d1350ef9b5d2f9d22f05c9238964db64191fbeed')
    stems = [name for name in names if re.fullmatch(r'town_[ct]\d{2}_field_streaming_l', name)]
    if len(stems) != 12:
        raise ValueError('Unexpected town landmark census')
    paths = [f'world/scene/parts/field/unity_output/{stem}_/{stem}_0.trscn' for stem in stems]
    resolved = resolve(paths, seconds=12, limit=24 << 20)
    result = {}
    for path in paths:
        owner, body, reason = resolved.get(path, (None, None, 'no_member'))
        if body is None:
            result[path] = {'owner': owner, 'failure': reason}
        else:
            decoded = points(body)
            candidates = [point for point in decoded if re.search(r'poke.?cen|fly|warp|arrival|landing', point['name'], re.I)]
            result[path] = {'owner': owner, 'input_sha256': sha256(body).hexdigest(), 'points_seen': len(decoded),
                            'center_or_travel_name_candidates': candidates}
    return result


if __name__ == '__main__':
    result = build()
    print(json.dumps({'scenes': len(result), 'decoded': sum('points_seen' in row for row in result.values()),
                      'candidates': sum(len(row.get('center_or_travel_name_candidates', [])) for row in result.values()),
                      'sha256': write_private('U', 'town_center_points.json', result)}))
