"""Shortlist original raid points whose exact swim and climb flags are both false."""

from collections import Counter, defaultdict
import json
from math import hypot, isfinite
import re

from O_catalogue import read_pinned
from O_closed_anchors import write_private


POINTS = ('claude2/W4-scene-points-raid.json', 'c092a5a4039543824232ac05b70b523b06a72c2ddf4cc3226d70bf6deef12e24')
FLY = ('chatgpt/U/fly_row_plan_02.json', '02cefd418a5906a385491aadb62a595b415955373ffe3d3b66f4768dbb1df7d0')
EVENTS = ('claude2/W4-event-census-01.json', '97ef79a8698d08acb2f8b67b769de54213160aa09594a2988dcbeb6aa37976ba')
MIN_FLY_CLEARANCE = 60
MIN_EVENT_CLEARANCE = 40
MIN_SITE_SPACING = 180


def region(path):
    if re.search(r'(?:/field_1/|su1_)', path, re.I):
        return 'kitakami'
    if re.search(r'(?:/field_2/|su2_)', path, re.I):
        return 'blueberry'
    return 'paldea'


def ground_gap(a, b):
    return hypot(a[0] - b[0], a[2] - b[2])


def points():
    original = read_pinned(*POINTS)
    unified = {}
    for path, rows in original.items():
        for row in rows:
            match = re.fullmatch(r'(?:RaidPoint|Su[12]Raid_Point)_(\d+)_(\d+)(?:_(\d+))?', row['name'])
            tokens = [token for token in row['props'] if re.fullmatch(r'\d{2}_\d{2}_\d{2}', token)]
            if (not match or len(tokens) != 1 or int(tokens[0].split('_')[0]) != int(match[1]) or
                    not all(isfinite(value) for value in row['xyz'])):
                raise ValueError('Invalid original raid name or location')
            key = region(path), row['name']
            position = row['xyz']
            data = unified.setdefault(key, {'region': key[0], 'area_number': int(match[1]), 'point': key[1],
                                            'source_point_number_token': tokens[0],
                                            'xyz': position, 'tile': row['tile'] if key[0] == 'paldea' else None,
                                            'scene_aliases': []})
            if data['xyz'] != position or data['source_point_number_token'] != tokens[0]:
                raise ValueError('Conflicting same-region raid alias coordinates')
            data['scene_aliases'].append(path)
    if Counter(data['region'] for data in unified.values()) != {'paldea': 300, 'kitakami': 400, 'blueberry': 240}:
        raise ValueError('Original raid census population changed')
    if any(len(data['scene_aliases']) != 2 for data in unified.values()):
        raise ValueError('A raid point lost one scene alias')
    return unified


def select(flags):
    fly = defaultdict(list)
    for row in read_pinned(*FLY)['resident_landings']:
        fly[row['region']].append(row['source_xyz'])
    events = defaultdict(list)
    event_census = read_pinned(*EVENTS)
    for row in event_census:
        xyz = row.get('xyz')
        if row.get('position_authority') != 'world_verified' or not xyz or not all(isfinite(value) for value in xyz):
            continue
        events[region(row['scene'])].append(xyz)

    held = Counter()
    options = defaultdict(list)
    original = points()
    for key, row in original.items():
        code = flags.get(key, {})
        if code.get('swim_check') is not False or code.get('climb_check') is not False:
            held['wet_climb_or_unverified'] += 1
            continue
        area = row['region'], row['area_number']
        fly_gap = min((ground_gap(row['xyz'], xyz) for xyz in fly[area[0]]), default=None)
        object_gap = min((ground_gap(row['xyz'], xyz) for xyz in events[area[0]]), default=None)
        if (fly_gap is not None and fly_gap < MIN_FLY_CLEARANCE or
                object_gap is not None and object_gap < MIN_EVENT_CLEARANCE):
            held['within_search_exclusion_radius'] += 1
            continue
        score = min(fly_gap if fly_gap is not None else 999, object_gap if object_gap is not None else 999)
        options[area].append((score, row | {'swim_check': False, 'climb_check': False,
                    'nearest_retained_fly_xz': fly_gap, 'nearest_retained_event_xz': object_gap,
                    'source_flag_evidence': code, 'native_clear_ground_and_star_gate_verified': False}))

    sections = {}
    for group in sorted({(data['region'], data['area_number']) for data in original.values()}):
        selection = []
        for _, row in sorted(options[group], key=lambda candidate: (-candidate[0], candidate[1]['point'])):
            if all(ground_gap(row['xyz'], known['xyz']) >= MIN_SITE_SPACING for known in selection):
                selection.append(row)
            if len(selection) == 2:
                break
        sections[f'{group[0]}:{group[1]}'] = selection

    return {'site_sections': sections, 'source_counts': dict(Counter(key[0] for key in original)),
            'excluded': held, 'event_positions_examined': {key: len(rows) for key, rows in events.items()},
            'event_census_rows_without_verified_world_frame': len(event_census) - sum(map(len, events.values())),
            'native_ready': False}


if __name__ == '__main__':
    from V_raid_properties import read_properties

    evidence = {}
    typed = read_properties()
    for (source_region, name), row in points().items():
        matching = [typed[path][name] for path in row['scene_aliases']]
        if len(matching) != 2 or matching[0] != matching[1]:
            raise ValueError('Exact raid property values differ between source aliases')
        evidence[source_region, name] = matching[0]
    result = select(evidence)
    print(json.dumps({'areas': len(result['site_sections']),
                      'shortlisted': sum(len(rows) for rows in result['site_sections'].values()),
                      'exclusions': result['excluded'],
                      'sha256': write_private('V', 'raid_shortlist.json', result)}))
