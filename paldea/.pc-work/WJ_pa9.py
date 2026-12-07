"""WJ r15: build an encrypted PA9 (Z-A Pokémon record, PK9 layout) from a gift operand. Static; used by the give step.

Field offsets are JP's (JP_egg_rules.PA9, live-verified on a private Z-A save by `verify-save`); cipher and checksum are
the ones Z-A's own Pokémon-core accessors use (LCG 0x41C64E6D/0x6073 at 0xe5d8c0, u16 sum at 0xe5d810; ~320 accessor
callers in 0xe47000+). self_test(): encrypt -> JP's pa9_decrypt round-trips every placed field and the checksum.
Placed: species, form, held item, TID/SID, ability number, nature, gender, moves, IVs (IV32), language, friendship,
ball, level (party stat), encryption constant / PID. Not placed (left 0 / native default): EVs, ribbons, OT name text,
met location/date, height/weight scalars, Tera type. Usage: WJ_pa9.py self-test
"""
import struct
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import JP_egg_rules as JP  # noqa: E402

SIZE = 0x158          # stored party record prefix JP decrypts (body 0x08..0x148 blocks + party stats to 0x158)


def checksum(rec):
    return sum(struct.unpack_from('<%dH' % ((0x148 - 8) // 2), rec, 8)) & 0xffff


def encrypt(dec):
    ec = int.from_bytes(dec[:4], 'little')
    sv = ((ec >> 13) & 31) % 24
    body = bytes(dec[8:0x148])
    shuffled = bytearray(dec)
    for b in range(4):                       # inverse of JP's unshuffle: block b came from src
        src = JP.BLOCK_ORDER[sv * 4 + b]
        shuffled[8 + 0x50 * src:8 + 0x50 * (src + 1)] = body[0x50 * b:0x50 * (b + 1)]
    out = bytearray(shuffled)
    for start, stop in ((8, 0x148), (0x148, len(dec))):
        seed = ec
        for i in range(start, stop - 1, 2):
            seed = (0x41C64E6D * seed + 0x6073) & 0xffffffff
            out[i:i + 2] = (int.from_bytes(shuffled[i:i + 2], 'little') ^ (seed >> 16)).to_bytes(2, 'little')
    return bytes(out)


def record(op, trainer, *, ec=0x12345678, pid=0x9ABCDEF0):
    """op = WJ_gifts operand; trainer = {'tid','sid','lang'}. IVs: talentType 1 with Vnum -> that many 31s, else values."""
    d = bytearray(SIZE)
    P = JP.PA9
    struct.pack_into('<I', d, 0, ec)
    struct.pack_into('<H', d, P['species'], op['species'])
    struct.pack_into('<H', d, P['item'], op.get('held_item') or 0)
    struct.pack_into('<HH', d, P['tid'], trainer['tid'], trainer['sid'])
    struct.pack_into('<I', d, 0x1C, pid)                       # PK9 PID
    d[P['abn']] = 1 << min(max((op.get('ability_slot') or 1) - 1, 0), 2)
    d[P['nature']] = (op.get('nature') or 0) % 25
    d[P['gender']] = ((op.get('sex') or 0) & 3) << 1
    struct.pack_into('<H', d, P['form'], op.get('form') or 0)
    moves = op['moves'] if isinstance(op.get('moves'), list) else []
    for i, m in enumerate(moves[:4]):
        struct.pack_into('<H', d, P['moves'] + 2 * i, m)
    ivs = op.get('ivs') or {}
    vals = ivs.get('values') or {}
    order = ('hp', 'atk', 'def', 'agi', 'spAtk', 'spDef')    # PA9 IV32 order: hp, atk, def, spe, spa, spd
    iv = [min(31, vals.get(k, 0)) for k in order]
    if ivs.get('talentType') == 1:                             # 'Vnum' guaranteed perfect IVs
        for k in range(min(ivs.get('talentVnum') or 0, 6)):
            iv[k] = 31
    struct.pack_into('<I', d, P['iv32'], sum(v << (5 * i) for i, v in enumerate(iv)))
    d[P['lang']] = trainer['lang']
    d[P['friendship']] = op.get('friendship') or 50
    d[P['ball']] = op.get('ball') or 4
    d[P['level']] = op['level']
    struct.pack_into('<H', d, 6, checksum(d))
    return bytes(d), encrypt(bytes(d))


def self_test():
    op = {'species': 906, 'form': 0, 'level': 5, 'sex': 1, 'nature': 3, 'ability_slot': 1, 'ball': 4, 'held_item': 0,
          'moves': [10, 45], 'ivs': {'talentType': 1, 'talentVnum': 2, 'values': {}}, 'friendship': 50}
    plain, enc = record(op, {'tid': 12345, 'sid': 54321, 'lang': 2})
    back = JP.pa9_parent(JP.pa9_decrypt(enc))
    assert back['species'] == 906 and back['level'] == 5 and back['ball'] == 4 and back['moves'][:2] == (10, 45)
    assert back['tid'] == 12345 and back['nature'] == 3 and back['ivs'][:2] == (31, 31) and not back['egg']
    assert JP.pa9_decrypt(enc)[:0x148] == plain[:0x148]
    return {'ok': True, 'species': back['species'], 'ivs': back['ivs']}


if __name__ == '__main__':
    print(self_test())
