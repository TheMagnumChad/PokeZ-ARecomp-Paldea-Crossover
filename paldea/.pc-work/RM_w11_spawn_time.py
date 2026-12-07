"""Extract owned Violet encounter eligibility and audit retained W5/W16 coverage on D:."""

import argparse
import json
from collections import Counter
from hashlib import sha256
from pathlib import Path
from tempfile import NamedTemporaryFile

from AO_build_spawns import PHASES, masks
from W5D_build_spawns import PRIVATE, W16_V5_MANIFEST_SHA, W12_FORMS, compass_layer, source_game, w16_stems
from W9_flat import Schema
from W12_spawn_conditions import TABLES, VERSION_KEY
from sv_source import selected


OUTPUT = Path('D:/Games/Paldea/temp/rm')
REMAP = W12_FORMS.with_name('species-remap-01.json')


def load_rosters(donor, layer):
    stems = {region: f'world/data/encount/pokedata/{name}/{name}_array'
             for region, name in TABLES.items()}
    members = [stem + ext for stem in stems.values() for ext in ('.bfbs', '.bin')]
    sources, regions = {}, {}
    with source_game(donor, layer) as game:
        owners = game.owners(members)

        def read(path):
            packs = owners[path]
            if len(packs) != 1 or (body := game.read(path, packs[0])) is None:
                raise ValueError(f'Expected one readable Violet owner for {path}')
            owner = f'compass:{layer.manifest["delta_revision"]}' if layer and path in layer.members() else packs[0]
            sources[path] = {'sha256': sha256(body).hexdigest(), 'owner': owner}
            return body

        for region, stem in stems.items():
            schema = Schema(read(stem + '.bfbs'))
            if any('weather' in field['name'].lower() for obj in schema.objects for field in obj['fields']):
                raise ValueError(f'{region} has a named weather field that requires translation')
            member = stem + '.bin'
            roster = schema.decode(read(member), enum_names=False)['values']
            rows = [{'ordinal': ordinal, 'dev': row['devid'], 'form': row['formno'],
                     'phase_mask': masks(row), 'weather': None}
                    for ordinal, row in enumerate(roster) if row['versiontable'][VERSION_KEY[donor.edition]]]
            regions[region] = {'member': member, 'source_count': len(roster), 'rows': rows}
    return regions, sources


def compare_w5(path, region, member, sources, rows):
    if not path.is_file():
        return {'status': 'missing', 'plan': str(path)}
    body = path.read_bytes()
    plan = json.loads(body)
    result = {'plan': str(path), 'plan_sha256': sha256(body).hexdigest()}
    if plan['edition'] != 'violet':
        return {**result, 'status': 'edition_mismatch'}
    section = plan if region == 'paldea' else plan['regions'].get(region)
    if section is None:
        return {**result, 'status': 'region_missing'}
    receipts = plan['source_members']
    for source in (member, member.removesuffix('.bin') + '.bfbs'):
        receipt = receipts.get(source)
        digest = receipt.get('sha256') if isinstance(receipt, dict) else receipt
        if digest != sources[source]['sha256']:
            return {**result, 'status': 'source_mismatch', 'member': source}

    rules = section['source_rules']
    by_ordinal = {row['ordinal']: row for row in rows}
    checked = set()
    mismatches = []
    fields = ('dev', 'form', 'phase_mask')
    for rule in rules:
        ordinal = rule['source_row']
        row = by_ordinal.get(ordinal)
        if ordinal in checked or row is None or any(row[field] != rule[field] for field in fields):
            mismatches.append(ordinal)
        checked.add(ordinal)
    witnesses = section['poco_witnesses' if region == 'paldea' else 'arrival_witnesses']
    arrival = {ordinal for point in witnesses for ordinal in point['source_rows']}
    missing_arrival = sorted(ordinal for ordinal in arrival
                             if ordinal not in checked or not by_ordinal.get(ordinal, {}).get('phase_mask'))
    return {**result, 'status': 'mismatch' if mismatches or missing_arrival else 'matched',
            'rule_count': len(rules), 'rule_mismatches': sorted(set(mismatches)),
            'eligibility_rows_without_w5_rule': len(by_ordinal.keys() - checked),
            'arrival_witness_ordinals': len(arrival), 'arrival_missing_or_disabled': missing_arrival}


