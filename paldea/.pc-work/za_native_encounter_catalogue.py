"""Survey exact trainer, encounter and progression names from two local TRPFD directories."""

from collections import defaultdict
import json
import re
import struct
import sys
from time import monotonic

from probe_world_resources import DIRECTORY_LIMIT, _Budget, _Reader, fnv, index_romfs, span, vector
from violet_scene_selector import archive_members
from violet_scene_stage import source_stamp
from za_native_field_members import receipt
from za_native_trace_packs import INPUT, PRIVATE


DATA_PREFIX = re.compile(r'^arc/(?:world(?:ik_)?data|(?:ik_)?data|script|world(?:ik_)?script)[a-z0-9_]*')
TRAINER = re.compile(r'trainer|trainerdata|trdata|trainertable')
PRESENTATION = re.compile(r'(?:trainer(?:icon|name|model|texture|color)|emot|.*\.bntx\.)')
SPAWN = re.compile(r'encount|object_generation_range|(?:pokemon|wild|symbol|area)(?:_)?spawn|wild_?zone|wild_?pokemon|(?:spawn|generation)(?:_)?manager')
BATTLE = re.compile(r'battle|gym|boss|battl|btl')
PROGRESSION = re.compile(r'result|clear|victory|defeat|progress|reward|event|quest|scenario|mission|flag|request|system|sequence')
PACK_NAME = re.compile(r'arc/[a-z0-9_./-]{1,190}\.trpak')
CONTEXTS = ('battle', 'trainer', 'encount', 'encounter', 'system', 'field', 'wild', 'mission', 'scenario', 'event')
SAMPLE_LIMIT, LOOKUP_LIMIT = 16, 20
RANK_REWARD_PACK = 'arc/worldik_datarank_battlerewardreward_array.bin.trpak'
RANK_REWARD_PATHS = ('world/ik_data/rank_battle/reward/reward_array.bin',
                     'world/ik_data/rank_battle/rewardreward_array.bin')


def role_names(name):
    lower = name.casefold()
    if not PACK_NAME.fullmatch(lower) or not DATA_PREFIX.match(lower) or PRESENTATION.search(lower):
        return ()
    roles = []
    if TRAINER.search(lower):
        roles.append('trainer_encounter_definition')
    if SPAWN.search(lower):
        roles.append('wild_spawn_or_encounter_configuration')
    if PROGRESSION.search(lower) and (BATTLE.search(lower) or TRAINER.search(lower)):
        roles.append('battle_progression_result_or_story')
    elif BATTLE.search(lower):
        roles.append('shared_battle_definition')
    return roles


def path_hypotheses(name, data_root):
    flat = name.removeprefix('arc/').removesuffix('.trpak')
    if not re.fullmatch(r'[A-Za-z0-9_]{1,156}\.(?:bin|bdat|json|trtbl|trdat|lua|luac)', flat, re.I):
        return ()
    for context in sorted(CONTEXTS, key=len, reverse=True):
        prefix = f'{data_root}/{context}'
        label = prefix.replace('/', '')
        if flat.startswith(label) and len(flat) > len(label):
            tail = flat[len(label):]
            dot = tail.index('.')
            return [f'{prefix}/{tail}', *(f'{prefix}/{tail[:i]}/{tail[i:]}' for i in range(1, dot))]
    return ()


