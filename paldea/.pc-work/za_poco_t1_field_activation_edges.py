"""Project declared stock t1 field or zone subscenes through sealed native reads."""

from argparse import ArgumentParser
import json
import posixpath
import re
from time import monotonic

from za_native_scene_delivery import logical_file
from za_poco_t1_activation_scene import (
    Archive, IMAGE, LEAF_LIMIT, LOCK, OUTDOOR_RUN, PATHS, THROW, _Budget,
    archive_members, fnv, histories, member_coverage, read_member, released_report,
    scene_projection, source_stamp,
)


PARENT_JOB = 'paldea-za-poco-t1-activation-scene-02'
PARENT_SHA = 'aa9b22fab8235863749a59b218fd09ae2fc21294b9b6d3db250769d42c844b68'
PARENT_SCENE_SHA = '5d80e5b7ed086c093aaec1fffb8aa13a97b26c12237d00ade5ae1ddfcadc6632'
LINKS = ('../t1/sub_scene/field_/field.trscn',
         '../t1/sub_scene/t1_field_area_/t1_field_area.trscn')
ZONE_LINK = '../t1/sub_scene/t1_zone_/t1_zone.trscn'
FIELD_JOB = 'paldea-za-poco-t1-field-activation-edges-01'
FIELD_SHA = 'd5c78fc07163b5f13d4eee78bc23e2d11d027bcd3d9c2b0fa130f0c499bb6e88'
ZONE_JOB = 'paldea-za-poco-t1-zone-activation-edge-01'
ZONE_SHA = '85ccd8c4227134e88d3211908623c251dfcd7b2955aff22a63d681aad1717d3c'
ZONE_MEMBER_BYTES = 288
ZONE_MEMBER_SHA = 'bb9a7e3db2e3d5fd8152207e9e81260ff7ef6a87f0a4b9188c0e39ba7ef6142e'
T1_PREFIX = 'world/ik_scene/field/area/t1/'
SUBSCENE_PREFIX = T1_PREFIX + 'sub_scene/'
PACK_LIMIT = 4 << 20
OWNER_LIMIT = 2


def exact_edges(parent, links=LINKS):
    base, numbered = parent['requested_members']
    topology = numbered['topology']
    coverage = numbered['complete_encoded_member_coverage']
    if (parent['kind'] != 'za_poco_t1_outdoor_direct_activation_sources'
            or parent['original_owner_packs_opened'] != 1 or parent['child_scene_packs_read'] != 0
            or (base['logical_path'], numbered['logical_path']) != PATHS
            or base['status'] != 'exact_member_missing'
            or numbered['status'] != 'exact_native_member_projected'
            or numbered['decoded_sha256'] != PARENT_SCENE_SHA
            or any(not coverage[run] for run in (LOCK, THROW, OUTDOOR_RUN))
            or topology['direct_types'].get('SubScene') != 9
            or topology['direct_typed_subscene_count'] != 9
            or topology['top_vector_and_direct_subscene_sets_equal'] is not True
            or topology['activation_named_direct_roots'] or topology['unprinted_subscene_link_count'] != 0
            or any(topology['other_typed_subscene_links'].count(link) != 1 for link in links)):
        raise ValueError('poco_t1_field_edges_expected_exact_numbered_parent')
    edges = {}
    directory = posixpath.dirname(numbered['logical_path'])
    for link in links:
        canonical = logical_file(posixpath.normpath(posixpath.join(directory, link)))
        stem, suffix = posixpath.splitext(canonical)
        # The same-title parent catalogue positively resolves this precise shard spelling.
        if not canonical.startswith(SUBSCENE_PREFIX) or PATHS[0].removesuffix(suffix) + '_0' + suffix != PATHS[1]:
            raise ValueError('poco_t1_field_edges_invalid_relative_path_or_numbered_convention')
        edges[link] = (canonical, stem + '_0' + suffix)
    return edges


def native_candidate(path, owners, archive, reads):
    key = fnv(path)
    result = {'logical_path': path, 'member_key': f'{key:016x}'}
    if not owners:
        return dict(result, status='exact_catalogue_member_missing')
    owner, = owners
    start, width = archive.packs[fnv(owner)]
    overlaps = {run: sum(lo < start + width and start < hi for _, lo, hi, _ in rows)
                for run, rows in reads.items()}
    result.update(owner=owner, owner_archive_span=[start, width], owner_overlapping_read_counts=overlaps)
    if not 0 < width <= PACK_LIMIT:
        return dict(result, status='exact_indexed_owner_exceeds_read_bound')
    if not any(overlaps[run] for run in (LOCK, THROW)):
        return dict(result, status='exact_indexed_owner_has_no_stock_overlap')
    _, _, members = archive.read_pack(owner, maximum_width=PACK_LIMIT)
    if key not in members:
        raise ValueError('poco_t1_field_edges_catalogue_and_owner_member_disagree')
    coverage = {run: member_coverage(archive, owner, path, rows) for run, rows in reads.items()}
    result['complete_encoded_member_coverage'] = coverage
    return dict(result, status='native_member_covered' if any(coverage[run] for run in (LOCK, THROW))
                else 'exact_indexed_member_without_complete_stock_read')


