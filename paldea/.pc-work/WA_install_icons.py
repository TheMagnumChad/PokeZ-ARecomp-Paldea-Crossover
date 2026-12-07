"""WA: Pokemon party-icon install step (player PC; renders from the player's own models; nothing shipped).
Wraps WA_stage_icons.py (unchanged) with per-install paths and a first-area-first split:
  batch 'first' = roster entries whose species (dev number) is in XW_sets.json Set 1 (house door to the lighthouse),
  batch 'rest'  = everything else. Each batch is rendered and sealed as its own layer; the two are disjoint, mount both.
The 8 frozen icons (WA_frozen_r16.json; shipped r3/r4 PNGs on the dev PC only) are rendered with the fitted rows of
WA_frozen_overrides.json (WA_frozen_fit.py), which win over WA_icon.OVERRIDES / WA_overrides_auto.json.
The dev-only drift check against the approved proto tiles (temp/wa/v0_*.png) is skipped when the tiles are absent.
  python -B WA_install_icons.py --work <dir> --out <dir> [--batch first|rest|all] [--check]
    <work>/png, <work>/render.json        renders (resumable: done stems are skipped)
    <out>/icons-wa-first, <out>/icons-wa-rest   sealed layers (romfs/ + manifest), new dirs only
  python -B WA_install_icons.py --plan   batch sizes only
"""
import argparse, json, sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import WA_stage_icons as S

ROWS = json.loads((HERE / 'WA_frozen_overrides.json').read_text())['rows'] if (HERE / 'WA_frozen_overrides.json').is_file() else {}
SET1 = set(json.loads((HERE / 'XW_sets.json').read_text(encoding='utf-8'))['sets'][0]['species'])


def batches():
    r = S.roster()
    first = [j for j in r if j['species'] in SET1]
    return {'first': first, 'rest': [j for j in r if j['species'] not in SET1]}


def _setup(work):
    """Worker/parent setup: per-install work dir, fitted rows for the frozen stems, no frozen PNG copies."""
    S._low_priority()
    S.WORK = Path(work)
    S.FROZEN = {}
    import WA_icon
    for stem, row in ROWS.items():
        WA_icon.OVERRIDES[stem] = dict(row)


def _job(job):
    return S._render(job)


def render(work, jobs):
    (Path(work) / 'png').mkdir(parents=True, exist_ok=True)
    meta_file = Path(work) / 'render.json'
    meta = json.loads(meta_file.read_text()) if meta_file.is_file() else {}
    todo = [j for j in jobs if j['model'] and j['stem'] not in meta]
    with ProcessPoolExecutor(1, initializer=_setup, initargs=(str(work),)) as pool:
        for i, (j, fut) in enumerate(zip(todo, [pool.submit(_job, j) for j in todo]), 1):
            try:
                stem, res = fut.result()
                meta[stem] = res
            except Exception as e:  # noqa: BLE001  recorded; stage skips it and lists it
                meta[j['stem']] = {'error': f'{type(e).__name__}: {e}'[:200]}
            if i % 25 == 0 or i == len(todo):
                meta_file.write_text(json.dumps(meta, indent=1))
                print(f'{i}/{len(todo)} rendered', flush=True)
    meta_file.write_text(json.dumps(meta, indent=1))


def stage(work, out_dir, name, jobs):
    _setup(work)
    S.STAGE = Path(out_dir) / f'icons-wa-{name}'
    keep = {j['stem'] for j in jobs}
    full = S.roster
    S.roster = lambda: [j for j in full() if j['stem'] in keep]
    if not all(p.is_file() for p in S.APPROVED.values()):
        S.APPROVED = {}          # player PC: no approved proto tiles (dev-only drift check)
    try:
        S.stage()
        return S.check(S.STAGE)
    finally:
        S.roster = full


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--work'); ap.add_argument('--out')
    ap.add_argument('--batch', default='all', choices=('first', 'rest', 'all'))
    ap.add_argument('--plan', action='store_true'); ap.add_argument('--check', action='store_true')
    a = ap.parse_args()
    b = batches()
    if a.plan:
        print(json.dumps({k: {'entries': len(v), 'files': 2 * len(v), 'species': len({j['species'] for j in v})} for k, v in b.items()}
                         | {'frozen_rows': sorted(ROWS)}))
        return
    names = ('first', 'rest') if a.batch == 'all' else (a.batch,)
    for n in names:
        if a.check:
            print(n, S.check(Path(a.out) / f'icons-wa-{n}'))
            continue
        render(a.work, b[n])
        print(n, stage(a.work, a.out, n, b[n]), flush=True)


if __name__ == '__main__':
    main()
