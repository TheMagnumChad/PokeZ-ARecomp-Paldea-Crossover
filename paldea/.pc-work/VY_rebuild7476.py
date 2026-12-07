"""VY: vy74-signposts-route-02 and vy76-plan-ruins-route-02 rebuilt with VY_part_build (W4 render-file closure +
colliders included). vy74 placed objects_un_guideboard01.trmdl, which no VH-mounted tree holds (scene-only layer);
vy76 named 62 p1_plan_terrain*.trcol colliders that VY_plan_ruins never wrote. Same parts/bks (p1_vwrsg01/bk0502,
p1_vwrpl01/bk0303). Usage: VY_rebuild7476.py 74|76"""
import sys
import VY_part_build as PB
P = 'D:/Games/Paldea/pc-agent-20261114/private/'
if sys.argv[1] == '74':
    import VY_signposts as SG
    print(PB.build(P + 'vy74-signposts-route-02', [SG.BOARD], 'p1_vwrsg01', '0502', keep=None, anchor='05_02'))
else:
    import VY_plan_ruins as R
    print(PB.build(P + 'vy76-plan-ruins-route-02', R.cells(), 'p1_vwrpl01', '0303', anchor='04_02'))
