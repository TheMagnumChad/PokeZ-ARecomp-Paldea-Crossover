"""Read the selected Violet scene, its exact model and collision pack entries, and one mesh edge."""
from collections import Counter
from functools import cached_property
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import struct
import sys
from time import monotonic

sys.path.insert(0, str(Path(__file__).resolve().parent))
from violet_scene_selector import (
    DATA, DIRECTORY_LIMIT, MAX_BYTES, MiB, OODLE_FRAMES, OOZ, DescriptorError, Oodle, _Budget, _Reader,
    archive_members, fnv, index_romfs, inspect, literal_paths, numeric_vector, span, vector,
)


PACK_LIMIT = 16 * MiB
SCENE_PREFIXES = ('world/scene/parts/fieldroom/', 'world/scene/parts/field_room/',
                  'world/scene/parts/field/room/', 'world/scene/parts/')


class Archive:
    def __init__(self, image, stream, budget):
        self.stream = stream
        self.budget = budget
        if image.is_dir():
            entry = {'offset': 0, 'size': (image / 'arc/data.trpfs').stat().st_size}
        else:
            entry = next(row for row in index_romfs(image) if row['path'] == 'arc/data.trpfs')
        self.start = entry['offset']
        self.end = self.start + entry['size']
        magic, footer = struct.unpack('<8sQ', span(stream, self.start, 16, self.start, self.end))
        if magic != b'ONEPACK\0' or footer < 16 or not 0 < entry['size'] - footer <= DIRECTORY_LIMIT:
            raise ValueError('invalid_archive_footer')
        directory = _Reader(memoryview(span(stream, self.start + footer, entry['size'] - footer,
                                           self.start, self.end)), budget)
        hashes = numeric_vector(directory.root, 0)
        offsets = numeric_vector(directory.root, 1)
        if (len(hashes) != len(offsets) or len(set(hashes)) != len(hashes)
                or len(set(offsets)) != len(offsets) or any(not 16 <= offset < footer for offset in offsets)):
            raise ValueError('invalid_archive_index')
        ordered = sorted(offsets)
        ends = dict(zip(ordered, ordered[1:] + [footer]))
        self.packs = {key: (offset, ends[offset] - offset) for key, offset in zip(hashes, offsets)}
        self.opened = {}
        self.total_read = 0

    @cached_property
    def decoder(self):
        return Oodle(OOZ)

    def read_pack(self, pack_name, *, maximum_width=PACK_LIMIT):
        self.budget.check()
        if pack_name not in self.opened:
            offset, width = self.packs[fnv(pack_name)]
            if width > maximum_width or self.total_read + width > 40 * MiB:
                raise ValueError('dependency_pack_read_bound')
            data = span(self.stream, self.start + offset, width, self.start, self.end)
            self.total_read += width
            reader = _Reader(memoryview(data), self.budget)
            keys = numeric_vector(reader.root, 0)
            files = reader.root.vector(1, 8192, required=True)
            if len(keys) != len(files) or len(set(keys)) != len(keys):
                raise ValueError('invalid_pack_member_index')
            self.opened[pack_name] = (data, reader, dict(zip(keys, files)))
        return self.opened[pack_name]

    def member(self, pack_name, key, *, decode):
        data, reader, members = self.read_pack(pack_name)
        if key not in members:
            return None, None
        file = reader.table(members[key])
        compression = file.scalar(1, 'b', -1)
        length = file.scalar(3, 'Q')
        count, start = vector(file, 4, 1, len(data))
        stored = compression == -1 and length in (0, count)
        oodle = (compression >= 0 and 2 <= count < length and data[start] in (0x8c, 0xcc)
                 and data[start + 1] in OODLE_FRAMES)
        result = {'pack': pack_name, 'member_hash': f'{key:016x}', 'encoded_bytes': count,
                  'decoded_size_declared': length or count, 'encoding': 'stored' if stored else 'oodle' if oodle else 'unknown'}
        if not decode or not 0 < (length or count) <= MAX_BYTES:
            return result, None
        if stored:
            decoded = data[start:start + count]
        elif oodle:
            decoded = self.decoder.unpack(compression, length, data[start:start + count])
            if len(decoded) != length:
                raise ValueError('dependency_decoder_size_mismatch')
        else:
            return result, None
        result['decoded_sha256'] = hashlib.sha256(decoded).hexdigest()
        return result, decoded


