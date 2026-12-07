"""Stage W20 moves-03c: moves-03b plus the eight field moves W20H stage 3 carries (W20H_moves.md, "Stage 3").

moves-03b held Sunny Day 241, Rain Dance 240, Sandstorm 201, Snowscape 883, Electric Terrain 604, Grassy Terrain 580,
Misty Terrain 581 and Psychic Terrain 678 ("Field state ... no battle field owner"). W20H stage 3 is that owner: the
move execution commit 0x857870 sets a 20 s battle weather/terrain and the phase-94 rate applies the SV multipliers.
moves-03c enables the eight as self-cast status moves on Calm Mind's (347) real-time timing, with no stat or ailment
rider (the SV record has none); their visuals are the SV particles, as for every moves-03 move. Weather Ball 311 and
Hydro Steam 875 / Psyblade 876 keep their moves-03b rows and gain the W20H weather/terrain notes. Chilly Reception 881
stays held: its switch-out half has no real-time owner (singles-only switch is the user's own action).

Everything else is W20_moves03b.build unchanged (CO rule, trainer list, sort index).

  python -B W20_moves03c.py --reference --check     build in memory, print counts
  python -B W20_moves03c.py --reference             stage private/w20/moves-03c (refuses a different manifest)
Static only: no game, no compiler, no lock.
"""
import argparse
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.dont_write_bytecode = True
import W20_moves03 as W  # noqa: E402
import W20_moves03_rules as R  # noqa: E402
import W20_moves03_check as C  # noqa: E402
import W20_moves03b as B  # noqa: E402

STAGE = W.PRIVATE / 'w20/moves-03c'
MOD = 'w20m3c'
KIND = 'w20-moves-03c'
DONOR = 347          # Calm Mind: self-cast status timing, no projectile
FIELD = {241: 'sun', 240: 'rain', 201: 'sandstorm', 883: 'snow', 604: 'Electric Terrain', 580: 'Grassy Terrain',
         581: 'Misty Terrain', 678: 'Psychic Terrain'}
NOTES = {
    311: 'W20H stage 3: Weather Ball takes Fire/Water/Rock/Ice from the battle weather at 0x859f00 and doubles its '
         'rate at phase 94 (0x23309c LR 0x859a2c).',
    875: 'W20H stage 3: Hydro Steam is boosted x1.5 in sun instead of weakened.',
    876: 'W20H stage 3: Psyblade x1.5 in Electric Terrain.',
}


def field_note(i):
    what = FIELD[i]
    kind = 'terrain' if 'Terrain' in what else 'weather'
    return (f'W20H stage 3: sets {what} for 20 s (SV 5 turns) when its execution commits at 0x857870; SV {kind} '
            f'multipliers at the phase-94 rate (0x23309c LR 0x859a2c); status timing from donor {DONOR}.')


def build(config=None, *, visuals_on=True, timelines='keep-stock'):
    for i in FIELD:
        R.SPECIAL[i] = dict(donor=DONOR, target=7, stats=(), note=field_note(i))
    B.MOD, B.KIND = MOD, KIND
    out, report, ledger, trainer = B.build(config, visuals_on=visuals_on, timelines=timelines)
    decisions = ledger['decisions']
    for i in FIELD:
        d = decisions[str(i)]
        assert d['status'] in ('adapted', 'donor') and d['donor'] == DONOR, (i, d['status'], d.get('reason'))
        d['w20h'] = dict(stage=3, field=FIELD[i], entries=['0x857870', '0x23309c', '0x31867c'])
    for i, note in NOTES.items():
        d = decisions.get(str(i))
        if d:
            d.setdefault('notes', []).append(note)
            d['w20h'] = dict(stage=3, note=note, entries=['0x859f00', '0x23309c'])
    assert decisions['881']['status'] == 'held'
    report.update(kind=KIND, w20h_stage3=dict(field_moves={str(k): v for k, v in FIELD.items()}, donor=DONOR,
                                              notes={str(k): v for k, v in NOTES.items()}))
    from collections import Counter
    report['counts'] = dict(Counter(d['status'] for d in decisions.values()))
    trainer['kind'] = 'w20-trainer-waza-03c'
    return out, report, ledger, trainer


def stage(config=None, check_only=False, visuals_on=True, timelines='keep-stock', output=None):
    files, report, ledger, trainer = build(config, visuals_on=visuals_on, timelines=timelines)
    manifest = (json.dumps(report, indent=1) + '\n').encode()
    files['overlay-manifest.json'] = manifest
    files['W20_ledger.json'] = (json.dumps(ledger, indent=1) + '\n').encode()
    files['trainer-waza-03c.json'] = (json.dumps(trainer, indent=1) + '\n').encode()
    print(json.dumps(dict(counts=report['counts'], files=len(report['files']),
                          field={k: ledger['decisions'][str(k)]['status'] for k in FIELD},
                          manifest=W.digest(manifest))))
    if check_only:
        return report
    dest = STAGE if not config else STAGE.with_name(f"moves-03c-{report['source_edition']}-{W.digest(manifest)[:12]}")
    if output is not None:
        dest = output.resolve()
        if not dest.is_relative_to(STAGE.parent.resolve()) or dest == STAGE.parent.resolve():
            raise ValueError("Expected a private W20 stage directory")
    dest.parent.mkdir(exist_ok=True, parents=True)
    if dest.exists():
        if (dest / 'overlay-manifest.json').read_bytes() != manifest:
            raise ValueError(f'{dest} exists with a different manifest; move it aside before restaging')
    else:
        with TemporaryDirectory(dir=dest.parent, prefix='W20M3C_') as tmp:
            pending = Path(tmp) / 'stage'
            for key, data in files.items():
                path = pending / key
                path.parent.mkdir(exist_ok=True, parents=True)
                path.write_bytes(data)
            pending.rename(dest)
    assert {p.relative_to(dest).as_posix() for p in dest.rglob('*') if p.is_file()} == set(files)
    assert all((dest / k).read_bytes() == v for k, v in files.items())
    result = C.co_rule(dest)
    assert not result['violations'], result['violations'][:5]
    return report


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    src = p.add_mutually_exclusive_group(required=True)
    src.add_argument('--reference', action='store_true')
    src.add_argument('--config', type=Path)
    p.add_argument('--check', action='store_true', help='build in memory and print counts only')
    p.add_argument('--no-visuals', action='store_true')
    p.add_argument('--replaced-timelines', choices=('keep-stock', 'hold'), default='keep-stock')
    p.add_argument('--output', type=Path)
    a = p.parse_args()
    stage(a.config, a.check, not a.no_visuals, a.replaced_timelines, a.output)
