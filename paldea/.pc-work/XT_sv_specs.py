"""XT round 22: Stage 0 / Stage 1 SV-audio specs for the Wwise trace host (static; written, checked, NOT queued).
Both = VY's vhn-85x4 (court travel: map, fly, Down, confirm -> travel_position 2521.1,27.5,-729.3, seed vq-bis-b-01),
no walking, stop 12000, LARECOMP_LOG_WWISE=1, VP_TEST_HOST = HOST (placeholder: VX packages XT_wwise_trace with the
wild cap under this label; lint/preflight below run on a copy with za-mh-75, the current host).
  vhn-97xw0  control: the 85x4 stack unchanged. Expect no 'post <f> cbc2cbf4' and no PALDEA_ENV load line.
  vhn-97xw1  Stage 1: + private/xt-sv-audio-stage1 (init list + bed zones + PALDEA_ENV.bnk from the slot job)
            + private/xt-bkc-xtw1 (VY_bk_compose of the stack incl. stage1, mounted last).
            Assert: the bank-load line for PALDEA_ENV.bnk (LoadBank result 1 = AK_Success; VX's trace patch) and
            '[wwise] post <frame> cbc2cbf4' (XT_SV_BASE_OCEAN, posted by the court's zone), then the bed's music
            play (XT_SV_PLAY_ENV_BASE's Play lives inside that event; no separate post). ce6b8a28 = SV's own
            SET_STATE_BASE_OCEAN is in the bank but no zone posts it, so it will NOT appear.
Refuses to write vhn-97xw1 until PALDEA_ENV.bnk exists in the stage1 layer (run the slot job first) unless --no-bank.
Usage: XT_sv_specs.py [--no-bank]
"""
import json, shutil, subprocess, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
PY = sys.executable
VH = Path('D:/Games/Paldea/temp/vh')
PRIV = Path('D:/Games/Paldea/pc-agent-20261114/private')
HOST = 'za-vx-wwise-01'
STAGE1 = PRIV / 'xt-sv-audio-stage1'
BANK = STAGE1 / 'romfs/audio/wwise/bin/Switch/PALDEA_ENV.bnk'


def make(label, extra_layers, purpose):
    s = json.loads((VH / 'vhn-85x4-spec.json').read_text())
    plan = json.loads(Path(s['command'][-1]).read_text())
    travel = '900:A:10,1850:PLUS:10,2080:Y:10,2280:DOWN:10,2680:A:10,3010:A:10'
    plan.update(label=label, input=travel, stop_frame='12000', capture_frames=[8900, 9300, 10500, 11800])
    plan.pop('function_profile_var', None)
    s['env'].pop('VH_PROFILE', None); s['env'].pop('LARECOMP_LOG_XFB_READS', None)
    s['env'].update(LARECOMP_LOG_WWISE='1', VP_TEST_HOST=HOST)
    if extra_layers:
        s['env']['VH_EXTRA'] = ';'.join(s['env']['VH_EXTRA'].split(';') + extra_layers)
    s['label'] = label
    s['purpose'] = plan['purpose'] = purpose
    snap = Path(s['command'][-1]).parent
    new_plan, spec = snap / f'{label}.json', VH / f'{label}-spec.json'
    assert not new_plan.exists() and not spec.exists(), label
    new_plan.write_text(json.dumps(plan))
    s['command'][-1] = new_plan.as_posix()
    spec.write_text(json.dumps(s, indent=1))
    tmp = VH / f'{label}-checkcopy-spec.json'          # checks run with the current host label
    c = json.loads(spec.read_text()); c['env']['VP_TEST_HOST'] = 'za-mh-75'; c['label'] = label
    tmp.write_text(json.dumps(c, indent=1))
    res = {t: subprocess.run([PY, '-B', str(HERE / t), str(tmp)], capture_output=True, text=True)
           for t in ('BF_spec_lint.py', 'VY_preflight.py', 'VY_layer_collide.py')}
    tmp.unlink()
    for t, r in res.items():
        print(label, t, r.returncode, (r.stdout + r.stderr).strip()[-220:].replace('\n', ' '))
    if res['BF_spec_lint.py'].returncode or res['VY_preflight.py'].returncode:
        spec.unlink(); new_plan.unlink(); print(label, 'REMOVED (failed)')
    return spec


if __name__ == '__main__':
    no_bank = '--no-bank' in sys.argv
    make('vhn-97xw0', [], 'XT Stage 0 control: vhn-85x4 court landing, idle, Wwise trace on, no SV audio layer. '
                         'Expect no XT_SV_BASE_OCEAN post (cbc2cbf4) and no PALDEA_ENV.bnk load.')
    assert no_bank or BANK.exists(), 'run the slot job XT_sv_bank.py build first'
    stage1 = (STAGE1 / 'xt-sv-audio-stage1.json').as_posix()
    probe = VH / 'vhn-97xw1-stack-spec.json'                      # stack for the compose tool (not a run spec)
    s = json.loads((VH / 'vhn-85x4-spec.json').read_text())
    s['env']['VH_EXTRA'] += ';' + stage1
    probe.write_text(json.dumps(s))
    bkc = PRIV / 'xt-bkc-xtw1'
    if not bkc.exists():
        r = subprocess.run([PY, '-B', str(HERE / 'VY_bk_compose.py'), 'build', str(probe), str(bkc)], capture_output=True, text=True)
        print('compose', r.returncode, r.stdout.strip()[-300:].replace('\n', ' | '))
    s['env']['VH_EXTRA'] += ';' + (bkc / 'xt-bkc-xtw1.json').as_posix()          # audit the final stack (compose last)
    probe.write_text(json.dumps(s))
    r = subprocess.run([PY, '-B', str(HERE / 'VY_bk_compose.py'), 'audit', str(probe)], capture_output=True, text=True)
    (Path('D:/Games/Paldea/temp/xt') / 'r22-audit-xtw1.txt').write_text(r.stdout + r.stderr)
    print('audit', 'LOST' in r.stdout and 'LOST lines present' or 'no LOST line', len(r.stdout.splitlines()), 'bk rows')
    probe.unlink()
    make('vhn-97xw1', [stage1, (bkc / 'xt-bkc-xtw1.json').as_posix()],
         'XT Stage 1: vhn-85x4 court landing, idle, Wwise trace on, + xt-sv-audio-stage1 (PALDEA_ENV.bnk v145 '
         'converted from the player\'s Violet COMMON/ENV at install, startup list slot 7, 369 SV bed zones) + '
         'xt-bkc-xtw1 composed block scenes last. Assert the PALDEA_ENV.bnk load line and [wwise] post <f> cbc2cbf4 '
         '(XT_SV_BASE_OCEAN at the court); then the user listens for SV\'s sea bed.')
