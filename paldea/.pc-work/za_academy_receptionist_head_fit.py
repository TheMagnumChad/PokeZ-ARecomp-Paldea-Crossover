"""Fit the exact Violet receptionist head to the private male Driver carrier."""

from collections import Counter
from hashlib import sha256
import json
from math import dist, isfinite
from struct import Struct, pack
from time import monotonic

from story_avatar_binding_probe import child_rows
from story_avatar_pose_candidates import IDENTITY, local_matrix, multiply
from story_avatar_rest_probe import inline_spans
from story_avatar_uniform_right_arm_bind import identity_residual
from violet_scene_bedroom_mother_actor import direct_strings
from violet_scene_dependencies import Archive, _Budget, _Reader, fnv, vector
from violet_scene_enrollment_attribution import require
from violet_scene_house_material_stage import read_text_field
from violet_scene_house_mesh_bounds_probe import stream_layout
from violet_scene_room_family import read_member
from violet_scene_stage import source_stamp
from za_academy_receptionist_head_alias import HEAD_SHA, HEAD_SOURCE, INDEXED_HEAD, INDEXED_OWNER
from za_academy_receptionist_recipe_redirect import LAYER, REPLAY
from za_native_station_profile_diff import bounded_bytes
from za_native_trace_packs import INPUT


STEM = HEAD_SOURCE.removesuffix('.trmdl')
RIG = STEM + '.trskl'
SOURCE_BODY = 'chara/model_cc_base/model/cc_base.trskl'
NATIVE_BODY = 'ik_chara/model_cc_base/dm/dm_base.trskl'
NATIVE_FACE = INDEXED_HEAD.removesuffix('.trmdl') + '.trskl'
NATIVE_HAIR = 'ik_chara/model_cc_vr/hrs/dm_hrs0004_00_driver_m/dm_hrs0004_00.trskl'
NATIVE_DRESS = 'ik_chara/model_cc_vr/drs/dm_drs0004_00_driver_m/dm_drs0004_00.trmdl'
SOURCE_PINS = {
    HEAD_SOURCE: (400, HEAD_SHA),
    RIG: (2276, 'd4172d4e88e3940ea32569f6d24f8faf909df41dcf3cdb44bc6be0549e60625e'),
    SOURCE_BODY: (15300, '7bbf3a2ebbe47251f53824af1cf1cca9a2284638ee6386fd290333615282228f'),
    STEM + '.trmsh': (26244, 'b0435ed8ddc0cccc219e024c2fd8610ef7ece565edb7b757d5bc25bb42a0afe5'),
    STEM + '.trmbf': (663540, '230a50ac90576cfec749a3f65b3af4ba217f11972b2acdec82f285d0bccda4bd'),
    STEM + '_lod1.trmsh': (5404, '84112e88b368448fb5e5eec888a811f3acaffc52a05c726887dbfca86062ccfe'),
    STEM + '_lod1.trmbf': (229136, '1cb1fabd833afa547b25f8d05d30e9479dc298c65419ad5550b406117a1ce851'),
    STEM + '_lod2.trmsh': (5052, '96e35a62616f016883da75d5e796edc0a8f602db03cb107194a88758b5860896'),
    STEM + '_lod2.trmbf': (79132, '853991171660b9f91f4f544dcd2c0f57b9dbff4e56827bdd9c7cb8a0904c33b2'),
}
NATIVE_PINS = {
    NATIVE_BODY: ('arc/ik_charamodel_cc_basedmdm_base.trmdl.trpak', 27824,
                  '6606bfa3543b819a9cb06b6d4dac510f12aeadc9d2633783d145722bfa7ca63f'),
    NATIVE_FACE: (INDEXED_OWNER, 6216, '0207a99313d8e4db449520b037e90de4b53f9beb230a4e9e45f6f30ccd76e61f'),
    NATIVE_HAIR: ('arc/ik_charamodel_cc_vrhrsdm_hrs0004_00_driver_mdm_hrs0004_00.trskl.trpak', 292,
                  '99251e27d9d797b0192b9135df6b2bb55653c320191423c3a5332f30d5af0e09'),
    NATIVE_DRESS: ('arc/ik_charamodel_cc_vrdrsdm_drs0004_00_driver_mdm_drs0004_00.trmdl.trpak', 348,
                   'c48da885c77f8d857aa530ddc8d5f3fd7902780d62def58df03077aa707b4011'),
}
OLD_OFFSET, NEW_OFFSET = 72, 164
JOINT_IDS = {5: 4, 7: 6} | {i: NEW_OFFSET + i - OLD_OFFSET for i in range(OLD_OFFSET, OLD_OFFSET + 11)}
XYZ, SPHERE, WEIGHT, U32 = Struct('<3f'), Struct('<4f'), Struct('<4H'), Struct('<I')
RIG_TOLERANCE = 2e-6


