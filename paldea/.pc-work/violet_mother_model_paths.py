"""Check the two grounded Mother model paths against the original kitchen reads."""

from hashlib import sha256
import json
import re
from time import monotonic

from violet_mother_message_companion import candidate_reads
from violet_mother_message_table import DATA, IMAGE, PACK_CAP, TRACE_SHA, accepted_trace, bounded, source_stamp
from violet_scene_dependencies import Archive, _Budget, archive_members, fnv
from violet_scene_mother_owner_catalogue import ACTOR_LABEL, MODEL_LABEL, TEMPLATE_RECEIPT_SHA, accepted_template
from za_native_station_asset_identity import member_coverage


OWNER_REPORT_SHA = '4bd0ff1cfa7194924615d4fde768cb0a063731427aa19f1bd85423526a8b8d8e'
AVATAR_REPORT_SHA = '110810bd73a1df7b6228e77b9f752e7d890410c63e114dc304a7523ac9d07e43'
SKELETON_REPORT_SHA = '3a28000a1ce15bb68220e3118d2471853b551e9fe2aedea3e4caf2c5011e0024'
FOLDER = f'chara/model_tr/{ACTOR_LABEL}'
LOCATOR = f'{FOLDER}/{MODEL_LABEL}_loc.trskl'
LOCATOR_OWNER = f"arc/{LOCATOR.replace('/', '')}.trpak"
MODELS = (f'{FOLDER}/{MODEL_LABEL}.trmdl', f'{FOLDER}/model/{MODEL_LABEL}.trmdl')
VIOLET_PART = 'chara/model_pc/p0_ftw0004_dressup/p0_ftw0004_00_ftw00.trmdl'
VIOLET_BASE_RIG = 'chara/model_pc_base/model/p0_base.trskl'
ZA_BASE_MODEL = 'ik_chara/model_pc_base/model/p0_base.trmdl'


def verified_json(name, digest):
    raw, _ = bounded(DATA / name, 128 * 1024)
    if sha256(raw).hexdigest() != digest:
        raise ValueError('mother_model_prior_evidence_digest_changed')
    return json.loads(raw)


def verify_layout_evidence():
    _, _, label = accepted_template()
    owners = verified_json('violet-native-bedroom-mother-owner-catalogue-01.json', OWNER_REPORT_SHA)
    avatar = verified_json('story-avatar-model-proof-01.json', AVATAR_REPORT_SHA)
    joints = verified_json('story-avatar-binding-proof-01.json', SKELETON_REPORT_SHA)
    anchor = [row for row in owners['candidate_owners'] if row['owner'] == LOCATOR_OWNER]
    if (owners['source_unchanged'] is not True or owners['accepted_template_receipt_sha256'] != TEMPLATE_RECEIPT_SHA
            or owners['exact_model_label_witness'] != label or label['name'] != MODEL_LABEL
            or len(anchor) != 1 or set(anchor[0]['matched_identifiers']) != {ACTOR_LABEL, MODEL_LABEL}
            or anchor[0]['suffix'] != 'trskl' or anchor[0]['role_from_owner_name'] != 'skeleton'
            or avatar['source_unchanged'] is not True or joints['source_unchanged'] is not True):
        raise ValueError('mother_model_exact_label_or_locator_layout_changed')
    verified = [avatar['models']['violet_footwear'], avatar['models']['za_body'], joints['titles']['violet']['skeleton']]
    for path, row in zip((VIOLET_PART, ZA_BASE_MODEL, VIOLET_BASE_RIG), verified):
        member = row['archive_member']
        if row['logical_path'] != path or member['member_hash'] != f'{fnv(path):016x}' or not member['decoded_sha256']:
            raise ValueError('mother_model_peer_layout_member_identity_changed')
    return label, anchor[0]


