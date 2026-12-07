"""Check five exact exit-only city scene pack names and their bounded member shapes."""

import json
from pathlib import Path
import sys
from time import monotonic

sys.path.insert(0, str(Path(__file__).resolve().parent))
from za_native_field_members import numbered_parts, receipt, scene_shape
from za_native_trace_packs import INPUT, PRIVATE
from violet_scene_dependencies import Archive, _Budget, archive_members, fnv, literal_paths
from violet_scene_stage import source_stamp


TRACE_REPORT = 'paldea-unified-za-departure-trace-01'
PACK_LIMIT = 8 * 1024
MEMBER_LIMIT = 64 * 1024
TOTAL_BYTES = 256 * 1024


def candidates():
    resident = 'common_resident'
    roots = [(f'arc/worldik_sceneparts{resident}_{resident}_0.trscn.trpak', 'shared_resident',
              numbered_parts('world/ik_scene/parts', resident))]
    for number in (4, 5, 6, 7):
        stem = f't1_replace_000_sub{number}'
        roots.append((f'arc/worldik_scenefieldarea{stem}_{stem}_0.trscn.trpak', 'field_area',
                      numbered_parts('world/ik_scene/field/area', stem)))
    return roots


def ranking(row):
    shapes = [member for member in row['members'] if member.get('scene_envelope_parsed')]
    component_count = max((sum(member['component_counts'].values()) for member in shapes), default=0)
    has_shape = any(member['root_object_count'] > 0 for member in shapes)
    return row['catalogue_role'] == 'field_area', component_count > 0, has_shape, component_count


def main():
    observations = receipt(PRIVATE / 'runs' / TRACE_REPORT / 'child.log')
    traced = {row['private_pack']: row for row in observations['world_candidates'] if row['exact_start_reads'] > 0}
    targets = candidates()
    if any(name not in traced or traced[name]['first_ms'] < 58_000 for name, _, _ in targets):
        raise ValueError('Expected all five post-trigger read candidates in archived trace')
    input_receipt = receipt(INPUT / 'input-receipt.json')
    if not all(input_receipt[k] for k in ('both_inputs_ready', 'source_files_unchanged', 'offline')):
        raise ValueError('Expected verified local inputs')
    source = INPUT / 'za/romfs.bin'
    before = source_stamp(source)
    budget = _Budget()
    budget.deadline = monotonic() + 10
    remaining = TOTAL_BYTES
    rows = []
    with source.open('rb') as stream:
        archive = Archive(source, stream, budget)
        hits = []
        for name, role, paths in targets:
            _, size = archive.packs[fnv(name)]
            if not 0 < size <= PACK_LIMIT:
                raise ValueError('Exact native pack exceeded the bounded read size')
            _, _, index = archive.read_pack(name)
            row = {'pack': name, 'catalogue_role': role, 'members_in_pack': len(index),
                   'first_read_ms': traced[name]['first_ms'], 'members': []}
            matched = [(path, fnv(path)) for path in paths if fnv(path) in index]
            if len(matched) > 4 or len({key for _, key in matched}) != len(matched):
                raise ValueError('Too many or ambiguous canonical member paths for a pack')
            hits.extend((row, path, key) for path, key in matched)
            rows.append(row)
        keys = {key for _, _, key in hits}
        owners = archive_members(source, before[0], keys, budget) if keys else {}
        for row, logical, key in hits:
            name = row['pack']
            if owners[key] != [name]:
                raise ValueError('Exact native member did not have the verified unique owner')
            meta, _ = archive.member(name, key, decode=False)
            data = None
            if 0 < meta['decoded_size_declared'] <= min(remaining, MEMBER_LIMIT):
                meta, data = archive.member(name, key, decode=True)
            out = {'logical_path': logical, **meta, 'decoded': data is not None}
            if data is not None:
                remaining -= len(data)
                try:
                    out.update(scene_shape(data, budget))
                except ValueError:
                    budget.check()
                    out['scene_envelope_parsed'] = False
                else:
                    out['scene_envelope_parsed'] = True
                    out['resource_literal_samples'] = sorted(path for path in literal_paths(data, budget)
                                                              if path.endswith(('.trscn', '.trmdl', '.trcol')))[:8]
            row['members'].append(out)
    if before != source_stamp(source):
        raise ValueError('Native input changed during bounded local inspection')
    rows.sort(key=ranking, reverse=True)
    primary = next((row['pack'] for row in rows if ranking(row)[:3] == (True, True, True)), None)
    print(json.dumps({'sorted_scene_candidates': rows, 'field_candidate_with_components': primary,
                      'decoded_bytes': TOTAL_BYTES - remaining, 'source_unchanged': True,
                      'scene_activation_verified': False}, indent=2), flush=True)


if __name__ == '__main__':
    main()
