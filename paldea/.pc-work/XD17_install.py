"""XD17: XD's install steps from the PLAYER's own copies (XD_steps_overlay.json). Every XD builder runs unchanged; its fixed
private paths are rebound in-process (the XN_player_steps pattern):
  workspace  W = sv_source.selected().workspace(private)  (= {private}/{ws}); every XD output goes to W/xd/<layer>
  edition    XD16_edition.apply(): JIMEN = Great Tusk (Scarlet) or Iron Treads (Violet); the 'violet' image = the copy
  served     W/xd/served-01/romfs: hard links (copy if linking fails) of the dependency steps' romfs trees, later step
             wins, in SERVED order. It replaces the dev-only candidate group (cgroup@...) and shared-build pin the
             builders read on this PC. Stock files fall through to the player's Z-A copy (X7.Served / W6C_build._za).
Steps (each refuses an existing target, as its builder does):
  served         -> xd/served-01
  scale03        XD8_titan_scale3 stage              -> xd/titan-scale-03
  scale03c       XD10_collide                        -> xd/titan-scale-03c
  scale03d       XD11_interact                       -> xd/titan-scale-03d
  scale04        XD14_titans scale                   -> xd/titan-scale-04  (xr-interact-01 + xr-titan-clips-01)
  scale05        XD15_titans scale                   -> xd/titan-scale-05
  herba          XD11_talk stage --mode herba        -> xd/herba-grant-01
  talk           XD11_talk stage --mode full         -> xd/titan-talk-01
  pins           XD14_titans pins                    -> xd/titan-pins-01  (reads xg-release-reference/pins)
  event          XD17_tables event                   -> xd/event-provider-01 (VX contract provider; no romfs blua)
  legends        XD13_legends stage                  -> xd/legends-arven-02 (assets + tables; its trigger rows are
                                                        composed at mount over the served stack, as on this PC)
usage: XD17_install.py stage STEP [--root DIR] | plan"""
import json
import os
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True

PRIVATE = Path('D:/Games/Paldea/pc-agent-20261114/private')
# dependency outputs merged into served-01, first = lowest priority (later wins); paths relative to {private}, {ws}/{profile} expanded
SERVED = ['w12/{ws}mods/w12-sv-pokemon-02', 'w12/{ws}mods/w12-sv-pokemon-qb-textures-01', 'w19/{ws}{profile}/items-07',
          'w9/staging/paldea-boss-swap-bcfg/overlay', 'w9/staging/paldea-bosses/overlay', 'un/titans-06-{profile}']
OUT = {'served': 'served-01', 'scale03': 'titan-scale-03', 'scale03c': 'titan-scale-03c', 'scale03d': 'titan-scale-03d',
       'scale04': 'titan-scale-04', 'scale05': 'titan-scale-05', 'herba': 'herba-grant-01', 'talk': 'titan-talk-01',
       'pins': 'titan-pins-01', 'event': 'event-provider-01', 'legends': 'legends-arven-02', 'gate': 'gc-zero-gate-01'}


def context(root=None):
    import XD16_edition as E
    ed, src = E.edition(sys.argv)
    ws = Path(root) if root else src.workspace(PRIVATE)
    ws_rel = '' if root else os.path.relpath(ws, PRIVATE).replace('\\', '/') + '/'
    E.apply(ed, src)
    return ed, src, ws, ws_rel


def expand(p, ws_rel):
    return PRIVATE / p.replace('{ws}', ws_rel).replace('{profile}', os.environ.get('W21_PROFILE', 'stock'))


def link_tree(src, dst):
    n = 0
    for p in src.rglob('*'):
        if p.is_file():
            t = dst / p.relative_to(src)
            t.parent.mkdir(parents=True, exist_ok=True)
            if t.exists():
                t.unlink()
            try:
                os.link(p, t)
            except OSError:
                shutil.copyfile(p, t)
            n += 1
    return n


def served(ws, ws_rel):
    out = ws / 'xd' / OUT['served']
    if out.exists():
        raise SystemExit(f'{out} exists')
    used = []
    for rel in SERVED:
        base = expand(rel, ws_rel)
        if not base.exists():
            raise SystemExit(f'missing dependency output {base}')
        trees = [base / 'romfs'] if (base / 'romfs').is_dir() else sorted(base.rglob('romfs'))
        for t in trees:
            used.append([str(t), link_tree(t, out / 'romfs')])
    (out / 'group.json').write_text(json.dumps({'layers': [u[0] for u in used], 'files': used, 'kind': 'xd-served'},
                                               indent=1), encoding='utf-8')
    print(out, sum(u[1] for u in used))