def data_root(data, budget):
    return _Reader(memoryview(data), budget).root


def signed_joint(row):
    return row.scalar(5, 'i', -1)


def rig_worlds(root, anchors):
    by_index, by_name = [], {}
    defaults = ((1., 1., 1.), (0., 0., 0.), (0., 0., 0.))
    for node in child_rows(root, 1):
        labels = direct_strings(node)
        name, parent, external = labels[0], node.scalar(4, 'i', -1), labels.get(6)
        require(name not in by_name and -1 <= parent < len(by_index), 'The exact skeleton node ordering changed')
        transform = node.child(1, required=True)
        srt = [XYZ.unpack_from(transform.reader.data, at) if (at := transform.field(slot, XYZ.size)) else default
               for slot, default in enumerate(defaults)]
        prior = by_index[parent] if parent >= 0 else anchors[external] if external else IDENTITY
        world = multiply(prior, local_matrix(srt, (0, 1, 2), (2, 1, 0), False))
        by_index.append(world)
        by_name[name] = (signed_joint(node), world)
    return by_name


def memory_columns(info):
    matrix = info.child(2, required=True)
    columns = inline_spans(matrix)
    require(len(columns) == 4 and all(columns.get(i, (0, 0))[1] == XYZ.size for i in range(4)),
            'Expected four inline joint-info matrix float triples')
    return [columns[i][0] for i in range(4)]


def inverse_bind(info):
    return tuple(zip(*(XYZ.unpack_from(info.reader.data, at) for at in memory_columns(info)))) + (IDENTITY[3],)


def write_edits(source, edits):
    """Apply disjoint fixed-width field edits to the original envelope."""
    output, previous = bytearray(source), 0
    for at, raw in sorted(edits.items()):
        require(previous <= at < at + len(raw) <= len(source), 'Overlapping or out-of-bounds fit edit')
        output[at:at + len(raw)] = raw
        previous = at + len(raw)
    return bytes(output)


def direction(matrix, xyz):
    return tuple(sum(a * v for a, v in zip(row[:3], xyz, strict=True)) for row in matrix[:3])


def translated(xyz, delta):
    return tuple(value + move for value, move in zip(xyz, delta, strict=True))


def blended(first, second, fraction):
    return tuple(a + fraction * (b - a) for a, b in zip(first, second, strict=True))


