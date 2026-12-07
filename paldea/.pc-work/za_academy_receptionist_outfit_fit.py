"""Fit the original Violet receptionist outfit to the native Driver body in memory."""

from collections import Counter
from hashlib import sha256
import json
from math import dist, isfinite, sqrt
from pathlib import PurePosixPath
from struct import Struct, pack
from time import monotonic

from story_avatar_binding_probe import child_rows
from story_avatar_model_probe import descriptor_refs
from story_avatar_pose_candidates import multiply
from story_avatar_uniform_right_arm_bind import identity_residual
from violet_mother_model_closure import material_links
from violet_scene_bedroom_mother_actor import direct_strings
from violet_scene_enrollment_attribution import require
from violet_scene_house_mesh_bounds_probe import read_pairs, stream_layout
from violet_scene_room_family import read_member
from violet_scene_stage import source_stamp
from za_academy_receptionist_head_fit import (
    Archive, LAYER, NATIVE_BODY, NATIVE_PINS, REPLAY, RIG_TOLERANCE, SOURCE_BODY, SOURCE_PINS as HEAD_PINS,
    WEIGHT, XYZ, _Budget, bounds_edits, data_root, declared_stream, direction, fnv, inverse_bind, rig_worlds,
    translated, write_edits,
)
from za_academy_receptionist_head_alias import HEAD_SOURCE
from za_native_station_profile_diff import bounded_bytes
from za_native_trace_packs import INPUT


ROOT = HEAD_SOURCE.rsplit('/', 1)[0]
PARTS = {part: f'{ROOT}/tr0810_00_{part}00' for part in ('lwb', 'upb')}
LODS = ('', '_lod1', '_lod2')
HALF_DIRECTION, HALF_VECTOR = Struct('<3e'), Struct('<4e')
STRIDE, NORMAL, TANGENT, JOINTS, WEIGHTS = 48, 12, 20, 36, 40
DECLARATION = (STRIDE, {(1, 0): (51, 0), (2, 0): (43, NORMAL), (3, 0): (43, TANGENT),
                        (6, 0): (48, 28), (7, 0): (22, JOINTS), (8, 0): (39, WEIGHTS)})
EXPECTED = {'lwb': (3, (1004, 461, 282), 12, 9, {'lowerbody00', 'lowerbody00_skin'}),
            'upb': (2, (1595, 871, 634), 52, 6, {'upperbody00', 'upperbody00_skin'})}
SOURCE_PINS = {
    'lwb': {
        '.trmdl': (360, '27fd59ddadb51670e75206ced71503ab65faf9581aa591ea4fd22206d9a1dc2d'),
        '.trmtr': (3920, 'fb3b514da327ac6c5c69af33e3a1bc95ea62933443051e321d92bce514c7d5ec'),
        '.trmmt': (4620, '970430273885d33bfb3fdf0036852357d632d98fa024471c39c0418b9d885d1e'),
        '.trmsh': (1616, '507c2655b7031d0cbe6484a1e5b6e41dfbb8d359175bee9dbf4ac7519bb0a8d6'),
        '.trmbf': (57008, '503cb6a0a5dc714b6b7fa2f0ee6ca9b1377ef65c8f5367e83d74f5cbebec553b'),
        '_lod1.trmsh': (1632, 'eb14a576749876f1177ee33e7b085fd0ac28fc5395f3c69f39730e5f4f7a7b12'),
        '_lod1.trmbf': (25676, 'df15a21eb284e2c108c583db7d54f9d59a8f359fc0e55f4abc0bfee015900efa'),
        '_lod2.trmsh': (1632, 'a5ec614585e46f3fde1d477be0b88bfa5f97641dcd97b927745a75ab6712d201'),
        '_lod2.trmbf': (15572, '22d53c2561afa9306e3b5478db24c513c6af8c5b6b9a74961aeb1e3a9478990e'),
    },
    'upb': {
        '.trmdl': (360, '2ee8f0c06251208b3b9c6ea41d1fe49c72b445be4a1e49af44f85c4666517558'),
        '.trmtr': (4160, '987c7779c04969991104524935252a751c6b89f0dfcb115b493669e01a9620a8'),
        '.trmmt': (4160, '37e42cda2376d1522d2ebc60bc21e88d69df446f4b79c8abe2827b5ad7c67f25'),
        '.trmsh': (1916, 'ab0b162cad345a959e9d135ab6714fa03522628440eb3d97a26e17daa69a666e'),
        '.trmbf': (91120, '5d457a77ef1a3501880d176ba62badad32658475b77a068b428fa247537b96ef'),
        '_lod1.trmsh': (1928, '7f3933636ab5d9a35e97f0a79589a51f8d00badf9477c78e3668fdd53881f62f'),
        '_lod1.trmbf': (49168, '50f25023befedabaa419bbbfab8868f136819087bd34b88d26d8fe94da8a4f81'),
        '_lod2.trmsh': (1912, 'ed89a566b2d27536b8be3d9658c2c1b92effc6e10afa0c70b038fe3be1f1552a'),
        '_lod2.trmbf': (35348, '666f6ec67c9c63137eb157a6a2ab1eeaa47ad262d181b43a75be068655ff2630'),
    },
}


