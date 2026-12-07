"""W20B: bisect the W20 battle startup abort (exit 3, 2002-6065 / 0x2f6202 after Continue) between the two kinds of
loose file the moves stages put over stock archive members.

CO's stock-encounter replay bs-w20-moves02b-battle-b01 still aborted, so the encounter overlay is ruled out. moves-02b
(sealed manifest f83740b0...) mounts 128 files: the main move table and the four real-time tables (5 members that
replace archived stock members) and 123 timelines (17 replace archived stock timelines, 106 are new paths).

Each variant mounts ONE part of the sealed moves-02b stage and keeps the stock seed save unmodified (no QA party,
so no move of the party references a staged row or timeline; the abort happened right after Continue, before any
move was used). Stock encounters. Same input, stop frame and capture frames as CO's replay.

    tables      w20b-tables-a01      avalon/data/waza_array.bin + the four param_ai real-time tables only
    timelines   w20b-timelines-a01   the 123 moves-02b timelines only (17 replacements + 106 additions)
    full        w20b-full-a01        (optional third run) all 128 files, still with the stock party

usage: W20B_bisect.py --check                    static: stage digests, plans, labels; no game
       W20B_bisect.py <plan.json>                lead slot, one plan per job
"""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True

PRIVATE = Path('D:/Games/Paldea/pc-agent-20261114/private')
STAGE = PRIVATE / 'w20/moves-02b'
MANIFEST_SHA = 'f83740b0c6ecfb15fbed7640dc190146f092466150d8f0ddfc0620682565b7b3'   # = BS_check.MANIFEST
MOD = 'w20b'
TABLES = ('avalon/data/waza_array.bin',
          'param_ai/data/ai/attack/attack_param/attack_param_array.bin',
          'param_ai/data/ai/bullet/bullet_param/bullet_param_array.bin',
          'param_ai/data/ai/waza/waza_param/waza_param_array.bin',
          'param_ai/data/battle/personal_waza_param/personal_waza_param_array.bin')
PLANS = {'tables': HERE / 'W20B_tables_plan.json', 'timelines': HERE / 'W20B_timelines_plan.json',
         'full': HERE / 'W20B_full_plan.json'}
LABELS = {'tables': 'w20b-tables-a01', 'timelines': 'w20b-timelines-a01', 'full': 'w20b-full-a01'}
COUNTS = {'tables': 5, 'timelines': 123, 'full': 128}


def digest(raw):
    return sha256(raw).hexdigest()


def stage_files():
    """{logical path: bytes} for the sealed moves-02b stage, every member checked against its manifest row."""
    raw = (STAGE / 'overlay-manifest.json').read_bytes()
    assert digest(raw) == MANIFEST_SHA, 'moves-02b manifest changed'
    files = {}
    for row in json.loads(raw)['files']:
        name = row['logical_path']
        assert row['relative_file'] == f'mods/bs20/romfs/{name}' and '..' not in Path(name).parts, name
        data = (STAGE / row['relative_file']).read_bytes()
        assert len(data) == row['size'] and digest(data) == row['sha256'], name
        files[name] = data
    assert set(TABLES) <= files.keys() and all(k.endswith('.trtml') for k in files.keys() - set(TABLES))
    return files


def part(files, variant):
    if variant == 'tables':
        out = {k: v for k, v in files.items() if k in TABLES}
    elif variant == 'timelines':
        out = {k: v for k, v in files.items() if k.endswith('.trtml')}
    else:
        assert variant == 'full'
        out = dict(files)
    assert len(out) == COUNTS[variant], (variant, len(out))
    return out


def stock_members(names):
    import BO_moves as bo
    return set(bo.read_members(bo.IMAGES['za'], sorted(names), optional=True))


def mount(value, data):
    import BO_check as base
    variant = value.removeprefix('moves02b-')
    data = Path(data)
    assert variant in LABELS and data.resolve(strict=True) == base.QA / LABELS[variant] / 'data'
    target = data.parent / 'save/save_0/main'
    assert target.resolve(strict=True) == target and target.stat().st_nlink == 1 and not target.samefile(base.SEED)
    assert digest(target.read_bytes()) == base.SEED_SHA, 'the stock seed save must stay unmodified'
    files = part(stage_files(), variant)
    replaced = stock_members(files)
    mod = data / 'mods' / MOD
    mod.mkdir(parents=True, exist_ok=False)
    (mod / 'mod.json').write_text(json.dumps({'name': MOD, 'version': '1', 'author': 'W20B'}))
    for k, v in files.items():
        dst = mod / 'romfs' / k
        dst.parent.mkdir(exist_ok=True, parents=True)
        dst.write_bytes(v)
        assert dst.read_bytes() == v
    return dict(variant=variant, stage_manifest=MANIFEST_SHA, files=len(files),
                replaces_stock=len(replaced), new_paths=len(files) - len(replaced),
                replaced=sorted(replaced), party='stock seed (unmodified)', encounters='stock')


def check():
    files = stage_files()
    out = {}
    import BO_check as base
    for variant, plan_path in PLANS.items():
        plan = json.loads(plan_path.read_bytes())
        assert plan['label'] == LABELS[variant] and plan['w20b_ingredient'] == f'moves02b-{variant}'
        assert plan['qa_save_seed'] == 'stock-wild-target-01' and 30 <= plan['stop_frame'] <= 17200
        assert len(plan['capture_frames']) <= 18 and not (base.QA / plan['label']).exists(), plan['label']
        chosen = part(files, variant)
        replaced = stock_members(chosen)
        out[variant] = dict(label=plan['label'], files=len(chosen), replaces_stock=len(replaced),
                            kinds=dict(Counter(k.rsplit('.', 1)[-1] for k in chosen)))
    print(json.dumps({'static_check': 'passed', 'stage': str(STAGE), **out}, indent=1))
    return 0


def run(plan_path):
    import BO_check as base
    import run_unified_za_qa as qa
    plan = json.loads(plan_path.read_bytes())
    variant = plan['w20b_ingredient'].removeprefix('moves02b-')
    assert plan_path.resolve() == PLANS[variant].resolve() and plan['label'] == LABELS[variant]
    qa.LAYERS['w20b_ingredient'] = 'W20B_bisect'
    out = base.QA / plan['label']
    assert not out.exists(), f'{plan["label"]} already used'
    status = qa.main(str(plan_path))
    log = (out / 'game.log').read_text(encoding='utf-8', errors='replace') if (out / 'game.log').is_file() else ''
    reads = (out / 'romfs-reads.log').read_text(errors='replace') if (out / 'romfs-reads.log').is_file() else ''
    staged = part(stage_files(), variant)
    read_names = {line.split()[0] for line in reads.splitlines() if line.strip()}
    result = dict(variant=variant, label=plan['label'], exit_status=status,
                  abort_2002_6065='2002-6065' in log or '0x2f6202' in log,
                  staged_read=sorted(read_names & staged.keys())[:40],
                  frames={n: (out / 'data/build/frames' / f'frame_{n:05}.png').is_file() for n in plan['capture_frames']},
                  reading=('this part alone reproduces the abort' if status else
                           'this part alone does not abort before the first capture; check the frames'))
    (out / 'W20B_result.json').write_text(json.dumps(result, indent=1), encoding='utf-8')
    print(json.dumps(result))
    return status


if __name__ == '__main__':
    sys.modules['W20B_bisect'] = sys.modules[__name__]
    args = sys.argv[1:]
    if args == ['--check']:
        raise SystemExit(check())
    if len(args) != 1:
        raise SystemExit(__doc__)
    raise SystemExit(run(Path(args[0])))
