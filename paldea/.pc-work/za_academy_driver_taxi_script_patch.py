"""Build the private patched taxi script for the Academy Driver ride offer (Lua 5.4 bytecode, same length).

event_ik.blua child 6210 (the taxi talk), word patches:
  107      JMP -> 114          skip the "Whereabouts, exactly?" line before the destination menu
  115      LOADI r12, CHOICE   the destination menu result (first entry, Gare de Lumiose), instead of the menu call
  116-117  JMP +0 (no-op)
  220      JMP -> 226          skip the arrival/fare line ("here we are ... That'll be")
  229      JMP -> 280          skip the fare check and charge
Original words are verified before patching. The output stays in the private D: staging folder."""

import json
import runpy
import sys
from hashlib import sha256
from pathlib import Path
from struct import pack_into, unpack_from
from time import monotonic

from violet_mother_script_registration import parse_chunk
from za_academy_driver_taxi_handler import CHILD
from za_native_hotel_blua_constants import (Archive, EVENT, INPUT, PARSER, _Budget, archive_members,
                                           read_preloaded_member, source_stamp)
from za_native_station_blua_pack_preflight import DECODED_BYTES, KEY

OUT = Path('D:/Games/Paldea/pc-agent-20261114/private/za-taxi-script-01')
CODE_OFFSET = 7567015
JMP, LOADI = 56, 1
EXPECTED_OPS = {107: 11, 115: 20, 116: 0, 117: 68, 220: 11, 229: 11}   # GETTABUP, SELF, MOVE, CALL, GETTABUP, GETTABUP


def jmp(pc, target):
    return JMP | ((target - (pc + 1) + 16777215) << 7)


def loadi(reg, value):
    return LOADI | (reg << 7) | ((value + 65535) << 15)


def patched(payload, choice):
    raw = bytearray(payload)
    for pc, op in EXPECTED_OPS.items():
        word = unpack_from('<I', raw, CODE_OFFSET + 4 * pc)[0]
        if word & 127 != op:
            raise ValueError(f'The taxi script word {pc} changed')
    words = {107: jmp(107, 114), 115: loadi(12, choice), 116: jmp(116, 117), 117: jmp(117, 118),
             220: jmp(220, 226), 229: jmp(229, 280)}
    for pc, word in words.items():
        pack_into('<I', raw, CODE_OFFSET + 4 * pc, word)
    return bytes(raw)


def main(choice):
    chunk = runpy.run_path(str(PARSER))['Chunk']
    image = INPUT / 'za/romfs.bin'
    stamp, budget = source_stamp(image), _Budget()
    budget.deadline = monotonic() + 25
    owners = archive_members(image, stamp[0], {KEY}, budget)
    with image.open('rb') as stream:
        archive = Archive(image, stream, budget)
        _, payload = read_preloaded_member(archive, EVENT, owners[KEY], [], None, DECODED_BYTES)
    _, children, _ = parse_chunk(payload, chunk, [])
    start, stop = children[CHILD]
    if not start < CODE_OFFSET < stop:
        raise ValueError('The taxi child moved')
    old_words = {pc: unpack_from('<I', payload, CODE_OFFSET + 4 * pc)[0] for pc in (107, 115, 116, 117, 220, 229)}
    body = patched(payload, choice)
    new_words = {pc: unpack_from('<I', body, CODE_OFFSET + 4 * pc)[0] for pc in old_words}
    parse_chunk(body, chunk, [])          # the patched chunk still parses
    OUT.mkdir(parents=True, exist_ok=True)
    target = OUT / f'event_ik_choice{choice}.blua'
    if not target.exists():
        target.write_bytes(body)
    print(json.dumps({'source_sha256': sha256(payload).hexdigest(), 'patched_sha256': sha256(body).hexdigest(),
                      'bytes': len(body), 'private_copy': str(target), 'choice': choice,
                      'old_words': {pc: hex(w) for pc, w in old_words.items()},
                      'new_words': {pc: hex(w) for pc, w in new_words.items()}}), flush=True)


if __name__ == '__main__':
    main(int(sys.argv[1]))
