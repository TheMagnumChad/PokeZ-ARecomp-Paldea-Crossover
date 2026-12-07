"""Inspect the exact donor/native top texture tables and isolate an independent color slot."""

import json
from pathlib import PurePosixPath
import re
import sys
from time import monotonic

from story_avatar_binding_probe import child_rows
from story_avatar_footwear_closure import owner_edges
from story_avatar_uniform_material_probe import MATERIAL, read_violet_material
from story_avatar_uniform_skin_order import PALETTE_RUN, PALETTE_SHA
from story_avatar_uniform_top_fit_probe import UPB, admission as stock_trace, owned
from story_avatar_uniform_tops_pilot import STOCK_UPPER_READ, TOP_RUN, TOP_SHA
from story_avatar_uniform_trace import IMAGE, pinned
from violet_scene_bedroom_mother_actor import direct_strings
from violet_scene_dependencies import Archive, _Budget, _Reader, archive_members, fnv
from violet_scene_house_material_stage import read_text_field
from violet_scene_stage import source_stamp
from za_native_trace_packs import INPUT, PRIVATE


PRIOR = 'paldea-story-avatar-uniform-material-probe-01'
PRIOR_SHA = '16ae8207f8499f14a887d40583e1e4cb74f34432a3f5dbf18f742b2e53731aaf'
MATERIAL_CAP = 16 * 1024
TEXTURE = re.compile(r'(?:[A-Za-z0-9_-]+/){0,8}[A-Za-z0-9_-]{1,160}\.(?:bntx|trtex|trtbf)')


def stock_material(expected, budget):
    trace = stock_trace()[3]
    if STOCK_UPPER_READ not in trace:
        raise ValueError('Exact native top material authority has no retained stock read')
    _, lo, hi, _ = STOCK_UPPER_READ
    image, logical = INPUT / 'za/romfs.bin', expected['logical_path']
    stamp = source_stamp(image)
    key = fnv(logical)
    if archive_members(image, stamp[0], {key}, budget) != {key: [UPB]}:
        raise ValueError('Stock IkCharacter top material directory owner changed')
    with image.open('rb') as stream:
        archive = Archive(image, stream, budget)
        if archive.packs.get(fnv(UPB)) != (lo, hi - lo):
            raise ValueError('Exact native material owner span changed')
        archive.read_pack(UPB, maximum_width=hi - lo)
        member, payload = owned(archive, UPB, logical, [STOCK_UPPER_READ], MATERIAL_CAP)
        if member != {key: expected[key] for key in member} or set(archive.opened) != {UPB} or archive.total_read != hi - lo:
            raise ValueError('Native top material digest, stock coverage or archive scope changed')
    if source_stamp(image) != stamp:
        raise ValueError('Native top material source changed')
    return image, stamp, member, payload


def texture_tables(payload, surface, shader, budget):
    root = _Reader(memoryview(payload), budget).root
    materials = child_rows(root, 1)
    named = {read_text_field(row, 0)[2].decode('ascii'): row for row in materials}
    if not 0 < len(named) == len(materials) <= 3 or surface not in named:
        raise ValueError('Exact top material row identity changed')
    selected = named[surface]
    shaders = [read_text_field(row, 0)[2].decode('ascii') for row in child_rows(selected, 1)]
    bindings = child_rows(selected, 2)
    if shaders != [shader] or not 0 < len(bindings) <= 16:
        raise ValueError('Scoped top material shader or binding envelope changed')
    other_tables = {row.at for name, peer in named.items() if name != surface for row in child_rows(peer, 2)}
    result = []
    for ordinal, row in enumerate(bindings):
        if len(row.slots) > 8:
            raise ValueError('Selected top binding table exceeds its structural scope')
        words = direct_strings(row)
        result.append({'ordinal': ordinal, 'inline_bytes': row.byte_size, 'present_slots': [i for i, v in enumerate(row.slots) if v],
                       'direct_text': words, 'shares_table_with_other_material_row': row.at in other_tables})
    return result


