"""VQ33: list a finished run's saved party (offline): slot, species, level, moves, encryption constant, and whether the
record is one of ours (built from a seed record: its EC is a seed party EC) or game-made.

usage: VQ_party.py RUN_LABEL"""
import struct
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import BO_check as base  # noqa: E402

QA = Path('D:/Games/Paldea/pc-agent-20261114/private/unified-za-qa')
SEED = QA / '_supplied-saves/lumiose-open-01/save/save_0/main'


def party(path):
    op, _ = base.pokemon_codec()
    raw = bytes(base.party_block(Path(path).read_bytes(), base.contract(), complete_slots=True))
    out = []
    for i in range(6):
        pk = op(raw[i * base.STRIDE:i * base.STRIDE + base.PREFIX])
        out.append(None if not pk or not struct.unpack_from('<H', pk, 8)[0] else
                   {'slot': i, 'species': struct.unpack_from('<H', pk, 8)[0], 'level': pk[0x148],
                    'moves': list(struct.unpack_from('<4H', pk, 0x72)), 'ec': f'{struct.unpack_from("<I", pk, 0)[0]:08x}'})
    return out


if __name__ == '__main__':
    ours = {m['ec'] for m in party(SEED) if m}
    for m in party(QA / sys.argv[1] / 'save/save_0/main'):
        print(m if m is None else dict(m, origin='seed/ours' if m['ec'] in ours else 'GAME-MADE'))