def scene_path_candidates(scene, key, budget):
    flat = scene['pack'].removeprefix('arc/').removesuffix('.trpak')
    if not re.fullmatch(r'[a-zA-Z0-9_./-]{1,160}\.trscn', flat):
        return []
    possibilities = set()
    for prefix in SCENE_PREFIXES:
        joined = prefix.replace('/', '')
        if not flat.startswith(joined):
            continue
        rest = flat[len(joined):]
        last_number = re.search(r'[0-9]+(?=\.trscn$)', rest)
        tails = [rest]
        if last_number:
            tails.extend(rest[:last_number.start()] + str(n) + rest[last_number.end():] for n in range(8))
        for tail in set(tails):
            end = tail.rfind('.')
            for first in range(end):
                budget.check()
                for second in range(first, end):
                    bits = [bit for bit in (tail[:first], tail[first:second], tail[second:]) if bit]
                    candidate = prefix + '/'.join(bits)
                    if fnv(candidate) == key:
                        possibilities.add(candidate)
    # Hash-matched guesses and archive literals have different provenance.
    return sorted(possibilities)


def scene_nodes(data, expected_paths, budget):
    reader = _Reader(memoryview(data), budget)
    todo = [(at, 0) for at in reader.root.vector(4, 256, required=True)]
    seen = set()
    known = []
    object_types = Counter()
    while todo:
        at, depth = todo.pop()
        if at in seen or len(seen) >= 256 or depth > 8:
            continue
        seen.add(at)
        table = reader.table(at)
        type_name = reader.raw_string(table.pointer(0, required=True)).decode('utf-8', 'replace')
        object_types[type_name] += 1
        size, start = vector(table, 1, 1, MAX_BYTES)
        known.extend({'type_label': type_name, 'depth': depth, 'path': path}
                     for path in sorted(literal_paths(data[start:start + size], budget) & expected_paths))
        if table.field(2) is not None:
            todo.extend((child, depth + 1) for child in table.vector(2, 256, required=True))
    return {'object_type_counts': dict(object_types), 'literals_in_node_payloads': known}


def model_mesh_refs(model, path):
    refs = set()
    def collect(_index, raw):
        value = raw.decode('ascii', 'replace')
        if re.fullmatch(r'[a-zA-Z0-9_./-]{1,240}\.trmsh', value) and not {'', '.', '..'}.intersection(value.split('/')):
            refs.add(value)
        return False  # The strict parser collects exact raw names. Archive lookups happen afterward.
    parsed = inspect([('trmdl', model)], mesh_exists=collect)['roots'][0]
    folder = PurePosixPath(path).parent
    return parsed['mesh_reference_count'], {ref: sorted({ref, str(folder / ref)}) for ref in refs}


