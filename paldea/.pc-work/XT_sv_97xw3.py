"""XT round 25: vhn-97xw3 = vhn-97xw2 (unchanged) + xt-sv-audio-stage1b, for AFTER 97xw2 has run.
Stage1b rewrites the same p1_bk block scenes as stage1, so 97xw2's compose layer (xt-bkc-90h5-xt) is swapped for a new
one, xt-bkc-90h5-xt1b, composed over 97xw2's stack + stage1b, mounted last. VY audit -> temp/xt/r25-audit-97xw3.txt.
Usage: XT_sv_97xw3.py
"""
import json, subprocess, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
PY = sys.executable
VH = Path('D:/Games/Paldea/temp/vh')
PRIV = Path('D:/Games/Paldea/pc-agent-20261114/private')
XT = Path('D:/Games/Paldea/temp/xt')
LAB = 'vhn-97xw3'
S1B = (PRIV / 'xt-sv-audio-stage1b/xt-sv-audio-stage1b.json').as_posix()
BKC = PRIV / 'xt-bkc-90h5-xt1b'


def tool(*a):
    r = subprocess.run([PY, '-B', *map(str, a)], capture_output=True, text=True)
    return r.returncode, r.stdout + r.stderr


def main():
    s = json.loads((VH / 'vhn-97xw2-spec.json').read_text(encoding='utf-8'))
    layers = [x for x in s['env']['VH_EXTRA'].split(';') if 'xt-bkc-90h5-xt/' not in x] + [S1B]
    probe = VH / 'xt-bkc-97xw3-probe-spec.json'
    s['env']['VH_EXTRA'] = ';'.join(layers)
    probe.write_text(json.dumps(s))
    if not BKC.exists():
        rc, out = tool(HERE / 'VY_bk_compose.py', 'build', probe, BKC)
        print('compose', rc, out.strip()[-200:].replace('\n', ' | '))
    s['env']['VH_EXTRA'] += ';' + (BKC / 'xt-bkc-90h5-xt1b.json').as_posix()
    probe.write_text(json.dumps(s))
    rc, out = tool(HERE / 'VY_bk_compose.py', 'audit', probe)
    probe.unlink()
    (XT / 'r25-audit-97xw3.txt').write_text(out)
    print('audit:', len(out.splitlines()), 'rows,', 'LOST present' if 'LOST' in out else 'no LOST')
    plan_old = Path(s['command'][-1])
    plan = json.loads(plan_old.read_text(encoding='utf-8'))
    plan['label'] = s['label'] = LAB
    plan['purpose'] = s['purpose'] = ('XT Stage 1b, after vhn-97xw2: same court travel/idle + xt-sv-audio-stage1b '
        '(PALDEA_ENV_1B.bnk in startup slot 8; 108 XT_SV_BASE_SILENCE ring zones) under xt-bkc-90h5-xt1b. Grep '
        'romfs-reads.log for Switch/PALDEA_ENV.bnk and Switch/PALDEA_ENV_1B.bnk after ENV.bnk.')
    new_plan, spec = plan_old.parent / f'{LAB}.json', VH / f'{LAB}-spec.json'
    assert not new_plan.exists() and not spec.exists(), LAB
    new_plan.write_text(json.dumps(plan, indent=1))
    s['command'] = s['command'][:-1] + [new_plan.as_posix()]
    spec.write_text(json.dumps(s, indent=1))
    res = {t: tool(HERE / t, spec) for t in ('BF_spec_lint.py', 'VY_preflight.py', 'VY_layer_collide.py')}
    for t, (rc, out) in res.items():
        print(t, rc, out.strip()[-200:].replace('\n', ' '))
    if res['BF_spec_lint.py'][0] or res['VY_preflight.py'][0]:
        spec.unlink(); new_plan.unlink(); print(LAB, 'REMOVED (failed)')
    else:
        print(spec)


if __name__ == '__main__':
    main()
