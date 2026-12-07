"""Mount the sealed Uva Spring skin fix for the project lead's native replay."""

from argparse import ArgumentParser
import json
from pathlib import Path
from shutil import copyfile
import sys

WORK = Path(__file__).resolve().parent
sys.path.insert(0, str(WORK))

from AE_player_fit import PRIVATE, QA_LAYER, check, digest, stock_stem, verify
from AX_uniform_skin import OUTPUT
from za_native_trace_packs import trace_rows


LABEL = 'w10-ax-neck-02'
CONTROL = WORK / 'AX_neck_control.json'
KEY = 'ax_uniform_skin_ingredient'
RECEIPT_SHA = '68b091e67bd34edcfb71023ba5a475a28904eb59ab1b5c461fa1bd4f0c5c7127'


def prepared():
    raw = (OUTPUT / 'receipt.json').read_bytes()
    check(digest(raw) == RECEIPT_SHA, 'Unexpected AX staging receipt')
    receipt = json.loads(raw)
    check(receipt['native_test_run'] is False and len(receipt['ax_skin_fit']['academy-additive']) == 8,
          'Expected the sealed eight-variant AX stage')
    verify(OUTPUT, receipt)
    return receipt['layers'][QA_LAYER]


def mount(name, data):
    check(name == QA_LAYER and data.resolve() == data == PRIVATE / 'unified-za-qa' / LABEL / 'data',
          'AX control must mount only in its fresh native QA directory')
    mods = data / 'mods'
    check(not mods.exists(), 'Unexpected mod peer in the AX replay')
    layer = mods / 'ax-uva-spring' / 'romfs'
    for path, record in prepared().items():
        target = layer / path
        target.parent.mkdir(parents=True, exist_ok=True)
        copyfile(OUTPUT / QA_LAYER / 'romfs' / path, target)
        check(digest(target.read_bytes()) == record['sha256'], f'AX mount readback failed for {path}')
    return {'receipt_sha256': RECEIPT_SHA, 'layer': name}


def check_native_reads():
    trace = PRIVATE / 'unified-za-qa' / LABEL / 'romfs-reads.log'
    with trace.open('rb') as stream:
        paths = {path.decode('utf-8') for path, _, width, _ in trace_rows(stream) if width}
    bodies = {}
    for body in ('p1', 'p2'):
        stem = stock_stem(body)
        if stem + '.trmdl' in paths:
            bodies[body] = sorted({stem + ext for ext in ('.trmmt', '.trmsh', '.trmbf')} - paths)
            if not ({stem + '.trmtr', stem + '_00.trmtr'} & paths):
                bodies[body].append('material table')
    uva = any(path.startswith('ik_chara/share/ae_academy/')
              and path.endswith('/cm_drs0000_00_bottoms00_00_00_alb.bntx') for path in paths)
    print(json.dumps({'outfit_reads_missing_by_variant': bodies, 'uva_bottoms_albedo_read': uva,
                      'capture_review_required': True}), flush=True)
    return bool(bodies and uva and not any(bodies.values()))


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true', help='Verify the sealed stage and replay inputs')
    args = parser.parse_args()
    control = json.loads(CONTROL.read_text(encoding='utf-8'))
    spec = json.loads((WORK / 'AX_native_spec.json').read_text(encoding='utf-8'))
    baseline = json.loads((WORK / 'unified-za-supplied-wardrobe-open-01.json').read_text(encoding='utf-8'))
    captures, stop = control['capture_frames'], control['stop_frame']
    check(control['label'] == LABEL and control[KEY] == QA_LAYER and control['trace_reads'] is True
          and control['supplied_save_seed'] == baseline['supplied_save_seed']
          and control['input'].startswith(baseline['input'] + ',3600:Y:10,')
          and captures[:len(baseline['capture_frames'])] == baseline['capture_frames']
          and len(captures) <= 18 and sorted(set(captures)) == captures
          and min(captures) > 0 and max(captures) < stop - 1 and 30 <= stop <= 17200,
          'AX replay route or frame limits changed')
    check(set(spec) == {'label', 'purpose', 'cwd', 'timeout_seconds', 'command'}
          and spec['label'] == 'paldea-unified-za-' + LABEL
          and Path(spec['cwd']) == WORK and spec['command'][1] == '-B'
          and Path(spec['command'][2]) == Path(__file__).resolve() and Path(spec['command'][0]).is_file(),
          'AX native spec paths or label failed readback')
    files = prepared()
    if args.check:
        print(json.dumps({'label': LABEL, 'verified_control_files': len(files), 'captures': len(captures),
                          'stop_frame': stop, 'receipt_sha256': RECEIPT_SHA}))
        return 0

    from run_unified_za_qa import LAYERS, main as run

    LAYERS[KEY] = Path(__file__).stem
    result = run(CONTROL)
    return result or (0 if check_native_reads() else 1)


if __name__ == '__main__':
    raise SystemExit(main())