def fit_rig(source, source_base, carrier, budget):
    base, destination = data_root(source_base, budget), data_root(carrier[NATIVE_BODY], budget)
    rig = data_root(source, budget)
    stock_face, stock_hair, stock_dress = (data_root(carrier[path], budget)
                                           for path in (NATIVE_FACE, NATIVE_HAIR, NATIVE_DRESS))
    original_infos, native_infos, eye_infos = (child_rows(root, 2) for root in (base, destination, rig))
    require(rig.field(4, 4, required=True) == 36 and rig.scalar(4, 'I') == OLD_OFFSET == len(original_infos)
            and len(child_rows(rig, 1)) == len(eye_infos) == 11 and not child_rows(rig, 3)
            and len(native_infos) == 74 and stock_hair.scalar(4, 'I') == 104 and len(child_rows(stock_hair, 2)) == 1
            and stock_face.scalar(4, 'I') == NEW_OFFSET and len(child_rows(stock_face, 2)) == 31
            and stock_dress.child(2) is None,
            'The proved donor or selected native face palette reservations changed')
    source_world, native_world = rig_worlds(base, {}), rig_worlds(destination, {})
    s_head, d_head = source_world['head'][1], native_world['head'][1]
    transfers = {}
    for name, original_id in (('head', 7), ('neck', 5)):
        s_id, s_world = source_world[name]
        d_id, d_world = native_world[name]
        require(s_id == original_id and d_id == JOINT_IDS[s_id], 'The exact named head or neck skin ID changed')
        s_inverse, d_inverse = inverse_bind(original_infos[s_id]), inverse_bind(native_infos[d_id])
        require(max(identity_residual(s_world, s_inverse), identity_residual(d_world, d_inverse)) <= RIG_TOLERANCE,
                'The original base head or neck bind no longer closes')
        transfers[name] = multiply(d_world, s_inverse)
    head = transfers['head']
    neck = transfers['neck']
    require(all(abs(head[i][j] - IDENTITY[i][j]) <= RIG_TOLERANCE for i in range(3) for j in range(3)),
            'The native head transfer must preserve the original face vertex and morph orientations')
    head_move = tuple(row[3] for row in head[:3])
    old_eye, new_eye = rig_worlds(rig, {'head': s_head}), rig_worlds(rig, {'head': d_head})
    to_source = multiply(s_head, inverse_bind(native_infos[JOINT_IDS[7]]))
    matrix_rows = {36: pack('<I', NEW_OFFSET)}
    seen = set()
    for name, (index, old_world) in old_eye.items():
        info = eye_infos[index]
        inverse = inverse_bind(info)
        require(new_eye[name][0] == index and identity_residual(old_world, inverse) <= RIG_TOLERANCE,
                'The original eye inverse bind is not uniquely attached to the donor head')
        seen.add(index)
        adjusted = multiply(inverse, to_source)
        for at, column in zip(memory_columns(info), zip(*adjusted[:3]), strict=True):
            matrix_rows[at] = XYZ.pack(*column)
    require(seen == set(range(11)), 'The eye transform to joint-info mapping is not one-to-one')
    result = write_edits(source, matrix_rows)
    updated = data_root(result, budget)
    actual = child_rows(updated, 2)
    residual = max(identity_residual(world, inverse_bind(actual[index])) for index, world in new_eye.values())
    require(updated.scalar(4, 'I') == NEW_OFFSET and rig_worlds(updated, {'head': d_head}) == new_eye
            and residual <= RIG_TOLERANCE, 'The fitted eye rig failed its rounded native bind readback')
    return result, head_move, neck, residual


def declared_stream(group):
    stride, = [row.scalar(0, 'I') for row in child_rows(group, 1)]
    fields = {}
    for attr in child_rows(group, 0):
        kind = attr.scalar(1, 'I'), attr.scalar(2, 'I')
        require(attr.scalar(0, 'I', -1) == 0 and kind not in fields, 'Unexpected head vertex attribute grouping')
        fields[kind] = (attr.scalar(3, 'I'), attr.scalar(4, 'I'))
    return stride, fields


def bounds_edits(row, box_slot, sphere_slot, points, delta, edits):
    box = row.child(box_slot, required=True)
    require({slot: size for slot, (_, size) in inline_spans(box).items()} == {0: 12, 1: 12}
            and inline_spans(row)[sphere_slot][1] == 16, 'Unexpected exact head bounds envelope')
    low, high = (translated(XYZ.unpack_from(row.reader.data, box.field(i, 12, required=True)), delta) for i in (0, 1))
    at = row.field(sphere_slot, 16, required=True)
    old_sphere = SPHERE.unpack_from(row.reader.data, at)
    centre = translated(old_sphere[:3], delta)
    radius = max(old_sphere[3], max(dist(p, centre) for p in points) + 2e-6)
    edits[box.field(0, 12, required=True)] = XYZ.pack(*(min(lo, min(values)) for lo, values in zip(low, zip(*points), strict=True)))
    edits[box.field(1, 12, required=True)] = XYZ.pack(*(max(hi, max(values)) for hi, values in zip(high, zip(*points), strict=True)))
    edits[at] = SPHERE.pack(*centre, radius)