def main():
    budget = _Budget()
    budget.deadline = monotonic() + 18
    data = json.loads((DATA / 'violet-scene-selector-01.json').read_text(encoding='utf-8'))
    picked = data['selected_member']
    if not picked or not picked['directory_owner_matches']:
        raise ValueError('missing_verified_scene_selection')
    image = DATA / 'violet/extracted/v400/romfs/romfs.bin'
    before = image.stat()
    key = int(picked['member_hash'], 16)
    targets = {path: picked['directory_literal_owner_packs'][path] for path in picked['archive_verified_literals']
               if PurePosixPath(path).suffix in ('.trmdl', '.trcol')}
    if not targets or len(targets) > 4:
        raise ValueError('missing_or_unbounded_target_paths')
    with image.open('rb') as stream:
        archive = Archive(image, stream, budget)
        scene_entry, scene = archive.member(picked['pack'], key, decode=True)
        if scene is None or inspect([('trscn', scene)])['roots'][0]['decoded_bytes'] != picked['decoded_bytes']:
            raise ValueError('scene_recheck_failed')
        if not targets.keys() <= literal_paths(scene, budget):
            raise ValueError('target_literal_recheck_failed')
        try:
            nodes = scene_nodes(scene, set(targets), budget)
        except ValueError:
            budget.check()
            nodes = {'child_layout_verified': False}
        matches = archive_members(image, before.st_size, {key, *map(fnv, targets)}, budget)
        if matches[key] != [picked['pack']]:
            raise ValueError('scene_directory_owner_recheck_failed')
        entries = []
        for path, owner in targets.items():
            if matches[fnv(path)] != [owner]:
                raise ValueError('dependency_owner_recheck_failed')
            member, decoded = archive.member(owner, fnv(path), decode=True)
            if not member:
                raise ValueError('missing_exact_dependency_in_owner_pack')
            member.update(path=path, decoded_payload_read=decoded is not None)
            if path.endswith('.trmdl') and decoded:
                try:
                    count, refs = model_mesh_refs(decoded, path)
                except DescriptorError:
                    budget.check()
                else:
                    mesh_paths = {candidate for candidates in refs.values() for candidate in candidates}
                    mesh_owners = archive_members(image, before.st_size, {fnv(path) for path in mesh_paths}, budget)
                    resolved = []
                    for raw, candidates in refs.items():
                        found = [path for path in candidates if len(mesh_owners[fnv(path)]) == 1]
                        if len(found) == 1:
                            mesh_path = found[0]
                            mesh, _ = archive.member(mesh_owners[fnv(mesh_path)][0], fnv(mesh_path), decode=False)
                            if mesh:
                                resolved.append({'model_reference': raw, 'archive_path': mesh_path, 'member': mesh})
                    member.update(typed_mesh_reference_count=count, archive_verified_mesh_entries=resolved)
            entries.append(member)
    guesses = scene_path_candidates(picked, key, budget)
    after = image.stat()
    if (before.st_size, before.st_mtime_ns) != (after.st_size, after.st_mtime_ns):
        raise ValueError('source_changed_during_observation')
    report = {'scene_archive_entry': scene_entry, 'scene_declared_path_witnesses': picked['archive_verified_scene_paths'],
              'scene_hash_matching_path_guesses': guesses, 'scene_node_path_observations': nodes,
              'verified_archive_dependencies': entries, 'scene_dependency_schema_verified': False,
              'collision_schema_verified': False, 'native_scene_loaded': False, 'source_unchanged': True}
    with (DATA / 'violet-scene-dependencies-01.json').open('x', encoding='utf-8') as output:
        json.dump(report, output, indent=2)
        output.write('\n')
    print(json.dumps({'scene_entry_verified': True, 'dependency_entries_verified': len(entries),
                      'dependency_payloads_decoded': sum(entry['decoded_payload_read'] for entry in entries),
                      'typed_model_mesh_references': sum(entry.get('typed_mesh_reference_count', 0) for entry in entries),
                      'archive_mesh_entries_verified': sum(len(entry.get('archive_verified_mesh_entries', ())) for entry in entries),
                      'scene_hash_matching_path_guesses': len(guesses),
                      'native_scene_loaded': False, 'source_unchanged': True}), flush=True)


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, KeyError, StopIteration) as error:
        print(json.dumps({'dependency_probe_failed': type(error).__name__,
                          'elapsed_limit': str(error) == 'elapsed_limit',
                          'pack_read_bound': str(error) == 'dependency_pack_read_bound'}), flush=True)
        raise SystemExit(1) from None
