"""W10C: stage and check the private "Uva Spring Uniform" built on Z-A's own Suspender Pants Set.

  --stage   read the stock Z-A inputs, run the Blender build (W10C_build.py), alias the model and
            material modes into the replay slot, rename the label and seal academy-uniform-05
  --check   verify the sealed stage and the replay control/spec (static, no game)
  --replay  lead only: hidden muted replay through run_unified_za_qa with this stage mounted

Design source: the player's own Violet copy (AE rig-fit stage academy-uniform-01, pinned by receipt).
Base garment: Z-A Suspender Pants Set (neck, upperbody skin, cloth rows, normals, AO, specular, cloth
skeleton all stock) + the stock Z-A Blazer & Shirt necktie row. Nothing here is packaged or committed.
"""

from argparse import ArgumentParser
from importlib import import_module
import json
from pathlib import Path, PurePosixPath
from shutil import copyfile
from struct import pack_into, unpack_from
import subprocess
import sys
from tempfile import TemporaryDirectory

WORK = Path(__file__).resolve().parent
sys.path.insert(0, str(WORK))

import AE_player_fit as ae  # noqa: E402
from violet_scene_dependencies import archive_members, fnv, index_romfs  # noqa: E402
from za_native_trace_packs import trace_rows  # noqa: E402

OUTPUT = ae.PRIVATE / 'w10/academy-uniform-05'
WORKROOT = ae.PRIVATE / 'w10/W10C'
ZA_ROOT = WORKROOT / 'za-root'
SV_STAGE = ae.PRIVATE / 'w10/academy-uniform-01'
SV_RECEIPT_SHA = '75cad0e496711dd708796af419f2c7bdc4f4fd750e0452f68f624f5bd397f2a4'
BLENDER = ae.PRIVATE / 'tools/blender-4.5.16-windows-x64/blender.exe'
LABEL = 'w10c-uva-01'
CONTROL = WORK / 'W10C_native_control.json'
SPEC = WORK / 'W10C_native_spec.json'
KEY = 'w10c_uva_spring_ingredient'
RECEIPT_SHA = '5c39b7ea39bfaf461bdf312e04ca0d20132a4eb2a5dc1ebbade8ce7d56a66000'
BODIES = ('p1', 'p2')
MODES = ('', '_00', '_01')
CELLS = {'BaseColorIndex1': 29, 'BaseColorIndex2': 32, 'BaseColorIndex3': 31}   # trousers/cuffs, collar, shirt
NAME = 'Uva Spring Uniform'


def suspender(body):
    return f'ik_chara/model_pc/{body}_drs0004_00_suspenders/{body}_drs0004_00'


def blazer(body):
    return f'ik_chara/model_pc/{body}_upb0005_00_jacketshirt/{body}_upb0005_00'


def stock_inputs():
    """Every stock Z-A file the build reads; refreshed from the image and compared with the work root."""
    paths = [ae.ZA_MSG + '.dat', ae.ZA_MSG + '.tbl',
             'ik_chara/share/pallete/p0_pallete11_90_alb/p0_pallete11_90_alb.bntx']
    for body in BODIES:
        s, b = suspender(body), blazer(body)
        paths += [s + ext for ext in ('.trmdl', '.trmmt', '.trskl', *(m + '.trmtr' for m in MODES),
                                      *(lod + e for lod in ae.LODS for e in ('.trmsh', '.trmbf')),
                                      '_body_00_alb.bntx', '_body_00_lym.bntx')]
        paths += [b + ext for ext in ('.trmdl', '.trmtr', *(lod + e for lod in ae.LODS for e in ('.trmsh', '.trmbf')))]
    budget = ae._Budget()
    raw = ae.za_members(sorted(set(paths)), budget)
    for path, data in raw.items():
        target = ZA_ROOT / path
        if not target.is_file() or target.read_bytes() != data:
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(data)
    return raw, budget


def texture_closure(raw, budget):
    """Stock textures the Uva materials still bind (normal, AO, specular, rim, tie textures...)."""
    need = set()
    for body in BODIES:
        for stem in (suspender(body), blazer(body)):
            for mode in MODES if stem == suspender(body) else ('',):
                for b in ae.material_links(raw[stem + mode + '.trmtr'], budget)['typed_texture_bindings']:
                    need.add(ae.normpath(str(PurePosixPath(stem).parent / b['literal'])))
    return need


