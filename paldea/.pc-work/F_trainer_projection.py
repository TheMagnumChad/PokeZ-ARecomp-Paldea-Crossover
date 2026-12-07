"""Check the closed stock admission pair and compare cached trainer schemas."""

from hashlib import sha256
import json
from pathlib import Path
import re
import sys

import za_native_royale_state_writers as royale
from za_native_hotel_saved_pose_compare import released_report

TABLE_JOB = 'paldea-violet-compass-trainer-compat-02'
TABLE_SHA = 'bec499955053c9de4904dd5ef3be9fa4763308362fe01f5fd7527b3f2e41ed00'
W9 = royale.PRIVATE / 'w9'
SCHEMAS = {
    'violet': ('violet/decoded/worlddatatrainertrtypetrtype_array.bfbs.trpak/world/data/trainer/trdata/trdata_array.fbs.txt',
               '10dd3975cdf97bc0a370481914276ec8dba362498dccb8562316efa101cd81b9'),
    'za': ('za/decoded/world/ik_data/trainer/trdata/trdata_array.fbs.txt',
           '2168aa4f3148ddaa1322255b3f14b9e6a7cd6a1748661c538b6e016cdc2ecb98'),
}


def closed_admission():
    pair = {
        role: royale.released_receipt('stock-royale-event-' + role + '-01', digest)['royale_event_state']
        for role, digest in royale.RECEIPTS.items()
    }
    royale.transition(**pair)
    roster = released_report(TABLE_JOB, TABLE_SHA)
    if (roster['stock_rows'], roster['compass_rows'], roster['identity_slot']) != (756, 1162, 0):
        raise ValueError('The admitted trainer table roles changed.')
    return roster


def fields(source, table):
    body, = re.findall(r'^table ' + re.escape(table) + r' \{\n(.*?)^\}', source, re.M | re.S)
    rows = re.findall(r'^  (\w+): ([^;]+);  // id (\d+)$', body, re.M)
    if not rows or len(rows) != len(body.splitlines()) or len(rows) != len({name for name, _, _ in rows}):
        raise ValueError('Expected exact W9 reflected field declarations.')
    return {name: [int(slot), kind] for name, kind, slot in rows}


def project(titles=SCHEMAS):
    result = {}
    for title in titles:
        name, digest = SCHEMAS[title]
        path = W9 / Path(name)
        with path.open('rb') as stream:
            raw = stream.read((256 << 10) + 1)
        if len(raw) > 256 << 10 or sha256(raw).hexdigest() != digest:
            raise ValueError('Cached trainer schema changed.')
        source = raw.decode('utf-8').replace('\r\n', '\n')
        move = 'WazaSetBattle' if title == 'za' else 'WazaSet'
        result[title] = {table: fields(source, table) for table in ('trainer.TrdataMain', 'PokeDataBattle', move)}
    return result


def self_test():
    roster = closed_admission()
    assert roster['shared_ids'] == 616 and roster['changed_shared_id_groups'] == 614
    compared = project()
    violet, za = compared['violet'], compared['za']
    assert violet['trainer.TrdataMain']['battleType'] == [4, 'trainer.BattleType']
    assert 'battleType' not in za['trainer.TrdataMain'] and za['trainer.TrdataMain']['aiDouble'] == [16, 'Bool']
    for slot in range(1, 7):
        assert violet['trainer.TrdataMain'][f'poke{slot}'] == [slot + 7, 'PokeDataBattle']
        assert za['trainer.TrdataMain'][f'poke{slot}'] == [slot + 6, 'PokeDataBattle']
    assert violet['WazaSet']['pointUp'] == [1, 'Byte'] and 'pointUp' not in za['WazaSetBattle']
    assert za['WazaSetBattle']['isPlusWaza'] == [1, 'Bool']
    print('Closed FieldMain/EventBattle pair and both cached trainer schema roles passed.')


if __name__ == '__main__':
    if sys.argv[1:] == ['--self-test']:
        self_test()
    elif sys.argv[1:] == ['--project']:
        print(json.dumps(project()), flush=True)
    else:
        raise SystemExit('Use --self-test or --project.')
