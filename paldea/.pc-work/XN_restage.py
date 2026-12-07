"""XN round 36: the opening re-point restage (XN_patches_r35/open_repoint.patch) as one slot-job runner. Static only.

Every opening stage is rebuilt from its own module, unchanged, under a NEW name '<old>-<tag>' (XN_RESTAGE_TAG, default
xo1), with the packs from XN_OPEN_SET (default chars3g-xnpc-01). Each step renames every chain module's STAGE after
import (QM_ok/QM_pk wrap OK/PK; RF..TE point QF.STAGE at their own output), so a step reads the NEW stage below it and
writes only its own NEW stage. Sealed stages are never touched; every step refuses an existing target.
Order (one slot spec each, XN_restage-NN-<step>-spec.json):
  ok   QM_ok    qm-ok-ek5-open-01    -> qm-ok-ek5-open-01-<tag>
  pk   QM_pk    qm-pk-poco-nemona-01 -> qm-pk-poco-nemona-01-<tag>
  qf   QF       qf-estate-01         -> qf-estate-01-<tag>
  rf   RF       rf-open-01           -> rf-open-01-<tag>
  rn   RN       rn-open-01           -> rn-open-01-<tag>
  ru   RU       rn-open-02           -> rn-open-02-<tag>
  si   SI       rn-open-03           -> rn-open-03-<tag>
  su   SU       rn-open-04           -> rn-open-04-<tag>
  te   TE       rn-open-05           -> rn-open-05-<tag>
  cast XN_opening_cast2 over the new rn-open-05/qm-pk/qm-ok -> xn-opening-cast-02-<tag>
    XN_restage.py <step>|all            dry run (default): prerequisites, names, bases present/pending, target absent
    XN_restage.py <step> --write        stage it (refuses an existing target or a missing base)
Needs: open_repoint.patch applied (checked) and the XN_OPEN_SET pack set staged (XN_slot-06).
"""
import importlib
import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
PRIV = Path('D:/Games/Paldea/pc-agent-20261114/private')
TAG = os.environ.get('XN_RESTAGE_TAG', 'xo1')
os.environ.setdefault('XN_OPEN_SET', 'chars3g-xnpc-01')
STEPS = [  # (step, module run, [(module, its sealed stage name)] in chain order)
    ('ok', 'QM_ok', 'OK_opening', 'qm-ok-ek5-open-01'),
    ('pk', 'QM_pk', 'PK_poco', 'qm-pk-poco-nemona-01'),
    ('qf', 'QF_estate', 'QF_estate', 'qf-estate-01'),
    ('rf', 'RF_open', 'RF_open', 'rf-open-01'),
    ('rn', 'RN_open', 'RN_open', 'rn-open-01'),
    ('ru', 'RU_open', 'RU_open', 'rn-open-02'),
    ('si', 'SI_open', 'SI_open', 'rn-open-03'),
    ('su', 'SU_open', 'SU_open', 'rn-open-04'),
    ('te', 'TE_open', 'TE_open', 'rn-open-05'),
    ('cast', 'XN_opening_cast2', None, 'xn-opening-cast-02'),
]
ORDER = [s[0] for s in STEPS]


def new(name):
    return f'{name}-{TAG}'


def require(ok, why):
    if not ok:
        raise SystemExit(f'XN_restage: {why}')


def prereq():
    for f in ('OK_opening.py', 'PK_poco.py', 'QF_estate.py', 'RN_open.py'):
        require("os.environ.get('XN_OPEN_SET')" in (HERE / f).read_text(encoding='utf-8'),
                f'{f}: open_repoint.patch not applied')
    packs = PRIV / 'w24' / os.environ['XN_OPEN_SET']
    require(packs.is_dir() and any(packs.glob('*/pack-manifest.json')), f'pack set {packs.name} not staged')


def setup(step):
    """Import the step's module (and the chain below it) and point every STAGE at its new name."""
    i = ORDER.index(step)
    if step in ('qf',):
        importlib.import_module('QM_pk')                   # as RF does: QM_pk retargets OK/PK first
    mod = importlib.import_module(STEPS[i][1])
    owners = {o: importlib.import_module(o) for _, _, o, _ in STEPS[:i + 1] if o}   # all imports first (QM_* retarget)
    for s, _, owner, old in STEPS[:i + 1]:
        if owner:
            m = owners[owner]
            require(Path(m.STAGE).name in (old, new(old)) or s in ('ok', 'pk') or m.__name__ == 'QF_estate',
                    f'{owner}.STAGE is {Path(m.STAGE).name}, expected {old}')
            m.STAGE = PRIV / new(old)
    if step not in ('ok', 'pk', 'cast'):
        importlib.import_module('QF_estate').STAGE = PRIV / new(STEPS[i][3])   # QF.stage writes the top module's
    if step == 'cast':
        X = mod.X
        swap = {o: new(o) for _, _, _, o in STEPS[:-1]}
        X.BASES = {b: [Path(*[swap.get(p, p) for p in Path(r).parts]) for r in roots] for b, roots in X.BASES.items()}
        mod.STAGE = PRIV / new(STEPS[i][3])
    return mod


def plan(step):
    i = ORDER.index(step)
    target = PRIV / new(STEPS[i][3])
    below = [PRIV / new(o) for _, _, _, o in STEPS[:i]]
    return {'step': step, 'module': STEPS[i][1], 'target': target.name, 'target_exists': target.exists(),
            'bases': {b.name: ('present' if b.exists() else 'pending') for b in below[-2:]},
            'pack_set': os.environ['XN_OPEN_SET']}


def write(step):
    p = plan(step)
    require(not p['target_exists'], f"{p['target']} exists (refusing to overwrite)")
    require(all(v == 'present' for v in p['bases'].values()), f"base not staged yet: {p['bases']}")
    mod = setup(step)
    if step == 'cast':
        return mod.stage()
    if hasattr(mod, 'main'):
        return mod.main(['--stage'])
    return mod.stage()


if __name__ == '__main__':
    a = sys.argv[1:]
    require(a and (a[0] in ORDER or a[0] == 'all') and a[1:] in ([], ['--write']), __doc__)
    prereq()
    if a[1:] == ['--write']:
        require(a[0] != 'all', 'write one step at a time (one slot spec each)')
        out = write(a[0])
        print(json.dumps({'staged': plan(a[0])['target'], 'result': out}, default=str)[:1500])
    else:
        for s in (ORDER if a[0] == 'all' else [a[0]]):
            print(json.dumps(plan(s)))
