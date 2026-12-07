"""Join the private sources for Task G without opening either game image."""

from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path
import re
from struct import iter_unpack

from J_trainer_batch import STOCK, W9, enums
from O_closed_anchors import PRIVATE, write_private
from O_catalogue import read_pinned
from violet_scene_selector import _Budget, _Reader, fnv, vector
import violet_compass_fixed_species_wild_membership as restored


CATALOGUES = {
    'za': ('ik_pokemon/data/', '67e13b5c39718a2a28aef3bb6085db8b805e686eb29b9d115793d57fa4e35850'),
    'violet': ('pokemon/data/', 'c6e3c08c77171c047723dc07c389452ed81dcacbb834204ce42b06cd4faa2eb3'),
}
TITANS = [(962, 0), (959, 0), (944, 0), (978, 0), (986, 0), (931, 0), (952, 0)]
ZA_PERSONAL_POSITIVE = {(25, 0), (172, 0), (677, 0), (733, 0), (915, 0), (665, 0), (665, 18), (666, 18)}
VIOLET_DIRECTORY = 'violet-reference-pack-probe-01/qa/resume-supplied-main-02/mods/restored-spewpa-romfs/arc/data.trpfd'
TITAN_MOTIONS = {
    1048: ('00000_defaultwait01_loop', '00021_turn_r090', '00296_eat03_start', '00500_damage01'),
    1063: ('00000_defaultwait01_loop', '00021_turn_r090', '20146_stepout01'),
    1066: ('00000_defaultwait01_loop', '00021_turn_r090', '00022_wallturn_r090', '00500_damage01'),
    1082: ('00000_defaultwait01_loop', '00021_turn_r090', '00500_damage01'),
    1090: ('00000_defaultwait01_loop', '00021_turn_r090', '00500_damage01'),
}


def pinned_bytes(path, expected):
    data = (PRIVATE / path).read_bytes()
    if sha256(data).hexdigest() != expected:
        raise ValueError(f'Unexpected source digest for {path}')
    return data


def wild_keys():
    _, _, base, proof = restored.admission(None)
    groups = {}
    for suffix, payload in restored.payloads(base, proof).items():
        reader = _Reader(memoryview(payload), _Budget())
        eligible, keys = 0, set()
        for at in reader.root.vector(0, 1400, required=True):
            row = reader.table(at)
            version = row.child(28)
            if version is None:
                continue
            flags = (version.scalar(0, 'B', 0), version.scalar(1, 'B', 0))
            if not all(flag in (0, 1) for flag in flags):
                raise ValueError('Unexpected edition flags')
            if any(flags):
                dev, form = row.scalar(0, 'H'), row.scalar(2, 'b', 0)
                if not dev or form < 0:
                    raise ValueError('Invalid wild species key')
                keys.add((dev, form))
                eligible += 1
        if eligible != restored.REQUIRED_ELIGIBLE[suffix]:
            raise ValueError('Wild edition count changed')
        groups[suffix] = keys
    if len(set.union(*groups.values())) != 701 or (665, 18) not in groups['']:
        raise ValueError('Restored roster union or exact form changed')
    return groups


def binding_paths(row, prefix):
    def paths(value):
        if isinstance(value, str):
            yield prefix + value
        elif isinstance(value, list):
            for entry in value:
                yield from paths(entry)
        elif isinstance(value, dict):
            for entry in value.values():
                yield from paths(entry)

    return sorted({path for name, value in row.items() if name != 'f0' for path in paths(value)})


def asset_catalogue(title):
    prefix, digest = CATALOGUES[title]
    source = read_pinned(f'w12/{title}-catalog-walk.json', digest)['f1']
    result = defaultdict(list)
    identities = set()
    for row in source:
        identity = row['f0']
        key = identity.get('f0', 0), identity.get('f1', 0), identity.get('f2', 0)
        if key in identities:
            raise ValueError('Duplicate catalogue DevID/form/sex')
        identities.add(key)
        result[key[:2]].append({'sex': key[2], 'model': prefix + row['f1'],
                                'motion_table': prefix + row['f2'] if row.get('f2') else None,
                                'paths': binding_paths(row, prefix)})
    return result


def violet_owners(paths):
    raw = pinned_bytes(VIOLET_DIRECTORY, '01a75b00d12e93fb76dc55b6d7ba002443f3af0fbe1c48f592ae4698615b49b9')
    reader = _Reader(memoryview(raw), _Budget())
    count, keys = vector(reader.root, 0, 8, 2_000_000)
    names_count, names = vector(reader.root, 1, 4)
    row_count, rows = vector(reader.root, 2, 4, 2_000_000)
    hashes = {fnv(path): path for path in paths}
    if len(hashes) != len(paths) or count != row_count or names_count != 23589:
        raise ValueError('Unexpected cached archive directory')
    owners = defaultdict(set)
    for i, (key,) in enumerate(iter_unpack('<Q', memoryview(raw)[keys:keys + count * 8])):
        if key not in hashes:
            continue
        slot = reader.table(reader.indirect(rows + i * 4)).scalar(0, 'Q')
        if slot >= names_count:
            raise ValueError('Invalid cached pack name index')
        owner = reader.raw_string(reader.indirect(names + slot * 4)).decode('utf-8')
        owners[hashes[key]].add(owner if owner.startswith('arc/') else 'arc/' + owner)
    return {path: sorted(names) for path, names in owners.items()}


def violet_personal():
    payload = pinned_bytes('violet-personal-native-81/session/game/dump/lp_violet_personal.bin',
                           'cc32b73e978992c91ab09c95285a20060eb688bf2bc46bf4eea6e45365090080')
    reader = _Reader(memoryview(payload), _Budget())
    keys = {reader.table(at).scalar(0, 'I', 0) for at in reader.root.vector(0, 1500, required=True)}
    if len(keys) != 1424:
        raise ValueError('Original Violet personal key count changed')
    return {(key & 65535, key >> 16) for key in keys}


