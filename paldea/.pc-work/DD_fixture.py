"""Read-only DD fixtures for registry, generator gates and the lead replay plan."""

import json
import os
from types import SimpleNamespace

os.environ['BX_SV_FIXTURE'] = '1'

import AJ_W7_sv_registration_boot as aj_table
import CH_services as ch
import CV_raid_data as cv
from DD_progress_flags import BADGES, DLC_REGIONS, LAYER, MIRRORS, RAID_RELEASE, RIDE, STAGE, registered
from W7_sv_registration import rows
from W9_flat import Schema
from sv_source import compass, read_layered, selected


def check_native_plan(manifest, payload, patched, controls):
    import DD_native as native
    from CH_native import LINEUP, SHOP_PREFIX, lineup_rows

    save, cont = controls
    fixture = json.loads((ch.HERE / 'DD_dd-badge-save-01.json').read_bytes())
    assert save == fixture and cont['qa_save_seed'] == save['label']
    assert len(save['capture_frames']) + len(cont['capture_frames']) <= 18
    for plan in controls:
        frames = plan['capture_frames']
        assert 30 <= plan['stop_frame'] <= 17200
        assert frames == sorted(set(frames)) and 0 < frames[0] < frames[-1] < plan['stop_frame'] - 1
        assert not (ch.QA / plan['label']).exists()
    assert '10350:X:10' not in cont['input'] and '14460:A:10' in save['input']
    modes = ('save', 'continue')
    markers = ('setter-installed\n[qa-dd] written 10752', 'readback-only\n[qa-dd] restored 2900')
    for mode, plan, marker in zip(modes, controls, markers, strict=True):
        assert callable(native.runner(plan, mode, '0' * 64, manifest, payload, patched))
        line = f'[qa-dd] {marker} {native.ROW_COUNT} {native.MASK}'
        assert native.observation(line, mode) in (10752, 2900)
        try:
            native.observation(line.removesuffix(str(native.MASK)) + '0', mode)
        except ValueError:
            pass
        else:
            raise AssertionError('DD accepted an incorrect badge mask')
    _, files, _ = ch.read_stage(ch.stage_location(cont['ch_ingredient']['stage']))
    lineups = dict(lineup_rows(files[f'mods/{ch.MOD}/romfs/{LINEUP}']))
    items = lambda badges: {item for item, _, _ in lineups[f'{SHOP_PREFIX}{badges}_lineup']}
    assert items(2) - items(0) == {3, 9, 14, 26}
    print('DD exact Save/Continue controls, source splices, trace fixtures and Mart tier difference passed.')


def check_raids():
    from CV_raids import active_flags

    flags = {RAID_RELEASE[2], RAID_RELEASE[4], DLC_REGIONS['kitakami'], RIDE['swim']}
    args = SimpleNamespace(progress_flags=SimpleNamespace(read_bytes=lambda: json.dumps(sorted(flags)).encode()),
                           badges=None, dlc=[], story_clear=False, postgame=False, swim=False, climb=False)
    _, names = registered(STAGE / LAYER)
    assert active_flags(args, names) == flags
    source = selected(fixture=True)
    lottery = []
    for layer in (None, compass(source)):
        raw = read_layered([cv.DIFFICULTY + ext for ext in ('.bin', '.bfbs')], layer)
        body, schema = (raw[cv.DIFFICULTY + ext][1] for ext in ('.bin', '.bfbs'))
        lottery.append([[(item['difficulty'], item['rate']) for item in row.values() if item['rate']]
                        for row in Schema(schema).decode(body)['values']])
    assert lottery[0][0] == [(1, 80), (2, 20)] and lottery[1][0] == [(1, 100)]
    assert lottery[0][4] == [(3, 30), (4, 40), (5, 30)] and lottery[1][4] == [(4, 25), (5, 75)]
    for difficulty in lottery:
        data = {'edition': 'violet', 'compass': difficulty == lottery[1], 'difficulty': difficulty,
                'sites': [], 'encounters': {}, 'gem_settings': {}}
        for region in cv.REGIONS:
            data['gem_settings'][region] = dict(gem_max=9, max_num_unexplored=9, max_num_an_area_unexplored=9)
            for kind in ('land', 'water', 'cliff'):
                data['sites'].append({'region': region, 'id': f'{region}-{kind}', 'xyz': [0, 0, 0],
                                      'group': kind, 'swim_check': kind == 'water', 'climb_check': kind == 'cliff'})
            for tier in range(1, 7):
                data['encounters'][f'{region}-{tier}'] = {'region': region, 'stars': tier,
                                                        'weight': 1, 'tera_type': 'NORMAL'}

        def rotate(flags):
            return cv.daily_rotation(data, '2026-11-30', 'DD fixture', flags)

        assert rotate(set(BADGES)) == rotate({RAID_RELEASE[6]}) == []
        for tier in range(2, 7):
            flags = {RAID_RELEASE[2], RAID_RELEASE[tier]}
            result = rotate(flags)
            assert result == rotate(flags | set(BADGES)) and len(result) == 1
            assert result[0]['site'] == 'paldea-land'
            stars = data['encounters'][result[0]['encounter']]['stars']
            assert stars in ({6} if tier == 6 else dict(difficulty[tier - 2]))
        flags = {*RAID_RELEASE.values(), DLC_REGIONS['kitakami'], RIDE['swim']}
        result = rotate(flags)
        assert {r['site'] for r in result} == {'paldea-land', 'paldea-water', 'kitakami-land', 'kitakami-water'}
        assert sum(r['encounter'].endswith('-6') for r in result) == 2
        result = rotate(flags | {DLC_REGIONS['terarium'], RIDE['climb']})
        assert len(result) == 9 and sum(r['encounter'].endswith('-6') for r in result) == 3


def main():
    from CH_fixture import verify_layer, za_members, IMAGES

    _, original = aj_table.checked_overlay()
    revised, _ = registered(STAGE / LAYER)
    assert rows(revised)[1] == rows(original)[1] + sorted(MIRRORS) and revised.endswith(original)
    manifest = json.loads((STAGE / 'manifest.json').read_bytes())
    assert manifest['overlay_rows'] == 1899 and manifest['spare_records'] == 149
    assert manifest['event_save_budget'] == dict(stock=1527, w6t=250, cm=32, dd=0, total=1809, spare_records=239)
    check_raids()
    stock_za = za_members(IMAGES['za'])
    _, stock = verify_layer('stock-04-gated', stock_za)
    _, modified = verify_layer('compass-04-gated', stock_za)
    assert {row['sv_item'] for row in modified['items']} - {row['sv_item'] for row in stock['items']} == set(range(1862, 1880))
    assert all(tuple(result['gate_map']['badge_count']) == BADGES for result in (stock, modified))
    print('DD W7 budget, all badge combinations, both layered Mart profiles and raid progression passed.')


if __name__ == '__main__':
    main()
