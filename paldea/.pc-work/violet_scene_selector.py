"""Select a Violet scene by its exact archive member and verify path witnesses."""
import json
from pathlib import Path
import re
import struct
import sys
from time import monotonic

sys.path.insert(0, str(Path(__file__).resolve().parent))
from probe_world_resources import (
    DATA, DIRECTORY_LIMIT, MAX_BYTES, MiB, OODLE_FRAMES, OOZ,
    DescriptorError, Oodle, _Budget, _Reader, fnv, index_romfs, inspect,
    numeric_vector, read_metadata, span, vector,
)


PATH_CHARS = rb"A-Za-z0-9_./-"
PATH = re.compile(
    rb"(?<![" + PATH_CHARS + rb"])([" + PATH_CHARS + rb"]{1,240}\.(?:"
    rb"trscn|trmdl|trmsh|trmbf|trcol|trtrr|trnm|trins|trsot|trmdt|trtml|trcma|trspb|"
    rb"trmat|trmtr|trskl|trnav|trnvm|trphs|trterrain|bfres|hkx|gfbmdl|gfbanm))\0"
)
GEOMETRY = {'.trmdl', '.trmsh', '.bfres', '.gfbmdl'}
MAX_PACKS = 12
MAX_MEMBERS = 80
MAX_DECODED = 16 * MiB


def literal_paths(blob, budget):
    paths = set()
    for match in PATH.finditer(blob):
        budget.check()
        start = match.start(1)
        raw = match[1]
        if (start >= 4 and struct.unpack_from('<I', blob, start - 4)[0] == len(raw)
                and not {b'', b'.', b'..'}.intersection(raw.split(b'/'))):
            paths.add(raw.decode('ascii'))
    return paths


def archive_members(image, image_size, wanted, budget):
    if image.is_dir():
        source = image / 'arc/data.trpfd'
        offset, size = 0, source.stat().st_size
        image_size = size
    else:
        source = image
        entry = next(row for row in index_romfs(image) if row['path'] == 'arc/data.trpfd')
        offset, size = entry['offset'], entry['size']
    if size > DIRECTORY_LIMIT:
        raise ValueError('directory_limit')
    with source.open('rb') as stream:
        data = span(stream, offset, size, 0, image_size)
    directory = _Reader(memoryview(data), budget)
    count, start = vector(directory.root, 0, 8, 2_000_000)
    pack_count, names_at = vector(directory.root, 1, 4)
    row_count, rows_at = vector(directory.root, 2, 4, 2_000_000)
    if row_count != count:
        raise ValueError('directory_row_count_mismatch')
    hits = {key: [] for key in wanted}
    for index, (key,) in enumerate(struct.iter_unpack('<Q', memoryview(data)[start:start + count * 8])):
        if index % 4096 == 0:
            budget.check()
        if key in hits:
            record = directory.table(directory.indirect(rows_at + index * 4))
            pack_index = record.scalar(0, 'Q')
            if pack_index >= pack_count:
                raise ValueError('directory_pack_index_out_of_bounds')
            name_at = directory.indirect(names_at + pack_index * 4)
            hits[key].append(directory.raw_string(name_at).decode('utf-8'))
    return hits


def scan_candidates(catalogue, budget):
    decoder = None
    decoded_bytes = 0
    inspected = 0
    scenes = []
    packs = catalogue['candidates'][:MAX_PACKS]
    with catalogue['image'].open('rb') as stream:
        for pack_name, at, width in packs:
            budget.check()
            payload = span(stream, catalogue['fs_start'] + at, width,
                           catalogue['fs_start'], catalogue['fs_end'])
            pack = _Reader(memoryview(payload), budget)
            hashes = numeric_vector(pack.root, 0)
            files = pack.root.vector(1, 1024, required=True)
            if len(files) != len(hashes) or len(set(hashes)) != len(hashes):
                raise ValueError('invalid_member_identity')
            for table_at, member_hash in zip(files, hashes):
                budget.check()
                if inspected >= MAX_MEMBERS:
                    return scenes, inspected, False
                inspected += 1
                try:
                    member = pack.table(table_at)
                    compression = member.scalar(1, 'b', -1)
                    length = member.scalar(3, 'Q')
                    count, start = vector(member, 4, 1, len(payload))
                except ValueError:
                    budget.check()
                    continue
                if not 0 < (length or count) <= MAX_BYTES:
                    continue
                if decoded_bytes + (length or count) > MAX_DECODED:
                    return scenes, inspected, False
                packed = payload[start:start + count]
                if compression == -1 and length in (0, count):
                    data = packed
                elif (compression >= 0 and 2 <= count < length and packed[0] in (0x8c, 0xcc)
                      and packed[1] in OODLE_FRAMES):
                    decoder = decoder or Oodle(OOZ)
                    try:
                        data = decoder.unpack(compression, length, packed)
                    except ValueError:
                        continue
                    if len(data) != length:
                        raise ValueError('decoded_length_mismatch')
                else:
                    continue
                decoded_bytes += len(data)
                try:
                    envelope = inspect([('trscn', data)])['roots'][0]
                except DescriptorError:
                    continue
                if not envelope['object_count']:
                    continue
                resource = _Reader(memoryview(data), budget)
                components = []
                for object_at in resource.root.vector(4, 256, required=True):
                    node = resource.table(object_at)
                    label = resource.raw_string(node.pointer(0, required=True)).decode('utf-8', 'replace')
                    size, offset = vector(node, 1, 1, MAX_BYTES)
                    paths = literal_paths(data[offset:offset + size], budget)
                    components.append({'type_label': label, 'literal_paths': sorted(paths)})
                # The root scan can also see untyped strings outside the component payloads.
                scenes.append({'pack': pack_name, 'pack_hash': f'{fnv(pack_name):016x}',
                               'member_hash': f'{member_hash:016x}', 'decoded_bytes': len(data),
                               'components': components, 'literal_paths': sorted(literal_paths(data, budget))})
    return scenes, inspected, len(catalogue['candidates']) <= MAX_PACKS


