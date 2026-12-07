"""VY: vhn-85x2 = vhn-85t2 + vy72-ambient-fx-poco (stock fountain04 at the house fountain) with vy65 (matched sea floor)
in place of vy28, rebased onto vhn-g-9746a72cee."""
import json, shutil
from pathlib import Path
from LEAD_clone_vh import clone
VH = Path('D:/Games/Paldea/temp/vh'); SNAP = VH / 'snap-9746a72cee'
assert not (VH / 'vhn-85x2-spec.json').exists()
clone('85t2', '85x2', 'VY 85x2: 85t2 + vy72 fountain effect (stock fountain04 at 2443.55, 36.88, -741.64, the t01house02 fountain '
      '~76 m west of the court at beach level) + vy65 sea floor instead of vy28, base 9746a72cee. Expect: water spray on the '
      'house fountain where it is in view (fixed teaser camera: candidates f12400/f15700/f16900, inference); sea as 85c3.',
      drop=['vy28-sea'], add=['vy65-sea-floor-matched/vy65-sea-floor-matched.json', 'vy72-ambient-fx-poco/vy72-ambient-fx-poco.json'])
sp = VH / 'vhn-85x2-spec.json'; s = json.loads(sp.read_text())
old = Path(s['command'][-1]); new = SNAP / old.name; shutil.copyfile(old, new)
s['command'][-1] = new.as_posix(); s['env']['VH_OVERLAY'] = 'vhn-g-9746a72cee'; sp.write_text(json.dumps(s, indent=1)); print(sp)
