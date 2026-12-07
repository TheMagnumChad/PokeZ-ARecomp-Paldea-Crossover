"""VY round 96: the never-staged ground-scene references on the teaser (clone of vhn-90r, RENDER_THREAD=0 setting).
  96a: 90r + vy42-ground-refs (68 models + 32 .trins: SV's far-LOD Mesagoza set c01_both_01 + a_w23 world cliffs +
       region00 cliff14, referenced by every ground scene of rows 01-02 incl. p1_g0401/0501, which 90r keeps resident).
"""
from pathlib import Path

from LEAD_clone_vh import clone

EXP = ('the far-LOD Mesagoza set (academy, plaza, bridge-gate tower, walls, city buildings; instances at x 2208-2706, '
       'z -1810..-1455, y 100-157, i.e. 0.7-1.1 km north of the court on the plateau) appears as distant silhouettes '
       'where the line of sight clears the cliffs: north-facing frames 12400 (top, beside the cliff-top house) and '
       '16900 (above the cliff line); nothing new seaward (08900). Cliffs, court, characters as 90r. Check the load '
       'still arrives (adds 146 MB of files, about 115 instances x the resident/streamed tile scenes that carry the set)')
SPECS = [('96a', ['vy42-ground-refs/vy42-ground-refs.json'], EXP)]

if __name__ == '__main__':
    for lab, *_ in SPECS:
        assert not Path(f'D:/Games/Paldea/temp/vh/vhn-{lab}-spec.json').exists(), lab
    for lab, add, exp in SPECS:
        print(clone('90r', lab, f'VY {lab}: 90r + vy42-ground-refs. Expect: {exp}.', add=add))
