"""EU boss results, assembled from the PG/DG release into private QA copies."""
import json
import sys
from pathlib import Path

import EQ_titans as eq
import PG_progression as pg
import W9_boss_mount as w9
from W9_flat import guess
from za_w17_flags_layer import add_shared_flags

ARENA = 'w9-titan-chain-cr02-qa'
RELEASE = 'w9-boss-cu01-dg01'
FINISH = 'spn_pld_titan_tatsugiri_01'


def members(mode):
    root = w9.STAGING / RELEASE / 'overlay/mods' / RELEASE / 'romfs'
    def ids(folder):
        table = guess((folder / pg.BOSS_TABLE).read_bytes(), depth=8)
        return {row['s0'] for row in table['s0']['items']}
    rows, _ = pg.boss_rows(ids(root), pg.item_operands())
    plan = {r['recovery_complete']: r for r in eq.build()['rows']}
    for row in rows:
        key, = row['params']
        if key in pg.TITAN_PHASE:
            end = pg.TITANS[pg.TITAN_PHASE[key]]
            r = plan[end]
            row['branches'][0]['cmds'] = [[pg.setw(r['clear_work']), pg.setf(r['herb_received']),
                                          pg.setf(r['feeding_unlock']), pg.setf(end)]]
    if mode == ARENA:
        arena = w9.STAGING / mode / 'overlay/mods' / mode / 'romfs'
        if FINISH not in ids(arena):
            raise ValueError('Missing terminal arena boss')
    body = pg.insert((root / pg.BOSS_RESULT).read_bytes(), rows, 20)
    decoded = pg.trigger.rows(body)
    for row in rows:
        key, = row['params']
        state = pg.new_state()
        first = pg.dispatch(decoded, 20, key, state)
        if first != row['branches'][0]['cmds'][0]:
            raise ValueError(key)
        pg.apply(first, state)
        if pg.dispatch(decoded, 20, key, state) != row['branches'][1]['cmds'][0]:
            raise ValueError('Repeat guard: ' + key)
    works = pg.WORKS_STAGE.read_bytes()
    if pg.w.sha(works) != pg.WORKS_SHA:
        raise ValueError('Unexpected work registry')
    import AJ_W7_sv_registration_boot as registry
    registered = set(registry.rows(registry.checked_overlay()[1])[1])
    for r in plan.values():
        if not {r[k] for k in ('herb_received', 'feeding_unlock', 'recovery_complete')} <= registered:
            raise ValueError(r['scene_candidate'])
        if r['clear_work'].encode() not in works:
            raise ValueError(r['clear_work'])
    return {pg.BOSS_RESULT: body, pg.WORKS: works}


def mount(value, data):
    if value not in (ARENA, RELEASE):
        raise ValueError(value)
    files = members(value)
    w9.mount(data, value)
    add_shared_flags(data)
    root = Path(data) / 'mods' / value / 'romfs'
    for name, body in files.items():
        dest = root / name
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(body)
    return dict(mode=value, files=len(files))


def run(path):
    import run_unified_za_qa as qa
    from AS_run_w18_mega import QA, SAVE_MAIN
    from BO_check import contract
    plan = json.loads(Path(path).read_bytes())
    r = next(r for r in eq.build()['rows'] if r['recovery_complete'] == pg.TITANS['DRAGON'])
    expect = dict(flags=[r[k] for k in ('herb_received', 'feeding_unlock', 'recovery_complete')],
                  works=[r['clear_work']], items=[])
    def verify(directory, value):
        state = pg.saved_state((directory / SAVE_MAIN).read_bytes(), contract(), expect)
        if any(n != value for group in ('flags', 'works') for n in state[group].values()):
            raise ValueError('Unexpected Dragon Titan save state')
    verify(QA / '_supplied-saves' / plan['supplied_save_seed'], 0)
    qa.LAYERS['w9_boss_ingredient'] = 'EU_boss_progression'
    status = qa.main(path)
    if not status:
        verify(QA / plan['label'], 1)
    return status


if __name__ == '__main__':
    if sys.argv[-1] == '--check':
        members(ARENA)
        print('Decoded and checked 10 guarded boss results')
    else:
        sys.exit(run(sys.argv[-1]))

