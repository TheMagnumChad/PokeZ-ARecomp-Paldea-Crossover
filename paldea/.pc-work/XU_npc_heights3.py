"""XU: xu-npc-heights-03 = -02's height fixes + 9 W6T rows that kept SV's spawn height (SV spawn points sit ~10 cm
above the ground; W6T to_za keeps the source y when the heightfield is >2 m off): the 3 first called 'missing
collider' (w6t_037/047/202: the Z-A collider exists and matches SV's model surface within 3 mm; the row is ~10 cm
above it) and the 6 floating above SV's own surfaces (incl. w6t_222 +186 cm). All go to the top collider surface.
    XU_npc_heights3.py   (refuses an existing output)"""
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import XU_npc_heights2 as N2  # noqa: E402

if __name__ == '__main__':
    miss = json.loads(Path('D:/Games/Paldea/temp/xu/missing-colliders.json').read_text())
    add = {r['name'] for r in miss if r['sv_model_surface_at_row'] is not None or r['sv_surfaces']}
    assert len(add) == 9, len(add)
    res = json.loads(N2.OUT.read_text())
    for r in res:
        if r['name'] in add and r['top'] is not None and r['class'] != 'ok':
            r['class'] = 'height fix'
    N2.NAME = 'xu-npc-heights-03'
    N2.build(res)
    print(sorted(add))
