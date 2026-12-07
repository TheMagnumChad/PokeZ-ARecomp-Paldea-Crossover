"""Static readback of EA door links and SV collision meshes."""
from collections import Counter

import EA_area_zero_rooms as ea
from W4_area_import import resolve
from W4_collider_convert import legacy_triangles
from W4C_ground_models import scene_col_refs


def main():
    areas = ea.ROOMS
    pairs = ea.door_pairs()
    expected = [(ea.FIELD, areas['a_w23_' + code]) for code in ('i11', 'i12', 'i13', 'i14', 'i21')]
    expected += [(areas['a_w23_i22'], areas['a_w23_' + code]) for code in ('i21', 'i23', 'd10')]
    expected.append((areas['a_w23_d10'], areas['a_w23_d11']))
    actual = [tuple(e['area'] for e in pair) for pair in pairs.values()]
    if Counter(map(frozenset, actual)) != Counter(map(frozenset, expected)):
        raise ValueError('Unexpected EA door topology')
    ea.exterior_support(pairs)
    ea.du.stage_doors(pairs, folder=ea.CONTACTS, prefix='ea_door')
    print(f'{len(pairs)} reciprocal door pairs verified', flush=True)
    for room in areas:
        roots, _ = ea.du.render_roots(room)
        refs, _ = scene_col_refs(ea.ce.leaf(roots))
        paths = sorted({path for path, _ in refs})
        if not paths:
            raise ValueError(f'{room} has no collision')
        meshes = resolve(paths)
        skipped = 0
        for path in paths:
            _, payload, refusal = meshes[path]
            if refusal or payload is None:
                raise ValueError(f'{room}: missing collider {path}')
            triangles, report = legacy_triangles(payload)
            if not len(triangles):
                raise ValueError(f'{room}: empty collider {path}')
            skipped += report['skipped_faces']
        print(f'{room}: {len(paths)} meshes decoded, {skipped} skipped source faces', flush=True)


if __name__ == '__main__':
    main()