def patch_trmmt(raw, dest, budget):
    """Every colour choice of every mode -> Uva cells (in place); mode material aliases -> dest."""
    out = bytearray(raw)
    modes = ae.child_rows(ae.data_root(raw, budget), 2)
    ae.check(ae.strings(modes, 0) == ['normal', 'tex_00', 'tex_01'], 'Suspender modes changed')
    patched = []
    for mode in modes:
        for prop in ae.child_rows(mode, 3):
            table = prop.child(10)
            if table is None:
                continue
            for material in ae.child_rows(table, 1):
                if ae.direct_strings(material)[0] != 'body':
                    continue
                for target in ae.child_rows(material, 4):
                    name = ae.direct_strings(target)[0]
                    count, start = ae.vector(target, 1, 4)
                    if name in CELLS:
                        for i in range(count):
                            pack_into('<I', out, start + 4 * i, CELLS[name])
                        patched.append((ae.direct_strings(mode)[0], ae.direct_strings(prop)[0], name, count))
    for mode, suffix in zip(modes[1:], MODES[1:], strict=True):
        ae.string_at(out, mode.pointer(1, required=True) + 4, PurePosixPath(dest + suffix + '.trmtr').name)
    result = ae.child_rows(ae.data_root(bytes(out), budget), 2)
    ae.check([ae.references(m, 1) for m in result]
             == [[], *[[PurePosixPath(dest + s + '.trmtr').name] for s in MODES[1:]]], 'Mode aliases failed readback')
    ae.check(len(patched) >= 4, 'Suspender colour tables changed')
    return bytes(out), patched


def model_alias(raw, dest, budget):
    """Stock Suspender model under the replay-slot names, including its cloth skeleton (ModelSkeleton table)."""
    out = bytearray(ae.native_model(raw, dest, False, budget))
    skel = ae.data_root(bytes(out), budget).child(2, required=True)
    ae.string_at(out, skel.field(0, required=True), PurePosixPath(dest + '.trskl').name)
    root = ae.data_root(bytes(out), budget)
    ae.check(ae.direct_strings(root.child(2, required=True))[0] == PurePosixPath(dest + '.trskl').name
             and ae.references(root, 3) == [PurePosixPath(dest + '.trmtr').name], 'Model alias failed readback')
    return bytes(out)


def build():
    raw, budget = stock_inputs()
    sv_receipt = (SV_STAGE / 'receipt.json').read_bytes()
    ae.check(ae.digest(sv_receipt) == SV_RECEIPT_SHA, 'Violet design source (academy-uniform-01) changed')
    ae.verify(SV_STAGE, json.loads(sv_receipt))
    tex = texture_closure(raw, budget)
    raw.update(ae.za_members(sorted(tex - raw.keys()), budget))
    for path in tex:
        target = ZA_ROOT / path
        if not target.is_file() or target.read_bytes() != raw[path]:
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(raw[path])
    with TemporaryDirectory(prefix='W10C_build_', dir=WORKROOT) as temp:
        res = subprocess.run([str(BLENDER), '-b', '--factory-startup', '--python', str(WORK / 'W10C_build.py'), '--',
                              str(ZA_ROOT), str(SV_STAGE / 'academy-additive' / 'romfs'), temp],
                             capture_output=True, text=True, timeout=1800)
        report_path = Path(temp) / 'build_report.json'
        ae.check(res.returncode == 0 and report_path.is_file(), 'Blender build failed:\n' + res.stdout[-3000:] + res.stderr[-2000:])
        report = json.loads(report_path.read_text(encoding='utf-8'))
        built = {p.relative_to(Path(temp) / 'romfs').as_posix(): p.read_bytes()
                 for p in (Path(temp) / 'romfs').rglob('*') if p.is_file()}
        previews = {p.name: p.read_bytes() for p in Path(temp).glob('*.png')}
    out = dict(built)
    for body in BODIES:
        src, dest = suspender(body), ae.stock_stem(body)
        out[dest + '.trmdl'] = model_alias(raw[src + '.trmdl'], dest, budget)
        out[dest + '.trskl'] = raw[src + '.trskl']
        out[dest + '.trmmt'], report[body]['trmmt_patched'] = patch_trmmt(raw[src + '.trmmt'], dest, budget)
        for lod in ae.LODS:
            name = PurePosixPath(dest + lod + '.trmbf').name
            pairs = ae.read_pairs(out[dest + lod + '.trmsh'], out[dest + lod + '.trmbf'], budget, expected=2,
                                  buffer_name=name.encode('ascii'), stream_limit=ae.CAP)
            ae.check(len(pairs) == 2, f'Mesh/buffer readback failed for {dest}{lod}')
        for mode in MODES:
            links = ae.material_links(out[dest + mode + '.trmtr'], budget)
            ae.check(not links['remaining_binding_refusals'] and set(links['material_names'])
                     == {'upperbody_skin', 'body', 'necktie'}, f'Material readback failed for {dest}{mode}')
            for b in links['typed_texture_bindings']:
                path = ae.normpath(str(PurePosixPath(dest).parent / b['literal']))
                ae.check(path in out or path in raw, f'Unresolved texture {path}')
    out.update(ae.english_messages(raw, {ae.STOCK_LABEL: NAME}, rename=True))
    # added private paths must not shadow any stock member
    added = {p for p in out if '_uva_' in p or p.endswith('.trskl')}
    owners = archive_members(ae.ZA_IMAGE, ae.ZA_IMAGE.stat().st_size, {fnv(p) for p in added}, budget)
    loose = {row['path'].casefold() for row in index_romfs(ae.ZA_IMAGE)}
    ae.check(not any(owners.values()) and not {p.casefold() for p in added} & loose, 'A private Uva path shadows a stock file')
    receipt = {
        'scope': 'Private Z-A 2.0.2 Uva Spring Uniform on the stock Suspender Pants Set (replay slot: Belted Romper Set)',
        'name': NAME, 'native_test_run': False, 'replay_slot': 'Belted Romper Set (dressup_item_group_208)',
        'z_a_base': 'Suspender Pants Set (drs0004) + Blazer & Shirt necktie row (upb0005)',
        'violet_design_source': {'stage': 'academy-uniform-01', 'receipt_sha256': SV_RECEIPT_SHA,
                                 'garment': 'p1/p2_drs7000_00 Uva (ver_01) Spring Uniform'},
        'stock_inputs': {p: ae.digest(r) for p, r in sorted(raw.items())},
        'build': report, 'added_private_paths': sorted(added),
        'layers': {ae.QA_LAYER: {p: {'size': len(r), 'sha256': ae.digest(r)} for p, r in sorted(out.items())}},
    }
    return out, receipt, previews


