"""Count official Violet encounter phase predicates without assigning clock durations."""

from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
from time import monotonic

sys.path.insert(0, str(Path(__file__).resolve().parent))
from violet_compass_encounter_compat import (Archive, EXACT_PAIRS, IMAGE, OWNER, PAIRED_SHA, SPAN, TABLES, _Budget,
                                             _Reader, checked_fields, exact_member, exact_report, fnv, source_stamp,
                                             stock_schemas)
from violet_encounter_named_selectors import field_value, object_fields, object_type, species_shape
from violet_poco_encounter_point_projection import PRIOR, PRIOR_SHA
from violet_poco_lighthouse_cliff import ARRIVAL_JOB, ARRIVAL_SHA
from violet_poco_terrain_bounds import sealed_report
from violet_poco_terrain_world_frame import LIGHT
from violet_scene_enrollment_attribution import PRIVATE, bounded, require


PHASES = ('morning', 'noon', 'evening', 'night')
ROW_LIMIT = 512
WEATHER = {'weather', 'rain', 'snow', 'fog', 'storm', 'sandstorm', 'hail'}
ACADEMY = PRIVATE / 'world-integration-inputs-01/violet-academy-lobby-dependencies-01.json'
ACADEMY_BYTES = 72_109
ACADEMY_SHA = 'dd232ff5645135b41796ec5787f0b159572f721ca6ad92c5932a4f1d02daeb24'
LISTENER = 'script/source/main/env/bg/BgWeatherListener.hx'
LISTENER_CLASS = 'C130B9CE7A84F5075'


def phase_counts(reader, timetable):
    checked_fields(reader.root, {0: 4})
    rows = reader.root.vector(0, ROW_LIMIT, required=True)
    require(0 < len(rows) == len(set(rows)), 'violet_phase_empty_or_aliased_species_rows')
    masks, enabled, defaults = Counter(), Counter(dict.fromkeys(PHASES, 0)), Counter(dict.fromkeys(PHASES, 0))
    absent = 0
    for at in rows:
        child = reader.table(at).child(19)
        if child is None:
            absent += 1
            continue
        checked_fields(child, dict.fromkeys(range(len(PHASES)), 1))
        flags = [field_value(child, timetable[name]) for name in PHASES]
        require(all(type(flag['value']) is bool for flag in flags), 'violet_phase_flag_default_invalid')
        mask = 0
        for index, (name, flag) in enumerate(zip(PHASES, flags, strict=True)):
            mask |= int(flag['value']) << index
            enabled[name] += flag['value']
            defaults[name] += not flag['stored']
        masks[mask] += 1
    return {'rows': len(rows), 'absent_time_tables': absent, 'enabled_rows_by_phase': dict(enabled),
            'defaulted_fields_by_phase': dict(defaults), 'time_masks_with_table': dict(sorted(masks.items()))}


def phase_view(payload, schema, budget):
    require(not schema.file_identifier or payload[4:8] == schema.file_identifier.encode('ascii'),
            'violet_phase_file_identifier_changed')
    fields = species_shape(schema)
    time = fields['timetable']
    table_name = object_type(schema, time, 15)
    timetable = object_fields(schema, table_name)
    require(time['id'] == 19 and set(timetable) == set(PHASES)
            and all((timetable[name]['id'], timetable[name]['type']['base_type'], timetable[name]['optional'])
                    == (slot, 2, False) and timetable[name]['default_integer'] in (0, 1)
                    for slot, name in enumerate(PHASES)), 'violet_phase_reflected_time_table_changed')
    verified_columns = [fields]
    for name in ('enabletable', 'timetable', 'versiontable'):
        reference = fields[name]['type']['index_reference']
        owners = [obj for obj, info in schema.objects.items() if info['name_sha256'] == reference['name_sha256']]
        owner, = owners
        verified_columns.append(object_fields(schema, owner))
    weather = sorted({name for mapping in verified_columns for name in mapping
                      if WEATHER.intersection(re.sub(r'([a-z])([A-Z])', r'\1_\2', name).casefold().split('_'))})
    return {'time_table_type': table_name, 'phase_defaults': {name: bool(timetable[name]['default_integer']) for name in PHASES},
            'direct_weather_named_fields_in_species_and_three_filter_objects': weather,
            **phase_counts(_Reader(memoryview(payload), budget), timetable)}


