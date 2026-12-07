"""VT15: swap list for ALL 58 queued tf22 specs (VT14's 3 swaps + the 36 blocked ones moved to the VT15 chain stages).

VT14_pbc_twins.py is imported unchanged (verdicts, drops, today's line by path). Blocked specs get a twin under
temp/vt/vt15/twins/ once the chain stages exist:
  label +'-pbc1' (slot), control label +'-pb' (QA; every value equal to an old twinned label is mapped, so seeds and
  qa_label follow), command = VT15_pbc_run.py + the spec's own script and arguments, and the pins re-taken from the
  rebuilt stages: w25_sha256 (W25 r/fr stage, or ET-combined lower), league_sha256 (DK league-01, or DW league-02 when
  the control names league_stage), pg_sha256 (ET pg2), oz name (+'-pbc1'), RD_W25_TEXT / RD_W25_SHA256 (rd-text-pbc1).
REFUSES (per spec, listed) when a stage it needs is not built; the others are still written.

  VT15_pbc_twins.py plan    static now: temp/vt/vt15/pbc-swap-15.tsv (+ which chain job each blocked spec waits for)
  VT15_pbc_twins.py make    after the chain: write the blocked twins (VT14's `make` writes the 3 direct ones)
"""
import json
import os
import subprocess
import sys
from hashlib import sha256
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import VT14_pbc_twins as V14  # noqa: E402

OUT = Path('D:/Games/Paldea/temp/vt/vt15')
TWINS = OUT / 'twins'
SFX, QSFX = '-pbc1', '-pb'
QA = Path('D:/Games/Paldea/pc-agent-20261114/private/unified-za-qa')


def sha(b):
    return sha256(b).hexdigest()


def load(spec_path):
    spec = json.loads(Path(spec_path).read_text(encoding='utf-8'))
    cmd = spec['command']
    at = next(i for i, a in enumerate(cmd) if a == '--run') + 1 if '--run' in cmd else V14.control_arg(cmd)
    return spec, cmd, at, json.loads(Path(cmd[at]).read_text(encoding='utf-8'))


def ingredient(ctl):
    sv = ctl.get('w24_sv_ingredient')
    if sv and sv.get('base_key') == 'w6t_ingredient':
        return sv['base']
    if sv and isinstance(sv.get('base'), dict) and isinstance(sv['base'].get('w6t'), dict):
        return sv['base']['w6t']
    return ctl.get('w6t_ingredient') or {}


def needs(ctl):
    """Chain steps (VT15_pbc_chain names) this control mounts."""
    sv = ctl.get('w24_sv_ingredient') or {}
    oz = (sv.get('base') or {}).get('oz') if isinstance(sv.get('base'), dict) else None
    if oz:
        return ['oz' if oz == 'oz-ap-tf22' else 'pm']
    ing = ingredient(ctl)
    if ing.get('league_stage'):
        return ['dk02']
    if ing.get('et_combined'):
        return ['et-qaopen', 'rd']
    gate, layout = ing.get('w25_gate'), ing.get('w25_layout')
    if 'w25b' in ctl:
        b = ctl['w25b']
        return [('iu-' if b.get('iu') else 'b2-talk-') + layout.removeprefix('qa-'), 'rd']
    step = {('qa-open', 'field'): 'w25-field-qaopen', ('production', 'qa-esper'): 'w25-qa-esper',
            ('production', 'dz-glaseado-v3'): 'glaseado', ('production', 'field'): 'w25-field-prod'}.get((gate, layout))
    return [step, 'rd'] if step else ['dk01']


JOB_OF = {s: j for j, (steps, _) in __import__('VT15_pbc_chain').JOBS.items() for s in steps}


def plan():
    OUT.mkdir(parents=True, exist_ok=True)
    rows = V14.rows()
    tsv = ['today_line\told_spec\tverdict\tnew_spec_or_reason\twaits_for']
    count = {}
    for r in rows:
        kind, _, why = r['verdict'].partition(':')
        wait = ''
        if kind == 'swap':
            new = V14.twin_paths(r)[0].as_posix()
            wait = 'vt13-w6t-pbc-01a'
        elif kind == 'blocked':
            _, _, _, ctl = load(r['spec'])
            steps = needs(ctl)
            kind = 'swap'
            new = (TWINS / f'{r["tail"]}{SFX}-spec.json').as_posix()
            wait = ' + '.join(sorted({JOB_OF[s] for s in steps}))
        else:
            new = why
        count[kind] = count.get(kind, 0) + 1
        tsv.append(f'{r["line"]}\t{Path(r["spec"]).as_posix()}\t{kind}\t{new}\t{wait}')
    (OUT / 'pbc-swap-15.tsv').write_text('\n'.join(tsv) + '\n', encoding='utf-8')
    print(OUT / 'pbc-swap-15.tsv', count)