def build():
    stock_schema = (W9 / f'violet/decoded/{STOCK}.fbs.txt').read_text(encoding='utf-8')
    dev = enums(stock_schema, 'DevID')
    wanted = defaultdict(set)
    for suffix, keys in wild_keys().items():
        for key in keys:
            wanted[key].add({'': 'wild_paldea', '_su1': 'wild_kitakami', '_su2': 'wild_blueberry'}[suffix])

    trainer = read_pinned('chatgpt/J/trainer_projection.json', 'dfac190d6f49eb6418dd10393d6c66ddfcc7f975a878a56f708f85fd20f6f79f')
    opening = {(dev[name], 0) for name in ('DEV_NEKO1', 'DEV_WANI1', 'DEV_KAMO1')}
    opening.update({(915, 0), (661, 0), (665, 18), (666, 18)})
    for title, rows in trainer['groups'].items():
        for row in rows:
            for cell in filter(None, row['team']):
                data = cell['candidate']
                key = dev[data['devId']], data['formId']
                wanted[key].add(f'trainer_{title}')
                if re.fullmatch(r'rival_01_(hono|kusa|mizu)', row['id']) and title == 'violet':
                    opening.add(key)
    for key in opening:
        wanted[key].add('opening_priority_candidate')

    boss = read_pinned('w9/W9-boss-conversion-01.json', '1b13b482521c6ad1c7cdf5cb1b34021eb25316583dbb531c19075da5189d1de3')
    for entry in boss['bosses']:
        if entry['kind'] in ('titan', 'starmobile'):
            for phase in entry['phases']:
                wanted[phase['devNo'], phase['formNo']].add(entry['kind'])

    raid_sources = list((W9 / 'violet/decoded').rglob('*raid_enemy_*_array.json'))
    if len(raid_sources) != 18:
        raise ValueError(f'Expected the 18 stock regional raid tier tables, got {len(raid_sources)}')
    for path in raid_sources:
        for row in json.loads(path.read_bytes())['values']:
            specimen = row['raidEnemyInfo']['bossPokePara']
            if specimen['devId'] != 'DEV_NULL':
                wanted[dev[specimen['devId']], specimen['formId']].add('raid_boss')

    za, violet = (asset_catalogue(title) for title in ('za', 'violet'))
    for key in TITANS:
        for entry in violet.get(key, ()):
            model = Path(entry['model'])
            clips = TITAN_MOTIONS.get(int(model.parts[2][2:]), ())
            entry['paths'].extend((model.parent / f'{model.stem}_{clip}.tranm').as_posix() for clip in clips)
    needed = {path for key in wanted if key not in za for entry in violet.get(key, ()) for path in entry['paths']}
    owners = violet_owners(needed)
    behavior = read_pinned('w16/behavior/W16-behavior-table-01.json',
                           '3ef048a4fb13501b93c915b92576504a8ebf7b99e3601b088bdb7a08fa97c595')['table']
    tags = json.loads((W9 / 'za/decoded/param_ai/data/ai/tag/tag/tag_array.json').read_bytes())
    named_tags = {tag['tag'] for data in tags['values'] for root in data['root'] for tag in root['tags']}
    personal = violet_personal()

    def order(key):
        if key in opening:
            return 0, key
        if key in TITANS:
            return 1, TITANS.index(key)
        return 2, key

    rows = []
    for key, reasons in sorted(wanted.items(), key=lambda item: order(item[0])):
        zw = za.get(key, [])
        vw = violet.get(key, [])
        paths = {path: owners.get(path, []) for entry in vw for path in entry['paths']} if not zw else {}
        model_numbers = {Path(entry['model']).parts[2][2:] for entry in (zw or vw)}
        candidates = [f'Poke{value}' for value in sorted(model_numbers) if f'Poke{value}' in named_tags]
        profile = behavior.get(f'{key[0]}-{key[1]}', {})
        rows.append({'dev': key[0], 'form': key[1], 'needed_for': sorted(reasons),
                     'za_catalogue': zw, 'violet_catalogue': vw, 'violet_owner_by_path': paths,
                     'za_personal_confirmed': True if key in ZA_PERSONAL_POSITIVE else None,
                     'violet_personal_present': key in personal, 'za_tag_candidates': candidates,
                     'w16_behavior_source': profile.get('source'), 'w16_animation_source': profile.get('anime_source')})
    if not all(any((row['dev'], row['form']) == key for row in rows) for key in TITANS + [(665, 18)]):
        raise ValueError('Missing required opening/Titan keys')
    return {'rows': rows, 'counts_by_input': Counter(reason for row in rows for reason in row['needed_for']),
            'gift_and_trade_coverage': 'only closed starter gift candidates; comprehensive table unjoined',
            'closure_status': 'catalogue references and exact directory owners; transitive closure unverified'}


if __name__ == '__main__':
    census = build()
    rows = census['rows']
    result = {'rows': len(rows), 'inputs': census['counts_by_input'],
              'za_model': sum(bool(row['za_catalogue']) for row in rows),
              'za_motion': sum(any(item['motion_table'] for item in row['za_catalogue']) for row in rows),
              'violet_model_candidates_when_za_missing': sum(not row['za_catalogue'] and bool(row['violet_catalogue']) for row in rows),
              'za_tag_candidates': sum(bool(row['za_tag_candidates']) for row in rows)}
    print(json.dumps({**result, 'sha256': write_private('G', 'species_asset_census_01.json', census)}))
