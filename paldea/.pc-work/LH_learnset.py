"""LH: read-only Z-A learnset of one species/form from the stock personal_array (static)."""
import sys
from pathlib import Path
from struct import iter_unpack, unpack_from
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from BI_items import read_members
from probe_world_resources import _Budget, _Reader
GAME = Path('D:/Games/Paldea/pc-agent-20261114/private/world-integration-inputs-01/za')
N = 'avalon/data/personal_array.bin'
p = read_members(GAME, [N])[N]
species, form = int(sys.argv[1]), int(sys.argv[2])
reader = _Reader(memoryview(p), _Budget())
for address in reader.root.vector(0, 5000, required=True):
    row = reader.table(address)
    if unpack_from('<HH', p, row.field(0, 20, required=True)) == (species, form):
        at = row.pointer(25, required=True)
        count, = unpack_from('<I', p, at)
        print([(m, lv) for m, lv, _ in iter_unpack('<HBB', p[at + 4:at + 4 + count * 4])])
