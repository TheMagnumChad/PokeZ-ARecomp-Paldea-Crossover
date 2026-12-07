"""Keep native hair, bare skin and visibility controls for Violet hats and socks."""

import json
from pathlib import Path, PurePosixPath as P
from struct import pack_into
import subprocess
from tempfile import TemporaryDirectory

import SO2_fit as fit
from SO2_names import ae


def rows(raw, budget):
    return ae.child_rows(ae.data_root(raw, budget), 1)


def write_tree(root, files):
    for path, raw in files.items():
        p = root / path
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(raw)


def cap_head_bind(model, donor, rigs, parents, budget):
    skel = model.removesuffix('.trmdl') + '.trskl'
    root = ae.data_root(donor[skel], budget)
    nodes, infos = (ae.child_rows(root, slot) for slot in (1, 2))
    offset = root.scalar(4, 'I')
    old, new = (ae.rig_worlds(root, {'head': rig['head'][1]}) for rig in rigs[:2])
    ae.check(offset == 124 and len(nodes) == len(infos) == 4
             and all(ae.direct_strings(r).get(6) == 'head' and r.scalar(4, 'i', -1) == -1 for r in nodes),
             'Violet cap cloth anchors changed')
    delta = {}
    for k, (i, world) in old.items():
        inverse = ae.inverse_bind(infos[i])
        ae.check(ae.identity_residual(world, inverse) <= ae.RIG_TOLERANCE, 'Invalid Violet cap bind')
        delta[offset + i] = ae.multiply(new[k][1], inverse)
    source, stats = fit.fit(model, donor, rigs, parents, budget, skeleton=delta)
    return source, stats, rigs[1]['head'][0]


def cap_pair(mesh, buf, old_name, new_name, head, budget):
    root = ae.data_root(mesh, budget)
    item, = ae.child_rows(root, 1)
    palette, = [r for r in ae.child_rows(item, 10) if r.scalar(0, 'I') == head]
    fitted = bytearray(mesh)
    at = item.pointer(10, required=True)
    pack_into('<I', fitted, at, 1)
    ae.set_vector(fitted, at, [palette.at])
    old_buffer = old_name + '.trmbf'
    new_buffer = new_name + '.trmbf'
    fit.replace_string(fitted, root.pointer(2, required=True), old_buffer, new_buffer)
    name = ae.direct_strings(item)[0]
    fit.replace_string(fitted, item.pointer(0, required=True), name, name.replace('hdw00_', 'hdw_'))
    spans = []
    ae.read_pairs(mesh, buf, budget, expected=1, stream_ranges=spans,
                  buffer_name=old_buffer.encode(), stream_limit=ae.CAP)
    out = bytearray(buf)
    (_, (start, size)), = spans
    for at in range(start, start + size, ae.STRIDE):
        out[at + ae.JOINTS:at + ae.JOINTS + 4] = bytes((head, 0, 0, 0))
        ae.WEIGHT.pack_into(out, at + ae.WEIGHTS, 65535, 0, 0, 0)
    return bytes(fitted), bytes(out)


def points(mesh, buf, budget, leaf):
    spans = []
    ae.read_pairs(mesh, buf, budget, expected=len(rows(mesh, budget)), stream_ranges=spans,
                  buffer_name=leaf.encode(), stream_limit=ae.CAP)
    return [ae.XYZ.unpack_from(buf, p) for _, (at, size) in spans for p in range(at, at + size, ae.STRIDE)]


def merge_shell(model, fitted, native, stock, entry, budget, out, folder, keep_prefix, expected, adapt):
    stem = model.removesuffix('.trmdl')
    before, after = [], []
    for lod in ae.LODS:
        src, dst = stem + lod, native + lod
        mesh, buf = (fitted[src + e] for e in ('.trmsh', '.trmbf'))
        mesh, buf = adapt(mesh, buf, P(src).name, P(dst).name)
        old_mesh, old_buf = (stock[dst + e] for e in ('.trmsh', '.trmbf'))
        old_rows = rows(old_mesh, budget)
        keep = [i for i, r in enumerate(old_rows) if ae.direct_strings(r)[0].startswith(keep_prefix)]
        ae.check(len(keep) == expected and len(old_rows) == expected + 1, 'Native garment partition changed')
        merged_mesh, merged_buf = (fit.splice(old, 1, [(old, [rows(old, budget)[i] for i in keep]),
                                                        (new, rows(new, budget))], budget)
                                   for old, new in ((old_mesh, mesh), (old_buf, buf)))
        old_name = P(dst + '.trmbf').name
        before.extend(points(old_mesh, old_buf, budget, old_name))
        after.extend(points(merged_mesh, merged_buf, budget, old_name))
        out[f'{folder}/{P(dst).name}.trmsh'] = merged_mesh
        out[f'{folder}/{P(dst).name}.trmbf'] = merged_buf
    old_model = stock[native + '.trmdl']
    edits = {}
    ae.fit_bounds(ae.data_root(old_model, budget), 5, 6, before, after, edits)
    out[entry['model']] = ae.write_edits(old_model, edits)