def rebind(ws, ws_rel):
    """Point every XD module's fixed private paths at the workspace (W/xd/...) and the served group."""
    xd = ws / 'xd'
    grp = xd / OUT['served']
    import XD8_titan_scale3 as T3
    T3.xd_group = lambda: grp
    T3.pin_roots = lambda: []
    T3.OUT = xd / OUT['scale03']
    import XD10_collide as C
    C.SRC, C.OUT = xd / OUT['scale03'], xd / OUT['scale03c']
    import XD11_interact as I
    I.SRC, I.OUT = xd / OUT['scale03c'], xd / OUT['scale03d']
    import XD10_phase2 as P
    P.GROUP = grp
    import XD11_talk as K
    K.OUTS = {'herba': xd / OUT['herba'], 'full': xd / OUT['talk']}
    import XD14_titans as X14
    X14.SRC, X14.OUT = xd / OUT['scale03d'], xd / OUT['scale04']
    X14.XR_INTERACT, X14.XR_CLIPS = PRIVATE / 'xr-interact-01', PRIVATE / 'xr-titan-clips-01'
    X14.PIN_OUT = xd / OUT['pins']
    X14.GC_OUT = xd / OUT['gate']           # GC_BASE stays the GC stage (reference-only until GC has an install step)
    import XD15_titans as X15
    X15.SRC, X15.OUT, X15.HERBA = xd / OUT['scale04'], xd / OUT['scale05'], xd / OUT['herba']
    import XD17_tables as T
    from hashlib import sha256
    T.OUT = xd / OUT['event']
    op = sorted(expand('ek5-player/{ws}ek5-tf21/overlay', ws_rel).rglob('event_ik.blua'))   # the installed opening
    if op:
        T.OPENING, T.OPENING_SHA = op[0], sha256(op[0].read_bytes()).hexdigest()
    T.COMPOSED = xd / 'no-dev-composition'          # dev composition list is this PC's; the install composer runs VX's
    import XD12_legends as L1
    import XD13_legends as L2
    L1.PACKS = PRIVATE / 'w24/chars3g-full-02'
    L1.STAGE = L2.STAGE = xd / OUT['legends']


def stage(step, root=None):
    ed, src, ws, ws_rel = context(root)
    print(f'XD17: {step} for {ed} -> {ws / "xd" / OUT[step]}')
    if step == 'served':
        return served(ws, ws_rel)
    rebind(ws, ws_rel)
    if step == 'scale03':
        sys.argv = ['XD8_titan_scale3.py', 'stage', '--group', str(ws / 'xd' / OUT['served']),
                    '--out', str(ws / 'xd' / OUT['scale03'])]
        import runpy
        return runpy.run_module('XD8_titan_scale3', run_name='__main__')
    if step in ('scale03c', 'scale03d'):                 # direct main(): module constants stay rebound
        import XD10_collide as C
        import XD11_interact as I
        m = C if step == 'scale03c' else I
        sys.argv = [step, '--src', str(m.SRC), '--out', str(m.OUT)]
        return m.main()
    if step in ('herba', 'talk'):
        import XD11_talk as K
        mode = 'herba' if step == 'herba' else 'full'
        sys.argv = ['XD11_talk.py', 'stage', '--mode', mode, '--group', str(ws / 'xd' / OUT['served']),
                    '--out', str(K.OUTS[mode])]
        return K.main()
    if step == 'scale04':
        import XD14_titans as X14
        return X14.scale()
    if step == 'scale05':
        import XD15_titans as X15
        return X15.scale()
    if step == 'pins':
        import XD14_titans as X14
        X14.PRIV = PRIVATE          # pins read xg-map-pins-03 / xg-travel-unlock-07 (XG's reference layers)
        return X14.pins()
    if step == 'gate':
        import XD14_titans as X14
        return X14.gate()
    if step == 'event':
        import XD17_tables as T
        return T.event()
    if step == 'legends':
        import XD13_legends as L2
        sys.argv = ['XD13_legends.py', 'stage']
        return L2.main()
    raise SystemExit(f'unknown step {step}')


def main():
    a = sys.argv[1:]
    if a[0] == 'plan':
        print(json.dumps({'outputs': {k: f'{{ws}}xd/{v}' for k, v in OUT.items()}, 'served_from': SERVED}, indent=1))
    elif a[0] == 'stage':
        stage(a[1], a[a.index('--root') + 1] if '--root' in a else None)
    else:
        raise SystemExit(__doc__)


if __name__ == '__main__':
    main()