def classify_edge(link, candidates, archive, budget):
    result = {'declared_typed_subscene_path': link, 'candidate_members': candidates}
    covered = [row for row in candidates if row['status'] == 'native_member_covered']
    if len(covered) != 1:
        return dict(result, status='multiple_native_numbered_or_base_members' if covered
                    else 'no_complete_stock_member_coverage', scene_members_decoded=0)
    selected, = covered
    entry, payload, refusal = read_member(archive, selected['owner'], int(selected['member_key'], 16), LEAF_LIMIT)
    if refusal:
        return dict(result, status='bounded_member_decode_withheld', selected_path=selected['logical_path'],
                    scene_members_decoded=0, refusal=refusal)
    topology = scene_projection(payload, budget)
    other_links = topology.pop('other_typed_subscene_links', [])
    topology['other_reportable_subscene_link_count'] = len(other_links)
    status = ('exact_stock_member_projected' if topology['status'] == 'bounded_direct_root_and_first_children_parsed'
              else 'exact_stock_member_topology_outside_bound')
    return dict(result, status=status, selected_path=selected['logical_path'],
                scene_members_decoded=1, decoded_bytes=len(payload), decoded_sha256=entry['decoded_sha256'],
                topology=topology)


def zone_prerequisite(report):
    field, area = report['edges']
    if (report['kind'] != 'za_poco_t1_field_activation_edges'
            or report['numbered_parent_report_sha256'] != PARENT_SHA or report['further_subscenes_followed'] != 0
            or (field['declared_typed_subscene_path'], area['declared_typed_subscene_path']) != LINKS
            or any(row['status'] != 'exact_stock_member_projected' for row in (field, area))
            or field['topology']['direct_types'] != {'SubScene': 39}
            or field['topology']['first_child_types']
            or area['topology']['first_child_types'] != {'trinity_CollisionComponent': 133}):
        raise ValueError('poco_t1_zone_expected_exact_released_field_and_area_results')


def zone_dependency_paths(wrapper_paths, link):
    if len(link) > 180 or not re.fullmatch(r'(?:[A-Za-z0-9_-]+/|\.\./)*[A-Za-z0-9_-]+\.trscn', link):
        raise ValueError('poco_t1_zone_child_not_a_single_logical_path')
    relative = posixpath.join(posixpath.dirname(wrapper_paths[1]), link)
    child = logical_file(link if link.startswith('world/') else posixpath.normpath(relative))
    stem, suffix = posixpath.splitext(child)
    _, separator, tail = posixpath.basename(stem).rpartition('_')
    choices = (child,) if separator and tail.isdigit() else (child, stem + '_0' + suffix)
    if not child.startswith(T1_PREFIX) or any(path in wrapper_paths for path in choices):
        raise ValueError('poco_t1_zone_child_escaped_t1_or_repeats_wrapper')
    return choices


def zone_wrapper(archive, budget, wrapper_paths, candidates):
    retained = released_report(ZONE_JOB, ZONE_SHA)
    wrapper, = retained['edges']
    base, numbered = candidates
    if (retained['kind'] != 'za_poco_t1_zone_activation_edge'
            or retained['numbered_parent_report_sha256'] != PARENT_SHA
            or retained['field_comparison_report_sha256'] != FIELD_SHA
            or retained['original_owner_packs_opened'] != 1 or retained['further_subscenes_followed'] != 0
            or wrapper['declared_typed_subscene_path'] != ZONE_LINK
            or wrapper['status'] != 'exact_stock_member_projected'
            or wrapper['selected_path'] != wrapper_paths[1] or wrapper['candidate_members'] != candidates
            or base['status'] != 'exact_catalogue_member_missing' or numbered['status'] != 'native_member_covered'
            or any(not numbered['complete_encoded_member_coverage'][run] for run in (LOCK, THROW))
            or wrapper['decoded_bytes'] != ZONE_MEMBER_BYTES or wrapper['decoded_sha256'] != ZONE_MEMBER_SHA):
        raise ValueError('poco_t1_zone_child_exact_wrapper_receipt_changed')
    entry, payload, refusal = read_member(archive, numbered['owner'], fnv(wrapper_paths[1]), ZONE_MEMBER_BYTES)
    if refusal or len(payload) != ZONE_MEMBER_BYTES or entry['decoded_sha256'] != ZONE_MEMBER_SHA:
        raise ValueError('poco_t1_zone_child_exact_wrapper_payload_changed')
    topology = scene_projection(payload, budget)
    links = topology.pop('other_typed_subscene_links', [])
    topology['other_reportable_subscene_link_count'] = len(links)
    if (topology != wrapper['topology'] or topology['direct_types'] != {'SubScene': 1}
            or topology['root_subscene_link_count'] != 1 or topology['direct_typed_subscene_count'] != 1
            or topology['top_vector_and_direct_subscene_sets_equal'] is not True or len(links) != 1):
        raise ValueError('poco_t1_zone_child_expected_one_congruent_typed_edge')
    return links[0], zone_dependency_paths(wrapper_paths, links[0])


