"""Build or run the lead-only AR box icon check with a verified W12 capture seed."""

import argparse
import json
from pathlib import Path
import re
import sys
from tempfile import NamedTemporaryFile

sys.path.insert(0, str(Path(__file__).resolve().parent))
from AR_apply_icons import QA, apply, layer

LABEL = 'ar-ico-01'
INGREDIENT = 'ar_w12_icons'
CAPTURES = [2550, 2840, 3060, 3380, 3640, 3860]
INPUT = '900:A:10,2890:X:10,3190:A:10'
TMP = Path('D:/Games/Paldea/tools/ar-pillow/tmp')


def mount(value, data):
    if value != 'box-icon':
        raise ValueError('unexpected AR mount value')
    from za_w12_for_w17 import mount as mount_w12

    w12 = mount_w12(data)
    result = apply(data)
    print(json.dumps({'w12': w12, 'ar_icons': result}), flush=True)
    return result


def control(seed):
    if not re.fullmatch(r'[a-z0-9-]{1,32}', seed) or seed == LABEL:
        raise ValueError('expected the label of a different private W12 capture run')
    run = QA / seed
    receipt = json.loads((run / 'receipt.json').read_bytes())
    if receipt['exit_code'] != 0 or not all(receipt.get(k) for k in (
            'known_host_and_game_library', 'game_render_series_complete', 'source_romfs_unchanged')):
        raise ValueError('seed run lacked a complete native receipt')
    if not (run / 'save/save_0/main').is_file():
        raise ValueError('seed run has no private main save')
    if (QA / LABEL).exists():
        raise FileExistsError(QA / LABEL)
    return {'label': LABEL, 'stop_frame': 3900, 'capture_frames': CAPTURES, 'input': INPUT,
            'trace_reads': True, 'qa_save_seed': seed, 'render_at_1x': True, INGREDIENT: 'box-icon'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument('--spec', metavar='VERIFIED_W12_CAPTURE_SEED')
    action.add_argument('--run', metavar='VERIFIED_W12_CAPTURE_SEED')
    args = parser.parse_args()
    layer()
    run_control = control(args.spec or args.run)
    if args.spec:
        script = Path(__file__).resolve()
        print(json.dumps({'label': LABEL, 'purpose': 'Show a caught W12 species in the native Boxes UI',
                          'cwd': str(script.parent), 'timeout_seconds': 440,
                          'command': [sys.executable, '-I', '-B', str(script), '--run', args.spec]}, indent=2))
        return 0

    import run_unified_za_qa as qa

    qa.LAYERS[INGREDIENT] = '__main__'
    with NamedTemporaryFile(mode='w', encoding='utf-8', suffix='.json', prefix='AR_', dir=TMP,
                            delete=False) as stream:
        path = Path(stream.name)
        json.dump(run_control, stream)
    try:
        return qa.main(path)
    finally:
        path.unlink(missing_ok=True)


if __name__ == '__main__':
    raise SystemExit(main())
