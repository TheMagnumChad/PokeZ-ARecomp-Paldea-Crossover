"""Join only the verified native resource key to the staged Z-A archive catalogue."""

from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import posixpath
import re
from time import monotonic

from build_za_hotel_host_clock import digest, require
from verify_violet_academy_walk_runtime import completed_run
from violet_scene_dependencies import Archive, _Budget, archive_members, fnv, index_romfs
from violet_scene_stage import source_stamp
from za_hotel_2f_destination_live import NAME_OUT, NAME_RUN, PATH_OUT, PATH_RUN, exact_name, name_readback, path_readback
from za_hotel_2f_dispatch_clock import CAPTURES
from za_native_hotel_subscenes import PARENT
from za_native_scene_delivery import HOTEL_PACK, QA
from za_native_station_profile_diff import bounded_bytes
from za_native_trace_packs import INPUT


def candidate_keys(name):
    proposals = {'verbatim': name}
    mount = re.match(r'^[A-Za-z][A-Za-z0-9_]{0,15}:/+', name)
    rest = name[mount.end():] if mount else name.lstrip('/')
    if rest != name:
        proposals['root_relative'] = rest
    normalized = posixpath.normpath(rest)
    if normalized != rest:
        proposals['collapsed_components'] = normalized
    if normalized.startswith('../'):
        proposals['lobby_scene_relative'] = posixpath.normpath(posixpath.join(posixpath.dirname(PARENT), rest))
    if normalized != normalized.lower():
        proposals['casefolded'] = normalized.lower()
    folder, leaf = posixpath.split(normalized)
    stem, suffix = posixpath.splitext(leaf)
    if suffix == '.trscn' and re.fullmatch(r't[0-9]_i[0-9]{3}(?:_[0-9]+)?', stem) and posixpath.basename(folder) == stem + '_':
        proposals['numbered_root_member'] = posixpath.join(folder, stem + '_0' + suffix)
    return proposals


def main(use_name=False):
    run, host_dir = (NAME_RUN, NAME_OUT) if use_name else (PATH_RUN, PATH_OUT)
    direction = QA / run
    completed_run(direction, f'paldea-unified-za-{run}', CAPTURES)
    receipt_path = direction / 'receipt.json'
    native = json.loads(bounded_bytes(receipt_path, 16 << 10))
    host = json.loads(bounded_bytes(host_dir / 'receipt.json', 8192))
    control_path = Path(__file__).with_name(f'unified-za-{run}.json')
    identity = native['hotel_2f_choice_identity']
    require((identity['host_sha256'], identity['library_sha256']) == (host['host_sha256'], host['expected_unchanged_library_sha256'])
            and identity['control_sha256'] == digest(control_path) and native['global_input_or_desktop_switch'] is False,
            'The archived native replay does not match the owned path observer')
    log = bounded_bytes(direction / 'game.log', 16 << 20).decode('utf-8', errors='replace').lower()
    trace = bounded_bytes(direction / 'romfs-reads.log', 4 << 20).decode('ascii').splitlines()
    verified = name_readback(log, trace) if use_name else path_readback(log, trace)
    operands = verified['comparison_operand_identity']
    require(operands == native['hotel_2f_storage_request']['comparison_operand_identity'], 'Retained native operands disagree')
    value, pattern = operands['value'], operands['pattern']
    require(host['catalogue_key_initial_value'] == f'{fnv(""):016x}'
            and pattern == {'class': 'path', 'length': 6, 'fnv1a64': 'f17bbdee297ae4c6', 'data_mount_prefix': True,
                        'catalogue_key_fnv1a64': f'{fnv(""):016x}'}, 'Expected the stock data-mount comparison prefix')
    key = value['catalogue_key_fnv1a64']
    keys = {'verbatim': int(key, 16)} if key else {}
    name_shape = None
    if use_name:
        name = exact_name(log, verified['destination_carrier']['thread'])
        require(sha256(name.encode('ascii')).hexdigest() == native['hotel_2f_storage_request']['verified_private_path_sha256']
                and f'{fnv(name):016x}' == key and not value['data_mount_prefix'], 'The private name does not match the known operand')
        keys = {method: fnv(candidate) for method, candidate in candidate_keys(name).items()}
        head, extension = posixpath.splitext(name)
        components = head.split('/')
        name_shape = {'extension': extension if re.fullmatch(r'\.[A-Za-z0-9]{1,12}', extension) else None,
                      'component_count': len(components), 'leading_slash': name.startswith('/'), 'has_mount': ':/' in name,
                      'relative_parent_component': '..' in components, 'lobby_area_token_component': 't1_i001' in components,
                      'second_floor_token_component': 't1_i001_4' in components,
                      'lobby_root_family': components[-2:] == ['t1_i001_', 't1_i001'],
                      'converter_entry_offset': verified['comparison_consumer_entry_offset']}

    path = INPUT / 'za/romfs.bin'
    stamp = source_stamp(path)
    budget = _Budget()
    budget.deadline = monotonic() + 10
    results = []
    if keys:
        wanted = set(keys.values())
        catalogue = archive_members(path, stamp[0], wanted, budget)
        loose = {key: 0 for key in wanted}
        for row in index_romfs(path):
            native_key = fnv(row['path'])
            if native_key in loose:
                loose[native_key] += 1
        with path.open('rb') as stream:
            archive = Archive(path, stream, budget)
            for method, native_key in keys.items():
                owners = catalogue[native_key]
                owner_reads = []
                for owner in owners:
                    bounds = archive.packs.get(fnv(owner))
                    if bounds:
                        prefix = f'arc/data.trpfs {bounds[0]:x} {bounds[1]:x} '
                        owner_reads.extend(i for i, row in enumerate(trace, 1) if row.startswith(prefix))
                results.append({'method': method, 'matched_archive_members': len(owners), 'loose_romfs_matches': loose[native_key],
                                'whole_owner_read_ordinals': sorted(set(owner_reads)), 'direct_pack_key_match': native_key in archive.packs,
                                'matches_exact_lobby_owner': owners == [HOTEL_PACK]})
            require(not archive.opened and archive.total_read == 0, 'Only catalogue metadata may be inspected')
    require(source_stamp(path) == stamp, 'The staged game changed during the catalogue check')
    print(json.dumps({'native_operand_receipt_sha256': digest(receipt_path), 'pattern_is_data_mount_prefix': True,
                      'value': value, 'scope': name_shape, 'lookup_results': results,
                      'archive_payloads_opened': 0, 'area_selection_verified': False}), flush=True)


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--exact-name', action='store_true')
    main(use_name=parser.parse_args().exact_name)
