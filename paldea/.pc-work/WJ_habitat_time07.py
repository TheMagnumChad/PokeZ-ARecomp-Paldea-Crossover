"""WJ r27: wj-habitat-time-07 = wj-habitat-time-06 + habitat lines and map rows for the five custom spawns (owner rules r27):
Rushing Currents, Gnawing Vines, Restless Sparks (Area Zero), Mosslax (Timeless Woods), Decorator Smeargle (as Smeargle).
from WJ_ct_custom.py -> projection-03avnsc.
Same code as WJ_habitat_time05 (imported, constants swapped): every line label the 03avnsc stage has and 03avns lacks is
set to the 03avnsc text; the distribution table is the 03avnsc one. New label, unmounted; 02..06 unchanged.
Usage: WJ_habitat_time07.py build | check
"""
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import WJ_habitat_time05 as T       # noqa: E402

T.SRC = T.PRIVATE / 'wj-habitat-time-06'
T.AVN = T.PRIVATE / 'chatgpt/CT/w17-sv-pokedex-03-violet-compass-projection-03avnsc-seal-01'
T.CT03 = T.PRIVATE / 'chatgpt/CT/w17-sv-pokedex-03-violet-compass-projection-03avns-seal-01'
T.OUT = T.PRIVATE / 'wj-habitat-time-07'

if __name__ == '__main__':
    out = T.build() if (sys.argv[1:2] or ['check'])[0] == 'build' else T.check()
    print(json.dumps(out, ensure_ascii=False)[:3000])
