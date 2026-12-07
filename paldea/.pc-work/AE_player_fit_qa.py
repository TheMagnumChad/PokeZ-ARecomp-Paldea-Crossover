"""Mount the sealed AE control when the project lead runs the native replay."""

from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from shutil import copyfile
import sys

WORK = Path(__file__).resolve().parent
sys.path.insert(0, str(WORK))

from AE_player_fit import OUTPUT, PRIVATE, QA_LAYER, check, stock_stem, verify
from za_native_trace_packs import trace_rows


LABEL = 'w10-ae-spring-fit-01'
CONTROL = WORK / 'AE_spring_control.json'
LAYER_KEY = 'ae_player_fit_ingredient'
RECEIPT_SHA = '75cad0e496711dd708796af419f2c7bdc4f4fd750e0452f68f624f5bd397f2a4'


def prepared():
    raw = (OUTPUT / 'receipt.json').read_bytes()
    check(sha256(raw).hexdigest() == RECEIPT_SHA, 'Unexpected W10 staging receipt')
    result = json.loads(raw)
    check(result['native_test_run'] is False, 'Expected the static W10 stage')
    verify(OUTPUT, result)
    return result['layers'][QA_LAYER]


def mount(name, data):
    check(name == QA_LAYER and data.resolve() == PRIVATE / 'unified-za-qa' / LABEL / 'data'
          and data.resolve() == data, 'W10 control must mount only in its fresh native QA directory')
    mods = data / 'mods'
    check(not mods.exists(), 'Unexpected mod peer in the AE controlled replay')
    layer = mods / 'ae-uva-spring' / 'romfs'
    for path, record in prepared().items():
        target = layer / path
        target.parent.mkdir(parents=True, exist_ok=True)
        copyfile(OUTPUT / QA_LAYER / 'romfs' / path, target)
        check(sha256(target.read_bytes()).hexdigest() == record['sha256'], f'AE mount readback failed: {path}')
    return {'receipt_sha256': RECEIPT_SHA, 'layer': QA_LAYER}


def check_native_reads():
    trace = PRIVATE / 'unified-za-qa' / LABEL / 'romfs-reads.log'
    with trace.open('rb') as stream:
        read = {path.decode('utf-8') for path, _, width, _ in trace_rows(stream) if width}
    bodies = {}
    for body in ('p1', 'p2'):
        stem = stock_stem(body)
        required = {stem + ext for ext in ('.trmdl', '.trmmt', '.trmsh', '.trmbf')}
        if stem + '.trmdl' in read:
            bodies[body] = {'missing_roles': sorted(required - read),
                            'material_read': bool({stem + '.trmtr', stem + '_00.trmtr'} & read)}
    lower = sorted(path for path in read if path.startswith('ik_chara/share/ae_academy/')
                   and path.endswith('/cm_drs0000_00_bottoms00_00_00_alb.bntx'))
    print(json.dumps({'bodies': bodies, 'uva_bottoms_albedo': lower, 'render_review_required': True}), flush=True)
    return bool(bodies and lower and all(not result['missing_roles'] and result['material_read']
                                        for result in bodies.values()))


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true', help='Verify the staged files and replay inputs without a game')
    args = parser.parse_args()
    control = json.loads(CONTROL.read_text(encoding='utf-8'))
    baseline = json.loads((WORK / 'unified-za-supplied-wardrobe-open-01.json').read_text(encoding='utf-8'))
    check(control['label'] == LABEL and control[LAYER_KEY] == QA_LAYER and control['trace_reads'] is True
          and control['supplied_save_seed'] == baseline['supplied_save_seed']
          and control['input'].startswith(baseline['input'] + ',')
          and control['capture_frames'][:len(baseline['capture_frames'])] == baseline['capture_frames']
          and max(control['capture_frames']) < control['stop_frame'], 'W10 replay diverges from the retained wardrobe route')
    files = prepared()
    if args.check:
        print(json.dumps({'label': LABEL, 'verified_files': len(files), 'receipt_sha256': RECEIPT_SHA}))
        return 0
    from run_unified_za_qa import LAYERS, main as run

    LAYERS[LAYER_KEY] = Path(__file__).stem
    result = run(CONTROL)
    return result or (0 if check_native_reads() else 1)


if __name__ == '__main__':
    raise SystemExit(main())