def lighting_witness():
    arrival = sealed_report(ARRIVAL_JOB, ARRIVAL_SHA)
    light, = (row for row in arrival['candidate_owners'] if row['owner'] == LIGHT)
    require((light['archive_start'], light['indexed_bytes'], light['first_read_ordinals'])
            == (2095689760, 783792, {'fly': 2890, 'trail': 2769}), 'violet_phase_exact_light_owner_trace_changed')
    raw, _ = bounded(ACADEMY, ACADEMY_BYTES)
    require(len(raw) == ACADEMY_BYTES and sha256(raw).hexdigest() == ACADEMY_SHA,
            'violet_phase_exact_lobby_weather_receipt_changed')
    nodes = json.loads(raw)['nested_scene_component_strings']
    script, = (row for row in nodes if row['component_type'] == 'trinity_ScriptComponent')
    strings = {item['slot']: item['literal'] for item in script['string_fields']}
    require((strings[0], strings[1]) == (LISTENER, LISTENER_CLASS) and sum(row['component_type'] == 'SubScene' for row in nodes) == 2,
            'violet_phase_lobby_weather_listener_or_subscenes_changed')
    return {'lighthouse_arrival_report_sha256': ARRIVAL_SHA, 'lighthouse_lighting_owner': light,
            'lobby_weather_receipt_sha256': ACADEMY_SHA, 'lobby_weather_script': LISTENER, 'lobby_weather_class': LISTENER_CLASS}


def main():
    proof = exact_report(PRIOR, PRIOR_SHA)
    settings = proof['settings_root']
    require(settings['type'] == 'SettingData' and settings['fields'] == [
        {'field': 'spawn_time', 'slot': 0, 'base_type': 'Float', 'element_type': 'None', 'referenced_type': None}],
        'violet_phase_sealed_setting_shape_changed')
    provenance = {int(row['member_key'], 16): row for row in proof['members']}
    require(set(provenance) == set(EXACT_PAIRS), 'violet_phase_original_species_members_changed')
    scene_evidence = lighting_witness()
    schemas, _ = stock_schemas()
    budget = _Budget()
    budget.deadline = monotonic() + 20
    stamp = source_stamp(IMAGE)
    reports = []
    with IMAGE.open('rb') as stream:
        archive = Archive(IMAGE, stream, budget)
        require(archive.packs.get(fnv(OWNER)) == SPAN, 'violet_phase_exact_encounter_owner_changed')
        archive.read_pack(OWNER, maximum_width=SPAN[1])
        for suffix, _, _, key in TABLES:
            record = provenance[key]
            payload = exact_member(archive, key, record['width'], record['sha256'])
            schema, digest = schemas[suffix]
            reports.append({'type': schema.root_name, 'member_key': f'{key:016x}', 'schema_sha256': digest,
                            **phase_view(payload, schema, budget)})
        require(set(archive.opened) == {OWNER} and archive.total_read == SPAN[1] and source_stamp(IMAGE) == stamp,
                'violet_phase_stock_source_or_pack_scope_changed')
    print(json.dumps({'kind': 'violet_encounter_phase_controls', 'species_source_receipt_sha256': PRIOR_SHA,
                      'species_schema_pairing_sha256': PAIRED_SHA, 'phase_bit_order': PHASES, 'original_species': reports,
                      'setting_shape_only': settings, 'presentation_witnesses': scene_evidence,
                      'phase_schedule_weather_gate_or_shared_live_clock_verified': False, 'payload_output_bytes': 0},
                     allow_nan=False), flush=True)


def self_test():
    from probe_world_resources import REFERENCE

    sys.path.insert(0, str(REFERENCE / 'tests'))
    from test_trinity_resource_metadata import Builder

    fixture = Builder()
    root = fixture.table({0: ('p', 0)}, 1)
    vector = fixture.vector(3)
    fixture.ref(root, 0, vector)
    for index, flags in enumerate(({1: ('B', 1)}, {}, None)):
        row = fixture.table({} if flags is None else {19: ('p', 0)}, 20)
        fixture.entry(vector, index, row)
        if flags is not None:
            fixture.ref(row, 19, fixture.table(flags, 4))
    defaults = {name: {'id': index, 'optional': False, 'default_integer': 0, 'type': {'base_type': 2}}
                for index, name in enumerate(PHASES)}
    result = phase_counts(_Reader(memoryview(fixture.finish(root)), _Budget()), defaults)
    assert result['absent_time_tables'] == 1 and result['time_masks_with_table'] == {0: 1, 2: 1}
    assert result['enabled_rows_by_phase']['noon'] == 1 and result['defaulted_fields_by_phase']['noon'] == 1
    print('Synthetic explicit noon eligibility, omitted flags, and absent table categories passed.')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--self-test', action='store_true')
    (self_test if parser.parse_args().self_test else main)()