def survey(image, data_root):
    before = source_stamp(image)
    budget = _Budget()
    budget.deadline = monotonic() + 10
    with image.open('rb') as stream:
        header = struct.unpack('<10Q', span(stream, 0, 80, 0, before[0]))
        if header[0] != 80 or header[4] + header[8] > DIRECTORY_LIMIT:
            raise ValueError('Expected bounded direct RomFS metadata')
        fd, = (row for row in index_romfs(image) if row['path'] == 'arc/data.trpfd')
        if not 0 < fd['size'] <= DIRECTORY_LIMIT:
            raise ValueError('Expected bounded named TRPFD directory')
        payload = span(stream, fd['offset'], fd['size'], 0, before[0])
    directory = _Reader(memoryview(payload), budget)
    count, names_at = vector(directory.root, 1, 4)
    names = [directory.raw_string(directory.indirect(names_at + i * 4)).decode('utf-8') for i in range(count)]
    groups = defaultdict(list)
    for i, name in enumerate(names):
        for role in role_names(name):
            groups[role].append((i, name))
    def shared_first(pair):
        name = pair[1].casefold()
        return (not bool(re.search(r'object_generation_range|encountpokedata|trainerdata|trainertable|battleresult', name)),
                len(name), name)

    samples = {role: sorted(rows, key=shared_first)[:SAMPLE_LIMIT] for role, rows in sorted(groups.items())}

    exact = defaultdict(list)
    for i, name in sorted({pair for group in samples.values() for pair in group[:LOOKUP_LIMIT // 4]}):
        for path in path_hypotheses(name, data_root):
            exact[fnv(path)].append((i, path))
    member_count, keys_at = vector(directory.root, 0, 8, 2_000_000)
    row_count, rows_at = vector(directory.root, 2, 4, 2_000_000)
    if member_count != row_count:
        raise ValueError('Expected corresponding TRPFD file-key and owner rows')
    hits = defaultdict(list)
    for i, (key,) in enumerate(struct.iter_unpack('<Q', directory.data[keys_at:keys_at + member_count * 8])):
        if i % 4096 == 0:
            budget.check()
        if key in exact:
            owner = directory.table(directory.indirect(rows_at + i * 4)).scalar(0, 'Q')
            if owner >= len(names):
                raise ValueError('File-key owner does not belong to the bounded directory')
            hits[key].append(owner)
    confirmed = []
    for key, owners in hits.items():
        if len(owners) == len(exact[key]) == 1 and owners[0] == exact[key][0][0]:
            confirmed.append({'logical_path': exact[key][0][1], 'catalogue_owner': names[owners[0]]})
    if source_stamp(image) != before:
        raise ValueError('Staged input changed during the directory check')
    return {'expected_data_root': data_root, 'pack_names': count, 'member_key_rows': member_count,
            'named_candidates': {role: {'count': len(groups[role]), 'sample': [name for _, name in rows]}
                                 for role, rows in samples.items()},
            'exact_canonical_owner_samples': sorted(confirmed, key=lambda row: row['logical_path']),
            'pack_payloads_read': 0, 'runtime_callback_or_record_semantics_verified': False}


def main():
    if sys.argv[1:] not in ([], ['--rank-reward-owner']):
        raise ValueError('Expected no arguments or --rank-reward-owner')
    control = receipt(INPUT / 'input-receipt.json')
    if not all(control[k] for k in ('offline', 'both_inputs_ready', 'source_files_unchanged')) or control['violet_version'] != '4.0.0':
        raise ValueError('Expected the pinned offline Violet 4.0.0 and Z-A staged inputs')
    if sys.argv[1:]:
        prior = receipt(PRIVATE / 'runs/paldea-unified-encounter-catalogue-01/child.log')
        observed = prior['za']['named_candidates']['battle_progression_result_or_story']['sample']
        if observed != [RANK_REWARD_PACK] or any(
                'arc/' + path.replace('/', '') + '.trpak' != RANK_REWARD_PACK for path in RANK_REWARD_PATHS):
            raise ValueError('Expected the exact archived ranked reward pack and bounded path shapes')
        image = INPUT / 'za/romfs.bin'
        stamp = source_stamp(image)
        keys = {fnv(path): path for path in RANK_REWARD_PATHS}
        owners = archive_members(image, stamp[0], keys, _Budget())
        matches = [path for key, path in keys.items() if owners[key] == [RANK_REWARD_PACK]]
        if stamp != source_stamp(image) or len(matches) > 1:
            raise ValueError('Ranked reward owner is ambiguous or the private input changed')
        print(json.dumps({'verified_unique_canonical_path': next(iter(matches), None), 'owner_pack': RANK_REWARD_PACK,
                          'catalogue_candidates_checked': len(keys), 'pack_payloads_read': 0,
                          'battle_completion_or_reward_semantics_verified': False}, indent=2), flush=True)
        return
    report = {'violet': survey(INPUT / 'violet/extracted/v400/romfs/romfs.bin', 'world/data'),
              'za': survey(INPUT / 'za/romfs.bin', 'world/ik_data')}
    print(json.dumps(report, indent=2), flush=True)


if __name__ == '__main__':
    main()