def vertex_span(table):
    require(table.slots == [4] and table.byte_size == 8, 'The original head stream wrapper changed')
    size, at = vector(table, 0, 1, 1 << 20)
    require(size > 0 and at % 4 == 0, 'Invalid bounded head stream extent')
    return at, size


def sparse_morphs(row, targets, buffer, fitted, neck_fractions, neck, edits, counts, used_spans):
    shapes = child_rows(row, 14)
    require(len(shapes) == len(targets), 'The sparse head morph shapes and streams no longer pair')
    expected = (('face_m4_mesh_shape', 93, 0, 16, 0), ('face_m3_mesh_shape', 73, 5, 15, 0),
                ('face_m2_mesh_shape', 73, 5, 15, 0), ('face_m1_mesh_shape', 474, 13, 17, 23))
    require(not targets or (direct_strings(row).get(0) == 'face_base_mesh_shape' and len(targets) == len(expected)),
            'Unexpected sparse head morph row')
    points = []
    for shape, target, (name, index_count, sentinel_count, stream_count, affected) in zip(shapes, targets, expected):
        index_span, *streams = [vertex_span(wrapper) for wrapper in child_rows(target, 0)]
        used_spans.extend((index_span, *streams))
        at, size = index_span
        indices = [i for (i,) in U32.iter_unpack(buffer[at:at + size])]
        active = {i for i in indices if i != 0xffffffff}
        require(direct_strings(shape).get(2) == name and len(indices) == index_count and len(streams) == stream_count
                and indices.count(0xffffffff) == sentinel_count and len(active) == index_count - sentinel_count
                and max(active) < len(fitted) and len(active & neck_fractions.keys()) == affected,
                'The exact sparse head morph index map changed')
        for start, width in streams:
            require(width == 28 * index_count, 'The original sparse morph does not use 28-byte records')
            for i, index in enumerate(indices):
                if index == 0xffffffff:
                    continue
                at = start + 28 * i
                delta = XYZ.unpack_from(buffer, at)
                require(all(isfinite(x) and abs(x) < .05 for x in delta), 'Unexpected sparse morph position delta')
                if index in neck_fractions:
                    new = XYZ.pack(*blended(delta, direction(neck, delta), neck_fractions[index]))
                    edits[at] = new
                    delta = XYZ.unpack(new)
                    counts['sparse_neck_deltas'] += 1
                points.append(translated(fitted[index], delta))
            counts['sparse_morph_streams'] += 1
    return points


