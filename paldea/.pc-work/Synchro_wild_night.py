"""Repeat the stock wild-battle control with the private copy set earlier at night."""

from struct import pack
from unittest.mock import patch

import DQ_capture as clock
import LH_run as battle


stock_fixture = battle.seed_fixture


def night_fixture(variant):
    candidate, source = stock_fixture(variant)
    return retime_fixture(candidate, source, 2)


def retime_fixture(candidate, source, hour):
    offset, seconds, play_time, area = clock.save_state(candidate)
    body = bytearray(candidate[:-32])
    night = hour * 3600
    for index, (old, new) in enumerate(zip(pack('<f', seconds), pack('<f', night), strict=True)):
        body[offset + index] ^= old ^ new
    candidate = bytes(body) + clock.signature(body)
    battle.require(clock.save_state(candidate) == (offset, night, play_time, area),
                   'Private clock retime changed the field or failed readback')
    return candidate, source


if __name__ == '__main__':
    with patch.object(battle, 'seed_fixture', night_fixture):
        raise SystemExit(battle.main())
