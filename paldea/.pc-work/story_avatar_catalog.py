"""Locate existing player, clothing, and ride asset names in the two local directories."""

from argparse import ArgumentParser
from collections import Counter, defaultdict
import json
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from za_native_trace_packs import INPUT, PRIVATE, load_archive_index, summarize, trace_path


RESOURCE = re.compile(r'\.([a-z][a-z0-9]{1,11})\.trpak$')
PLAYER_TYPES = {'trskl', 'trmdl', 'trmsh', 'trmtr', 'trmbf', 'tranm', 'tracp', 'trscn', 'trsot', 'trins', 'trtbl', 'bntx'}
LOOKUP_TYPES = {'trscn', 'trsot', 'trins', 'trtbl'}
RIDE_ACTOR_TYPES = {'trskl', 'trmdl', 'trmsh', 'trmtr', 'trmbf', 'tranm', 'tracp'}
RIDE_SPECIES_NUMBER = re.compile(r'pm100[78](?![0-9])')
PLAYER_NAME = re.compile(r'player|mainchara|chara(?:acter)?p[0-9]|/p[0-9]{3}_')
PC_ASSET = re.compile(r'^arc/(?:ik_)?chara[a-z0-9]*_pcp([0-9]{1,2})(?=[_.-])(?:_([a-z]{3})[0-9]+)?')
ZA_PLAYER_PREFIX = re.compile(r'^arc/(?:ik_)?chara[a-z0-9]*_pc(?=[_.-])')
CLOTHING_NAME = re.compile(r'dress[_-]?up|fashion|clothing|wardrobe|uniform|outfit')
RIDE_NAME = re.compile(r'koraidon|miraidon|pokemon[_-]?ride|ride[_-]?pokemon')
RIDE_CONTEXT = re.compile(r'(?:^|[/_-])(?:ride|rider|riding|rideable|mount|mounted|mounting|dismount|saddle|bike)(?=[0-9_.-])'
                          r'|(?:player|pokemon|poke)[_-]?(?:ride|mount)(?=[_0-9.]|$)')
RIDE_ACTOR_PREFIXES = ('arc/chara', 'arc/ik_chara', 'arc/pokemon', 'arc/pokeanim', 'arc/pokemodel')
RIDE_PROP_CONTEXT = re.compile(r'dressup(?:ride|mount)|(?:^|_)shop(?=[_.-]|$)|/shop/')
SAMPLE_LIMIT = 20


def candidates(names, runtime):
    groups = defaultdict(list)
    counts = defaultdict(Counter)
    for name in names:
        if not name:
            continue
        normalized = name.casefold()
        if (extension := RESOURCE.search(normalized)) is None:
            continue
        kind = extension[1]
        pc = PC_ASSET.match(normalized)
        opening = runtime.get(name)
        player_named = bool(PLAYER_NAME.search(normalized) or ZA_PLAYER_PREFIX.match(normalized) or pc)
        roles = []
        if kind == 'trskl' and not normalized.startswith('arc/pokemon'):
            roles.append('other_skeleton')
        if player_named and (kind in PLAYER_TYPES or any(label in normalized for label in ('rig', 'lookup', 'dressup'))):
            roles.append('player_name')
        if CLOTHING_NAME.search(normalized) and kind in PLAYER_TYPES:
            roles.append('wardrobe_name')
        if pc and pc[2]:
            roles.append('pc_wardrobe_prefix')
            if kind == 'trskl':
                roles.append('pc_part_skeleton')
        if player_named and kind == 'trskl' and not (pc and pc[2]):
            roles.append('player_rig_name')
            if opening and opening['exact_start_reads']:
                roles.append('opening_player_rig')
        if player_named and (kind in LOOKUP_TYPES or any(label in normalized for label in ('lookup', 'rig', 'config'))):
            roles.append('player_lookup_name')
            if opening and opening['exact_start_reads']:
                roles.append('opening_player_lookup')
        if RIDE_SPECIES_NUMBER.search(normalized) or RIDE_NAME.search(normalized):
            roles.append('ride_name_or_number')
        if RIDE_PROP_CONTEXT.search(normalized):
            roles.append('ride_prop_context')
        elif RIDE_CONTEXT.search(normalized):
            if (player_named or normalized.startswith(RIDE_ACTOR_PREFIXES)) and kind in RIDE_ACTOR_TYPES:
                roles.append('ride_actor_context')
            else:
                roles.append('ride_other_context')
        row = {'pack': name, 'kind': kind, 'native_opening_read': opening is not None}
        if pc:
            row.update(pc_variant=pc[1], pc_part_code=pc[2])
        if opening:
            row.update(opening_exact_start_reads=opening['exact_start_reads'], opening_first_ms=opening['first_ms'])
        for role in roles:
            counts[role][kind] += 1
            groups[role].append(row)
    result = {role: {'counts_by_kind': dict(counts[role]),
                     'native_opening_reads': sum(row['native_opening_read'] for row in hits),
                     'sample': sorted(hits, key=lambda row: (not row['native_opening_read'], row['pack']))[:SAMPLE_LIMIT]}
              for role, hits in sorted(groups.items())}
    if wardrobe := groups.get('pc_wardrobe_prefix'):
        variants = defaultdict(Counter)
        for row in wardrobe:
            variants[row['pc_variant']][row['pc_part_code']] += 1
        result['pc_wardrobe_prefix']['counts_by_variant_and_part_code'] = {
            variant: dict(parts) for variant, parts in sorted(variants.items())}
    return result


