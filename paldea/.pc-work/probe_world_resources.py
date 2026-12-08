"""Compare actual Violet and Z-A Trinity container metadata and one scene-setting pair."""
from collections import Counter
from itertools import combinations
import json
import os
from pathlib import Path
import re
import struct
import sys

from paldea_romfs import index_romfs
from paldea_descriptor import inspect, _Reader, _Budget, DescriptorError, MAX_BYTES
from sv_source import PRIVATE

DATA = PRIVATE / 'world-integration-inputs-01'
ZA = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ZA / 'tools/za'))
from lod_mod import fnv
from trinity import Oodle as _Oodle

OOZ = os.environ.get('PALDEA_OOZ_LIBRARY')


class Oodle(_Oodle):
    def __init__(self, path):
        if not path:
            raise ValueError('Set PALDEA_OOZ_LIBRARY to your local ooz decoder for compressed members.')
        super().__init__(path)


MiB = 1024**2
DIRECTORY_LIMIT = 48 * MiB
PACK_LIMIT = 8 * MiB
MAX_PACKS = 180_000
NAME_PATTERN = re.compile(r'(?:graphics_setting|lod_setting).*\.trscn\.trpak$')
SAMPLE_PREFIXES = ('world/ik_scene/parts/', 'world/ik_scene/', 'world/scene/', 'world/', 'ik_scene/parts/', '')
OODLE_FRAMES = (0x06, 0x0A, 0x0B, 0x0C, 0x0D)


def span(stream, at, width, lower, upper):
    if at < lower or width < 0 or at + width > upper:
        raise ValueError('resource_span_out_of_bounds')
    stream.seek(at)
    data = stream.read(width)
    if len(data) != width:
        raise ValueError('short_resource_read')
    return data


def vector(table, slot, width, limit=MAX_PACKS):
    base = table.pointer(slot, required=True)
    count = table.reader.unpack('I', base)
    if count > limit:
        raise ValueError('resource_vector_limit')
    begin = base + 4
    table.reader.check(begin, count * width)
    return count, begin


def numeric_vector(table, slot):
    n, at = vector(table, slot, 8)
    return struct.unpack_from(f'<{n}Q', table.reader.data, at)


def pick_scene_file(name, hashes, budget):
    """Recover a flattened pack name only when a unique path hashes to a real member."""
    stem = name.removeprefix('arc/').removesuffix('.trpak')
    if not stem.endswith('.trscn') or len(stem) > 160 or '\\' in stem or '..' in stem:
        return None
    found = set()
    for prefix in SAMPLE_PREFIXES:
        joined = prefix.replace('/', '')
        if not stem.startswith(joined):
            continue
        rest = stem[len(joined):]
        # Known outer prefixes first. Split at most twice inside the remaining
        # flattened name. This search never treats a similar name as a match.
        stem_end = len(rest) - len('.trscn')
        cuts = [i for i in range(1, stem_end) if rest[i - 1] != '/' and rest[i] != '/']
        for count in range(3):
            for index, split in enumerate(combinations(cuts, count)):
                if index % 256 == 0:
                    budget.check()
                starts = (0, *split)
                ends = (*split, len(rest))
                candidate = prefix + '/'.join(rest[start:end] for start, end in zip(starts, ends))
                if fnv(candidate) in hashes:
                    found.add(candidate)
        if len(found) > 1:
            return None
    return next(iter(found), None)


