"""Lead-only Lacey quiz-to-battle replay and static private mount check."""
import argparse
import json
from pathlib import Path
import sys
import tempfile
from unittest.mock import patch

import SL_run as sl
from SZ_trials import BLUEBERRY, QUIZ, TRIALS

ROOT = sl.sl.PRIVATE / 'chatgpt/SZ'
AREA = 'p1_dlc2'
LABEL = 'sz-lc1'
SLOT = 'paldea-unified-za-' + LABEL


def case():
    root = ROOT / BLUEBERRY
    rows = json.loads((root / 'manifest.json').read_bytes())['entries']
    actor, = [row for row in rows if row['name'] == 'Lacey']
    return root, actor, AREA


def control():
    from W6C_run import BOOT, fight

    inputs = [BOOT, '9160:STICK_LEFT:6', '9190:A:10']
    for i, (_, _, correct) in enumerate(QUIZ):
        at = 9590 + 290 * i
        inputs.extend(f'{at + 45 * j}:DOWN:10' for j in range(correct))
        inputs.append(f'{at + 170}:A:10')
    inputs += ['11550:A:10', '11730:A:10', *fight(12100, 15700),
               *(f'{t}:A:10' for t in range(15730, 16200, 90)), '16300:X:10', '16500:R:10', '16700:A:10']
    return dict(label=LABEL, stop_frame=17200, input=','.join(inputs), trace_reads=True,
                capture_frames=[4220, 9060, 9510, 9710, 9980, 10240, 10540, 10820, 11140,
                                11520, 11840, 12260, 13000, 13850, 14900, 15950, 16750, 17000],
                supplied_save_seed=sl.SEED, sz_ingredient={'label': LABEL})


def mount(value, data):
    if value != {'label': LABEL}:
        raise ValueError('Unexpected SZ control')
    return sl.mount(value, data, encounter=case(), trial_root=ROOT / TRIALS)


def verify():
    from PG_progression import saved_state

    _, lacey, _ = case()
    layout, authenticate = sl.save_codec()
    out = sl.QA / LABEL
    raw = (out / sl.SAVE).read_bytes()
    if authenticate(raw[:-32]) != raw[-32:]:
        raise ValueError('SZ post-trial save authentication failed')
    flags = [*lacey['requires'], lacey['progress'], lacey['ids']['flag']]
    reward = sl.items()[2][lacey['ids']['btl']]['item']
    before = json.loads((out / 'SL-before.json').read_bytes())
    after = saved_state(raw, layout, dict(flags=flags, works=[], items=[reward]))
    passed = (not before['flags'][lacey['requires'][1]] and all(after['flags'].values())
              and after['items'][str(reward)] == before['items'][str(reward)] + 1)
    (out / 'SZ-outcome.json').write_text(json.dumps(dict(before=before, after=after, passed=passed)), encoding='utf-8')
    return 0 if passed else 1


def specs():
    if (sl.QA / LABEL).exists() or (sl.sl.PRIVATE / 'runs' / SLOT).exists():
        raise ValueError(f'SZ slot is already used: {SLOT}')
    path = sl.HERE / f'SZ_{LABEL}.json'
    spec = sl.HERE / f'SZ_{LABEL}-spec.json'
    purpose = ('Start with only Terarium arrival, pass Lacey’s quiz, then enter and win her battle. '
               'Authenticate the saved trial and victory flags and confirm one TM reward.')
    record = dict(label=SLOT, purpose=purpose, cwd=sl.HERE.as_posix(), timeout_seconds=2400,
                  command=[Path(sys.executable).as_posix(), '-B', Path(__file__).as_posix(), '--run', path.as_posix()],
                  env={'BX_SV_FIXTURE': '1', 'W6T_PROFILE': 'stock', 'PYTHONIOENCODING': 'utf-8'})
    for target, value in ((path, control()), (spec, record)):
        target.write_text(json.dumps(value, indent=2) + '\n', encoding='utf-8')
    (sl.TEMP / 'sz-new-specs.txt').write_text(spec.as_posix() + '\n', encoding='utf-8')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_mutually_exclusive_group(required=True)
    actions.add_argument('--specs', action='store_true')
    actions.add_argument('--dry-check', action='store_true')
    actions.add_argument('--run', type=Path)
    args = parser.parse_args()
    if args.specs:
        return specs()
    with patch.object(sys, 'argv', [sys.argv[0], '--stock', '--doubles', 'singles', '--tf7']):
        import W6T_trainers  # noqa: F401
    if args.dry_check:
        with tempfile.TemporaryDirectory(dir=sl.TEMP) as directory:
            out = Path(directory)
            save = out / sl.SAVE
            save.parent.mkdir(parents=True)
            save.write_bytes((sl.QA / '_supplied-saves' / sl.SEED / sl.SAVE).read_bytes())
            data = out / 'data'
            report = mount({'label': LABEL}, data)
            longest = max(len(str(sl.QA / LABEL / 'data' / p.relative_to(data))) for p in data.rglob('*') if p.is_file())
            if longest >= 260:
                raise ValueError(f'SZ mount reaches {longest} characters')
            print(f'{report["actor"]} dry mount and authenticated closed-gate seed pass, maximum path {longest}')
            return 0
    import run_unified_za_qa as qa

    if json.loads(args.run.read_bytes()) != control():
        raise ValueError('Unexpected SZ QA plan')
    with patch.dict(qa.LAYERS, sz_ingredient='SZ_run'):
        return qa.main(args.run) or verify()


if __name__ == '__main__':
    raise SystemExit(main())