def pinned_source(path, bytes_and_hash):
    size, digest = bytes_and_hash
    data = bounded_bytes(REPLAY / LAYER / path, size)
    require(len(data) == size and sha256(data).hexdigest() == digest, 'The admitted original outfit input changed')
    return data


def body_rigs(budget):
    source = data_root(pinned_source(SOURCE_BODY, HEAD_PINS[SOURCE_BODY]), budget)
    image = INPUT / 'za/romfs.bin'
    stamp = source_stamp(image)
    owner, size, digest = NATIVE_PINS[NATIVE_BODY]
    with image.open('rb') as stream:
        archive = Archive(image, stream, budget)
        _, raw, error = read_member(archive, owner, fnv(NATIVE_BODY), size)
    require(not error and len(raw) == size and sha256(raw).hexdigest() == digest and source_stamp(image) == stamp,
            'The exact native Driver base rig or image changed')
    native = data_root(raw, budget)
    source_worlds, native_worlds = rig_worlds(source, {}), rig_worlds(native, {})
    source_infos, native_infos = (child_rows(rig, 2) for rig in (source, native))
    require(len(source_infos) == 72 and len(native_infos) == 74 and source.scalar(4, 'I') == native.scalar(4, 'I') == 0,
            'Expected the original zero-offset Violet and Driver body palettes')
    return source_worlds, native_worlds, source_infos, native_infos


def cross(a, b):
    return a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]


def dot(a, b):
    return sum(x * y for x, y in zip(a, b, strict=True))


def unit(v):
    length = sqrt(dot(v, v))
    require(.2 < length < 4., 'The original surface direction cannot be normalized in the new rest frame')
    return tuple(x / length for x in v)


def blend_vertex(lanes, matrices, total):
    affine = tuple(tuple(sum(matrices[joint][i][j] * weight for joint, weight in lanes) / total
                         for j in range(4)) for i in range(3))
    a, b, c = (row[:3] for row in affine)
    dual = (cross(b, c), cross(c, a), cross(a, b))
    determinant = dot(a, dual[0])
    require(.3 < determinant < 1.001, 'The exact weighted outfit rest transform folds or degenerates')
    inverse_transpose = tuple(tuple(v / determinant for v in row) for row in dual)
    return affine, inverse_transpose, determinant


def fit_bounds(row, box_slot, sphere_slot, before, after, edits):
    old = tuple(zip(*before))
    fitted = tuple(zip(*after))
    delta = tuple((min(b) + max(b) - min(a) - max(a)) / 2 for a, b in zip(old, fitted, strict=True))
    bounds_edits(row, box_slot, sphere_slot, after, delta, edits)