def read_metadata(path, budget, *, select_packs=None):
    before = path.stat()
    with path.open('rb') as stream:
        header = struct.unpack('<10Q', span(stream, 0, 80, 0, before.st_size))
        if header[0] != 80 or header[4] + header[8] > DIRECTORY_LIMIT:
            raise ValueError('romfs_metadata_limit')
    entries = {row['path']: (row['offset'], row['size']) for row in index_romfs(path)
               if row['path'] in ('arc/data.trpfd', 'arc/data.trpfs')}
    fd_start, fd_size = entries['arc/data.trpfd']
    fs_start, fs_size = entries['arc/data.trpfs']
    fs_end = fs_start + fs_size
    if fd_size > DIRECTORY_LIMIT:
        raise ValueError('pack_directory_byte_limit')
    with path.open('rb') as stream:
        directory = _Reader(memoryview(span(stream, fd_start, fd_size, 0, before.st_size)), budget)
        fd_pack_count, names_at = vector(directory.root, 1, 4)
        names = [directory.raw_string(directory.indirect(names_at + i * 4)).decode('utf-8')
                 for i in range(fd_pack_count)]
        if len(set(names)) != len(names):
            raise ValueError('duplicate_pack_name')
        packed_files, _ = vector(directory.root, 0, 8, 2_000_000)
        packed_rows, _ = vector(directory.root, 2, 4, 2_000_000)
        if packed_files != packed_rows:
            raise ValueError('pack_directory_file_vector_mismatch')
        magic, root_at = struct.unpack('<8sQ', span(stream, fs_start, 16, fs_start, fs_end))
        if magic != b'ONEPACK\0' or root_at < 16 or not 0 < fs_size - root_at <= DIRECTORY_LIMIT:
            raise ValueError('unsupported_ONEPACK_directory')
        archive = _Reader(memoryview(span(stream, fs_start + root_at, fs_size - root_at, fs_start, fs_end)), budget)
        hashes = numeric_vector(archive.root, 0)
        offsets = numeric_vector(archive.root, 1)
    if len(hashes) != len(offsets) or len(set(hashes)) != len(hashes) or len(set(offsets)) != len(offsets):
        raise ValueError('pack_archive_vector_mismatch')
    ordered = sorted(offsets)
    if any(not 16 <= offset < root_at for offset in ordered):
        raise ValueError('pack_offset_out_of_bounds')
    ends = dict(zip(ordered, ordered[1:] + [root_at]))
    spans = dict(zip(hashes, [(at, ends[at] - at) for at in offsets]))
    matched = [(name, *spans[key]) for name in names if (key := fnv(name)) in spans]
    types = Counter(Path(name.removesuffix('.trpak')).suffix or '(none)' for name, _, _ in matched)
    candidates = [(name, at, width) for name, at, width in matched if 'scene' in name and
                  'common_resident' not in name and NAME_PATTERN.search(name) and width <= PACK_LIMIT]
    loose_role = [(name, at, width) for name, at, width in matched if name.endswith('.trscn.trpak')
                  and width <= PACK_LIMIT and re.search(r'world|area|field|scene', name)]
    # Violet does not name its scene-setting packs like Z-A. A nearby catalogue
    # role qualifies this only as a read-only sample until the descriptor agrees.
    if not candidates:
        candidates = sorted(loose_role, key=lambda row: (not bool(re.search(r'field|world|area', row[0])), row[2]))
    else:
        candidates.sort()
    result = {'image': path, 'stat': before, 'fs_start': fs_start, 'fs_end': fs_end,
              'packs_by_type': dict(types), 'directory_pack_count': fd_pack_count,
              'archive_pack_count': len(hashes), 'named_pack_count': len(matched), 'packed_files': packed_files,
              'setting_candidate_count': sum(bool(NAME_PATTERN.search(name)) for name, _, _ in candidates),
              'scene_candidate_count': len(loose_role), 'candidates': candidates}
    if select_packs is not None:
        result['selected_pack_metadata'] = [row for row in matched if select_packs(row[0])]
    return result