def confirm_paths(scenes, owner_packs):
    scene_hashes = {scene['member_hash'] for scene in scenes}
    witnesses = {path for scene in scenes for path in scene['literal_paths'] if path.endswith('.trscn')}
    witnessed_scenes = {}
    for path in sorted(witnesses):
        key = fnv(path)
        if len(owner_packs[key]) == 1 and f'{key:016x}' in scene_hashes:
            witnessed_scenes.setdefault(f'{key:016x}', []).append(path)
    for scene in scenes:
        owners = owner_packs[int(scene['member_hash'], 16)]
        scene['directory_hash_occurrences'] = len(owners)
        scene['directory_owner_matches'] = owners == [scene['pack']]
        scene['archive_verified_scene_paths'] = witnessed_scenes.get(scene['member_hash'], [])
        scene['archive_verified_literals'] = [
            path for path in scene.pop('literal_paths') if len(owner_packs[fnv(path)]) == 1
        ]
        scene['directory_literal_owner_packs'] = {
            path: owner_packs[fnv(path)][0] for path in scene['archive_verified_literals']
        }
        scene['geometry_named_literals'] = [
            path for path in scene['archive_verified_literals'] if Path(path).suffix in GEOMETRY
        ]


def main():
    budget = _Budget()
    budget.deadline = monotonic() + 14
    fixture = b'world/test/model.trmdl'
    assert literal_paths(struct.pack('<I', len(fixture)) + fixture + b'\0', budget) == {fixture.decode('ascii')}
    assert literal_paths(b'\0\0\0\0' + fixture + b'\0', budget) == set()
    receipt = json.loads((DATA / 'input-receipt.json').read_text(encoding='utf-8'))
    if not receipt['both_inputs_ready']:
        raise ValueError('fresh_inputs_unavailable')
    image = DATA / 'violet/extracted/v400/romfs/romfs.bin'
    catalogue = read_metadata(image, budget)
    scenes, inspected, sampled_all = scan_candidates(catalogue, budget)
    wanted = {fnv(path) for scene in scenes for path in scene['literal_paths']}
    wanted.update(int(scene['member_hash'], 16) for scene in scenes)
    before = catalogue['stat']
    confirm_paths(scenes, archive_members(image, before.st_size, wanted, budget))
    after = image.stat()
    if (before.st_size, before.st_mtime_ns) != (after.st_size, after.st_mtime_ns):
        raise ValueError('source_changed_during_observation')
    confirmed = [scene for scene in scenes if scene['directory_owner_matches']]
    picked = min(confirmed, key=lambda scene: (not bool(scene['geometry_named_literals']),
                 not bool(scene['archive_verified_scene_paths']), scene['decoded_bytes'],
                 scene['pack'], scene['member_hash']), default=None)
    report = {'candidate_pack_cap': MAX_PACKS, 'examined_all_candidate_packs': sampled_all,
              'inspected_members': inspected, 'archive_verified_scene_members': len(confirmed),
              'selected_member': picked, 'sampled_scene_envelopes': scenes,
              'loose_path_witness_scope': 'length-prefixed literal and unique archive hash',
              'typed_dependencies_verified': False, 'native_scene_loaded': False, 'source_unchanged': True}
    with (DATA / 'violet-scene-selector-01.json').open('x', encoding='utf-8') as output:
        json.dump(report, output, indent=2)
        output.write('\n')
    print(json.dumps({'archive_verified_scene_members': len(confirmed), 'inspected_members': inspected,
                      'exact_member_selected': picked is not None,
                      'selected_literal_scene_path_witnesses': len(picked['archive_verified_scene_paths']) if picked else 0,
                      'selected_archive_verified_geometry_literals': len(picked['geometry_named_literals']) if picked else 0,
                      'native_scene_loaded': False, 'source_unchanged': True}), flush=True)


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, KeyError, StopIteration) as error:
        print(json.dumps({'selector_failed': type(error).__name__,
                          'elapsed_limit': str(error) == 'elapsed_limit'}), flush=True)
        raise SystemExit(1) from None
