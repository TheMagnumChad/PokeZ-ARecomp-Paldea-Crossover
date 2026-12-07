"""W6H: plain (non -sv) -tf7 replacement controls and specs for the held -tf6 runs (W6C Fix 7 base, w6c-09).

Each -tf6 control is cloned into a NEW file with a fresh '-tf7' label. Stage names in the ingredient move to -tf7,
every digest pin is recomputed from the -tf7 stage on D:, the stop is capped at 15800 (process freezes seen at
~f16017 / f16657), captures stay <= 18 and before stop - 100, and inputs past the stop are dropped. The spec gets
the new label, the --tf7 runner flag and a W6H hold note. Existing files are never overwritten.

W25 and W25b write their own -tf7 controls (W25_run.py / W25b_run.py --tf7 --specs[-menu]); DZ's control comes
from W25_glaseado.py --tf7 (dz-controls); EC's from EC_dlc_trainers.py --tf7 (relabelled here).

    python -B W6H_specs.py            write the clones, BF-lint every -tf7 spec, print the run list
"""
import copy
import hashlib
import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
PY = 'C:/Users/sjbel/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe'
PRIVATE = Path('D:/Games/Paldea/pc-agent-20261114/private')
DK = PRIVATE / 'chatgpt/DK/release'
STOP = 15800
HOLD = ('W6H -tf7 (Fix 7: placed trainers carry placementNpcInfo {trainerId, battleAreaId}; W6T base on W6C -09). '
        'Hold until w6c-yng1-a10 shows a trainer battle with party. ')

# -tf6 control -> new -tf7 control file name (same prefix)
CLONES = ['W6T_w6t-trio-a02-t1-tf6', 'W6T_w6t-compass-trio-a01-t1-tf6', 'W6D_w6t-compass-double-ds01-t1-tf6',
          'CM_cm-b2b-plaza-c01-t1-tf6', 'CM_cm-b2b-plaza-s01-t1-tf6', 'CM_cm-k1b-mossui-c01-t1-tf6',
          'CM_cm-k1b-mossui-s01-t1-tf6', 'DK_katy_cortondo_01-tf6', 'DW_katy_court_a01-tf6']
GENERATED = ['W25_w25-medali-a01-tf7', 'W25_w25-esp-a01-tf7', 'W25_w25-esp-b01-tf7', 'W25_w25-tulip-c01-tf7',
             *(f'W25b_w25b-{g}-a01-tf7' for g in ('normal', 'kusa', 'denki', 'mizu', 'mushi', 'ghost')),
             'W25b_w25c-normal-a01-tf7', 'W25b_w25c-ghost-a01-tf7', 'W25b_w25c-mizu-a01-tf7']


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def tf7(value):
    if isinstance(value, str):
        return value.replace('-tf6', '-tf7')
    if isinstance(value, list):
        return [tf7(v) for v in value]
    if isinstance(value, dict):
        return {k: tf7(v) for k, v in value.items()}
    return value


