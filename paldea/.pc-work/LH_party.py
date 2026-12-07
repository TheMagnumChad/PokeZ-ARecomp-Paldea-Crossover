"""LH: read-only party/held-item dump of a private QA seed save (static)."""
import sys
from pathlib import Path
from struct import unpack_from
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import BO_check as base
raw = Path(sys.argv[1]).read_bytes()
layout = base.contract()
party = base.party_block(raw, layout, complete_slots=True)
op, _ = base.pokemon_codec()
for s in range(6):
    rec = party[s * base.STRIDE:s * base.STRIDE + base.PREFIX]
    pk = op(rec)
    if pk is None:
        print(s, 'invalid'); continue
    print(s + 1, 'species', unpack_from('<H', pk, 8)[0], 'form', pk[0x24] if False else unpack_from('<H', pk, 10)[0],
          'held', unpack_from('<H', pk, 0xa)[0], 'lv', unpack_from('<H', pk, 0x148)[0])
