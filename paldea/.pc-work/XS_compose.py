"""XS: Starfall composition rule and its static check.

Rule (mount order: W21 release [SL -> UT Segin -> XS_bases] then the spec's ingredient chain [tz-open-01 .. top]):
  1. Flags. The ingredient chain's system_flag.bin replaces the release's, so the TOP stage's table must register
     every Starfall flag exactly once: the 5 DD clears, the 8 DAN map markers, the top stage's own finale flags,
     the 20 UT barrage flags (5 bases x ACTIVE/CLEAR/HOST/LIVE) and the 5 LP flags. Nothing else may append them
     later (UT.mount refuses an already-registered name, so UT/XS_bases mount before the chain, never after).
  2. Map. Exactly one provider ships trigger_map_t2.bin at the top: the top TZ-chain stage, with the reveal guard
     applied to its own map and every QA variant map (XS_finale_b.build). xs-starfall-flags-01's map is a preview and
     is never mounted. Every DAN_<crew>=TRUE write must sit in a branch that requires CROSSOVER_SV_DAN_<crew>_CLEAR off.
  3. Boss rows. trigger_boss_battle_global.bin is composed in one provider: PG/DG/UT rows -> XS_starfall_flags.patch
     -> XS_cass.patch (xs-cass-01 is that order applied to the tf22 rows).
  4. Every Starfall flag the winning map and boss rows read or write is registered (rule 1 table).

    python -B XS_compose.py <spec.json> [--with <private layer dir> ...]
"""
import json
import sys
from pathlib import Path

import XS_cass as C
import XS_starfall_flags as XF

PRIVATE = XF.PRIVATE
STAGES = {'XS_finale': 'xs-finale-01', 'XS_finale_b': 'xs-finale-02', 'VB_open': 'tz-open-06'}
FLAGS_REL = 'ik_event/bin/flag/system_flag.bin'
CLEARS = [f'CROSSOVER_SV_DAN_{c}_CLEAR' for c in XF.CREW_ORDER]
MARKERS = [XF.MARK + c for c in (*XF.CREW_ORDER, 'FINAL', 'FINAL_02', 'FINAL_03')]
RUSH = [f'{p}_UT_{b}_RUSH_{s}' for b in ('SEGIN', 'SCHEDAR', 'NAVI', 'RUCHBAH', 'CAPH')
        for p, s in (('FEVT', 'ACTIVE'), ('FEVT', 'CLEAR'), ('FSYS', 'HOST'), ('FSYS', 'LIVE'))]
PREFIXES = ('CROSSOVER_SV_DAN_', XF.MARK, 'PLD_TZ_XS_', 'PLD_XS_LP_', 'FEVT_UT_', 'FSYS_UT_')


def manifest(stage):
    return json.loads((PRIVATE / stage / 'manifest.json').read_text(encoding='utf-8'))


def chain(stage):
    bases = [v['base'] for v in manifest(stage).get('report', {}).values() if isinstance(v, dict) and 'base' in v]
    return (chain(bases[-1]) if bases else []) + [stage]


def winner(stages, member, variant):
    """Top-most provider of member ('ek5/<logical>'), a QA variant copy beating the same stage's plain copy."""
    mod, rel = member.split('/', 1)
    for stage in reversed(stages):
        doc = manifest(stage)
        if variant and f'{variant}/{member}' in doc['variants']:
            return stage, PRIVATE / stage / 'variants' / variant / 'mods' / mod / 'romfs' / rel
        if member in doc['files']:
            return stage, PRIVATE / stage / 'mods' / mod / 'romfs' / rel
    return None, None


def refs(rows):
    out = set()
    for r in rows:
        for b in r['branches']:
            out |= {c['params'][0] for g in b['conds'] for c in g if c['name'] == 'flag_condition'}
            out |= {c['params'][0] for g in b['cmds'] for c in g if c['code'] == 8}
    return {f for f in out if f.startswith(PREFIXES)}


def unguarded(rows):
    bad, n = [], 0
    for r in rows:
        for b in r['branches']:
            for crew in XF.CREW_ORDER:
                if any(XF.setf(XF.MARK + crew) in g for g in b['cmds']):
                    n += 1
                    if XF.cond(f'CROSSOVER_SV_DAN_{crew}_CLEAR', False) not in b['conds']:
                        bad.append((r['params'], crew))
    return n, bad


def check(spec_path, layers=()):
    import W6C_trigger as trigger
    from W7_sv_registration import rows as flag_rows
    spec = json.loads(Path(spec_path).read_text(encoding='utf-8'))
    plan = json.loads(Path(spec['command'][-1]).read_text(encoding='utf-8'))
    top = STAGES[plan['fo_host']['layers']['w6c_ingredient']]
    variant = spec.get('env', {}).get('TZ_VARIANT', '')
    stages = chain(top)
    problems, notes = [], [f'stack {" > ".join(stages)} variant={variant or "-"} layers={[Path(l).name for l in layers]}']
    fstage, fpath = winner(stages, 'ek5/' + FLAGS_REL, variant)
    names = flag_rows(fpath.read_bytes())[1]
    own = manifest(top).get('report', {}).get('xs', {}).get('flags', [])
    want = CLEARS + MARKERS + own + RUSH + list(C.LP_FLAGS.values())
    counts = {f: names.count(f) for f in want}
    missing = sorted(f for f, n in counts.items() if n == 0)
    dup = sorted(f for f, n in counts.items() if n > 1)
    notes.append(f'flag table from {fstage}: {len(want) - len(missing)}/{len(want)} Starfall flags registered')
    if missing:
        problems.append(f'rule 1: {len(missing)} not registered: {missing[:6]}{" ..." if len(missing) > 6 else ""}')
    if dup:
        problems.append(f'rule 1: registered more than once: {dup}')
    mstage, mpath = winner(stages, 'ek5/' + XF.MAP_REL, variant)
    files = {'map': (mstage, mpath)}
    for layer in map(Path, layers):
        for rel, key in ((XF.MAP_REL, 'map'), (XF.BOSS_REL, 'boss'), (FLAGS_REL, 'flags')):
            if (layer / 'romfs' / rel).is_file():
                if key in files and files[key][1].read_bytes() != (layer / 'romfs' / rel).read_bytes():
                    problems.append(f'rule 2/3: {rel} has two providers ({files[key][0]}, {layer.name})')
                files[key] = (layer.name, layer / 'romfs' / rel)
    rows = trigger.rows(files['map'][1].read_bytes())
    n, bad = unguarded(rows)
    notes.append(f'map from {files["map"][0]}: {n} DAN marker reveals, {len(bad)} unguarded')
    if n == 0:
        problems.append('rule 2: winning map has no Starfall reveal (XG37 insertion + guard absent)')
    if bad:
        problems.append(f'rule 2: unguarded reveals {bad[:4]}')
    used = refs(rows)
    if 'boss' in files:
        used |= refs(trigger.rows(files['boss'][1].read_bytes()))
    else:
        notes.append('boss rows: not in this stack (release provides them; rule 3 not checked)')
    loose = sorted(used - set(names))
    if loose:
        problems.append(f'rule 4: read/written but not registered: {loose[:6]}')
    return problems, notes


if __name__ == '__main__':
    args = sys.argv[1:]
    spec, layers = args[0], [a for a in args[2:]] if args[1:2] == ['--with'] else []
    assert len(RUSH) == 20 and len(MARKERS) == 8
    problems, notes = check(spec, layers)
    print('\n'.join(notes + [f'FAIL {p}' for p in problems] or []))
    print('PASS' if not problems else f'{len(problems)} problem(s)')
    sys.exit(1 if problems else 0)
