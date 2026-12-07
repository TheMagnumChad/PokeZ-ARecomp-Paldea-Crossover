"""Resolve the exact typed spawner SubScene path that the earlier scope withheld."""

from argparse import ArgumentParser
from hashlib import sha256
import json
import posixpath
import re
from time import monotonic

from violet_scene_dependencies import Archive, _Budget, archive_members, fnv
from violet_scene_room_family import read_member
from violet_scene_stage import source_stamp
from za_native_hotel_saved_pose_compare import released_report
from za_native_station_asset_identity import member_coverage
from za_native_station_profile_diff import bounded_bytes
from za_poco_stock_spawner_holder_edge import (
    HASHLIST, HASHLIST_SHA, IMAGE, LEAF, LOCK, OWNER, OWNER_EXTENT, PATHS, THROW,
    admitted, candidate_paths, histories, leaf_edge,
)


PREVIOUS_JOB = 'paldea-za-poco-stock-spawner-holder-edge-01'
PREVIOUS_SHA = '2b86aa2fa323708f77bb1a0e10befba85d31a6cfd43b66a07d501206c38f550d'
AREA = 'world/ik_scene/field/area/'
PATH = re.compile(r'(?:\.\./)*(?:[A-Za-z0-9_-]+/){1,20}[A-Za-z0-9_-]+\.trscn\Z')


def resolved_path(literal):
    if not isinstance(literal, str) or len(literal) > 220 or not PATH.fullmatch(literal):
        return None
    path = literal if literal.startswith('world/') else posixpath.normpath(posixpath.join(posixpath.dirname(LEAF), literal))
    return path if path.startswith(AREA) else None


def catalogue_paths(literal, lines):
    if not (path := resolved_path(literal)):
        return []
    stem, suffix = posixpath.splitext(path)
    paths = (path,) if stem.endswith('_0') else (path, stem + '_0' + suffix)
    return [name for name in paths if f'0x{fnv(name):016X} {name}'.encode('ascii') in lines]


def probe():
    previous = released_report(PREVIOUS_JOB, PREVIOUS_SHA)
    if previous['one_original_typed_leaf_edge'] != {
        'typed_leaf_root_path': None, 'root_path_vector_storage': 'present_nonempty', 'exact_catalogue_paths': [],
    }:
        raise ValueError('The exact earlier scoped SubScene refusal changed')
    prior = admitted()[LEAF]
    expected = prior['exact_member']
    reads = histories()
    stamp, budget = source_stamp(IMAGE), _Budget()
    budget.deadline = monotonic() + 22
    with IMAGE.open('rb') as stream:
        archive = Archive(IMAGE, stream, budget)
        if archive.packs.get(fnv(OWNER)) != OWNER_EXTENT:
            raise ValueError('The one original streaming archive owner changed')
        archive.read_pack(OWNER, maximum_width=OWNER_EXTENT[1])
        for run in (LOCK, THROW):
            if member_coverage(archive, OWNER, LEAF, reads[run]) != prior['whole_stock_encoded_member_delivery'][run]:
                raise ValueError('The exact prior stock SubScene coverage changed')
        entry, data, refusal = read_member(archive, OWNER, PATHS[LEAF], 328)
        if refusal or entry != expected or data is None or len(data) != 328:
            raise ValueError('The exact stock SubScene member changed')
        literal, storage = leaf_edge(data, budget)
        if storage != 'present_nonempty' or candidate_paths(LEAF, literal) or len(literal) > 220 or not literal.isascii() or not literal.isprintable():
            raise ValueError('The exact bounded original path cannot be reported under the previous scope')
    raw = bounded_bytes(HASHLIST, 16 << 20)
    if sha256(raw).hexdigest() != HASHLIST_SHA:
        raise ValueError('The exact local original pathname catalogue changed')
    names = catalogue_paths(literal, set(raw.splitlines()))
    keys = {fnv(name): name for name in names}
    owners = archive_members(IMAGE, stamp[0], set(keys), budget) if keys else {}
    if source_stamp(IMAGE) != stamp:
        raise ValueError('The original archive changed during the bounded check')
    return {'kind': 'za_stock_spawner_bounded_leaf_path', 'prior_leaf_scope_sha256': PREVIOUS_SHA,
            'exact_typed_subscene_literal': literal, 'relative_scope_path': resolved_path(literal),
            'exact_indexed_candidate_owners': {keys[key]: rows for key, rows in owners.items()},
            'target_payload_opened': False, 'runtime_spawner_or_point_verified': False}


def self_test():
    literal = '../../other_/other.trscn'
    path = resolved_path(literal)
    assert path and path.startswith(AREA) and path.endswith('/other_/other.trscn')
    numbered = path.removesuffix('.trscn') + '_0.trscn'
    assert catalogue_paths(literal, {f'0x{fnv(numbered):016X} {numbered}'.encode()}) == [numbered]
    assert resolved_path('../../../../../../../../other_/other.trscn') is None
    assert resolved_path('world/ik_scene/field/area/../../other_/other.trscn') is None
    assert resolved_path('world/ik_scene/field/area/a.tbl') is None


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--self-test', action='store_true')
    if parser.parse_args().self_test:
        self_test()
        print('Exact numbered path and escaped-path refusals passed.')
    else:
        print(json.dumps(probe(), allow_nan=False), flush=True)