def exact_color(rows):
    candidates = [row for row in rows if row['direct_text'].get(0) == 'BaseColorMap']
    if len(candidates) != 1 or candidates[0]['shares_table_with_other_material_row']:
        return None
    words = candidates[0]['direct_text']
    return words[1] if TEXTURE.fullmatch(words.get(1, '')) and (2 not in words or words[2] == words[1]) else None


def lookup_color(image, stamp, material, literal, budget):
    if literal is None:
        return None
    paths = sorted({literal, str(PurePosixPath(material).parent / literal)}) if '/' not in literal else [literal]
    return owner_edges(image, stamp[0], {literal: paths}, budget)[literal]


def main():
    prior = pinned(PRIVATE / 'runs' / PRIOR / 'child.log', PRIOR_SHA)
    fit = pinned(PRIVATE / 'runs' / TOP_RUN / 'child.log', TOP_SHA)['native_upper']
    donor = pinned(PRIVATE / 'runs' / PALETTE_RUN / 'child.log', PALETTE_SHA)['diagnostic']['mesh_rows'][1]
    attrs = fit['primary_mesh_rows'][0]['declared_attributes']
    uv_shape = {'stream': 0, 'attribute_id': 6, 'attribute_instance': 0, 'format_id': 48,
                'offset': 28, 'span_to_next_attribute': 8}
    if (prior['all_original_part_names_uniquely_bound'] is not True or prior['texture_directory_links']
            or len(prior['violet']['binding_parse_failures']) != 22 or attrs != donor['declared_attributes']
            or [a for a in attrs if a['attribute_id'] == 6] != [uv_shape]):
        raise ValueError('Expected exact prior unresolved bindings and unchanged matching garment declaration')
    budget = _Budget()
    budget.deadline = monotonic() + 17
    stamp, member, payload = read_violet_material(budget)
    if member != {key: prior['violet'][key] for key in member}:
        raise ValueError('Prior exact Violet material digest or coverage changed')
    donor_rows = texture_tables(payload, 'tops02', 'Standard', budget)
    image, stock_stamp, stock, body = stock_material(fit['material'], budget)
    stock_rows = texture_tables(body, 'tops', 'IkCharacter', budget)
    donor_link = lookup_color(IMAGE, stamp, MATERIAL, exact_color(donor_rows), budget)
    native_link = lookup_color(image, stock_stamp, stock['logical_path'], exact_color(stock_rows), budget)
    if source_stamp(IMAGE) != stamp or source_stamp(image) != stock_stamp:
        raise ValueError('Read-only garment material sources did not remain stable')
    print(json.dumps({'kind': 'exact_uniform_top_color_binding_preflight', 'material_proof_sha256': PRIOR_SHA,
                      'violet_tops02_binding_tables': donor_rows, 'za_tops_binding_tables': stock_rows,
                      'exact_violet_color_owner': donor_link, 'exact_za_color_owner': native_link,
                      'independent_exact_color_bindings_and_owners': all(link and link['status'] == 'unique_directory_owner'
                                                                         for link in (donor_link, native_link)),
                      'matching_active_uv_candidate_declaration': uv_shape,
                      'uv_sampling_or_container_compatibility_verified': False, 'textures_decoded': 0,
                      'material_descriptors_decoded': 2, 'payloads_written': 0}, allow_nan=False), flush=True)


def self_test():
    binding = {'direct_text': {0: 'BaseColorMap', 1: 'example.bntx'}, 'shares_table_with_other_material_row': False}
    assert exact_color([binding]) == 'example.bntx'
    assert exact_color([binding, binding]) is None
    assert exact_color([{**binding, 'shares_table_with_other_material_row': True}]) is None
    assert exact_color([{**binding, 'direct_text': {0: 'BaseColorMap', 1: 'example'}}]) is None
    assert exact_color([{**binding, 'direct_text': {0: 'BaseColorMap', 1: 'example.bntx', 2: 'other.bntx'}}]) is None
    print('Synthetic exact color, duplicate, body-shared, extensionless and alias controls passed')


if __name__ == '__main__':
    if sys.argv[1:] == ['--self-test']:
        self_test()
    elif not sys.argv[1:]:
        main()
    else:
        raise SystemExit('Unexpected argument')
