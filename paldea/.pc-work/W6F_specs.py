"""W6F: the final held-spec replacements on the -tf6 stages with W24's -sv post-step (lead, 2026-11-30).

For each held -tf4 control (D:/Games/Paldea/temp/held-after-yng1-a07.txt) the plain -tf6 control written by its own
generator is wrapped for W24_sv_layer ({'base_key', 'base_layer', 'base', 'sv'}) under a fresh '-sv' label, on a W24
-sv delta built from the -tf6 stage the control pins. Inputs, captures, stop and seed are the -tf6 control's.
The stock W6T trio also keeps its plain -tf6 control (the no-SV-model reference).

Runners: DK/DW and W25 -sv specs run through DK_run.py / W25_run.py (their save-outcome checks accept the wrapper);
the others run through W24_sv_run.py with the base generator's own flags, so W6T selects the same stage at import.

    python -B W6F_specs.py --tf6        build missing -sv deltas, write controls/specs, BF-lint, dry-check
No game, native job, compiler or lock. Generated data stays on D:."""
import json
import subprocess
import sys
from pathlib import Path

FIX = 'tf7' if '--tf7' in sys.argv else 'tf6'
if sys.argv.count('--tf6') + sys.argv.count('--tf7') != 1:
    raise SystemExit('select one release with --tf6 or --tf7')
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import W24_sv_overlay as O  # noqa: E402

PY = 'C:/Users/sjbel/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe'
CWD = HERE.as_posix()
PRIVATE = Path('D:/Games/Paldea/pc-agent-20261114/private')
C = PRIVATE / 'chatgpt'
R = PRIVATE / 'w25/r'
# plain -tf6 control -> (W24 kind, -tf6 base stage dir, -sv name, runner script, runner flags, env)
JOBS = {
    'W6T_w6t-trio-a02-t1-tf6': ('w6t', PRIVATE / 'w6t-03-t1-tf6', 'w6t-03-t1-tf6-sv', 'W24_sv_run.py',
                                ['--stock', '--doubles', 'skip', '--tf6'], {}),
    'W6T_w6t-compass-trio-a01-t1-tf6': ('w6t', PRIVATE / 'w6t-c02-t1-tf6', 'w6t-c02-t1-tf6-sv', 'W24_sv_run.py',
                                        ['--compass', '--doubles', 'skip', '--tf6'], {'W6T_PROFILE': 'compass'}),
    'W6D_w6t-compass-double-ds01-t1-tf6': ('w6t', PRIVATE / 'w6t-c-ds01-t1-tf6', 'w6t-c-ds01-t1-tf6-sv',
                                           'W24_sv_run.py', ['--compass', '--doubles', 'singles', '--tf6'],
                                           {'W6T_PROFILE': 'compass', 'W6T_DOUBLES': 'singles'}),
    **{f'CM_cm-{view}-{p[0]}01-t1-tf6': ('w6t', PRIVATE / f'w6t-dlc-{p[0] if p == "compass" else ""}02-t1-tf6',
                                          f'w6t-dlc-{p[0] if p == "compass" else ""}02-t1-tf6-sv', 'W24_sv_run.py',
                                          ['--dlc', f'--{p}', '--doubles', 'skip', '--tf6'], {})
       for view in ('b2b-plaza', 'k1b-mossui') for p in ('compass', 'stock')},
    'CH_ch-los-platos-02-tf6': ('ch', C / 'CH/compass-03-gated-qa-tf6', 'ch-compass-03-gated-qa-tf6-sv',
                                'W24_sv_run.py', ['--tf6'], {'BX_SV_FIXTURE': '1'}),
    'CV_cv-poco-raid-1s-03-tf6': ('cv', C / 'CV/cv-poco-raid-1s-03-tf6', 'cv-poco-raid-1s-03-tf6-sv', 'W24_sv_run.py',
                                  ['--tf6'], {'BX_SV_FIXTURE': '1'}),
    'CV_cv-poco-raid-5s-03-tf6': ('cv', C / 'CV/cv-poco-raid-5s-03-tf6', 'cv-poco-raid-5s-03-tf6-sv', 'W24_sv_run.py',
                                  ['--tf6'], {'BX_SV_FIXTURE': '1'}),
    'DK_katy_cortondo_01-tf6': ('dk', C / 'DK/release/w6t-league-01-tf6/stock', 'w6t-league-01-tf6-stock-sv',
                                'DK_run.py', ['--stock', '--doubles', 'skip', '--w12', '03b'], {'BX_SV_FIXTURE': '1'}),
    'DW_katy_court_a01-tf6': ('dk', C / 'DK/release/w6t-league-02-tf6/stock', 'w6t-league-02-tf6-stock-sv',
                              'DK_run.py', ['--stock', '--doubles', 'skip', '--w12', '03b'], {'BX_SV_FIXTURE': '1'}),
    **{f'W25_w25-{name}-tf6': ('w25', R / f'production-{layout}-tf6/stock', f'w25-production-{layout}-tf6-stock-sv',
                               'W25_run.py', ['--stock', '--doubles', 'skip', '--w12', '03b'], {'BX_SV_FIXTURE': '1'})
       for name, layout in (('medali-a01', 'qa-normal'), ('esp-a01', 'qa-esper'), ('esp-b01', 'qa-esper'),
                            ('tulip-c01', 'qa-esper'))},
}
JOBS_TF7 = {
    name.replace('tf6', 'tf7'): (
        kind, Path(str(base).replace('tf6', 'tf7')), sv.replace('tf6', 'tf7'),
        runner, [flag for flag in flags if flag != '--tf6'] + ['--tf7'], env)
    for name, (kind, base, sv, runner, flags, env) in JOBS.items() if kind not in ('ch', 'cv')
}
LAYER = {'W6T_trainers': 'W6T_trainers', 'CH_services': 'CH_services', 'CV_raids': 'CV_raids', 'DK_run': 'DK_run',
         'W25_run': 'W25_run'}


