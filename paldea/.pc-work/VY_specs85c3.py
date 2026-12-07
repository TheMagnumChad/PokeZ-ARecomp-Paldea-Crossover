"""VY: vhn-85c3 = vhn-85c2 with vy65-sea-floor-matched (floor at the seam's seabed y 0) in place of vy28 (floor 1 m deep,
likely tint step at the grid edge), for the user's vy65-vs-vy30 (86c2) comparison."""
from pathlib import Path
from LEAD_clone_vh import clone
assert not Path('D:/Games/Paldea/temp/vh/vhn-85c3-spec.json').exists()
print(clone('85c2', '85c3', 'VY 85c3: 85c2 with vy65-sea-floor-matched instead of vy28. Expect f08900: open sea the same tint as the '
            'tile water across the grid edge (no line one tile out); compare with 86c2 (vy30).', drop=['vy28-sea'],
            add=['vy65-sea-floor-matched/vy65-sea-floor-matched.json']))
