"""Project Violet encounter masks onto the native W5 candidate condition."""
import re

from AO_build_spawns import HOURS


ENCOUNTER = re.compile(r'ect_(bd|k1|b2)_(\d+)_\d+_\d+')
REGIONS = {'bd': 'paldea', 'k1': 'kitakami', 'b2': 'blueberry'}
TIME = {'time_current_condition', 'time_noon_condition', 'time_night_condition'}


def conditions(mask):
    if not 1 <= mask <= 15:
        raise ValueError(f'Invalid Violet phase mask {mask}')
    if mask == 15:
        return []
    spans = []
    for hour, phase in enumerate(HOURS):
        if phase & mask:
            if spans and spans[-1][1] == hour - 1:
                spans[-1][1] = hour
            else:
                spans.append([hour, hour])
    return [{'condition': 'time_current_condition', 'op': 8, 'param': list(map(str, span))}
            for span in spans]


def apply(rows, masks):
    count = 0
    for spawner in rows:
        for row in spawner.get('encountDataInfoList') or ():
            encounter = row['encountDataId']
            match = ENCOUNTER.fullmatch(encounter)
            if not match:
                continue
            code, ordinal = match.groups()
            mask = masks[REGIONS[code]].get(int(ordinal))
            if mask is None:
                raise ValueError(f'Missing Violet timetable for {encounter}')
            phase = conditions(mask)
            groups = row['activationCondition'] or []
            if len(groups) != 1:
                raise ValueError(f'Unexpected W5 condition groups for {encounter}')
            clauses = []
            for clause in groups[0]['element']:
                names = {item['condition'] for item in clause['param']}
                if names & TIME:
                    if names - TIME:
                        raise ValueError(f'Mixed W5 time and other predicates in {encounter}')
                elif names != {'force_condition'}:
                    clauses.append(clause)
            if phase:
                clauses.insert(0, {'param': phase})
            if not clauses:
                clauses.append({'param': [{'condition': 'force_condition', 'op': 0, 'param': None}]})
            row['activationCondition'] = [{'element': clauses}]
            row['activationConditionForUi'] = (
                [{'element': [{'param': [{**item, 'condition': 'force_condition'} for item in phase]}]}]
                if phase else None
            )
            row['appearedTimeCondition'] = 0
            count += 1
    if not count:
        raise ValueError('The W5 spawn table contains no Violet encounter rows')
    return count


def roster_masks(donor, profile, *, partial=False):
    from RM_w11_spawn_time import load_rosters
    from W5D_build_spawns import compass_layer

    regions, _ = load_rosters(donor, compass_layer(donor, donor.edition, profile, allow_partial=partial))
    return {region: {row['ordinal']: row['phase_mask'] for row in data['rows']}
            for region, data in regions.items()}


def project(body, masks):
    from W5R_build import rows_of, table
    from W9_flat_write import encode

    schema, _, _ = table('spawner')
    tree = schema.decode(body)
    apply(rows_of(tree), masks)
    result = encode(schema, tree)
    if schema.decode(result) != tree:
        raise ValueError('W5 phase table failed canonical readback')
    return result