def sv_label(label, suffix='-sv'):
    out = label + suffix
    if len(out) > 32:                                  # QA labels are [a-z0-9-]{1,32} (W24 convention)
        out = out.replace('compass-double', 'c-double')
    assert len(out) <= 32, out
    return out


def sv_stage(kind, base, name, rev):
    if not (O.OUT / name / 'sv-manifest.json').is_file():
        O.build(kind, base, name, rev=rev)
    r = O.check(name)
    if r['mismatched'] or not r['base_unchanged']:
        raise ValueError(f'{name}: {r}')
    return r


def lint(spec):
    p = subprocess.run([PY, '-B', str(HERE / 'BF_spec_lint.py'), str(spec)], capture_output=True, text=True,
                       encoding='utf-8')
    return p.returncode, (p.stdout.strip() or p.stderr.strip())[-300:]


def main():
    out = []
    jobs = JOBS_TF7 if FIX == 'tf7' else JOBS
    rev = O.REV
    suffix = '-sv3' if rev == 'v3' else '-sv'
    for name, (kind, base, sv, runner, flags, env) in jobs.items():
        sv = sv.removesuffix('-sv') + suffix
        plain = json.loads((HERE / f'{name}.json').read_text(encoding='utf-8'))
        plain_spec = json.loads((HERE / f'{name}-spec.json').read_text(encoding='utf-8'))
        key, = [k for k in plain if k.endswith('_ingredient')]
        r = sv_stage(kind, base, sv, rev)
        label = sv_label(plain['label'], suffix)
        base_value = dict(plain[key])
        if 'qa_label' in base_value:
            base_value['qa_label'] = label
        layer = LAYER[next(Path(x).stem for x in plain_spec['command'] if x.endswith('.py'))]
        ctl = {k: v for k, v in plain.items() if k != key}
        ctl['label'] = label
        if ctl.get('qa_save_seed'):                    # chained W25 runs continue from the -sv predecessor
            ctl['qa_save_seed'] = sv_label(ctl['qa_save_seed'], suffix)
        ctl['w24_sv_ingredient'] = {'base_key': key, 'base_layer': layer, 'base': base_value, 'sv': sv}
        plan = HERE / f'W6F_{label}.json'
        spec = HERE / f'W6F_{label}-spec.json'
        tail = ['--run', plan.as_posix()] if runner in ('DK_run.py', 'W25_run.py') else [plan.as_posix()]
        if runner == 'W24_sv_run.py':
            tail = [plan.as_posix(), *flags]
            flags = []
        document = {
            'label': f'paldea-unified-za-{label}',
            'purpose': (plain_spec['purpose'] + f' W24 -sv (W6F): the same -{FIX} stage and control with its authored '
                        f'NPCs drawn by the converted SV characters (delta {sv}: {r["npcs"]} NPCs converted, '
                        f'{r["unconverted"]} unchanged). Compare with the -{FIX} frames if a plain run exists.'),
            'cwd': CWD, 'timeout_seconds': min(int(plain_spec.get('timeout_seconds', 2400)), 3600),
            'command': [PY, '-B', (HERE / runner).as_posix(), *flags, *tail],
            'env': {'PYTHONIOENCODING': 'utf-8', **{k: v for k, v in plain_spec.get('env', {}).items()}, **env}}
        plan.write_text(json.dumps(ctl, indent=2) + '\n', encoding='utf-8')
        spec.write_text(json.dumps(document, indent=2) + '\n', encoding='utf-8')
        code, msg = lint(spec)
        out.append({'spec': spec.name, 'label': label, 'sv': sv, 'npcs': r['npcs'], 'unconverted': r['unconverted'],
                    'stop': ctl['stop_frame'], 'captures': len(ctl['capture_frames']), 'lint': code,
                    'lint_out': msg if code else msg[-120:]})
    code, msg = lint(HERE / f'W6T_w6t-trio-a02-t1-{FIX}-spec.json')
    out.append({'spec': f'W6T_w6t-trio-a02-t1-{FIX}-spec.json', 'label': f'w6t-trio-a02-t1-{FIX}', 'sv': None,
                'lint': code, 'lint_out': msg[-120:]})
    return out


if __name__ == '__main__':
    res = main()
    print(json.dumps(res, indent=1))
    raise SystemExit(0 if all(r['lint'] == 0 for r in res) else 1)