def fit_lod(part, lod, payloads, mapping, matrices, budget):
    stem = PARTS[part] + lod
    mesh, buffer = (payloads[stem + ext] for ext in ('.trmsh', '.trmbf'))
    row_count, _, _, _, materials = EXPECTED[part]
    root = data_root(mesh, budget)
    rows = child_rows(root, 1)
    spans = []
    pairs = read_pairs(mesh, buffer, budget, expected=row_count, stream_ranges=spans,
                       buffer_name=PurePosixPath(stem + '.trmbf').name.encode(), stream_limit=1 << 20)
    require(len(rows) == row_count, 'The original outfit LOD row count changed')
    sections = sorted((at, at + size) for pair in spans for at, size in pair)
    require(all(end <= next_start for (_, end), (next_start, _) in zip(sections, sections[1:])),
            'The original outfit LOD has overlapping stream ranges')
    mesh_edits, buffer_edits, old_all, new_all, local_ids = {}, {}, [], [], set()
    counts = Counter()
    min_det, max_displacement = 1., 0.
    for row, (_, parts, streams), (_, (start, size)) in zip(rows, pairs, spans, strict=True):
        declaration, = child_rows(row, 3)
        require(declared_stream(declaration) == DECLARATION and not child_rows(row, 14)
                and all(mat.decode('ascii') in materials for _, _, mat in parts),
                'The authored body vertex layout, material or morph role changed')
        candidates = [layout for width in (2, 4) if (layout := stream_layout(parts, streams, 0, width)) is not None]
        require(len(candidates) == 1, 'The original outfit index layout is ambiguous')
        indices, _, stride, _ = candidates[0]
        require(stride == STRIDE and size % stride == 0 and set(indices) == set(range(size // stride)),
                'The outfit index stream no longer covers all its original vertices')
        old_points, new_points, active = [], [], set()
        for at in range(start, start + size, stride):
            position = XYZ.unpack_from(buffer, at)
            normal = HALF_VECTOR.unpack_from(buffer, at + NORMAL)
            tangent = HALF_VECTOR.unpack_from(buffer, at + TANGENT)
            ids = buffer[at + JOINTS:at + JOINTS + 4]
            weights = WEIGHT.unpack_from(buffer, at + WEIGHTS)
            lanes = [(j, w) for j, w in zip(ids, weights, strict=True) if w]
            total = sum(weights)
            require(65534 <= total <= 65536 and all(isfinite(v) and abs(v) < 2 for v in position)
                    and normal[3] == 0 and tangent[3] == 1 and .997 < dot(normal[:3], normal[:3]) <= 1.001
                    and .997 < dot(tangent[:3], tangent[:3]) <= 1.001
                    and all(j in mapping for j, _ in lanes), 'The original outfit control vertex changed')
            affine, normal_matrix, determinant = blend_vertex(lanes, matrices, total)
            fitted = XYZ.pack(*translated(direction(affine, position), [r[3] for r in affine]))
            n = HALF_DIRECTION.pack(*unit(direction(normal_matrix, normal[:3])))
            t = HALF_DIRECTION.pack(*unit(direction(affine, tangent[:3])))
            buffer_edits.update({at: fitted, at + NORMAL: n, at + TANGENT: t,
                                 at + JOINTS: bytes(mapping[j] if w else j for j, w in zip(ids, weights, strict=True))})
            old_points.append(position)
            new_points.append(XYZ.unpack(fitted))
            min_det = min(min_det, determinant)
            max_displacement = max(max_displacement, dist(position, new_points[-1]))
            active.update(j for j, _ in lanes)
            counts['weighted_lanes'] += len(lanes)
            counts['vertices'] += 1
        palette = child_rows(row, 10)
        require(len(palette) == len(active) and {entry.scalar(0, 'I') for entry in palette} == active
                and all(entry.slots == [4, 8] and entry.byte_size == 12 for entry in palette),
                'The declared outfit palette must equal the proved active joint-info IDs')
        for entry in palette:
            mesh_edits[entry.field(0, 4, required=True)] = pack('<I', mapping[entry.scalar(0, 'I')])
        fit_bounds(row, 1, 9, old_points, new_points, mesh_edits)
        local_ids.update(active)
        counts['palette_entries'] += len(palette)
        old_all.extend(old_points)
        new_all.extend(new_points)
    return (write_edits(mesh, mesh_edits), write_edits(buffer, buffer_edits), old_all, new_all, local_ids,
            {'rows': row_count, **counts, 'min_linear_determinant': min_det, 'max_vertex_displacement': max_displacement})


def decode_candidate_joints(rigs, active):
    source, native, source_rows, native_rows = rigs
    by_id = {index: name for name, (index, _) in source.items() if index >= 0}
    mapping, matrices, residuals = {}, {}, []
    for j in sorted(active):
        name = by_id[j]
        target, target_world = native[name]
        donor_world = source[name][1]
        require(target >= 0, 'The exact outfit joint has no native weighted match')
        original_inverse, target_inverse = inverse_bind(source_rows[j]), inverse_bind(native_rows[target])
        residuals.extend((identity_residual(donor_world, original_inverse), identity_residual(target_world, target_inverse)))
        mapping[j] = target
        matrices[j] = multiply(target_world, original_inverse)
    maximum = max(residuals)
    require(len(set(mapping.values())) == len(mapping) and maximum <= RIG_TOLERANCE,
            'The exact signed slot5 joint mapping or original bind proof changed')
    return mapping, matrices, maximum


def prepare():
    """Return 14 same-size body resources and proof for the separate outfit roles."""
    budget = _Budget()
    budget.deadline = monotonic() + 20
    pins = {PARTS[part] + extension: pin for part, files in SOURCE_PINS.items() for extension, pin in files.items()}
    payloads = {path: pinned_source(path, pin) for path, pin in pins.items()}
    ids = {entry.scalar(0, 'I') for path, raw in payloads.items() if path.endswith('.trmsh')
           for row in child_rows(data_root(raw, budget), 1) for entry in child_rows(row, 10)}
    require(len(ids) == 62, 'The original outfit must use exactly 62 distinct weighted slot5 IDs')
    mapping, matrices, residual = decode_candidate_joints(body_rigs(budget), ids)
    result, reports = {}, {}
    for part, stem in PARTS.items():
        _, vertex_counts, part_joints, selections, materials = EXPECTED[part]
        model_path, table_path, map_path = (stem + extension for extension in ('.trmdl', '.trmtr', '.trmmt'))
        model, links = descriptor_refs(payloads[model_path], model_path, budget)
        normal, = child_rows(data_root(payloads[map_path], budget), 2)
        colour, = child_rows(normal, 3)
        decoded_material = material_links(payloads[table_path], budget)
        expected_links = {PurePosixPath(stem + lod + '.trmsh').name for lod in LODS} | {PurePosixPath(table_path).name}
        require(model['mesh_reference_count'] == 3 and 2 not in model['present_root_slots']
                and {row['literal'] for row in links} == expected_links
                and direct_strings(normal) == {0: 'normal'} and len(child_rows(normal, 2)) == selections
                and direct_strings(colour).get(0) == 'color_00' and not decoded_material['remaining_binding_refusals']
                and set(decoded_material['material_names']) == materials,
                'Expected complete original separate outfit descriptors and matching normal materials')
        whole_before, whole_after, active, lods = [], [], set(), {}
        for lod, expected_vertices in zip(LODS, vertex_counts, strict=True):
            mesh, buf, before, after, weighted, fact = fit_lod(part, lod, payloads, mapping, matrices, budget)
            require(fact['vertices'] == expected_vertices, 'The original outfit LOD vertex count changed')
            result.update({stem + lod + '.trmsh': mesh, stem + lod + '.trmbf': buf})
            whole_before.extend(before)
            whole_after.extend(after)
            active.update(weighted)
            lods[lod.removeprefix('_') or 'lod0'] = fact
        require(len(active) == part_joints, 'The original outfit part weighted joint count changed')
        model_edits = {}
        fit_bounds(data_root(payloads[model_path], budget), 5, 6, whole_before, whole_after, model_edits)
        result[model_path] = write_edits(payloads[model_path], model_edits)
        reports[part] = {'lods': lods, 'weighted_joints': len(active), 'material_table_sha256': pins[table_path][1],
                         'normal_material_map_sha256': pins[map_path][1], 'material_mesh_selectors': selections}
    require(len(result) == 14 and all(len(raw) == pins[path][0] for path, raw in result.items()),
            'The outfit rest fit must emit only fourteen same-length files')
    proof = {'scope': 'source-space outfit refit for the exact common Driver body', 'parts': reports,
             'weighted_slot5_ids': mapping, 'original_bind_residual': residual, 'native_render_or_motion_verified': False,
             'outputs': {path: {'bytes': len(data), 'sha256': sha256(data).hexdigest(), 'original_sha256': pins[path][1]}
                         for path, data in result.items()}}
    return result, proof


if __name__ == '__main__':
    print(json.dumps(prepare()[1], separators=(',', ':')), flush=True)
