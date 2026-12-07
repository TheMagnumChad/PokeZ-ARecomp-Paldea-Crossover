"""VY: vhn-85t2 = vhn-85f3 + vy67-templates-route (route tiles' detail parts rebuilt with SV ObjectTemplate placements
expanded, visual only: 05_01 lighthouse body + 5 near templates, 04_02 3). Base fe3930da70, profile window as 85f3."""
from pathlib import Path
from LEAD_clone_vh import clone
assert not Path('D:/Games/Paldea/temp/vh/vhn-85t2-spec.json').exists()
print(clone('85f3', '85t2', 'VY 85t2: 85f3 + vy67-templates-route. Expect: the Cabo Poco lighthouse (objects_un_lighthouse01 at 2590, 79, '
            '-920, ~210 m from the court, with its rotating light) standing on the 05_01 headland in inland/east-facing frames '
            '(f12400, f15700, f16900; the teaser camera is fixed, no dedicated shot); template props on 05_01/04_02 present; '
            'no new collision on them (XU builds xu-template-col-01).', add=['vy67-templates-route/vy67-templates-route.json']))
