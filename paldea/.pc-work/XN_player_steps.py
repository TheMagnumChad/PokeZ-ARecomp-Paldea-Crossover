"""XN round 37: XN's character layers rebuilt from the PLAYER's own copies (install steps of XN_steps_overlay.json).
New file; every XN builder is used unchanged: its fixed private folder (PRIV) is rebound to the player workspace
(SV_SOURCE.workspace(private), as XW_opening_owned does) and its fixed dev inputs to the player's step outputs.
Inputs: the player's W24 set w24/chars3g-full-02 (W21 step w24-full-cast, opt-in W21_W24_FULL_CAST=1).
  XN_player_steps.py stage STEP [--root DIR]   one step (DIR: scratch root; default the player workspace)
  XN_player_steps.py plan                      steps, builders, inputs (no writes)
Steps (each refuses an existing target, as its builder does):
  chars   XN_char_fix_all.build(set, 'xn-chars-all-03')        composed character fixes (all packs)
  metal   XN_tone_metal metal                                    -> xn-metal-01 (over chars)
  mom     XN_tone_metal mom <XN_MOM_TONE>                        -> xn-mom-tone-c<k> (k = lead's choice, 1..3)
  bake    W24_convert3 (W24_OS_SVFACE=bake, Nemona only) -> XN_overlay (bake-01) -> XN_face_masks (02) ->
          XN_bake_slim (03) -> XN_bake_glint (04, no material dir: 05 drops materials) -> XN_bake_all03 -> xn-bake-05
  hair    XN_haircard build <XN_HAIRCARD> over chars -> XN_haircard2 -> xn-haircard-<k>2
"""
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True
PRIVATE = Path('D:/Games/Paldea/pc-agent-20261114/private')
LIT = "Path('D:/Games/Paldea/pc-agent-20261114/private')"
SET = os.environ.get('XN_PLAYER_SET', 'chars3g-full-02')
NEM = 'tr0040_friend-tr0040_00'
BAKE_SET = 'chars3g-xnbake-p1'                          # W24 set name of the Nemona bake (new; never a dev set)
BAKE_MEMBERS = [f'ik_chara/model_uq/tr4003_00_friendxx/tr4003_00{s}' for s in
                ('.trmbf', '.trmsh', '.trskl', '_lod1.trmbf', '_lod1.trmsh', '_lod2.trmbf', '_lod2.trmsh')] + \
               [f'ik_chara/motion_uq/tr4003_00_friendxx/tr4003_00_{s}' for s in
                ('08000_eyeblink01.tranm', '08101_mouth01.tranm', '08102_mouth02.tranm', '08103_mouth03.tranm',
                 'base.tracr')]
CHARS_LAYER = os.environ.get('XN_CHARS_LAYER', 'xn-chars-all-03')   # r40: xn-chars-first-03 for Set 1
STEPS = {'chars': 'xn-chars-all-03', 'metal': 'xn-metal-01', 'mom': None, 'bake': 'xn-bake-05', 'hair': None}


def out_name(step):
    if step == 'mom':
        k = os.environ.get('XN_MOM_TONE', '')
        if k not in ('1', '2', '3'):
            raise SystemExit('mom: set XN_MOM_TONE=1|2|3 (lead decision)')
        return f'xn-mom-tone-c{k}'
    if step == 'hair':
        k = os.environ.get('XN_HAIRCARD', '')
        if k not in ('a', 'b'):
            raise SystemExit('hair: set XN_HAIRCARD=a|b (88hc1sb/88hc2sb verdict)')
        return f'xn-haircard-{k}2'
    return STEPS[step]


def run_main(script, argv, priv, extra=()):
    """Run a builder's __main__ block with its PRIV literal pointed at priv (and extra literal swaps)."""
    src = (HERE / script).read_text(encoding='utf-8').replace(LIT, f"Path(r'{priv}')")
    for a, b in extra:
        if a not in src:
            raise SystemExit(f'{script}: {a!r} not found (builder changed)')
        src = src.replace(a, b)
    old = sys.argv
    sys.argv = [str(HERE / script)] + list(argv)
    try:
        exec(compile(src, str(HERE / script), 'exec'), {'__name__': '__main__', '__file__': str(HERE / script)})
    finally:
        sys.argv = old