def fit_lod(mesh, buffer, row_count, delta, neck, budget):
    mesh_root, buffer_root = data_root(mesh, budget), data_root(buffer, budget)
    rows, streams = child_rows(mesh_root, 1), child_rows(buffer_root, 1)
    require(len(rows) == len(streams) == row_count, 'The exact head LOD mesh/buffer pairing changed')
    mesh_edits, buffer_edits, whole, used_spans = {}, {}, [], []
    counts = Counter()
    for row, buf in zip(rows, streams, strict=True):
        declarations = [declared_stream(group) for group in child_rows(row, 3)]
        stride, attrs = declarations[0]
        joints, weights = (52, 56) if stride == 64 else (36, 40)
        require(stride in (48, 52, 64) and attrs[1, 0] == (51, 0)
                and attrs[7, 0] == (22, joints) and attrs[8, 0] == (39, weights)
                and all(decl == (28, {(1, 0): (51, 0), (2, 0): (43, 12), (3, 0): (43, 20)}) for decl in declarations[1:]),
                'The head skin or absolute morph stream declarations changed')
        index, = child_rows(buf, 0)
        index_span = vertex_span(index)
        vertex_spans = [vertex_span(wrapper) for wrapper in child_rows(buf, 1)]
        require(len(vertex_spans) == len(declarations), 'The exact absolute head morph stream pairing changed')
        used_spans.extend((index_span, *vertex_spans))
        parts = [(p.scalar(0, 'I'), p.scalar(1, 'I'), read_text_field(p, 3)[2]) for p in child_rows(row, 4)]
        at, size = vertex_spans[0]
        i_at, i_size = index_span
        layouts = [x for width in (2, 4) if (x := stream_layout(
            parts, (memoryview(buffer)[i_at:i_at + i_size], memoryview(buffer)[at:at + size]), 0, width)) is not None]
        require(len(layouts) == 1, 'The exact head index and vertex stream layout is ambiguous')
        (indices, _, layout_stride, _), = layouts
        vertex_count = size // stride
        require(layout_stride == stride and size % stride == 0 and set(indices) == set(range(vertex_count)),
                'The primary head stream no longer covers exactly its indexed vertex population')

        palette = set()
        for entry in child_rows(row, 10):
            old = entry.scalar(0, 'I')
            require(entry.slots == [4, 8] and entry.byte_size == 12 and old not in palette and old in JOINT_IDS,
                    'Unexpected original head slot10 palette row')
            palette.add(old)
            mesh_edits[entry.field(0, 4, required=True)] = pack('<I', JOINT_IDS[old])
        counts['palette_entries'] += len(palette)
        original, fitted = [], []
        neck_fractions = {}
        for start in range(at, at + size, stride):
            p = XYZ.unpack_from(buffer, start)
            weighted = [(joint, weight) for joint, weight in zip(buffer[start + joints:start + joints + 4],
                                                                WEIGHT.unpack_from(buffer, start + weights), strict=True)]
            total = sum(weight for _, weight in weighted)
            require(65534 <= total <= 65536 and all(isfinite(x) and abs(x) < 2 for x in p),
                    'The original head position or unit skin weights changed')
            neck_weight = sum(weight for joint, weight in weighted if joint == 5)
            q = translated(p, delta)
            if neck_weight:
                blend = neck_weight / total
                neck_fractions[len(original)] = blend
                q = blended(q, translated(direction(neck, p), tuple(row[3] for row in neck[:3])), blend)
            original.append(p)
            packed = XYZ.pack(*q)
            fitted.append(XYZ.unpack(packed))
            buffer_edits[start] = packed
            for lane, (joint, weight) in enumerate(weighted):
                if weight:
                    require(joint in JOINT_IDS, 'The original weighted joint left the proved mapping')
                    buffer_edits[start + joints + lane] = bytes([JOINT_IDS[joint]])
                    counts['weighted_lanes'] += 1
                    counts['outside_original_row_palette'] += joint not in palette
        counts['vertices'] += vertex_count
        counts['neck_vertices'] += len(neck_fractions)
        row_points = fitted[:]
        for morph_at, morph_size in vertex_spans[1:]:
            require(not neck_fractions and morph_size == 28 * vertex_count,
                    'The absolute morph has no proved rigid primary counterpart')
            for index, start in enumerate(range(morph_at, morph_at + morph_size, 28)):
                old = XYZ.unpack_from(buffer, start)
                require(all(isfinite(x) for x in old) and 1.3 < old[1] < 1.7,
                        'The original head morph is not the admitted absolute vertex target')
                raw = XYZ.pack(*translated(old, delta))
                new = XYZ.unpack(raw)
                require(max(abs((a - b) - (c - d)) for a, b, c, d in zip(new, fitted[index], old, original[index], strict=True)) < 3e-7,
                        'The retained absolute morph changed its original offset from the base vertex')
                row_points.append(new)
                buffer_edits[start] = raw
            counts['morph_streams'] += 1
        row_points.extend(sparse_morphs(row, child_rows(buf, 2), buffer, fitted, neck_fractions, neck,
                                       buffer_edits, counts, used_spans))
        bounds_edits(row, 1, 9, row_points, delta, mesh_edits)
        whole.extend(row_points)
    ends = sorted((at, at + width) for at, width in used_spans)
    require(all(end <= next_start for (_, end), (next_start, _) in zip(ends, ends[1:])),
            'Exact head index, primary and morph stream spans must be disjoint')
    return write_edits(mesh, mesh_edits), write_edits(buffer, buffer_edits), whole, counts