def select_setting(report, budget):
    # Resolve the scene filename against actual member hashes before reading its payload.
    observations = Counter()
    decoded_bytes = 0
    inspected = 0
    decoder = None
    with report['image'].open('rb') as stream:
        for name, at, width in report['candidates'][:8]:
            payload = span(stream, report['fs_start'] + at, width, report['fs_start'], report['fs_end'])
            pack = _Reader(memoryview(payload), budget)
            file_hashes = numeric_vector(pack.root, 0)
            files = pack.root.vector(1, 1024, required=True)
            if len(files) != len(file_hashes):
                raise ValueError('pack_entry_mismatch')
            if not files:
                observations['empty_pack'] += 1
                continue
            path = pick_scene_file(name, set(file_hashes), budget)
            if len(set(file_hashes)) != len(file_hashes):
                observations['duplicate_member_hash'] += 1
                continue
            if path is not None:
                indices = [file_hashes.index(fnv(path))]
            else:
                observations['main_member_unresolved'] += len(files) != 1
                # Compare only recognizable settings members. The member hash
                # identifies its archive entry but cannot establish a resource path.
                indices = range(min(len(files), 4))
            for index in indices:
                if inspected >= 32 or decoded_bytes >= 8 * MiB:
                    return None, {'prefixes_seen': dict(observations), 'stop_reason': 'bounded_sample_limit'}
                file = pack.table(files[index])
                try:
                    compression = file.scalar(1, 'b', -1)
                    decoded_size = file.scalar(3, 'Q')
                    size, start = vector(file, 4, 1, MAX_BYTES)
                except ValueError:
                    observations['unsupported_entry_layout_or_size'] += 1
                    continue
                data = payload[start:start + size]
                if decoded_bytes + (decoded_size or size) > 8 * MiB:
                    observations['decoded_byte_limit'] += 1
                    continue
                if compression == -1 and decoded_size in (0, len(data)):
                    decoded = data
                    codec = 'stored'
                elif (compression >= 0 and len(data) >= 2 and data[0] in (0x8c, 0xcc)
                      and data[1] in OODLE_FRAMES and len(data) < decoded_size <= MAX_BYTES):
                    decoder = decoder or Oodle(OOZ)
                    decoded = decoder.unpack(compression, decoded_size, data)
                    if len(decoded) != decoded_size:
                        raise ValueError('decoded_length_mismatch')
                    codec = 'oodle'
                else:
                    observations['unsupported_encoding'] += 1
                    continue
                inspected += 1
                decoded_bytes += len(decoded)
                try:
                    parsed = inspect([('trscn', decoded)])['roots'][0]
                except DescriptorError:
                    observations['different_or_invalid_descriptor_shape'] += 1
                    continue
                if not parsed['reader_subset_recognized']:
                    key = 'scene_envelope_with_other_objects' if parsed['object_count'] else 'empty_scene_envelope'
                    observations[key] += 1
                    continue
                return decoded, {'codec': codec, 'catalogue_role': 'area_setting_candidate',
                                 'private_pack_name': name, 'private_file_path': path,
                                 'private_member_hash': f'{file_hashes[index]:016x}',
                                 'exact_main_member_hash_match': path is not None,
                                 'prefixes_seen': dict(observations)}
    return None, {'prefixes_seen': dict(observations), 'decoded_candidate_found': False}


def main():
    receipt = json.loads((DATA / 'input-receipt.json').read_text(encoding='utf-8'))
    if not receipt['both_inputs_ready']:
        raise RuntimeError('Two verified prepared inputs are required.')
    paths = {'za': DATA / 'za/romfs.bin', 'violet': DATA / 'violet/extracted/v400/romfs/romfs.bin'}
    budget = _Budget()
    reports = {title: read_metadata(path, budget) for title, path in paths.items()}
    decoded = []
    for title, row in reports.items():
        try:
            data, scene = select_setting(row, budget)
        except (OSError, ValueError) as error:
            data, scene = None, {'decoded_candidate_found': False, 'stop_reason': str(error)}
        if data is not None:
            decoded.append(('trscn', data))
        row['picked_setting'] = scene
        after = row.pop('image').stat()
        before = row.pop('stat')
        if (before.st_size, before.st_mtime_ns) != (after.st_size, after.st_mtime_ns):
            raise RuntimeError('A source image changed during inspection.')
        for key in ('fs_start', 'fs_end', 'candidates'):
            del row[key]
    shared_types = set(reports['za']['packs_by_type']) & set(reports['violet']['packs_by_type'])
    result = {'offline': True, 'sources_unchanged': True, 'titles': reports,
              'shared_pack_extension_count': len(shared_types), 'decoded_setting_count': len(decoded),
              'paired_scene_setting_layout': inspect(decoded) if len(decoded) == 2 else None,
              'native_scene_loaded': False, 'resources_and_saves_written': False}
    report_path = DATA / 'world-resource-layout-05.json'
    with report_path.open('x', encoding='utf-8') as out:
        out.write(json.dumps(result, indent=2) + '\n')
    print(json.dumps({'pack_metadata_compared': True,
                      'shared_pack_extension_count': len(shared_types), 'decoded_setting_count': len(decoded),
                      'scene_loaded': False}), flush=True)


if __name__ == '__main__':
    main()