# ------------------------------------------------------------------------------------------------ make (pbc1 world)
def stage_dir(ctl):
    import VT15_pbc_world as world
    import VT15_pbc_chain as C
    step = needs(ctl)[0]
    return C.paths(step)[0], step


def make():
    import VT15_pbc_world as world
    world.activate()
    import VT15_pbc_chain as C
    TWINS.mkdir(parents=True, exist_ok=True)
    blocked = [r for r in V14.rows() if r['verdict'].startswith('blocked')]
    old_labels = {}
    for r in blocked:
        _, _, _, ctl = load(r['spec'])
        old_labels[ctl['label']] = ctl['label'] + QSFX
    done, refused = [], []
    for r in blocked:
        spec, cmd, at, ctl = load(r['spec'])
        spec_out, ctl_out = TWINS / f'{r["tail"]}{SFX}-spec.json', TWINS / f'{r["tail"]}{SFX}.json'
        missing = [s for s in needs(ctl) if not C.paths(s)[0].exists()]
        if missing:
            refused.append(f'{r["label"]}: chain steps not built: {missing}')
            continue
        if spec_out.exists() or (QA / old_labels[ctl['label']]).exists():
            refused.append(f'{r["label"]}: twin or QA label exists')
            continue
        new = json.loads(json.dumps(ctl), object_hook=lambda d: {k: old_labels.get(v, v) if isinstance(v, str) else v
                                                                 for k, v in d.items()})
        ing = ingredient(new)
        env = dict(spec.get('env', {}))
        step = needs(ctl)[0]
        root = C.paths(step)[0]
        if step in ('oz', 'pm'):
            sv = new['w24_sv_ingredient']['base']
            sv['oz'] = sv['oz'] + SFX
        elif step == 'dk02':
            import DW_league as dw
            ing['league_sha256'] = sha((dw.STAGES / 'stock' / 'manifest.json').read_bytes())
        else:
            import DK_league as dk
            w25 = root / 'manifest.json'
            ing['w25_sha256'] = sha(w25.read_bytes())
            if 'league_sha256' in ing:
                ing['league_sha256'] = sha((dk.STAGES / 'stock' / 'manifest.json').read_bytes())
            if 'pg_sha256' in ing:
                ing['pg_sha256'] = sha((world.ET_ROOT / 'pg2' / 'stock-qa-open' / 'manifest.json').read_bytes())
            if 'RD_W25_TEXT' in env:
                variant = world.RD_ROOT / ing['w25_sha256'][:12]
                env['RD_W25_TEXT'] = variant.as_posix()
                env['RD_W25_SHA256'] = sha((variant / 'manifest.json').read_bytes())
        ctl_out.write_text(json.dumps(new, indent=2) + '\n', encoding='utf-8')
        new_cmd = [*cmd[:2], (HERE / 'VT15_pbc_run.py').as_posix(), *cmd[2:at], ctl_out.as_posix(), *cmd[at + 1:]]
        spec.update(label=spec['label'] + SFX, command=new_cmd, env=env,
                    purpose='VT15 pbc1 twin (every talk battle makes the stock pre-battle call; stages rebuilt by '
                            'VT15_pbc_chain). ' + spec.get('purpose', ''))
        spec_out.write_text(json.dumps(spec, indent=1) + '\n', encoding='utf-8')
        done.append(spec_out)
    for p in done:
        lint = subprocess.run([sys.executable, '-B', str(HERE / 'BF_spec_lint.py'), str(p)], cwd=HERE,
                              capture_output=True, text=True)
        print(p.name, (lint.stdout + lint.stderr).strip().splitlines()[-1:] or ['OK'])
    for x in refused:
        print('REFUSED', x)
    print(len(done), 'twins written,', len(refused), 'refused')


if __name__ == '__main__':
    cmd = sys.argv[1:2]
    if cmd == ['plan']:
        plan()
    elif cmd == ['make']:
        make()
    else:
        raise SystemExit(__doc__)