def rig_followup(groups):
    matches = groups.get('opening_player_rig', {}).get('sample', [])
    if len(matches) != 1:
        return {'status': 'no_unique_named_opening_rig_pack'}
    return {'status': 'one_named_opening_rig_pack_requires_member_witness', 'candidate_pack': matches[0]['pack'],
            'maximum_packs': 2, 'maximum_members': 4, 'maximum_decoded_bytes': 4 * 1024**2,
            'proof': ['Bind a canonical member path and a single directory owner to the named opening pack.',
                      'Verify the skeleton joint names and hierarchy and a matching body mesh skin joint map.',
                      'Follow a separately witnessed ride actor lookup for a typed rider attachment or mount joint.'],
            'skeleton_skin_or_mount_bind_verified': False}


def self_test():
    fixture = ('arc/playerbodyplayer.trskl.trpak', 'arc/pm1008_00model.trmdl.trpak', 'arc/pm10080model.trmdl.trpak',
               'arc/charamodel_pcp1_ftw0010_example.trmdl.trpak', 'arc/charamodel_pcp0_hrs0100_example.trskl.trpak',
               'arc/ik_charamodel_pc_mount_pose.tranm.trpak', 'arc/terrain_dressupride01_door_wait.tranm.trpak',
               'arc/ik_player_demo.trsot.trpak', 'arc/other_named_npc.trskl.trpak')
    witness = {'exact_start_reads': 1, 'first_ms': 42}
    result = candidates(fixture, {fixture[index]: witness for index in (0, 4, 7, 8)})
    assert result['ride_name_or_number']['counts_by_kind'] == {'trmdl': 1}
    assert result['pc_wardrobe_prefix']['counts_by_variant_and_part_code'] == {'0': {'hrs': 1}, '1': {'ftw': 1}}
    assert result['ride_actor_context']['sample'][0]['pack'] == fixture[5]
    assert result['ride_prop_context']['sample'][0]['pack'] == fixture[6]
    assert result['opening_player_lookup']['sample'][0]['pack'] == fixture[7]
    assert rig_followup(result)['candidate_pack'] == fixture[0]
    assert 'opening_player_rig' not in candidates(fixture, {fixture[0]: dict(witness, exact_start_reads=0)})


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--report-index', choices=('01', '02'), default='01')
    parser.add_argument('--self-test', action='store_true')
    args = parser.parse_args()
    self_test()
    if args.self_test:
        print('Avatar catalogue fixture passed.')
        return
    inputs = json.loads((INPUT / 'input-receipt.json').read_text(encoding='utf-8'))
    assert all(inputs[k] for k in ('both_inputs_ready', 'source_files_unchanged', 'offline'))
    report = {}
    for title, path in (('za', INPUT / 'za/romfs.bin'),
                        ('violet', INPUT / 'violet/extracted/v400/romfs/romfs.bin')):
        if path.resolve(strict=True) != path:
            raise ValueError('Expected direct staged resource images')
        starts, names, archive_size, _ = load_archive_index(path)
        runtime = {}
        if title == 'za':
            trace = trace_path(PRIVATE / 'unified-za-qa/opening-05/romfs-reads.log')
            with trace.open('rb') as stream:
                _, runtime = summarize(stream, starts, names, archive_size)
        report[title] = candidates(names, runtime)
    target = INPUT / f'story-avatar-asset-catalog-{args.report_index}.json'
    with target.open('x', encoding='utf-8') as stream:
        json.dump({'roles_are_name_candidates_only': True, 'pack_payloads_read': 0,
                   'verified_character_compatibility': False, 'opening_trace_title': 'za',
                   'bounded_rig_followup': rig_followup(report['za']), 'titles': report}, stream, indent=2)
        stream.write('\n')
    print(json.dumps({title: {role: row['counts_by_kind'] for role, row in groups.items()}
                      for title, groups in report.items()}), flush=True)


if __name__ == '__main__':
    main()
