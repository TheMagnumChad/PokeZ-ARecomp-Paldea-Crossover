"""LH: read-only dump of stock Z-A megaevo_data rows for chosen species (static)."""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from BI_items import read_members
sys.path.insert(0, 'D:/Games/Paldea/PokeZ-ARecomp-Paldea-Crossover/tools/za')
from content_mod import FB
GAME = Path('D:/Games/Paldea/pc-agent-20261114/private/world-integration-inputs-01/za')
N = 'world/exl/pokemon/megaevo_data/megaevo_data.bin'
fb = FB(read_members(GAME, [N])[N])
want = {int(x) for x in sys.argv[1:]}
for r in fb.rows():
    vals = [fb.u32(r + o) if o else None for o, *_ in [fb.fields(r)[i] for i in sorted(fb.fields(r))]]
    if vals[0] in want or not want:
        print(vals[:8])
