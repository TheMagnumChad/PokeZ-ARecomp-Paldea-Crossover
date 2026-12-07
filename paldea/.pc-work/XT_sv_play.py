"""XT round 23: SV Stage 1 beds in the user's play session and in one plain hidden run (static; nothing launched here).
  XT_sv_play.py compose     build private/xt-bkc-90h5-xt = VY_bk_compose of VQ's play stack (vhn-90h5 + vq-wh-pc|pc6gc)
                            + xt-sv-audio-stage1 (once). (85c2's stack hangs on travel, r24.)
  XT_sv_play.py spec        write vhn-97xw2 (hidden QA run, NO trace switches): VQ's play base (vhn-90h5 layers,
                            overlay vhn-g-6796b7e885, pc6gc, APP 6336, GFAST_ALL, za-mh-75) + stage1 + composed bk last;
                            court travel (map, fly, Down, confirm), idle, stop 12000; lint + preflight + VY audit
  XT_sv_play.py play [args]  what 'Play Paldea Teaser.cmd' does (VQ_play_teaser.main: GO gate, ordinary slot lease,
                            refusal while a native test holds the slot), with the two XT layers appended to the session
Proof without the Wwise trace (after 97xw2): romfs-reads.log lists the startup banks in list order
(BGM ME COMMON DEMO UI VIB ENV ...), so a 'audio/wwise/bin/Switch/PALDEA_ENV.bnk' line right after ENV.bnk proves the list
is honoured; reads reaching the file's end (offset+length = bank size) mean the header was accepted (Wwise stops at a
wrong BKHD version; inferred). The loose init file shows as 'world/ik_data/audio/engine/init_settings/...' lines.
"""
import json, subprocess, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
PY = sys.executable
VH = Path('D:/Games/Paldea/temp/vh')
PRIV = Path('D:/Games/Paldea/pc-agent-20261114/private')
STAGE1 = (PRIV / 'xt-sv-audio-stage1/xt-sv-audio-stage1.json').as_posix()
BKC = PRIV / 'xt-bkc-90h5-xt'                      # r24: 85c2's terrain stack hangs on travel; VQ plays 90h5's
LAYERS = [STAGE1, (BKC / 'xt-bkc-90h5-xt.json').as_posix()]
LAB = 'vhn-97xw2'


def compose():
    import VQ_play_teaser as V
    s = json.loads(V.BASE_SPEC.read_text())               # vhn-90h5 + vq-wh-pc|pc6gc, as VQ's play session mounts it
    s['env']['VH_EXTRA'] = ';'.join([x for x in s['env']['VH_EXTRA'].split(';') if 'vq-wh-' not in x and 'wh-overlay/' not in x]
                                    + [V.PC, STAGE1])
    probe = VH / 'xt-bkc-90h5-probe-spec.json'
    probe.write_text(json.dumps(s))
    if not BKC.exists():
        r = subprocess.run([PY, '-B', str(HERE / 'VY_bk_compose.py'), 'build', str(probe), str(BKC)], capture_output=True, text=True)
        print('compose', r.returncode, r.stdout.strip()[-200:].replace('\n', ' | '))
    s['env']['VH_EXTRA'] += ';' + LAYERS[1]
    probe.write_text(json.dumps(s))
    r = subprocess.run([PY, '-B', str(HERE / 'VY_bk_compose.py'), 'audit', str(probe)], capture_output=True, text=True)
    probe.unlink()
    (Path('D:/Games/Paldea/temp/xt') / 'r24-audit-90h5.txt').write_text(r.stdout + r.stderr)
    print('audit:', len(r.stdout.splitlines()), 'bk rows,', 'LOST present' if 'LOST' in r.stdout else 'no LOST')


def spec():
    import VQ_play_teaser as V
    s = json.loads(V.BASE_SPEC.read_text(encoding='utf-8'))
    plan = json.loads(Path(s['command'][-1]).read_text(encoding='utf-8'))
    travel = '900:A:10,1850:PLUS:10,2080:Y:10,2280:DOWN:10,2680:A:10,3010:A:10'
    plan.update(label=LAB, input=travel, stop_frame='12000', capture_frames=[8900, 9300, 10500, 11800], trace_reads=True)
    plan.pop('function_profile_var', None)
    e = {k: v for k, v in s['env'].items() if k not in ('LARECOMP_WH_HEAP_TRACE', 'LARECOMP_LOG_XFB_READS', 'VH_PROFILE')}
    e['VH_EXTRA'] = ';'.join([x for x in e['VH_EXTRA'].split(';') if 'vq-wh-' not in x and 'wh-overlay/' not in x]
                             + [V.PC] + LAYERS)
    e.update(VH_OVERLAY=f'vhn-g-{V.B}', LARECOMP_APP_MEMORY_MB='6336', VP_TEST_HOST='za-mh-75', LARECOMP_GFAST_ALL='1')
    snap = VH / f'snap-{V.B}'
    new_plan, out = snap / f'{LAB}.json', VH / f'{LAB}-spec.json'
    assert not new_plan.exists() and not out.exists(), LAB
    plan['purpose'] = s['purpose'] = ('XT Stage 1 bank-load proof without the trace: VQ play base + xt-sv-audio-stage1 + '
        'xt-bkc-85c2-xt, court travel, idle. Grep romfs-reads.log for Switch/PALDEA_ENV.bnk after ENV.bnk.')
    new_plan.write_text(json.dumps(plan, indent=1))
    s.update(label=LAB, env=e, command=s['command'][:2] + [(snap / 'run2.py').as_posix(), new_plan.as_posix()])
    out.write_text(json.dumps(s, indent=1))
    res = {t: subprocess.run([PY, '-B', str(HERE / t), str(out)], capture_output=True, text=True)
           for t in ('BF_spec_lint.py', 'VY_preflight.py', 'VY_layer_collide.py')}
    for t, r in res.items():
        print(t, r.returncode, (r.stdout + r.stderr).strip()[-200:].replace('\n', ' '))
    if res['BF_spec_lint.py'].returncode or res['VY_preflight.py'].returncode:
        out.unlink(); new_plan.unlink(); print(LAB, 'REMOVED (failed)')
    else:
        print(out)


def play(argv):
    import VQ_play_teaser as V
    bank = PRIV / 'xt-sv-audio-stage1/romfs/audio/wwise/bin/Switch/PALDEA_ENV.bnk'
    if not bank.exists() or not BKC.exists():
        print('The SV sound bank has not been built yet, so this session is not offered. Nothing was started.')
        return 2
    make = V.make_spec

    def with_layers(mode, hz, legacy=False, terrain=False):
        label = make(mode, hz, legacy, terrain)
        p = V.OUT / f'{label}-vh-spec.json'
        s = json.loads(p.read_text(encoding='utf-8'))
        s['env']['VH_EXTRA'] = ';'.join(s['env']['VH_EXTRA'].split(';') + LAYERS)
        s['env']['VQ_PLAY_MODE'] = s['env'].get('VQ_PLAY_MODE', 'teaser') + '+xt-sv-beds'
        p.write_text(json.dumps(s, indent=1), encoding='utf-8')
        return label
    V.make_spec = with_layers
    return V.main(argv)


if __name__ == '__main__':
    cmd = sys.argv[1]
    if cmd == 'compose':
        compose()
    elif cmd == 'spec':
        spec()
    elif cmd == 'play':
        raise SystemExit(play(sys.argv[2:]))