def shell_material(donor_path, native, stock, budget, out, folder, retain, rename=None):
    material = f'{folder}/{P(native).name}.trmtr'
    old = stock[native + '.trmtr']
    old = fit.art_material(old, native + '.trmtr', material, lambda q: ae.za_members(q, budget), out, budget)
    new = fit.art_material(ae.sv_members([donor_path])[donor_path], donor_path, material, ae.sv_members, out, budget)
    if rename:
        edit = bytearray(new)
        item, = rows(new, budget)
        ae.string_at(edit, item.field(0, required=True), rename)
        new = bytes(edit)
    kept, = [r for r in rows(old, budget) if ae.direct_strings(r)[0] == retain]
    out[material] = fit.splice(old, 1, [(old, [kept]), (new, rows(new, budget))], budget)


def hats(model, donor, native, stock, entry, budget, out, folder):
    rigs, parents = ae.rig_pair(budget)
    fitted, stats, head = cap_head_bind(model, donor, rigs, parents, budget)
    merge_shell(model, fitted, native, stock, entry, budget, out, folder, 'bangs_', 4,
                lambda mesh, buf, src, dst: cap_pair(mesh, buf, src, dst, head, budget))
    shell_material(model.removesuffix('.trmdl') + '_00.trmtr', native, stock, budget, out, folder, 'hairstyle01')
    entry['hidden'] = [f'bangs_{key}_mesh_shape' for key in 'abcd']
    return stats | {'native_cap': True, 'native_bangs_and_aux_skeleton': True}


def gloves(model, donor, native, stock, entry, budget, out, folder):
    rigs, parents = ae.rig_pair(budget)
    fitted, stats = fit.fit(model, donor, rigs, parents, budget)

    def adapt(mesh, buf, src, dst):
        root = ae.data_root(mesh, budget)
        item, = ae.child_rows(root, 1)
        edit = bytearray(mesh)
        name = ae.direct_strings(item)[0]
        source_name = 'glv00_glove_mesh_shape'
        ae.check(name.startswith(source_name), 'Violet glove mesh naming changed')
        ae.string_at(edit, item.field(0, required=True), 'glv_gloves_mesh_shape' + name[len(source_name):])
        fit.replace_string(edit, root.pointer(2, required=True), src + '.trmbf', dst + '.trmbf')
        for part in ae.child_rows(item, 4):
            ae.string_at(edit, part.field(3, required=True), 'gloves')
        return bytes(edit), buf

    merge_shell(model, fitted, native, stock, entry, budget, out, folder, 'glv_barehands_', 1, adapt)
    shell_material(model.removesuffix('.trmdl') + '.trmtr', native, stock, budget, out, folder,
                   'barehands_skin', rename='gloves')
    entry['hidden'] = ['glv_barehands_mesh_shape']
    return stats | {'native_wrist_skin': True}


def align_glasses(model, assets, budget):
    stem = model.removesuffix('.trmdl')
    before, after = [], []
    for lod in ae.LODS:
        mesh, buffer = stem + lod + '.trmsh', stem + lod + '.trmbf'
        old_mesh, old_buffer = assets[mesh], assets[buffer]
        spans = []
        mesh_rows = rows(old_mesh, budget)
        ae.read_pairs(old_mesh, old_buffer, budget, expected=len(mesh_rows), stream_ranges=spans,
                      buffer_name=P(buffer).name.encode(), stream_limit=ae.CAP)
        edits, vertex_edits = {}, {}
        for row, (_, (start, size)) in zip(mesh_rows, spans, strict=True):
            original, new = [], []
            for at in range(start, start + size, ae.STRIDE):
                x, y, z = ae.XYZ.unpack_from(old_buffer, at)
                w = min(max(z / .055, 0.), 1.)
                moved = (x, y - .012 - .012 * w, z + .014 * w)
                vertex_edits[at] = ae.XYZ.pack(*moved)
                if 0 < w < 1:
                    ny, nz = -.012 / .055, 1 + .014 / .055
                    n, t = (ae.HALF_VECTOR.unpack_from(old_buffer, at + k) for k in (ae.NORMAL, ae.TANGENT))
                    vertex_edits[at + ae.NORMAL] = ae.HALF_DIRECTION.pack(*ae.unit((n[0], n[1], (n[2] - ny*n[1])/nz)))
                    vertex_edits[at + ae.TANGENT] = ae.HALF_DIRECTION.pack(*ae.unit((t[0], t[1] + ny*t[2], nz*t[2])))
                original.append((x, y, z))
                new.append(moved)
            ae.fit_bounds(row, 1, 9, original, new, edits)
            before.extend(original)
            after.extend(new)
        assets[mesh] = ae.write_edits(old_mesh, edits)
        assets[buffer] = ae.write_edits(old_buffer, vertex_edits)
    edits = {}
    ae.fit_bounds(ae.data_root(assets[model], budget), 5, 6, before, after, edits)
    assets[model] = ae.write_edits(assets[model], edits)
    return {'native_frame_reseat_mm': {'lower': 24, 'forward': 14, 'rear_temple_lower': 12}}


