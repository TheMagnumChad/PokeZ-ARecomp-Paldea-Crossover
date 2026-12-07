"""VY round 89: court scenery streamed instead of forced (clone of vhn-83a = 78a setup + lift + mh-74 CBUF_AT_SUBMIT).
  89a: 83a - vy25-scenery|all (nothing forced always-loaded) - vy5|res + vy5|split-res (ground resident on 0401/0501;
       water/detail/clod of the 3x3 tiles in a 2nd group with a 300/340 box; grass cells keep their own +-71 boxes)
       + vy33-lod (SV LOD levels back on the 25 small scenery models; big cliff hulls + cave01 stay LOD0).
"""
from pathlib import Path

from LEAD_clone_vh import clone

SPECS = [('89a', ['vy25-scenery', 'vy5-overlay'], ['vy5-overlay/vy5-overlay.json|split-res', 'vy33-lod/vy33-lod.json'],
          'arrives (no load hang, no lift needed for scenery since nothing is forced); after arrival cliffs, cave01, rocks '
          'and grass appear around the court within a few seconds (streamed, not at load); battle frames (f12400-f16900) '
          'show grass and rocks as in 83a; fps in the battle above 81b (9-32) since small models draw their LOD1/2 at range; '
          'no rock or grass shown as a coarse hull next to the player')]

if __name__ == '__main__':
    for lab, *_ in SPECS:
        assert not Path(f'D:/Games/Paldea/temp/vh/vhn-{lab}-spec.json').exists(), lab
    for lab, drop, add, exp in SPECS:
        print(clone('83a', lab, f'VY {lab}: 83a (mh-74 CBUF_AT_SUBMIT=1, lift) with the court scenery STREAMED, not forced: '
                    f'- vy25|all, vy5 res -> split-res, + vy33-lod. Expect: {exp}.', drop=drop, add=add))