def index_paths(paths, stamp, budget):
    keys = {fnv(path) for path in paths}
    if len(keys) != len(paths):
        raise ValueError('poco_t1_field_edges_logical_key_alias')
    catalogue = archive_members(IMAGE, stamp[0], keys, budget)
    owners = {owner for matches in catalogue.values() for owner in matches}
    if len(owners) > OWNER_LIMIT or any(len(matches) > 1 for matches in catalogue.values()):
        raise ValueError('poco_t1_field_edges_owner_count_or_identity_ambiguous')
    return catalogue, owners


def probe(*, zone=False, zone_child=False):
    zone = zone or zone_child
    if zone:
        zone_prerequisite(released_report(FIELD_JOB, FIELD_SHA))
    links = (ZONE_LINK,) if zone else LINKS
    edges = exact_edges(released_report(PARENT_JOB, PARENT_SHA), links)
    reads = histories()
    stamp, budget = source_stamp(IMAGE), _Budget()
    budget.deadline = monotonic() + 26
    catalogue, owners = index_paths([path for choices in edges.values() for path in choices], stamp, budget)
    with IMAGE.open('rb') as stream:
        archive = Archive(IMAGE, stream, budget)
        if not all(fnv(owner) in archive.packs for owner in owners):
            raise ValueError('poco_t1_field_edges_owner_missing_from_original_index')
        rows = []
        for link, choices in edges.items():
            candidates = [native_candidate(path, catalogue[fnv(path)], archive, reads) for path in choices]
            if zone_child:
                link, choices = zone_wrapper(archive, budget, choices, candidates)
                child_catalogue, child_owners = index_paths(choices, stamp, budget)
                owners |= child_owners
                if (set(child_catalogue) & set(catalogue) or len(owners) > OWNER_LIMIT
                        or not all(fnv(owner) in archive.packs for owner in child_owners)):
                    raise ValueError('poco_t1_zone_child_owner_or_key_scope_grew')
                candidates = [native_candidate(path, child_catalogue[fnv(path)], archive, reads) for path in choices]
            rows.append(classify_edge(link, candidates, archive, budget))
        if not set(archive.opened) <= owners or archive.total_read > OWNER_LIMIT * PACK_LIMIT:
            raise ValueError('poco_t1_field_edges_owner_read_scope_grew')
    if source_stamp(IMAGE) != stamp:
        raise ValueError('poco_t1_field_edges_original_image_changed')
    result = {'kind': 'za_poco_t1_field_activation_edges', 'numbered_parent_report_sha256': PARENT_SHA,
              'edges': rows, 'exact_catalogue_owner_count': len(owners),
              'original_owner_packs_opened': len(archive.opened), 'original_owner_bytes_read': archive.total_read,
              'further_subscenes_followed': 0, 'game_payload_emitted': False,
              'native_activation_or_registration_verified': False}
    if zone:
        result.update(kind='za_poco_t1_zone_activation_edge', field_comparison_report_sha256=FIELD_SHA)
    if zone_child:
        result.update(kind='za_poco_t1_zone_child_activation_edge', zone_wrapper_report_sha256=ZONE_SHA,
                      zone_wrapper_decoded_sha256=ZONE_MEMBER_SHA,
                      further_subscenes_followed=rows[0]['scene_members_decoded'])
    return result


def self_test():
    wrapper = tuple(SUBSCENE_PREFIX + 't1_zone_/' + name for name in ('t1_zone.trscn', 't1_zone_0.trscn'))
    child = SUBSCENE_PREFIX + 't1_zone/part_/part'
    assert zone_dependency_paths(wrapper, '../t1_zone/part_/part.trscn') == (child + '.trscn', child + '_0.trscn')
    assert zone_dependency_paths(wrapper, child + '_2.trscn') == (child + '_2.trscn',)
    for invalid in ('t1_zone.trscn', 't1_zone_0.trscn', '/' + child + '.trscn', '../../../outside/part.trscn',
                    '../t1_zone//part_/part.trscn', 'ignored:/../part.trscn', 'part.trmdl'):
        try:
            zone_dependency_paths(wrapper, invalid)
        except ValueError:
            continue
        raise AssertionError('Expected the zone path guard to reject the synthetic invalid child')
    print('Zone child path scope and numbered alias synthetic checks passed.')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--zone', action='store_true')
    mode.add_argument('--zone-child', action='store_true')
    mode.add_argument('--self-test', action='store_true')
    args = parser.parse_args()
    if args.self_test:
        self_test()
    else:
        print(json.dumps(probe(zone=args.zone, zone_child=args.zone_child), allow_nan=False), flush=True)