def behavior_coverage(rows, stems, remap, forms):
    keys = {(row['dev'], row['form']) for row in rows if row['phase_mask']}
    gaps = []
    for dev, form in sorted(keys):
        slot = remap.get(str(dev)) if dev > 1010 else dev
        native_form = form
        if dev > 1010 and form:
            entry = forms.get(f'{dev}-{form}', {})
            slot, native_form = map(int, entry['slot_form'].split('-')) if entry.get('ok') else (None, form)
        if slot is None or f'{slot:04d}_{native_form:02d}_00' not in stems:
            gaps.append({'dev': dev, 'form': form, 'za_slot': slot, 'za_form': native_form})
    return {'active_species_forms': len(keys), 'covered_species_forms': len(keys) - len(gaps), 'missing': gaps}


def publish(output, table):
    output.parent.mkdir(parents=True, exist_ok=True)
    stream = NamedTemporaryFile('w', encoding='utf-8', dir=output.parent, delete=False)
    temporary = Path(stream.name)
    try:
        with stream:
            json.dump(table, stream, separators=(',', ':'))
            stream.write('\n')
        temporary.replace(output)
    finally:
        temporary.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--compass', action='store_true', help='use the verified Violet Compass layer')
    parser.add_argument('--fixture', action='store_true', help='use the retained owned Violet fixture')
    parser.add_argument('--ao-plan', type=Path, help='compare a specific Paldea W5 projection plan')
    parser.add_argument('--dlc-plan', type=Path, help='compare a specific W5D projection plan')
    args = parser.parse_args()
    donor = selected(expected='violet', fixture=args.fixture)
    variant = 'compass' if args.compass else 'stock'
    layer = compass_layer(donor, donor.edition, variant)
    profile = '-compass' if layer else ''
    ao = args.ao_plan or donor.workspace(PRIVATE / 'w5') / f'ao-spawn-02-violet{profile}-f3/AO_spawn_plan.json'
    dlc = args.dlc_plan or donor.workspace(PRIVATE / 'w5') / f'w5d-spawn-02-violet{profile}-f3/W5D_spawn_plan.json'
    regions, sources = load_rosters(donor, layer)
    stems = w16_stems()
    remap_body, forms_body = REMAP.read_bytes(), W12_FORMS.read_bytes()
    remap, forms = json.loads(remap_body)['map'], json.loads(forms_body)['forms']
    for region, data in regions.items():
        member, rows = data['member'], data['rows']
        w5 = compare_w5(ao if region == 'paldea' else dlc, region, member, sources, rows)
        w16 = behavior_coverage(rows, stems, remap, forms)
        data['coverage'] = {'phase_masks': dict(sorted(Counter(r['phase_mask'] for r in rows).items())),
                            'w5': w5, 'w16': w16}
        print(f'{region}: {len(rows)}/{data["source_count"]} Violet rows, W5 {w5["status"]} '
              f'({w5.get("rule_count", 0)} rules), W16 {w16["covered_species_forms"]}/{w16["active_species_forms"]} forms')
    output = OUTPUT / ('fixture' if donor.game is None else 'owned') / variant / 'spawn-eligibility.json'
    publish(output, {'schema': 1, 'edition': donor.edition, 'variant': variant, 'source': donor.identity(),
                     'compass_revision': layer.manifest['delta_revision'] if layer else None,
                     'phase_bits': dict(zip(PHASES, (1, 2, 4, 8))), 'sources': sources,
                     'weather': 'Null means no explicit predicate exists in the reflected roster schema.',
                     'w16_manifest_sha256': W16_V5_MANIFEST_SHA, 'w16_slot_remap_sha256': sha256(remap_body).hexdigest(),
                     'w16_form_remap_sha256': sha256(forms_body).hexdigest(), 'regions': regions})
    print(output)
    return int(any(data['coverage']['w5']['status'] != 'matched' for data in regions.values()))


if __name__ == '__main__':
    raise SystemExit(main())
