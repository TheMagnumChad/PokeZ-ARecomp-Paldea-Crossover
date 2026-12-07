"""Damage one party member in the authenticated QA save copy and read back healing."""

from hashlib import sha256
import json
from pathlib import Path
from struct import pack_into, unpack_from
from tempfile import NamedTemporaryFile

from BO_check import (PRIVATE, PREFIX, QA, SAVE_AUTH, contract, headers, party_block,
                      pokemon_codec, staged_main_path)

SEED_NAME = 'lumiose-open-01'
SEED = QA / '_supplied-saves' / SEED_NAME / 'save/save_0/main'
CURRENT_HP = 0x8a
MAX_HP = 0x14a


def hp(mon):
    return tuple(unpack_from('<H', mon, pos)[0] for pos in (CURRENT_HP, MAX_HP))


def signed_damage(raw):
    with staged_main_path().open('rb') as source:
        ro_offset = unpack_from('<I', source.read(256), 0x24)[0]
    with (PRIVATE / 'w9/za/main.rodata.bin').open('rb') as source:
        source.seek(SAVE_AUTH - ro_offset)
        auth = source.read(128)

    def sign(body):
        return sha256(auth[:64] + body + auth[64:]).digest()

    if len(auth) != 128 or sign(raw[:-32]) != raw[-32:]:
        raise ValueError('CH requires the authenticated Lumiose save seed')
    layout = contract()
    party = party_block(raw, layout, complete_slots=True)
    start = headers(raw, layout, include_party=True)[1][layout[2]].offset
    unseal, seal = pokemon_codec()
    first = party[:PREFIX]
    mon = unseal(first)
    if mon is None or hp(mon)[0] != hp(mon)[1] or hp(mon)[1] < 4:
        raise ValueError('CH seed needs a healthy first party member')
    mon = bytearray(mon)
    maximum = hp(mon)[1]
    damage = maximum // 2
    pack_into('<H', mon, CURRENT_HP, damage)
    encoded = seal(mon)
    body = bytearray(raw[:-32])
    body[start:start + PREFIX] = bytes(a ^ b ^ c for a, b, c in zip(
        body[start:start + PREFIX], first, encoded, strict=True))
    result = bytes(body) + sign(body)
    verified = party_block(result, layout, complete_slots=True)
    if (verified != encoded + party[PREFIX:] or hp(unseal(verified[:PREFIX])) != (damage, maximum)
            or sign(result[:-32]) != result[-32:]):
        raise ValueError('CH damage fixture failed readback')
    return result, {'starting_hp': damage, 'max_hp': maximum, 'fixture_sha256': sha256(result).hexdigest()}


def prepare(out):
    target = out / 'save/save_0/main'
    seed = json.loads((SEED.parents[2] / 'receipt.json').read_bytes())
    if target.resolve(strict=True) != target or target.stat().st_nlink != 1 or target.samefile(SEED):
        raise ValueError('CH only edits the native runner’s private save copy')
    raw = target.read_bytes()
    if sha256(raw).hexdigest() != seed['main_sha256']:
        raise ValueError('CH copied save does not match the authenticated seed receipt')
    body, report = signed_damage(raw)
    with NamedTemporaryFile(dir=target.parent, prefix='CH_', delete=False) as pending:
        pending.write(body)
    Path(pending.name).replace(target)
    return report


def verify(out, fixture):
    raw = (out / 'save/save_0/main').read_bytes()
    layout = contract()
    first = party_block(raw, layout, complete_slots=True)[:PREFIX]
    unseal, _ = pokemon_codec()
    expected = unseal(party_block(SEED.read_bytes(), layout, complete_slots=True)[:PREFIX])
    member = unseal(first)
    if (member is None or member[:6] != expected[:6] or member[8:10] != expected[8:10]
            or hp(member) != (fixture['max_hp'], fixture['max_hp'])):
        return {'hp_recovered': False, 'final_hp': hp(member)[0] if member is not None else None}
    return {'hp_recovered': True, 'final_hp': hp(member)[0]}
