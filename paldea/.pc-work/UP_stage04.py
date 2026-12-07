"""Stage Axel's open-terrain talk battle and its daylight QA seed."""

import json
from pathlib import Path

import IT_wrlv
import JL_ie01
from za_native_trace_packs import PRIVATE


LABEL = 'paldea-up04'
SEED = 'mh-smk-play-09'
QA = PRIVATE / 'unified-za-qa'
SEED_MAIN = QA / SEED / 'save/save_0/main'
STOCK_TALK_BATTLE = 'btl_npc_sub04_0001'
ZONE_GATE = {'LARECOMP_QA_BC_WRLD': '1', 'LARECOMP_QA_BC_ROYALE': '1'}


def position_only(body):
    import W6C_build as B

    scene = B.W.parse(body)
    group, = (obj for obj in scene['objects'] if B.S.name(obj) == 'battle_pos_group')
    children = [obj['type'] for obj in B._walk(group)]
    if (scene['deps'] or children.count('trinity_ScenePoint') != 5 or
            children.count('trinity_PropertySheet') != 5 or len(children) != 10):
        raise ValueError('Expected five battle positions with their point properties')
    scene['objects'] = [group]
    raw = B.W.write(scene)
    if B.W.parse(raw) != scene:
        raise ValueError('Position-only court failed readback')
    return raw


def battle_index(body, battle_id):
    from W6F_check import _btl_rows

    index, = (i for i, row in enumerate(_btl_rows(body)) if row[0] == battle_id)
    return index


def battle_row(body, battle_id):
    from W6C_flat import _rows
    from W9_flat import Buf

    return Buf(body).table(_rows(body)[battle_index(body, battle_id)])


def battle_type(body, battle_id):
    row = battle_row(body, battle_id)
    return row.b.u('I', row.field_at(13))


def trainer_files(base, manifest_digest, entry):
    import W6C_build as B

    manifest = json.loads(JL_ie01.checked(base / 'overlay-manifest.json', manifest_digest))
    rows = {row['relative_file']: row for row in manifest['files']}
    files = {relative: base / relative for relative in rows}

    def change(relative, patch):
        body = JL_ie01.checked(base / relative, rows[relative]['sha256'])
        revised = patch(body)
        if revised == body:
            raise ValueError(f'Open-terrain patch changed no bytes: {relative}')
        files[relative] = revised
        rows[relative].update(size=len(revised), sha256=IT_wrlv.digest(revised))

    court = entry['court']
    paths = [p for p in rows if p.endswith((f'/{court}.trscn', f'/{court}_0.trscn'))]
    if len(paths) != 2:
        raise ValueError('Expected two aliases of Axel’s court')
    for relative in paths:
        change(relative, position_only)

    stock_type = battle_type(B._za(B.L['btl']), STOCK_TALK_BATTLE)
    if stock_type != B.FIX12_TALK_S13:
        raise ValueError('The stock story talk battle has an unexpected type')
    battle, = (p for p in rows if p.endswith('/' + B.L['btl']))
    change(battle, lambda raw: B.set_btl_s13(raw, battle_index(raw, entry['btl']), stock_type))
    manifest.update(talk_battle_type=stock_type, position_only=True)
    files['overlay-manifest.json'] = (json.dumps(manifest, indent=1) + '\n').encode()
    return files


def daylight_save(expected_digest):
    from DQ_capture import save_state
    from GL2_poco import retime

    source = JL_ie01.checked(SEED_MAIN, expected_digest)
    at, seconds, play, area = save_state(source)
    if area != 't1' or not 14400 < seconds < 21600:
        raise ValueError('Expected the authenticated post-dawn Lumiose save')
    day = retime(source, 10)
    if (save_state(day) != (at, 36000, play, area) or day[:at] != source[:at] or
            day[at + 4:-32] != source[at + 4:-32]):
        raise ValueError('The daylight seed changed more than the field clock')
    return day


def mount(value, data):
    data = Path(data)
    if data != QA / LABEL / 'data':
        raise ValueError('Expected the private UP04 replay directory')
    day = daylight_save(value['day_seed_sha256'])
    copies = data.parent / 'save/save_0'
    main = copies / 'main'
    backup = copies / 'backup'
    JL_ie01.checked(main, value['day_seed_sha256'])
    for path, original in ((main, SEED_MAIN), (backup, SEED_MAIN.with_name('backup'))):
        if path.resolve(strict=True) != path or path.stat().st_nlink != 1 or path.samefile(original):
            raise ValueError('Expected independent saves copied by the private runner')
    state = JL_ie01.mount(value, data)
    # Both slots use the post-dawn state so backup recovery cannot re-enter Royale night.
    for path in (main, backup):
        path.write_bytes(day)
        JL_ie01.checked(path, IT_wrlv.digest(day))
    return state