def stage():
    files, receipt, previews = build()
    payload = (json.dumps(receipt, indent=2, sort_keys=True, allow_nan=False) + '\n').encode('utf-8')
    ae.check(OUTPUT.resolve() == OUTPUT, 'Redirected private staging root')
    if OUTPUT.exists():
        ae.check((OUTPUT / 'receipt.json').read_bytes() == payload, 'Existing academy-uniform-05 stage differs')
        ae.verify(OUTPUT, receipt)
    else:
        ae.check(sum(map(len, files.values())) < 32 << 20, 'Stage exceeds byte budget')
        with TemporaryDirectory(prefix='W10C_', dir=OUTPUT.parent) as temp:
            root = Path(temp) / OUTPUT.name
            for path, raw in files.items():
                ae.check_path(path)
                target = root / ae.QA_LAYER / 'romfs' / path
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(raw)
            (root / 'receipt.json').write_bytes(payload)
            ae.verify(root, receipt)
            root.rename(OUTPUT)
    preview_dir = WORKROOT / 'stage-previews'
    preview_dir.mkdir(exist_ok=True)
    for name, raw in previews.items():
        (preview_dir / name).write_bytes(raw)
    return ae.digest(payload), len(files), sum(map(len, files.values()))


def prepared():
    raw = (OUTPUT / 'receipt.json').read_bytes()
    ae.check(RECEIPT_SHA is not None and ae.digest(raw) == RECEIPT_SHA, 'Unexpected academy-uniform-05 receipt')
    receipt = json.loads(raw)
    ae.verify(OUTPUT, receipt)
    return receipt['layers'][ae.QA_LAYER]


def mount(name, data):
    ae.check(name == ae.QA_LAYER and data.resolve() == data == ae.PRIVATE / 'unified-za-qa' / LABEL / 'data',
             'W10C mount must use its fresh private QA directory')
    mods = data / 'mods'
    ae.check(not mods.exists(), 'Unexpected mod peer in the W10C replay')
    for path, metadata in prepared().items():
        target = mods / 'W10C-uva-spring' / 'romfs' / path
        target.parent.mkdir(parents=True, exist_ok=True)
        copyfile(OUTPUT / name / 'romfs' / path, target)
        ae.check(ae.digest(target.read_bytes()) == metadata['sha256'], f'W10C mount readback failed for {path}')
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
             'W10C replay route or frame limits changed')
    ae.check(set(spec) == {'label', 'purpose', 'cwd', 'timeout_seconds', 'command'}
             and spec['label'] == 'paldea-unified-za-' + LABEL and Path(spec['cwd']) == WORK
             and spec['command'][1:] == ['-B', str(Path(__file__).resolve()), '--replay']
             and Path(spec['command'][0]).is_file(), 'W10C native spec points to the wrong runner')
    return captures, stop


def native_readback():
    trace = ae.PRIVATE / 'unified-za-qa' / LABEL / 'romfs-reads.log'
    with trace.open('rb') as stream:
        paths = {path.decode('utf-8') for path, _, width, _ in trace_rows(stream) if width}
    seen = {}
    for body in BODIES:
        stem = ae.stock_stem(body)
        core = {stem + ext for ext in ('.trmdl', '.trmmt', '.trmsh', '.trmbf', '.trmtr', '.trskl')}
        seen[body] = {'core': sorted(core & paths), 'uva_textures': sorted(p for p in paths if p.startswith(stem + '_uva'))}
    ok = any(len(v['core']) == 6 and len(v['uva_textures']) == 3 for v in seen.values())
    print(json.dumps({'candidate_reads': seen, 'candidate_fully_read': ok, 'capture_review_required': True}), flush=True)
    return ok


def main():
    parser = ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument('--stage', action='store_true')
    action.add_argument('--check', action='store_true')
    action.add_argument('--replay', action='store_true')
    args = parser.parse_args()
    if args.stage:
        sha, count, size = stage()
        print(json.dumps({'receipt_sha256': sha, 'files': count, 'bytes': size}))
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
