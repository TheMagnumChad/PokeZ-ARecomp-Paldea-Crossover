"""Describe only the delegate shared by all sealed structural paths."""

from za_native_hotel_blua_marker_uses import HASH_STYLE, IDENTIFIER, MAX_FIELD_DEPTH, field_fingerprint
from za_native_hotel_blua_wide_key_cfg import sealed_cfg_probe
from za_native_instance_owner_inventory import pinned
from za_native_trace_packs import PRIVATE


CFG_SHA = '86d5876eea3d3f524452db64f546d88951d4bb33fee2bcf58d71e15f3e1dedf1'
PATH_COUNT = 4


def delegate_shape(data, strings, delegates, *, keep_keys=None):
    if len(delegates) != PATH_COUNT:
        raise ValueError('Expected an exact delegate witness from all four supported paths')
    identities = set()
    position_sets = []
    for site, slots, arity, positions in delegates:
        if (not 0 < len(slots) <= MAX_FIELD_DEPTH or not all(slot in strings for slot in slots)
                or not positions or any(not 1 <= position <= arity for position in positions)):
            raise ValueError('The exact rooted delegate shape is outside the admitted subset')
        captured = []
        shape = field_fingerprint(data, strings, slots, keep_keys=captured.append)
        if shape['status'] != 'rooted_literal_field_path':
            raise ValueError('The exact rooted delegate path has an unsupported key size')
        identities.add((site, captured[0], shape['path_sha256'], arity))
        position_sets.append(set(positions))
    if len(identities) != 1:
        raise ValueError('The supported paths do not agree on one exact delegate')
    _, keys, digest, arity = identities.pop()
    if keep_keys is not None:
        keep_keys(keys)
    classes = [('hash_style' if HASH_STYLE.fullmatch(key) else
                'identifier_style' if IDENTIFIER.fullmatch(key) else 'other_literal_key') for key in keys]
    # The retained metadata has no independent plaintext game API map for this delegate.
    return {'delegate_path_sha256': digest, 'delegate_path_depth': len(keys), 'fixed_argument_arity': arity,
            'first_formal_positions_on_all_supported_paths_1_based': sorted(set.intersection(*position_sets)),
            'delegate_path_component_classes': classes,
            'independently_verified_plaintext_game_api_component': False}


def sealed_delegate_probe():
    prior = pinned(PRIVATE / 'runs/paldea-unified-za-supplied-hotel-blua-companion-wide-key-cfg-01/child.log', CFG_SHA)

    def inspect(report, data, strings, delegates):
        if (report != prior or report['unexplored_frontier_states'] != 0
                or report['resolved_path_end_category_counts']
                or report['unresolved_path_end_category_counts'] != {'fixed_call_boundary': PATH_COUNT}
                or report['proved_argument_role_site_counts'] != {'argument_forwarded_to_rooted_fixed_call': 1}):
            raise ValueError('The exact sealed four-path forwarding result changed')
        return delegate_shape(data, strings, delegates)

    return sealed_cfg_probe(delegate_report=inspect)