def check_model(archive, trace, path, owners):
    key = fnv(path)
    row = {'logical_path_candidate': path, 'member_hash': f'{key:016x}', 'catalogue_owners': owners}
    if not owners:
        return dict(row, status='no_exact_catalogue_member_owner')
    if len(owners) != 1:
        return dict(row, status='catalogue_member_owner_ambiguous')
    owner = owners[0]
    interval = archive.packs.get(fnv(owner))
    row['indexed_owner_range'] = interval
    if interval is None or not 0 < interval[1] <= PACK_CAP:
        return dict(row, status='unique_catalogue_owner_outside_pack_metadata_bound')
    reads, crossing = candidate_reads(archive.end - archive.start, interval, trace)
    archive.read_pack(owner, maximum_width=PACK_CAP)
    member, _ = archive.member(owner, key, decode=False)
    if not member or member['pack'] != owner or member['member_hash'] != row['member_hash'] or not 0 < member['encoded_bytes'] <= interval[1]:
        return dict(row, status='catalogue_member_missing_from_owner_table')
    covered = member_coverage(archive, owner, path, reads)
    if covered and covered['encoded_size'] != member['encoded_bytes']:
        raise ValueError('mother_model_encoded_span_metadata_disagrees')
    return dict(row, member=member, contained_kitchen_owner_reads=len(reads), cross_boundary_owner_reads=crossing,
                complete_encoded_member_read_in_kitchen_trace=covered,
                status='exact_member_fully_read_in_kitchen_trace' if covered else 'exact_member_without_complete_kitchen_read')


def main():
    model_label, locator_owner = verify_layout_evidence()
    trace = accepted_trace()
    before = source_stamp(IMAGE)
    budget = _Budget()
    budget.deadline = monotonic() + 14
    keys = {fnv(path) for path in (*MODELS, LOCATOR)}
    if len(keys) != 3:
        raise ValueError('mother_model_probe_catalogue_key_collision')
    directory = archive_members(IMAGE, before[0], keys, budget)
    rows = []
    packs_opened = 0
    locator_names = directory[fnv(LOCATOR)]
    model_owners = [directory[fnv(path)] for path in MODELS]
    if any(len(owners) == 1 for owners in model_owners):
        with IMAGE.open('rb') as stream:
            archive = Archive(IMAGE, stream, budget)
            if locator_names == [LOCATOR_OWNER] and archive.packs.get(fnv(LOCATOR_OWNER)) != (
                    locator_owner['pack_archive_start'], locator_owner['indexed_pack_span']):
                raise ValueError('mother_model_locator_owner_interval_changed')
            rows = [check_model(archive, trace, path, owners) for path, owners in zip(MODELS, model_owners)]
            packs_opened = len(archive.opened)
    else:
        rows = [{'logical_path_candidate': path, 'member_hash': f'{fnv(path):016x}', 'catalogue_owners': owners,
                 'status': 'catalogue_member_owner_ambiguous' if owners else 'no_exact_catalogue_member_owner'}
                for path, owners in zip(MODELS, model_owners)]
    if source_stamp(IMAGE) != before:
        raise ValueError('mother_model_violet_source_changed')
    result = {'kind': 'violet_mother_model_path_probe', 'accepted_template_receipt_sha256': TEMPLATE_RECEIPT_SHA,
              'accepted_owner_catalogue_sha256': OWNER_REPORT_SHA, 'exact_model_label_witness': model_label,
              'accepted_avatar_descriptor_layout_sha256': AVATAR_REPORT_SHA, 'accepted_avatar_skeleton_layout_sha256': SKELETON_REPORT_SHA,
              'locator_layout_control': {'logical_path_candidate': LOCATOR, 'known_owner': LOCATOR_OWNER,
                                         'catalogue_owners': locator_names, 'catalogue_owner_matches': locator_names == [LOCATOR_OWNER]},
              'native_kitchen_trace_sha256': TRACE_SHA, 'model_candidates': rows, 'owner_pack_metadata_blocks_opened': packs_opened,
              'member_payloads_decoded': 0, 'member_payloads_written': 0, 'source_unchanged': True,
              'native_live_actor_model_or_motion_binding_verified': False}
    with (DATA / 'violet-native-mother-model-paths-01.json').open('x', encoding='utf-8') as out:
        json.dump(result, out, indent=2)
        out.write('\n')
    print(json.dumps({'locator_catalogue_owner_matches': locator_names == [LOCATOR_OWNER],
                      'model_candidate_statuses': [row['status'] for row in rows], 'member_payloads_decoded': 0}), flush=True)


if __name__ == '__main__':
    try:
        main()
    except (KeyError, OSError, TypeError, ValueError) as error:
        reason = str(error) if isinstance(error, ValueError) and re.fullmatch(r'[a-z_]{4,100}', str(error)) else None
        print(json.dumps({'mother_model_path_probe_failed': type(error).__name__, 'reason': reason}), flush=True)
        raise SystemExit(1) from None
