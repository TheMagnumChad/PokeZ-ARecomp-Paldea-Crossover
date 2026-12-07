"""Stage and check a private native Z-A outfit color trial for the project lead."""

from argparse import ArgumentParser
from importlib import import_module
import json
from os.path import normpath
from pathlib import Path, PurePosixPath
from shutil import copyfile
from struct import pack, unpack_from
import sys
from tempfile import TemporaryDirectory

WORK = Path(__file__).resolve().parent
sys.path.insert(0, str(WORK))

import AE_player_fit as ae
from AX_uniform_skin import donor_stem
from za_native_trace_packs import trace_rows


OUTPUT = ae.PRIVATE / 'w10/academy-uniform-03'
LABEL = 'w10-ax3-look-01'
CONTROL = WORK / 'AX3_native_control.json'
SPEC = WORK / 'AX3_native_spec.json'
KEY = 'ax3_native_look_ingredient'
RECEIPT_SHA = '13e673053f4e6d6df47dd05e1dc721543d16657a3a2715a794828748c6d363f0'
BODIES = ('p1', 'p2')
MATERIALS = ('', '_00', '_01')
PALETTE = 'ik_chara/share/pallete/p0_pallete11_90_alb/p0_pallete11_90_alb.bntx'


def native_palette(raw, destination, budget):
    modes = ae.child_rows(ae.data_root(raw, budget), 2)
    ae.check(ae.strings(modes, 0) == ['normal', 'tex_00', 'tex_01'], 'Suspender modes changed')
    out = bytearray(raw)
    normal = modes[0]
    props = {ae.direct_strings(row)[0]: row for row in ae.child_rows(normal, 3)}
    for name, index, expected, replacement in (
        ('color_drs_rep', 'BaseColorIndex1', (18, 23, 9), (8, 23, 9)),
        ('color_drs_con', 'BaseColorIndex3', (22, 20, 1, 9, 23, 11, 2, 3, 21), None),
    ):
        material, = ae.child_rows(props[name].child(10, required=True), 1)
        target, = ae.child_rows(material, 4)
        ae.check(ae.direct_strings(material)[0] == 'body' and ae.direct_strings(target)[0] == index,
                 'Suspender cloth palette target changed')
        count, start = ae.vector(target, 1, 4)
        shape = f'<{count}I'
        ae.check(unpack_from(shape, raw, start) == expected, 'Suspender cloth palette changed')
        if replacement:
            vector = ae.align(out, 4)
            out.extend(pack('<I', count) + pack(shape, *replacement))
            ae.relative(out, target.field(1, required=True), vector)
            ae.check(unpack_from(shape, out, vector + 4) == replacement, 'Plum palette failed readback')

    for mode, suffix in zip(modes[1:], MATERIALS[1:], strict=True):
        ae.string_at(out, mode.pointer(1, required=True) + 4,
                     PurePosixPath(destination + suffix + '.trmtr').name)
    result = ae.child_rows(ae.data_root(out, budget), 2)
    ae.check([ae.references(mode, 1) for mode in result]
             == [[], *[[PurePosixPath(destination + suffix + '.trmtr').name] for suffix in MATERIALS[1:]]],
             'Suspender material mode aliases failed readback')
    color = ae.child_rows(result[0], 3)[0]
    material, = ae.child_rows(color.child(10, required=True), 1)
    target, = ae.child_rows(material, 4)
    count, start = ae.vector(target, 1, 4)
    ae.check(ae.direct_strings(color)[0] == 'color_drs_rep' and count == 3
             and unpack_from('<3I', out, start) == (8, 23, 9), 'Plum palette did not survive reparse')
    ae.check([ae.strings(ae.child_rows(mode, 2), 0) for mode in result]
             == [ae.strings(ae.child_rows(mode, 2), 0) for mode in modes], 'Stock mesh selection changed')
    for before, after in zip(modes, result, strict=True):
        props_before = ae.child_rows(before, 3)
        props_after = ae.child_rows(after, 3)
        ae.check([(ae.direct_strings(row), row.at) for row in props_before]
                 == [(ae.direct_strings(row), row.at) for row in props_after], 'Stock properties moved')
    return bytes(out)


