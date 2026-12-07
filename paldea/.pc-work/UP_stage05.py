"""Retime only the field clock in UP03's independently copied travel seed."""

import json
from pathlib import Path

import IT_wrlv
import JL_ie01
from UP_stage04 import QA


LABEL = 'paldea-up05'
SEED = 'lumiose-open-01'
SEED_ROOT = QA / '_supplied-saves' / SEED
SEED_MAIN = SEED_ROOT / 'save/save_0/main'
DAY_HOUR = 10


def clock_patch(expected_digest):
    from DQ_capture import save_state
    from GL2_poco import retime

    receipt = json.loads((SEED_ROOT / 'receipt.json').read_bytes())
    source = JL_ie01.checked(SEED_MAIN, expected_digest)
    if (receipt['kind'] != 'user_supplied_za_save' or not receipt['source_archive_unchanged'] or
            receipt['main_sha256'] != expected_digest or receipt['size'] != len(source)):
        raise ValueError('Expected the original authenticated UP03 travel seed')
    at, seconds, play, area = save_state(source)
    if (seconds, area) != (11015, 't1'):
        raise ValueError('The UP03 travel seed clock or area changed')
    day = retime(source, DAY_HOUR)
    if (save_state(day) != (at, DAY_HOUR * 3600, play, area) or day[:at] != source[:at] or
            day[at + 4:-32] != source[at + 4:-32]):
        raise ValueError('The travel save changed outside its clock and authentication')
    return day


def mount(value, data):
    data = Path(data)
    if data != QA / LABEL / 'data':
        raise ValueError('Expected the private UP05 replay directory')
    main = data.parent / 'save/save_0/main'
    if main.resolve(strict=True) != main or main.stat().st_nlink != 1 or main.samefile(SEED_MAIN):
        raise ValueError('Expected the runner’s independent copy of the UP03 travel seed')
    expected = value['clock_seed_sha256']
    JL_ie01.checked(main, expected)
    day = clock_patch(expected)
    state = JL_ie01.mount(value, data)
    main.write_bytes(day)
    JL_ie01.checked(main, IT_wrlv.digest(day))
    return state
