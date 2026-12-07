"""W24: build the '-sv' stages for the held -tf4 replays and write their controls + specs.

Each -sv control = the held -tf4 control (same inputs, captures, stop, seed, positions) with a fresh '-sv' label and
its single ingredient wrapped for W24_sv_layer ({'base_key', 'base', 'sv'}). Runner: W24_sv_run.py.

    W24_sv_specs.py            build missing -sv stages, (re)write controls/specs, lint them
"""
import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import W24_sv_overlay as O  # noqa: E402

PY = 'C:/Users/sjbel/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe'
PRIVATE = Path(r'D:\Games\Paldea\pc-agent-20261114\private')
# held -tf4 control -> (kind, sealed base stage dir)
HELD = {
    'W6T_w6t-trio-a02-t1-tf4.json': ('w6t', PRIVATE / 'w6t-03-t1-tf4'),
    'W6T_w6t-compass-trio-a01-t1-tf4.json': ('w6t', PRIVATE / 'w6t-c02-t1-tf4'),
    'CH_ch-los-platos-02-tf4.json': ('ch', PRIVATE / 'chatgpt/CH/stock-03-gated-tf4'),
    'CV_cv-poco-raid-1s-03-tf4.json': ('cv', PRIVATE / 'chatgpt/CV/cv-poco-raid-1s-03-tf4'),
    'CV_cv-poco-raid-5s-03-tf4.json': ('cv', PRIVATE / 'chatgpt/CV/cv-poco-raid-5s-03-tf4'),
    'CM_cm-b2b-plaza-c01-t1-tf4.json': ('w6t', PRIVATE / 'w6t-dlc-c02-t1-tf4'),
    'CM_cm-b2b-plaza-s01-t1-tf4.json': ('w6t', PRIVATE / 'w6t-dlc-02-t1-tf4'),
    'CM_cm-k1b-mossui-c01-t1-tf4.json': ('w6t', PRIVATE / 'w6t-dlc-c02-t1-tf4'),
    'CM_cm-k1b-mossui-s01-t1-tf4.json': ('w6t', PRIVATE / 'w6t-dlc-02-t1-tf4'),
    'W6D_w6t-compass-double-ds01-t1-tf4.json': ('w6t', PRIVATE / 'w6t-c-ds01-t1-tf4'),
    'DK_katy_cortondo_01-tf4.json': ('dk', PRIVATE / 'chatgpt/DK/release/w6t-league-01-tf4/stock'),
}


def ingredient_key(control):
    keys = [k for k in control if k.endswith('_ingredient')]
    if len(keys) != 1:
        raise ValueError(f'expected one ingredient, got {keys}')
    return keys[0]


def run():
    out = []
    for name, (kind, base) in HELD.items():
        src = HERE / name
        if not src.is_file() or not base.is_dir():
            out.append({'control': name, 'skipped': 'missing control or base stage'})
            continue
        c = json.loads(src.read_text(encoding='utf-8'))
        key = ingredient_key(c)
        sv = (base.parent.name + '-' + base.name if base.name in ('stock', 'compass') else base.name) + '-sv'
        if not (O.OUT / sv / 'sv-manifest.json').is_file():
            O.build(kind, base, sv)
        r = O.check(sv)
        label = c['label'] + '-sv'
        if len(label) > 32:                       # QA labels are [a-z0-9-]{1,32}
            label = label.replace('compass-double', 'c-double')
        assert len(label) <= 32, label
        ctl = {k: v for k, v in c.items() if k != key}
        ctl['label'] = label
        base_spec0 = json.loads((HERE / name.replace('.json', '-spec.json')).read_text(encoding='utf-8'))
        runner = next(Path(x).stem for x in base_spec0['command'] if x.endswith('.py') and 'BF_' not in x)
        layer = {'W6T_trainers': 'W6T_trainers', 'CH_services': 'CH_services', 'CV_raids': 'CV_raids',
                 'DK_run': 'DK_run', 'W6C_run': 'W6C_layer'}[runner]
        ctl['w24_sv_ingredient'] = {'base_key': key, 'base_layer': layer, 'base': c[key], 'sv': sv}
        plan = HERE / f'W24_{label}.json'
        spec = HERE / f'W24_{label}-spec.json'
        plan.write_text(json.dumps(ctl, indent=2) + '\n', encoding='utf-8')
        base_spec = json.loads((HERE / name.replace('.json', '-spec.json')).read_text(encoding='utf-8'))
        spec.write_text(json.dumps({
            'label': f'paldea-unified-za-{label}',
            'purpose': (f'W24 -sv: {base_spec.get("label")} with its authored NPCs drawn by the converted SV '
                        f'characters (W24_convert2: SV models + SV own / personality animation on a Z-A NPC graph). '
                        f'Same inputs, captures and stop as the held -tf4 control; same prerequisites. '
                        f'{r["npcs"]} NPCs converted, {r["unconverted"]} unchanged. Read: SV-looking trainers / staff '
                        f'idle, turn to talk, SV throw/command/lose poses in battle; compare with the -tf4 frames.'),
            'cwd': HERE.as_posix(), 'timeout_seconds': min(int(base_spec.get('timeout_seconds', 2400)), 3600),
            'command': [PY, '-B', (HERE / 'W24_sv_run.py').as_posix(), plan.as_posix()],
            'env': {'PYTHONIOENCODING': 'utf-8'}}, indent=2) + '\n', encoding='utf-8')
        lint = subprocess.run([PY, '-B', str(HERE / 'BF_spec_lint.py'), str(spec)], capture_output=True, text=True)
        out.append({'spec': spec.name, 'sv_stage': sv, 'npcs': r['npcs'], 'unconverted': r['unconverted'],
                    'lint': lint.stdout.strip() or lint.stderr.strip()[-200:]})
    return out


if __name__ == '__main__':
    print(json.dumps(run(), indent=1))