def socks(model, donor, native, stock, entry, budget, out, folder):
    rigs, parents = ae.rig_pair(budget)
    fitted, stats = fit.fit(model, donor, rigs, parents, budget)
    stem = model.removesuffix('.trmdl')
    source_mode = stem + '.trmmt'
    source_mat = stem + '_00.trmtr'
    source_out = {p: raw for p, raw in fitted.items()}
    donor_material = stem + '.trmtr'
    source_out[donor_material] = fit.art_material(ae.sv_members([source_mat])[source_mat], source_mat,
                                                  donor_material, ae.sv_members, source_out, budget)
    source_out[source_mode] = fit.wardrobe_mode(donor[source_mode], 'ver_01', P(donor_material).name, budget)
    native_material = native + '.trmtr'
    material = f'{folder}/{P(native_material).name}'
    out[material] = fit.art_material(stock[native_material], native_material, material,
                                    lambda q: ae.za_members(q, budget), out, budget)
    garment, = [r for r in rows(out[material], budget) if ae.direct_strings(r)[0] == 'legs']
    cloth, = [a[1] for r in ae.child_rows(garment, 2) if (a := ae.direct_strings(r))[0] == 'BaseColorMap']
    neutral = bytearray(out[material])
    edited = set()
    for p in ae.child_rows(garment, 4):
        key = ae.direct_strings(p)[0]
        if key.startswith('LayerMaskScale') or key in ('SaturationPower', 'BaseColorDarkness'):
            value = 1.0 if key == 'SaturationPower' else 0.0
            if (at := p.field(1, 4)) is not None:
                pack_into('<f', neutral, at, value)
            edited.add(key)
    ae.check({'LayerMaskScale1', 'LayerMaskScale2', 'LayerMaskScale3', 'LayerMaskScale4'} <= edited,
             'Native knee sock shader layer controls changed')
    base, = [p for p in ae.child_rows(garment, 7) if ae.direct_strings(p)[0] == 'BaseColor']
    at = base.field(1, 16, required=True)
    pack_into('<4f', neutral, at, 1., 1., 1., 1.)
    out[material] = bytes(neutral)
    entry['hidden'] = []
    with TemporaryDirectory(prefix='so2-socks-art-', dir=ae.PRIVATE / 'w10') as tmp:
        root = Path(tmp)
        write_tree(root / 'sv', source_out)
        write_tree(root / 'za', out)
        blender = ae.PRIVATE / 'tools/blender-4.5.16-windows-x64/blender.exe'
        script = Path(__file__).with_name('SO2_sock_texture.py')
        args = [str(blender), '-b', '--factory-startup', '--python-exit-code', '1', '--python', str(script), '--',
                str(root), model, entry['model'], f'{folder}/{cloth}']
        res = subprocess.run(args, capture_output=True, text=True, timeout=180)
        ae.check(not res.returncode, 'Sock projection failed: ' + res.stderr[-900:] + res.stdout[-900:])
        out[f'{folder}/{cloth}'] = (root / 'projection.bntx').read_bytes()
        stats['projection'] = json.loads((root / 'masks.json').read_bytes())
    return stats | {'native_legwear_and_barefeet_skin': True}


def shell(category, model, donor, native, entry, budget):
    stock = fit.closure(native + '.trmdl', lambda paths: ae.za_members(paths, budget), budget)
    folder = str(P(entry['model']).parent)
    out = {f'{folder}/{P(p).name}': raw for p, raw in stock.items() if p.endswith(('.trmsh', '.trmbf', '.trskl'))}
    out[entry['model']] = stock[native + '.trmdl']
    roles = ae.strings(ae.child_rows(ae.child_rows(ae.data_root(stock[native + '.trmmt'], budget), 2)[0], 3), 0)
    keep = [r for r in roles if r != {'hats': 'color_hdw_00', 'socks': 'color_lgw_00', 'gloves': 'color_glv_00'}[category]]
    out[entry['model'].removesuffix('.trmdl') + '.trmmt'] = fit.wardrobe_mode(
        stock[native + '.trmmt'], 'normal', P(native).name + '.trmtr', budget, keep=keep)
    builder = {'hats': hats, 'socks': socks, 'gloves': gloves}[category]
    stats = builder(model, donor, native, stock, entry, budget, out, folder)
    return out, stats