def trim(plan):
    stop = min(plan['stop_frame'], STOP)
    # Taps within 100 frames of the new stop are dropped (as in W6C a10: the late second-talk taps go).
    events = [e for e in plan['input'].split(',') if e and int(e.split(':')[0]) < stop - 100]
    caps = [c for c in plan['capture_frames'] if c <= stop - 100]
    while len(caps) > 18:
        caps.pop(len(caps) // 2)
    return dict(plan, stop_frame=stop, capture_frames=caps, input=','.join(events))


def repin(plan, old):
    ing = plan['w6t_ingredient']
    if 'league_sha256' in ing:
        stage = ing.get('league_stage', 'w6t-league-01-tf7')
        old_stage = old['w6t_ingredient'].get('league_stage', 'w6t-league-01-tf6')
        prof = ing['league_profile']
        if old['w6t_ingredient']['league_sha256'] != sha(DK / old_stage / prof / 'manifest.json'):
            raise ValueError(f'{plan["label"]}: league pin formula does not reproduce the -tf6 control')
        ing['league_sha256'] = sha(DK / stage / prof / 'manifest.json')
    if 'platform_sha256' in ing:
        old_stage = old['w6t_ingredient']['league_stage']
        if old['w6t_ingredient']['platform_sha256'] != sha(DK / old_stage / 'platforms/manifest.json'):
            raise ValueError(f'{plan["label"]}: platform pin formula does not reproduce the -tf6 control')
        ing['platform_sha256'] = sha(DK / ing['league_stage'] / 'platforms/manifest.json')
    unknown = [k for k in ing if k.endswith('sha256') and k not in ('league_sha256', 'platform_sha256')]
    if unknown:
        raise ValueError(f'{plan["label"]}: unhandled pins {unknown}')
    return plan


def spec_for(old_spec, label, control_path, *, purpose):
    cmd = [str(control_path).replace('\\', '/') if i and old_spec['command'][i - 1] == '--run' else
           ('--tf7' if a == '--tf6' else a) for i, a in enumerate(old_spec['command'])]
    if '--tf7' not in cmd and cmd[2].endswith(('W24_sv_run.py', 'EC_dlc_trainers.py', 'W25_glaseado.py')):
        raise ValueError(label)
    return dict(old_spec, label=f'paldea-unified-za-{label}', purpose=purpose, command=cmd)


def write_new(path, value):
    if path.exists():
        if json.loads(path.read_bytes()) != value:
            raise FileExistsError(f'{path.name} exists with other content; pick a fresh label')
        return
    path.write_text(json.dumps(value, indent=1) + '\n', encoding='utf-8')


def clone(name):
    old = json.loads((HERE / f'{name}.json').read_bytes())
    old_spec = json.loads((HERE / f'{name}-spec.json').read_bytes())
    plan = repin(trim(tf7(copy.deepcopy(old))), old)
    for key in ('supplied_save_seed', 'qa_save_seed'):
        if key in plan and plan[key] != old[key]:
            raise ValueError(f'{name}: seed changed')       # no chained clone in this set
    new = name.replace('-tf6', '-tf7')
    cpath, spath = HERE / f'{new}.json', HERE / f'{new}-spec.json'
    purpose = HOLD + old_spec['purpose'].replace('Hold until w6c-yng1-a09 shows a battle', 'Was held on a09')
    write_new(cpath, plan)
    write_new(spath, spec_for(old_spec, plan['label'], cpath, purpose=purpose))
    return spath


def ec(label):
    plan = json.loads((PRIVATE / f'chatgpt/EC-tf7/{label}.json').read_bytes())
    plan = trim(dict(plan, label=f'{label}-tf7'))
    old_spec = json.loads((HERE / f'{label}-spec.json').read_bytes())
    cpath, spath = HERE / f'EC_{label}-tf7.json', HERE / f'EC_{label}-tf7-spec.json'
    write_new(cpath, plan)
    write_new(spath, spec_for(old_spec, plan['label'], cpath, purpose=HOLD + old_spec['purpose']))
    return spath


def dz():
    control = PRIVATE / 'w25/dz-controls/dz-glaseado-run-a03-tf7.json'
    plan = json.loads(control.read_bytes())
    if plan['stop_frame'] > STOP or len(plan['capture_frames']) > 18:
        raise ValueError('DZ control over the -tf7 limits')
    old_spec = json.loads((HERE / 'DZ_glaseado-run-a03-tf6-spec.json').read_bytes())
    spath = HERE / 'DZ_glaseado-run-a03-tf7-spec.json'
    purpose = HOLD + old_spec['purpose'].replace('-tf6', '-tf7').replace(
        'Hold until w6c-yng1-a09 shows a battle', 'Was held on a09')
    write_new(spath, spec_for(old_spec, plan['label'], control, purpose=purpose))
    return spath


def lint(spath):
    r = subprocess.run([PY, '-B', str(HERE / 'BF_spec_lint.py'), str(spath)], capture_output=True, text=True,
                       encoding='utf-8', errors='replace')
    return r.returncode, (r.stdout + r.stderr).strip().splitlines()[-1:] or ['']


def main():
    specs = [clone(n) for n in CLONES] + [dz(), ec('ec-carmine'), ec('ec-champion')]
    specs += [HERE / f'{n}-spec.json' for n in GENERATED]
    out, bad = [], 0
    for s in specs:
        code, msg = lint(s)
        bad += code != 0 and not msg[0].startswith('missing seed')     # chained W25 runs seed from their predecessor
        plan = json.loads(Path(json.loads(s.read_bytes())['command'][-1]).read_bytes())
        out.append(dict(spec=s.name, label=plan['label'], stop=plan['stop_frame'],
                        captures=len(plan['capture_frames']), lint=code, msg=msg[0][:120]))
    print(json.dumps(out, indent=1))
    held = Path('D:/Games/Paldea/temp/held-after-yng1-a10.txt')
    if not bad:
        held.write_text(''.join(f'.pc-work/{s.name}\n' for s in specs), encoding='utf-8', newline='\n')
        print(f'{len(specs)} specs -> {held}')
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
