"""Strict static audit. Withheld rows are reported and make the check fail."""
from collections import Counter
import argparse
import json
from pathlib import Path

from AJ_W7_sv_registration_boot import checked_overlay
from W7_sv_registration import rows as flag_rows
from XG_opening_fly_flags import FLAGS
from XU_ground import snap

P = Path('D:/Games/Paldea/pc-agent-20261114/private')


def read(name):
    return json.loads((P/name).read_bytes())


def audit():
    issues = []

    def fail(kind, rid):
        issues.append((kind, rid))

    def unique(name, keys):
        for key, count in Counter(keys).items():
            if count > 1:
                fail('duplicate '+name, key)

    catalogue = read('xg-travel-all-06/travel.json')['rows']
    unique('catalogue ID', (r['id'] for r in catalogue))
    unique('jump key', (r['jump_key'] for r in catalogue))
    catalog = {r['id']: r for r in catalogue}
    native = set(flag_rows(checked_overlay()[1])[1])
    writers = {}
    for region in ('paldea', 'kitakami', 'blueberry'):
        pins = read(f'xg-map-pins-{region}-01/pins.json')['pins']
        unique(region+' pin ID', (r['id'] for r in pins))
        for pin in pins:
            r = catalog.get(pin['id'])
            if r is None or r['region'] != region:
                fail('pin without catalogue match', pin['id'])
            elif pin['enable_flag'] != r['enable_flag']:
                fail('pin flag mismatch', pin['id'])
    paldea = read('xg-travel-unlock-02/triggers.json')['rows']
    dlc = read('xg-travel-unlock-dlc-01/contacts.json')['rows']
    unique('trigger ID', (r['id'] for r in paldea+dlc))
    data = read('xg-travel-unlock-03/contact.json')
    unique('contact name', (r['params'][0] for r in data['rows']))
    contact_flags = {c['params'][0] for r in data['rows'] for b in r['branches']
                     for g in b['cmds'] for c in g if c['code'] == 8}
    story_flags = {c['command']['params'][0] for c in data['story_completion_commands']}
    explicit = {flag for flags in FLAGS.values() for flag in flags}
    if explicit != story_flags:
        fail('opening command set differs', str(sorted(explicit ^ story_flags)))
    for r in paldea+dlc:
        flag = r['enable_flag']
        if r.get('enabled') and flag in contact_flags | story_flags:
            writers[r['id']] = flag
        if r.get('trigger') and r.get('box'):
            writers[r['id']] = flag
    for r in read('xg-travel-unlock-05/writers.json')['rows']:
        command = r['story']['command'] if 'story' in r else r['trigger']['branches'][0]['cmds'][0][0]
        assert command == {'code': 8, 'params': [r['flag'], 'TRUE']}
        writers[r['id']] = r['flag']
    for r in catalogue:
        rid, flag = r['id'], r['enable_flag']
        for name in {flag, r.get('reveal_flag')} - {'', None}:
            if name not in native:
                fail('unregistered W7 flag', f'{rid} {name}')
        if writers.get(rid) != flag:
            fail('unbound staged flag', rid)
        landing = r.get('runtime_arrival_xyz')
        if not landing:
            fail('missing runtime landing', rid)
        elif r['region'] == 'paldea' and r['area'] in ('p1_wrlv', 'p1_msc1'):
            x, y, z = landing
            floor, status = snap(x, z, y)
            if status != 'collider' or floor > y + .05:
                fail('no indexed collider under landing', rid)
        else:
            # The current index is Paldea-only; wrong-region coordinates can alias.
            fail('no qualified regional collider index', rid)
    return issues


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--report', type=Path, help='Write a new TSV with all failing rows')
    args = parser.parse_args()
    errors = audit()
    if args.report:
        with args.report.open('x', encoding='utf-8') as out:
            out.write('failure\trow\n')
            for kind, row in errors:
                out.write(f'{kind}\t{row}\n')
    for kind, count in sorted(Counter(k for k, _ in errors).items()):
        print(f'{kind}: {count}')
    raise SystemExit(bool(errors))
