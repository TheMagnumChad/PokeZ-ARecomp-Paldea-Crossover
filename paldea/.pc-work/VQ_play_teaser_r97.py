"""VQ97: play route revision 2 = the showable teaser composition vhn-200ta/b, played by hand (the USER runs it).

  VQ_play_teaser_r97.py [--mat a|b] [--hz 120] [--force]      (what 'Play Paldea Teaser Day.cmd' calls)

Composition (the core spec vhn-200t<mat>-core-spec.json on base vhn-g-9c6487f908, so it is the reviewed stack exactly):
10:00 court site start (site-vq-court-75), the 85c2s ground (vy85), Nemona's ball pose (xu-nemona-ball-01), the
Sprigatito material (a = xr-spr-mat-01, b = xr-spr-mat-01l; default = gates/spr-mat.json 'winner', else a),
VH_POST_BATTLE=1, VH_COMPASS=1, pc6gc on za-mh-75. QA-only switches are dropped as in VQ_play_teaser.
Gate: vhn-91fxs2 (the site-start proof) must have a clean receipt and gates/site-vq-court-75.json must say go; otherwise
this prints why and runs the previous route (VQ_play_teaser.py, unchanged). The rest (slot lease, visible session,
settings, waiting for the window) is VQ_play_teaser's own --inside.
"""
import json
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import VQ_play_teaser as T  # noqa: E402

VH = Path('D:/Games/Paldea/temp/vh')
QA = Path('D:/Games/Paldea/pc-agent-20261114/private/unified-za-qa')
PROOF = 'vhn-91fxs2'


def gate_ok():
    import WF_site_save as WF
    r = QA / PROOF / 'receipt.json'
    if not r.is_file():
        return f'{PROOF} has not run yet'
    if not WF.run_ok(json.loads(r.read_text(encoding='utf-8'))):
        return f'{PROOF} did not pass'
    if not T.site_ready():
        return f'gates/site-{T.SITE}.json does not say go'
    return None


def variant(argv):
    if '--mat' in argv:
        return argv[argv.index('--mat') + 1]
    g = T.GATES / 'spr-mat.json'
    return json.loads(g.read_text(encoding='utf-8')).get('winner', 'a') if g.is_file() else 'a'


def make_spec(mat, hz):
    core = json.loads((VH / f'vhn-200t{mat}-core-spec.json').read_text(encoding='utf-8'))
    plan = json.loads(Path(core['command'][-1]).read_text(encoding='utf-8'))
    label = 'vhn-9p' + time.strftime('%d%H%M')
    snap = Path(core['command'][-2]).parent
    (snap / f'{label}.json').write_text(json.dumps(dict(plan, label=label), indent=1), encoding='utf-8')
    e = {k: v for k, v in core['env'].items() if k not in T.QA_KEYS}
    e['VH_EXTRA'] = ';'.join([x for x in e['VH_EXTRA'].split(';') if 'vq-wh-' not in x and 'wh-overlay/' not in x] + [T.PC])
    e.update(LARECOMP_APP_MEMORY_MB='6336', VP_TEST_HOST='za-mh-75', VQ_PLAY_MODE='teaser', LARECOMP_GFAST_ALL='1')
    if hz == 120:
        e.update(VP_TEST_HOST='za-mh-80', LARECOMP_HFR='120')
    vh = dict(core, label=label, env=e, purpose=f'VQ97 manual play of vhn-200t{mat} by the user',
              command=core['command'][:2] + [str(snap / 'run2.py'), str(snap / f'{label}.json')])
    play = {'label': label, 'purpose': f'VQ97 manual play (200t{mat}, {hz} Hz) by the user', 'cwd': str(HERE).replace('\\', '/'),
            'timeout_seconds': 3600, 'command': [T.PY, '-B', str(HERE / 'VQ_play_teaser.py').replace('\\', '/'), '--inside',
                                                 str(T.OUT / f'{label}-vh-spec.json').replace('\\', '/')], 'env': {}}
    T.OUT.mkdir(parents=True, exist_ok=True)
    (T.OUT / f'{label}-vh-spec.json').write_text(json.dumps(vh, indent=1), encoding='utf-8')
    (T.OUT / f'{label}-spec.json').write_text(json.dumps(play, indent=1), encoding='utf-8')
    return label


def main(argv):
    hz = 120 if '--hz' in argv and argv[argv.index('--hz') + 1] == '120' else 60
    why = None if '--force' in argv else gate_ok()
    if why:
        print(f'The new daylight teaser is not offered yet ({why}); starting the previous teaser instead.', flush=True)
        return T.main([a for a in argv if a not in ('--mat', 'a', 'b')])
    host = 'za-mh-80' if hz == 120 else 'za-mh-75'
    g = T.GATES / f'gate-{host}.json'
    if '--force' not in argv and not (g.is_file() and json.loads(g.read_text(encoding='utf-8')).get('go')):
        print(f'The test build for this ({host}) has not passed its checks yet. Use "Play Paldea Shared Build.cmd" meanwhile.')
        return 2
    label = make_spec(variant(argv), hz)
    r = subprocess.call([T.PY, '-B', T.SLOT, str(T.OUT / f'{label}-spec.json')], cwd=str(HERE))
    if r == 75:
        print('A native test holds the slot (or a game is already running). Nothing was started; try again later.')
    return r


if __name__ == '__main__':
    raise SystemExit(main(sys.argv[1:]))