def bind_stock_textures(raw, source, destination, budget):
    table = ae.material_links(raw, budget)
    ae.check(not table['remaining_binding_refusals'], 'Suspender material bindings are unresolved')
    rows = ae.child_rows(ae.data_root(raw, budget), 1)
    out = bytearray(raw)
    expected = []
    textures = set()
    for binding in table['typed_texture_bindings']:
        literal = binding['literal']
        original = normpath(str(source.parent / literal)).replace('\\', '/')
        if '/' not in literal:
            ae.check(binding['material'] == 'body', 'Unexpected local skin texture')
            literal = f'../{source.parent.name}/{literal}'
            row = ae.child_rows(rows[binding['material_ordinal']], 2)[binding['binding_ordinal']]
            ae.string_at(out, row.field(binding['slot'], required=True), literal)
        ae.check(normpath(str(destination.parent / literal)).replace('\\', '/') == original,
                 'Material alias must still read the exact stock texture')
        expected.append(binding | {'literal': literal})
        textures.add(original)
    actual = ae.material_links(bytes(out), budget)
    ordinal = lambda entry: (entry['material_ordinal'], entry['binding_ordinal'], entry['slot'])
    ae.check(sorted(actual['typed_texture_bindings'], key=ordinal) == sorted(expected, key=ordinal)
             and not actual['remaining_binding_refusals'],
             'Suspender material alias did not round-trip')
    return bytes(out), textures


def build():
    budget = ae._Budget()
    suffixes = ['.trmdl', '.trmmt', *(mode + '.trmtr' for mode in MATERIALS),
                *(lod + ext for lod in ae.LODS for ext in ('.trmsh', '.trmbf'))]
    assets = ae.za_members([donor_stem(body, 'neck') + suffix for body in BODIES for suffix in suffixes]
                           + [ae.ZA_MSG + '.dat', ae.ZA_MSG + '.tbl'], budget)
    source_names = ae.Msg(assets[ae.ZA_MSG + '.dat'], assets[ae.ZA_MSG + '.tbl'])
    ae.check(source_names.text(ae.STOCK_LABEL) == 'Belted Romper Set', 'Known wardrobe slot changed')
    out = ae.english_messages(assets, {ae.STOCK_LABEL: 'Slate & Plum Set'}, rename=True)
    textures = set()
    for body in BODIES:
        source, dest = donor_stem(body, 'neck'), ae.stock_stem(body)
        out[dest + '.trmdl'] = ae.native_model(assets[source + '.trmdl'], dest, False, budget)
        out[dest + '.trmmt'] = native_palette(assets[source + '.trmmt'], dest, budget)
        for lod in ae.LODS:
            src, dst = source + lod, dest + lod
            mesh = assets[src + '.trmsh']
            root = ae.data_root(mesh, budget)
            names = ae.strings(ae.child_rows(root, 1), 0)
            ae.check(set(names) == {part + lod for part in
                                    ('drs_body_mesh_shape', 'drs_upperbodyskin_mesh_shape')},
                     'Suspenders cloth or stock skin row missing')
            buffer = PurePosixPath(dst + '.trmbf').name
            alias = bytearray(mesh)
            ae.string_at(alias, root.field(2, required=True), buffer)
            out[dst + '.trmsh'] = bytes(alias)
            out[dst + '.trmbf'] = assets[src + '.trmbf']
            ae.check(len(ae.read_pairs(out[dst + '.trmsh'], out[dst + '.trmbf'], budget,
                                       expected=2, buffer_name=buffer.encode('ascii'), stream_limit=ae.CAP)) == 2,
                     'Suspender mesh/buffer alias failed readback')
        for mode in MATERIALS:
            suffix = mode + '.trmtr'
            out[dest + suffix], refs = bind_stock_textures(
                assets[source + suffix], PurePosixPath(source), PurePosixPath(dest), budget)
            textures.update(refs)
    ae.check(PALETTE in textures, 'Stock garment palette missing')
    assets.update(ae.za_members(sorted(textures), budget))
    receipt = ae.manifest({ae.QA_LAYER: out}, {}, [], {path: ae.digest(raw) for path, raw in assets.items()})
    for key in ('input_catalogues', 'rigs', 'uniforms', 'sku_shop_unlock'):
        del receipt[key]
    receipt.update(scope='Static Z-A 2.0.2 Slate & Plum preview on the stock Suspender Pants Set',
                   stock_comparison_group='Suspender Pants Set',
                   replay_slot='Belted Romper Set', native_palette={'pants': 8, 'shirt': 22},
                   sv_assets_used=False, geometry_overrides='Stock buffer bytes under private preview aliases')
    return out, receipt