def stage(step, root=None):
    if root is not None:                                 # r40: test builds only under temp/xn
        from XN_guard import scratch
        root = scratch(root)
    if root is None:
        import W6C_build as w
        if w.SV_SOURCE.game is None:
            raise SystemExit('fixture without --root would write the reference layers; give a scratch --root')
        root = w.SV_SOURCE.workspace(PRIVATE)
    root = Path(root)
    root.mkdir(parents=True, exist_ok=True)
    name, packs = out_name(step), PRIVATE / 'w24' / SET
    if (root / name).exists():
        raise SystemExit(f'{root / name} exists')
    if not (packs / NEM).is_dir():
        raise SystemExit(f'{packs} has no {NEM} (run w24-full-cast with W21_W24_FULL_CAST=1)')
    if step == 'chars':
        import XN_char_fix_all as F
        F.PRIV = root
        F.build(SET, name)
    elif step in ('metal', 'mom'):
        args = ['metal'] if step == 'metal' else ['mom', name[-1]]
        run_main('XN_tone_metal.py', args, root, [("REL, L3 = PRIV / 'w24/chars3g-rel-03', PRIV / 'xn-chars-all-03'",
                                                    f"REL, L3 = Path(r'{packs}'), PRIV / '{CHARS_LAYER}'"),
                                                   ("PRIV / 'w24/cast.json'", f"Path(r'{PRIVATE}/w24/cast.json')")])
    elif step == 'bake':
        work = root / 'xn-bake-work'
        env = dict(os.environ, PYTHONIOENCODING='utf-8', W24_C3_REV='04', W24_C3_GRAPH='own', W24_C3_OUT=BAKE_SET,
                   W24_C3_LIMIT_EYE_GAZE='1', W24_OS_SVFILL='1', W24_OS_SVFACE='bake')
        if not (PRIVATE / 'w24' / BAKE_SET / NEM).is_dir():
            subprocess.run([sys.executable, '-B', str(HERE / 'W24_convert3.py'), 'build', NEM], cwd=HERE, env=env,
                           check=True)
        run_main('XN_overlay.py', ['b01', str(PRIVATE / 'w24' / BAKE_SET / NEM / 'romfs'), *BAKE_MEMBERS], work)
        import XN_face_masks as M
        M.PRIV = work
        M.build(work / 'b01', 'b02')
        run_main('XN_bake_slim.py', ['build', str(work / 'b02'), 'b03'], work)
        import XN_cutout as C
        C.PRIV = work
        with tempfile.TemporaryDirectory() as td:
            (Path(td) / 'romfs').mkdir()
            run_main('XN_bake_glint.py', ['build', str(work / 'b03'), td, 'b04'], work)
        (work / 'b04' / 'xn-bake-04.json').write_bytes((work / 'b04' / 'b04.json').read_bytes())
        run_main('XN_bake_all03.py', ['build', name], root, [("PRIV / 'xn-bake-04'", f"Path(r'{work / 'b04'}')")])
    elif step == 'hair':
        k = name[-2]
        import XN_haircard as H
        H.PRIV, H.BASE = root, root / CHARS_LAYER / 'romfs'
        run_main('XN_haircard.py', ['build', k], root,
                 [("PRIV / 'xn-chars-all-01/romfs'", f"PRIV / '{CHARS_LAYER}/romfs'"),
                  ("PRIV / 'w24/chars3g-rel-03/tr0040_friend-tr0040_00/romfs'", f"Path(r'{packs / NEM / 'romfs'}')")])
        import XN_haircard2 as H2
        H2.build(k)
    return {'step': step, 'stage': str(root / name)}


def plan():
    return {s: {'target': (STEPS[s] or {'mom': 'xn-mom-tone-c<XN_MOM_TONE>', 'hair': 'xn-haircard-<XN_HAIRCARD>2'}[s]),
                'set': SET, 'set_present': (PRIVATE / 'w24' / SET / NEM).is_dir()} for s in STEPS}


if __name__ == '__main__':
    a = sys.argv[1:]
    if a == ['plan']:
        print(json.dumps(plan(), indent=1))
    elif a[:1] == ['stage'] and a[1:2] and a[1] in STEPS and a[2:] in ([], ['--root', *a[3:4]]) and len(a) in (2, 4):
        print(json.dumps(stage(a[1], Path(a[3]) if len(a) == 4 else None)))
    else:
        raise SystemExit(__doc__)
