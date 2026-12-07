"""XN round 38: owned-copy adapter for the hour-two opening branch under xn-hour2-cast (new file; XW_opening_owned.py
pattern, every generator unchanged, only stage/base folders rebound).
tz-open-06 is NOT the XW chain's output: XW ends at te (TE_open -> rn-open-05). The hour-two stack branches off su
(rn-open-04, SU_open) as six further links (TF and TE both build on SU):
  tf  TF_open  tf-open-02   SU + W19 opening gifts           (fixed input: w19/tf/items-03)
  tv  TV_open  tv-open-02   TF + trainer outcomes            (BASE = TF.STAGE)
  tz  TZ_open  tz-open-01   TV + the opening after Arven     (BASE = TV.STAGE; reads w24/chars3g-full-02, kn-03)
  uk  UK_open  tz-open-02   delta over tz-open-01 (+ d060)   (BASE = T.STAGE; reads SU/stage/<UK_demo.LABEL>)
  uy  UY_open  tz-open-03   delta over tz-open-02            (BASE = K.STAGE)
  vb  VB_open  tz-open-06   delta over tz-open-03            (BASE fixed; fixed input: w19/vb/items-07)
Each step runs in its own process. Lower links (ek5..su) are bound exactly as XW_opening_owned.stage binds them.
  XN_tz_owned.py stage STEP [--root DIR] [--tf-items DIR] [--vb-items DIR] [--uk-private DIR]
      DIR: scratch root (default SV_SOURCE.workspace(private)). Round 39 input rebinding (generators unchanged):
      --tf-items  TF_open.W19        (dev: private/w19/tf/items-03 = W19_items --opening; no install step yet)
      --vb-items  VB_open.ITEMS      (dev: private/w19/vb/items-07 = W19_items --opening --orb = step w19-items-open)
      --kn-rooms  TZ_open.room_reference root (r41: step xn-kn-rooms output <ws>kn-03)
      --uk-private UK_demo.PRIVATE   (dev: private/UK; step xn-uk-demo builds <ws>UK/stage/uk-demo-01)
      kn-03 (kn-rooms) and w24/chars3g-full-02 (w24-full-cast) are read at their step output paths as they are.
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True
import XW_opening_owned as O  # noqa: E402

STEPS = {'tf': ('TF_open', 'tf-open-02'), 'tv': ('TV_open', 'tv-open-02'), 'tz': ('TZ_open', 'tz-open-01'),
         'uk': ('UK_open', 'tz-open-02'), 'uy': ('UY_open', 'tz-open-03'), 'vb': ('VB_open', 'tz-open-06')}
ORDER = list(STEPS)


def stage(step, root=None, tf_items=None, vb_items=None, uk_private=None, kn_rooms=None):
    if root is not None:                                 # r40: test builds only under temp/xn
        from XN_guard import scratch
        root = scratch(root)
    import importlib
    import XW_house_owned as H
    H.modules(root)
    mod = importlib.import_module(STEPS[step][0])
    import W6C_build as w
    if root is None and w.SV_SOURCE.game is None:
        raise SystemExit('fixture without --root would write the reference stages; give a scratch --root')
    where = (lambda name: Path(root) / name) if root else (lambda name: w.SV_SOURCE.workspace(O.PRIVATE) / name)
    for name, s in O.HOLDERS.items():                    # ek5 .. su, as XW binds them
        if name in sys.modules:
            sys.modules[name].STAGE = where(O.STEPS[s][1])
    mine = {s: sys.modules[m] for s, (m, _) in STEPS.items() if m in sys.modules}
    for s, m in mine.items():
        m.STAGE = where(STEPS[s][1])
    bases = {'tv': 'tf', 'tz': 'tv', 'uk': 'tz', 'uy': 'uk', 'vb': 'uy'}
    for s, below in bases.items():
        if s in mine:
            mine[s].BASE = where(STEPS[below][1])
    qf = sys.modules.get('QF_estate')
    if qf is not None:
        qf.STAGE = where(STEPS[step][1])
    if tf_items and 'TF_open' in sys.modules:
        sys.modules['TF_open'].W19 = Path(tf_items)
    if vb_items and 'VB_open' in sys.modules:
        sys.modules['VB_open'].ITEMS = Path(vb_items)
    if uk_private and 'UK_demo' in sys.modules:
        sys.modules['UK_demo'].PRIVATE = Path(uk_private)
    if kn_rooms and 'TZ_open' in sys.modules:           # r41: owned kn-03 (XN_kn_owned)
        T = sys.modules['TZ_open']
        kn = Path(kn_rooms)

        def room_reference():
            refs = {}
            for area in T.ROOMS:
                base = kn / area
                for member, row in T.read(base / 'manifest.json')['files'].items():
                    p = base / 'romfs' / member
                    if member in refs:
                        T.TV.require(T.seal(p) == T.seal(refs[member][0]), f'TZ room member collision: {member}')
                    refs[member] = p, row
            return refs
        T.room_reference = room_reference
    if step == 'vb':                                     # VB requires U.STAGE == BASE (flags-only UY parent)
        mine['uy'].STAGE = mod.BASE
    rc = mod.main(['--stage'])
    return {'step': step, 'stage': str(where(STEPS[step][1])), 'rc': rc}


if __name__ == '__main__':
    a = sys.argv[1:]
    if a[:1] == ['stage'] and a[1:2] and a[1] in STEPS:
        opt = lambda k: a[a.index(k) + 1] if k in a else None  # noqa: E731
        print(json.dumps(stage(a[1], opt('--root') and Path(opt('--root')), opt('--tf-items'), opt('--vb-items'), opt('--uk-private'), opt('--kn-rooms')), default=str))
    else:
        raise SystemExit(__doc__)
