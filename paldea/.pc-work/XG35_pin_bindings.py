"""Build or check the private XG35 pin bindings from retained static inputs."""
import json
from pathlib import Path
import re
import sys

import DD_progress_flags as progress
import MH15_w7_table as w7
import OV_w7_table as ov

P = progress.PRIVATE
T = P.parent.parent / 'temp'
OUT = P / 'xg-map-pins-02'
CLASSES = {'JIM': 'gym', 'NUSHI': 'titan', 'DAN': 'team_star_base'}


def read(path):
    return json.loads(path.read_bytes())


def build():
    registered = set(w7.rows(ov.checked_table())[1])
    registered.update(n for key in ('et_event_flag', 'et_system_work') for n in w7.names_of(w7.sealed(key)))
    registered.update(read(P / 'wj-dex-flags-01/sidecar.json')['aliases'])
    titan_source = (T / 'xd/titan-sites.tsv').read_text(encoding='utf-8')
    source = P / 'xg-travel-unlock-01'
    icons = read(source / 'objective-icons.json')['rows']
    layer = read(P / 'xg-map-pins-paldea-01/pins.json')
    rows = layer['pins']
    for region in ('kitakami', 'blueberry'):
        rows.extend(read(P / f'xg-map-pins-{region}-01/pins.json')['pins'])
    for row in rows:
        row.update(pin_class=row['icon_type'], art_slot=row['icon_type'], clear_flag=None)
        if re.search(r'_yagura_|_lighthouse_', row['id']):
            row.update(pin_class='tower', art_slot='stock_fly', icon_type='flying_taxi')
        if row['id'] == 'SU2_SPOT11':
            row.update(pin_class='cave', art_slot='wa_cave', icon_type='flying_taxi')
    for icon in icons:
        kind = icon['kind']
        if kind not in CLASSES:
            continue
        prefix, _, key = icon['icon_id'].partition('_')
        clear = {
            'JIM': f'FSYS_YMAP_SCENARIO_GYM_CLEAR_{'MUSHI' if key == 'MUSI' else key}',
            'NUSHI': progress.TITANS.get(key),
            'DAN': progress.STAR_BASES.get(key),
        }[kind]
        if not clear or (kind == 'JIM' and clear not in progress.BADGES):
            continue
        if kind == 'NUSHI':
            assert clear in titan_source, clear
        pin_class = CLASSES[kind]
        rows.append(dict(id=icon['icon_id'], name=icon['icon_id'], viewed_page=1, region='paldea',
                         uv=icon['uv'], pin_class=pin_class, art_slot=f'wa_{pin_class}',
                         icon_type='team_star_base' if kind == 'DAN' else 'flying_taxi',
                         reveal_flag=icon['reveal_flag'], enable_flag=None, clear_flag=clear,
                         hidden=False, sv_icon_kind=kind, zoom=icon['zoom']))
    academy = read(T / 'vh/snap-6f81c565ef/vhn-99xga.json')
    proof = next(v for v in academy.values() if isinstance(v, dict) and v.get('target') == 'Naranja Academy')
    x, _, z = proof['landing']
    rows.append(dict(id='XG_ACADEMY', name='Naranja Academy', viewed_page=1, region='paldea',
                     uv=[x / 5000, 1 + z / 5000], pin_class='academy', art_slot='wa_academy',
                     icon_type='flying_taxi', reveal_flag=progress.STORY['treasure_hunt'],
                     enable_flag=None, clear_flag=None, hidden=False, marker_source='staged landing'))
    held = []
    for row in rows:
        row['reveal_flag'] = row['reveal_flag'] or row['enable_flag']
        if row['reveal_flag'] not in registered or any(row[k] and row[k] not in registered for k in ('enable_flag', 'clear_flag')):
            held.append(row)
    rows[:] = [row for row in rows if row not in held]
    assert len({(r['viewed_page'], r['id']) for r in rows}) == len(rows)
    for row in rows:
        assert row['pin_class'] and row['art_slot']
        assert row['viewed_page'] == {'paldea': 1, 'kitakami': 2, 'blueberry': 3}[row['region']]
        assert len(row['uv']) == 2 and all(0 <= v <= 1 for v in row['uv']), row['id']
        assert row['reveal_flag'] in registered, (row['id'], row['reveal_flag'])
        for field in ('enable_flag', 'clear_flag'):
            assert not row[field] or row[field] in registered, (row['id'], field, row[field])
    layer['state_rule'] = ['undiscovered unless reveal_flag or clear_flag',
                           'cleared when clear_flag', 'otherwise available']
    layer['mounted'] = False
    missing = {}
    for region, obj, icon_rows in (
        ('paldea', read(source / 'paldea-map.json')['objective_rules'], icons),
        *((region, data['objective_rules'], data['icons'])
          for region, data in read(P / 'xg-map-dlc-01/map.json')['pages'].items()),
    ):
        seen = {r.get('icon_id', r.get('id')): r.get('reveal_flag') for r in icon_rows}
        missing[region] = dict(rule_count=len(obj),
                               unregistered=sorted({f for f in seen.values() if f and f not in registered}),
                               rules_without_icon=sorted({r['iconID'] for r in obj if r.get('iconID') and r['iconID'] not in seen}),
                               registered_reveal_flags=sorted({f for f in seen.values() if f and f in registered}))
    shrine_rows = []
    for site, sub in {'UTSUWA': '014', 'TSURUGI': '015', 'MOKKAN': '016', 'MAGATAMA': '017'}.items():
        stakes = [f'FEVT_SUB_{sub}_KUI_{i:02}_RELEASE' for i in range(1, 9)]
        fly = f'FSYS_YMAP_FLY_{site}'
        assert len(set(stakes)) == 8 and set([fly, *stakes]) <= registered
        shrine_rows.append({'destination': site, 'all_required_flags': stakes, 'visit_flag': fly,
                            'require_qualified_exterior_floor': True})
    return {'shrine-gates.json': shrine_rows, 'pins.json': layer, 'objective-flag-audit.json': missing, 'held-unregistered.json': held}


if __name__ == '__main__':
    payloads = build()
    if sys.argv[1:] == ['--write']:
        OUT.mkdir(exist_ok=True)
        for name, data in payloads.items():
            with (OUT / name).open('w', encoding='utf-8') as stream:
                json.dump(data, stream, indent=2)
    elif OUT.exists():
        assert all(read(OUT / name) == data for name, data in payloads.items())
    print(len(payloads['pins.json']['pins']), 'checked pins')



