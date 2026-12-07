"""VY: specs on the frozen base vhn-g-fe3930da70 (allows LARECOMP_VK_GPU_TIMER / GPUPROF_*). Clone, then move the plan into
snap-fe3930da70 and set VH_OVERLAY.
  85s2 = 85c2 + vy66-shadow-detail (stock caster rule on small detail), VH_PROFILE 12300:13700, GPU timer on
  85f3 = 85f2 (route LOD/materials + far xl band) rebased onto fe39, same profile window, GPU timer on
"""
import json, shutil
from pathlib import Path
from LEAD_clone_vh import clone

VH = Path('D:/Games/Paldea/temp/vh'); SNAP = VH / 'snap-fe3930da70'
PROF = {'VH_PROFILE': '12300:13700', 'LARECOMP_VK_GPU_TIMER': '1'}


def rebase(label):
    sp = VH / f'vhn-{label}-spec.json'; s = json.loads(sp.read_text())
    old = Path(s['command'][-1]); new = SNAP / old.name
    shutil.copyfile(old, new); s['command'][-1] = new.as_posix(); s['env']['VH_OVERLAY'] = 'vhn-g-fe3930da70'
    sp.write_text(json.dumps(s, indent=1)); return sp.as_posix()


for lab, src, add, why in [
        ('85s2', '85c2', ['vy66-shadow-detail/vy66-shadow-detail.json'],
         'stock caster rule on detail: 31 small-detail Shadow rows off (pebble rocks/props < 2.5 m), trees/big rocks/cliffs/'
         'structures keep casting. Expect: depth passes A/B draws below 85c2 by the small-detail casters x 3 cascades; '
         'no visible change except missing tiny pebble shadows'),
        ('85f3', '85f2', [], '85f2 rebased onto fe3930da70 with the GPU timer')]:
    assert not (VH / f'vhn-{lab}-spec.json').exists(), lab
    clone(src, lab, f'VY {lab}: {src} + {", ".join(a.split("/")[0] for a in add) or "rebase"} on vhn-g-fe3930da70 '
          f'(VH_PROFILE 12300:13700, LARECOMP_VK_GPU_TIMER=1). {why}.', add=add, env=PROF)
    print(rebase(lab))
