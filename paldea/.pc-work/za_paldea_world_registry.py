"""Combine the three verified Paldea registrations without changing their native rows."""

from hashlib import sha256

from add_delibird_form_data import FB, Front, clone, new_root
from build_delibird_native_assets import redirect, string
from probe_world_resources import _Budget, _Reader
from tools.compare_trinity_schemas import Schema
from violet_encounter_named_selectors import object_fields, object_type
from za_academy_area_registry import info_name, original_registry, pointer_fields
from za_poco_outdoor_area_registry import preserved_body


SOURCES = {
    'p1_poco': '7c91c7cf5ab5b8255fb2499624315ad2e1c66db288ade111c16e0aafbd20718c',
    'p1_home': '710452ab2a3a10b1d2bce6f53a10edea39dc292abafc8770ec67a2c99cfbfa32',
    'p1_acad': 'e9ba6d90ab9b9bcd63e59be4107b2f4500813c425471b77e6e6ea0cf48f5d6ee',
}
CENTERED_HOME_SHA = 'a49577b3b4ccc0e8bfcf3e0e01bb4a3691a314188aae2fc8610c53ca4977899b'


def compose(home_registry, academy_registry, poco_registry):
    inputs = (poco_registry, home_registry, academy_registry)
    if any(len(data) != 52_228 or sha256(data).hexdigest() not in allowed
           for data, allowed in zip(inputs, ((SOURCES['p1_poco'],), (SOURCES['p1_home'], CENTERED_HOME_SHA),
                                             (SOURCES['p1_acad'],)), strict=True)):
        raise ValueError('Expected the three exact native-tested Paldea registries')

    original, reflection = original_registry()
    original_reader = _Reader(memoryview(original), _Budget())
    stock_rows = original_reader.root.vector(0, 125, required=True)
    start = 4 + len(poco_registry) - len(original)
    if len(stock_rows) != 125:
        raise ValueError('Expected all 125 original world registrations')

    schema = Schema(reflection)
    values = object_fields(schema, schema.root_name)['values']
    sections = object_fields(schema, object_type(schema, values, 14, 15))
    info_field = sections['areaInfo']
    info_slot = info_field['id']
    fields = object_fields(schema, object_type(schema, info_field, 15))
    identity_slots = tuple(fields[key]['id'] for key in ('areaName', 'scenePath', 'subAreaName'))
    if values['id'] != 0 or len(set(identity_slots)) != 3:
        raise ValueError('The admitted native world registry schema changed')

    front, labels = Front(poco_registry), {}
    entries = []
    for name, data in zip(SOURCES, inputs, strict=True):
        buffer = FB(data)
        reader = _Reader(memoryview(data), _Budget())
        rows = reader.root.vector(0, 126, required=True)
        row = reader.table(rows[-1])
        info = row.child(info_slot, required=True)
        identity = tuple(info_name(info, slot) for slot in identity_slots)
        if (len(rows) != 126 or rows[:125] != [at + start - 4 for at in stock_rows]
                or data[start:] != original[4:] or identity != (
                    name, f'world/ik_scene/field/area/{name}_/{name}.trscn', f'PLACENAME_{name}')
                or any(buffer.vtable(at) < start for at in (row.at, info.at))):
            raise ValueError('A tested Paldea row no longer shares the exact stock registry body')
        row_refs = pointer_fields(schema, sections, row)
        info_refs = pointer_fields(schema, fields, info)
        if (info_slot not in row_refs or not set(identity_slots) <= set(info_refs)
                or any(table.pointer(slot, required=True) < start
                       for table, pointers, rewritten in ((row, row_refs, (info_slot,)), (info, info_refs, identity_slots))
                       for slot in pointers if slot not in rewritten)):
            raise ValueError('A Paldea row has an unexpected reference outside the common stock body')
        entries.append((buffer, row, info, identity, row_refs, info_refs))
        if name == 'p1_poco':
            new_root(buffer, front, labels, [*rows, 'p1_home', 'p1_acad'])
            poco_rows = rows
            continue
        label = name + '_info'
        labels[name] = clone(front, buffer, row.at, pointers=row_refs)
        redirect(front, buffer, labels[name], row.at, info_slot, label)
        labels[label] = clone(front, buffer, info.at, pointers=info_refs)
        for slot, text in zip(identity_slots, identity, strict=True):
            string_label = f'{name}_{slot}'
            redirect(front, buffer, labels[label], info.at, slot, string_label)
            string(front, labels, string_label, text)

    result = front.done(labels, 'root')
    delta = len(result) - len(poco_registry)
    check = _Reader(memoryview(result), _Budget())
    merged = check.root.vector(0, 128, required=True)
    if (len(merged) != 128 or merged[:126] != [at + delta for at in poco_rows]
            or result[delta + 4:] != poco_registry[4:]):
        raise ValueError('The merged vector changed a stock row or the existing outdoor Poco row')
    merged_buffer = FB(result)
    for offset, (buffer, row, info, identity, row_refs, info_refs) in zip(merged[125:], entries, strict=True):
        merged_row = check.table(offset)
        merged_info = merged_row.child(info_slot, required=True)
        preserved_body(row, merged_row, row_refs, {info_slot}, delta)
        preserved_body(info, merged_info, info_refs, set(identity_slots), delta)
        if (tuple(info_name(merged_info, slot) for slot in identity_slots) != identity
                or merged_buffer.vtable(merged_row.at) != buffer.vtable(row.at) + delta
                or merged_buffer.vtable(merged_info.at) != buffer.vtable(info.at) + delta):
            raise ValueError('A merged Paldea identity or native table layout changed')
    return result


if __name__ == '__main__':
    import json
    from za_academy_area_registry import FILE
    from za_native_scene_delivery import QA
    from za_native_station_profile_diff import bounded_bytes

    inputs = [bounded_bytes(QA / label / 'data' / FILE, 64 << 10) for label in (
        'p1-home-reload-02', 'academy-place-label-01', 'poco-gare-visible-surface-01')]
    merged = compose(*inputs)
    try:
        compose(inputs[1], inputs[0], inputs[2])
    except ValueError as error:
        if str(error) != 'Expected the three exact native-tested Paldea registries':
            raise
    else:
        raise AssertionError('Registry inputs accepted under the wrong area identities')
    print(json.dumps({'merged_registry_sha256': sha256(merged).hexdigest(), 'bytes': len(merged),
                      'preserved_stock_rows': 125, 'paldea_rows': list(SOURCES)}, allow_nan=False), flush=True)
