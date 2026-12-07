"""WJ r25: wj-habitat-time-06 = wj-habitat-time-05 + habitat lines and map rows for the 10 DLC species Compass removed
from the Kitakami/Blueberry grids but still spawns (Pikachu, Stantler, Seedot, Nuzleaf, Whiscash, Pachirisu, Orthworm,
Toedscool; Minccino, Cinccino), from SV's stock grid records (WJ_ct_restore.py -> projection-03avns).
Same code as WJ_habitat_time05 (imported, constants swapped): every line label the 03avns stage has and 03avn lacks is
set to the 03avns text; the distribution table is the 03avns one. New label, unmounted; 02..05 unchanged.
Usage: WJ_habitat_time06.py build | check
"""
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import WJ_habitat_time05 as T       # noqa: E402

T.SRC = T.PRIVATE / 'wj-habitat-time-05'
T.AVN = T.PRIVATE / 'chatgpt/CT/w17-sv-pokedex-03-violet-compass-projection-03avns-seal-01'
T.CT03 = T.PRIVATE / 'chatgpt/CT/w17-sv-pokedex-03-violet-compass-projection-03avn-seal-01'
T.OUT = T.PRIVATE / 'wj-habitat-time-06'

if __name__ == '__main__':
    out = T.build() if (sys.argv[1:2] or ['check'])[0] == 'build' else T.check()
    print(json.dumps(out, ensure_ascii=False)[:3000])
