"""Resolve XT's wild-spawn form keys against the selected Violet resource catalogue."""
import csv
import json
from pathlib import Path, PurePosixPath

from CS_census import SHARED, personal_heights, resource_keys
from sv_source import compass, fixture_or_selected
from W9_archive import Game

TEMP = Path('D:/Games/Paldea/temp')
W12 = Path('D:/Games/Paldea/pc-agent-20261114/private/w12')
CATALOGUE = 'pokemon/catalog/catalog/poke_resource_table.trpmcatalog'
PERSONAL = 'avalon/data/personal_array.bin'


def main():
    with (TEMP / 'xt/w12-missing-forms.tsv').open(newline='', encoding='utf-8-sig') as file:
        reader = csv.DictReader(file, delimiter='\t')
        fields = reader.fieldnames
        rows = list(reader)
    assert len(rows) == len({(row['dev'], row['form']) for row in rows}) == 36
    source = fixture_or_selected()
    layer = compass(source, allow_partial=True)
    assert layer and not layer.partial
    remap = json.loads((W12 / 'species-remap-01.json').read_bytes())['map']
    unresolved = []
    results = []
    with Game('sv', source=source) as game:
        models = resource_keys(layer.read(CATALOGUE) or game.read_required(CATALOGUE))
        heights = personal_heights(layer.read(PERSONAL) or game.read_required(PERSONAL))
        fields = fields + ['sv_model_folders', 'resource_key', 'model_kind', 'w12_species',
                           'w12_form', 'w12_sv_folder', 'w12_target_slot', 'catalogue_gender',
                           'w12_job_json', 'notes']
        for row in rows:
            dev, form, slot = (int(row[key]) for key in ('dev', 'form', 'za_slot'))
            assert slot == remap.get(str(dev), dev)
            key = dev, form
            visual = key if key in models else SHARED.get(key, key)
            donors = models.get(visual, [])
            folders = [PurePosixPath(item['f1']).parent for item in donors]
            paths = [f"pokemon/data/{item['f1']}" for item in donors]
            members = [f'pokemon/data/{folder}/{folder.name}.trmbf' for folder in folders]
            lookup = game.owners([*paths, *members])
            missing = [p for p in (*paths, *members) if p not in layer.members() and not lookup.get(p)]
            if not donors or key not in heights or missing:
                reason = f'catalogue rows={len(donors)}, personal={key in heights}, missing assets={missing}'
                unresolved.append((key, reason))
                results.append(dict(row, model_kind='unresolved', notes=reason))
                continue

            genders = [item['f0'].get('f2', 0) for item in donors]
            kind, notes = 'distinct model', 'SV ships its own model and mesh buffer'
            if visual != key:
                kind, notes = 'shared form-0 model', 'Own Tempo personal form. Add a catalogue alias; reuse the form-0 files.'
            elif dev == 916 and form == 1:
                kind, notes = 'gender difference', 'Female form with a distinct mesh.'
            elif dev == 215 and form == 1:
                notes = 'Hisuian form has separate gender meshes. Keep both catalogue selectors.'
            elif dev == 194 and form == 1:
                notes = 'Paldean catalogue entry. pm0194_01_00 is a Johtonian form-0 gender mesh.'
            elif dev in (585, 854):
                notes = 'Cosmetic form ships a separately named, byte-different mesh buffer and its own model.'
            jobs = [] if visual != key else [[p.name, dev, slot, heights[key]] for p in folders]
            results.append(dict(row, sv_model_folders=';'.join(f'pokemon/data/{p}/' for p in folders),
                                resource_key=f'{visual[0]}/{visual[1]}', model_kind=kind, w12_species=dev,
                                w12_form=form, w12_sv_folder=';'.join(p.name for p in folders),
                                w12_target_slot=slot, catalogue_gender=';'.join(map(str, genders)),
                                w12_job_json=json.dumps(jobs, separators=(',', ':')), notes=notes))
    assert len(results) == 36
    dest = TEMP / 'xk/w12-missing-forms-sources.tsv'
    with dest.open('w', newline='', encoding='utf-8') as file:
        writer = csv.DictWriter(file, fieldnames=fields, delimiter='\t')
        writer.writeheader()
        writer.writerows(results)
    print(f'{len(rows)-len(unresolved)}/{len(rows)} resolved; {len(unresolved)} unresolved')
    for key, reason in unresolved:
        print(key, reason)
    print(dest)


if __name__ == '__main__':
    main()