def prepare():
    """Return eight exact-length fitted head files and source-only proof metadata."""
    budget = _Budget()
    budget.deadline = monotonic() + 20
    donor = {}
    for path, (length, digest) in SOURCE_PINS.items():
        data = bounded_bytes(REPLAY / LAYER / path, length)
        require(len(data) == length and sha256(data).hexdigest() == digest, 'The admitted original Violet head input changed')
        donor[path] = data
    image = INPUT / 'za/romfs.bin'
    stamp = source_stamp(image)
    carrier = {}
    with image.open('rb') as stream:
        archive = Archive(image, stream, budget)
        for path, (owner, length, digest) in NATIVE_PINS.items():
            _, data, error = read_member(archive, owner, fnv(path), length)
            require(not error and len(data) == length and sha256(data).hexdigest() == digest,
                    'The admitted native Driver rig reservation source changed')
            carrier[path] = data
    require(source_stamp(image) == stamp, 'The original Z-A source image changed during the bounded read')

    rig, delta, neck, residual = fit_rig(donor[RIG], donor[SOURCE_BODY], carrier, budget)
    replacement, complete, facts = {RIG: rig}, [], {}
    for suffix, row_count, expected in (('', 17, (3691, 23, 57, 63, 391, 914)), ('_lod1', 12, (3440, 32, 0, 0, 0, 0)),
                                        ('_lod2', 11, (1179, 30, 0, 0, 0, 0))):
        mesh, buffer = (STEM + suffix + extension for extension in ('.trmsh', '.trmbf'))
        out_mesh, out_buffer, positions, counts = fit_lod(donor[mesh], donor[buffer], row_count, delta, neck, budget)
        require(tuple(counts[k] for k in ('vertices', 'neck_vertices', 'morph_streams', 'sparse_morph_streams',
                                          'sparse_neck_deltas', 'outside_original_row_palette')) == expected,
                'The exact head LOD control counts changed')
        replacement.update({mesh: out_mesh, buffer: out_buffer})
        complete.extend(positions)
        facts[suffix.removeprefix('_') or 'lod0'] = {'rows': row_count, **counts}
    model = data_root(donor[HEAD_SOURCE], budget)
    model_edits = {}
    bounds_edits(model, 5, 6, complete, delta, model_edits)
    replacement[HEAD_SOURCE] = write_edits(donor[HEAD_SOURCE], model_edits)
    require(len(replacement) == 8 and all(len(data) == len(donor[path]) for path, data in replacement.items()),
            'The head fit must return exactly eight same-size resource replacements')
    proof = {
        'scope': 'source-proved rest fit of the Violet head on the exact male Driver carrier',
        'face_palette': [OLD_OFFSET, NEW_OFFSET, 11], 'joint_ids': JOINT_IDS, 'eye_inverse_bind_residual': residual,
        'head_translation_xyz': delta, 'lods': facts, 'normal_tangent_bytes_preserved': True,
        'absolute_morph_offsets_preserved': True, 'sparse_neck_morph_deltas_transformed': True,
        'original_skin_weights_preserved': True, 'native_animation_or_render_verified': False,
        'outputs': {path: {'bytes': len(data), 'sha256': sha256(data).hexdigest(), 'original_sha256': SOURCE_PINS[path][1]}
                    for path, data in replacement.items()},
    }
    return replacement, proof


if __name__ == '__main__':
    print(json.dumps(prepare()[1], separators=(',', ':')), flush=True)