def stage():
    files, receipt = build()
    payload = (json.dumps(receipt, indent=2, sort_keys=True, allow_nan=False) + '\n').encode('utf-8')
    ae.check(OUTPUT.resolve() == OUTPUT, 'Redirected private staging root')
    if OUTPUT.exists():
        ae.check((OUTPUT / 'receipt.json').read_bytes() == payload, 'Existing AX3 stage differs')
        ae.verify(OUTPUT, receipt)
    else:
        ae.check(sum(map(len, files.values())) < 8 << 20, 'AX3 private stage exceeds byte budget')
        with TemporaryDirectory(prefix='AX3_', dir=OUTPUT.parent) as temp:
            root = Path(temp) / OUTPUT.name
            for path, raw in files.items():
                ae.check_path(path)
                target = root / ae.QA_LAYER / 'romfs' / path
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(raw)
            (root / 'receipt.json').write_bytes(payload)
            ae.verify(root, receipt)
            root.rename(OUTPUT)
    return ae.digest(payload)


def prepared():
    raw = (OUTPUT / 'receipt.json').read_bytes()
    ae.check(ae.digest(raw) == RECEIPT_SHA, 'Unexpected AX3 staging receipt')
    receipt = json.loads(raw)
    ae.verify(OUTPUT, receipt)
    return receipt['layers'][ae.QA_LAYER]


def mount(name, data):
    ae.check(name == ae.QA_LAYER and data.resolve() == data == ae.PRIVATE / 'unified-za-qa' / LABEL / 'data',
             'AX3 mount must use its fresh private QA directory')
    mods = data / 'mods'
    ae.check(not mods.exists(), 'Unexpected mod peer in the AX3 replay')
    for path, metadata in prepared().items():
        target = mods / 'AX3-native-look' / 'romfs' / path
        target.parent.mkdir(parents=True, exist_ok=True)
        copyfile(OUTPUT / name / 'romfs' / path, target)
        ae.check(ae.digest(target.read_bytes()) == metadata['sha256'], f'AX3 mount readback failed for {path}')
    return {'receipt_sha256': RECEIPT_SHA, 'layer': name}


def check_run():
    control = json.loads(CONTROL.read_text(encoding='utf-8'))
    spec = json.loads(SPEC.read_text(encoding='utf-8'))
    route = json.loads((WORK / 'AX_neck_control.json').read_text(encoding='utf-8'))
    captures, stop = control['capture_frames'], control['stop_frame']
    ae.check(control['label'] == LABEL and control[KEY] == ae.QA_LAYER and control['trace_reads'] is True
             and control['supplied_save_seed'] == route['supplied_save_seed']
             and control['input'].startswith(route['input'].split(',4350:', 1)[0] + ',')
             and len(captures) <= 18 and sorted(set(captures)) == captures
             and 0 < min(captures) <= max(captures) < stop - 1 and 30 <= stop <= 17200,
             'AX3 replay route or frame limits changed')
    ae.check(set(spec) == {'label', 'purpose', 'cwd', 'timeout_seconds', 'command'}
             and spec['label'] == 'paldea-unified-za-' + LABEL and Path(spec['cwd']) == WORK
             and spec['command'][1:] == ['-B', str(Path(__file__).resolve()), '--replay']
             and Path(spec['command'][0]).is_file(), 'AX3 native spec points to the wrong runner')
    return captures, stop


def native_readback():
    trace = ae.PRIVATE / 'unified-za-qa' / LABEL / 'romfs-reads.log'
    with trace.open('rb') as stream:
        paths = {path.decode('utf-8') for path, _, width, _ in trace_rows(stream) if width}
    seen = []
    for body in BODIES:
        stem = ae.stock_stem(body)
        core = {stem + ext for ext in ('.trmdl', '.trmmt', '.trmsh', '.trmbf', '.trmtr')}
        if core <= paths and donor_stem(body, 'neck') + '_body_00_alb.bntx' in paths:
            seen.append(body)
    print(json.dumps({'candidate_body_reads': seen, 'stock_comparison_model_read': any(
        donor_stem(body, 'neck') + '.trmdl' in paths for body in BODIES), 'capture_review_required': True}),
        flush=True)
    return bool(seen)


def main():
    parser = ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument('--stage', action='store_true')
    action.add_argument('--check', action='store_true')
    action.add_argument('--replay', action='store_true')
    args = parser.parse_args()
    if args.stage:
        print(json.dumps({'receipt_sha256': stage()}))
        return 0
    captures, stop = check_run()
    files = prepared()
    if args.check:
        print(json.dumps({'label': LABEL, 'verified_files': len(files), 'captures': len(captures),
                          'stop_frame': stop, 'receipt_sha256': RECEIPT_SHA}))
        return 0
    runner = import_module('run_unified_za_qa')
    runner.LAYERS[KEY] = Path(__file__).stem
    return runner.main(CONTROL) or (0 if native_readback() else 1)


if __name__ == '__main__':
    raise SystemExit(main())
