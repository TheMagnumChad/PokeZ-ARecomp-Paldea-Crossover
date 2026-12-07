"""Recheck XK donor IDs against the private archive and record per-row model lineage."""
import csv
from hashlib import file_digest
from pathlib import Path

from W9_archive import Game
from W16_flatwalk import Walk
from sv_source import fixture_or_selected


PRIVATE = Path('D:/Games/Paldea/pc-agent-20261114/private')
W12 = PRIVATE / 'w12'
OUT = PRIVATE / 'w12-xk-forms-01'
SV_CAT = 'pokemon/catalog/catalog/poke_resource_table.trpmcatalog'
ZA_CAT = 'ik_pokemon/catalog/catalog/poke_resource_table.trpmcatalog'


def keys(raw):
    model_paths = {}
    for row in Walk(raw).root()['f1']:
        species = row['f0']
        if row.get('f1'):
            model_paths.setdefault((species.get('f0', 0), species.get('f1', 0)), set()).add(row['f1'])
    return model_paths


def main():
    with Game('sv', source=fixture_or_selected()) as sv, Game('za') as za:
        sv_raw = sv.read_required(SV_CAT)
        sv_rows = keys(sv_raw)
        za_rows = keys(za.read_required(ZA_CAT))
        assert sv_raw == (W12 / 'sv-root' / SV_CAT).read_bytes()
        absent = {(829, 0), (830, 0), (658, 1)}
        assert not (absent & (sv_rows.keys() | za_rows.keys()))
        assert (658, 0) in sv_rows and (658, 0) in za_rows
        for species in (829, 830):
            assert all(key[0] != species for key in sv_rows.keys() | za_rows.keys())
        reversed_ids = [(key, path) for key, paths in sv_rows.items() for path in sorted(paths)
                        if any(token in path.lower() for token in ('pm0829', 'pm0830', 'himenka', 'watashiraga'))]
        assert len(reversed_ids) == 3 and all(key[0] == 745 for key, _ in reversed_ids)
        print('SV pm0829 reverse lookup:', reversed_ids)
        with (OUT / 'evidence.tsv').open(newline='', encoding='utf-8') as file:
            built = [row for row in csv.DictReader(file, delimiter='\t') if row['case'] == 'sv']
        assert len(built) == 38
        result = []
        for row in built:
            key = int(row['species']), int(row['form'])
            model = row['model_or_fallback']
            assert model in sv_rows[key] and key not in za_rows
            mesh = Path(model).with_suffix('.trmbf')
            source = W12 / 'sv-root/pokemon/data' / mesh
            asset = OUT / 'romfs/ik_pokemon/data' / mesh
            layer = OUT.name
            if not asset.is_file():
                layer = 'w12-sv-pokemon-03-pw'
                asset = W12 / 'mods' / layer / 'romfs/ik_pokemon/data' / mesh
            with source.open('rb') as before, asset.open('rb') as after:
                digest = file_digest(before, 'sha256').hexdigest()
                assert file_digest(after, 'sha256').hexdigest() == digest, str(key)
            result.append((*key, 'SV', model, layer, digest))
    dest = PRIVATE.parent.parent / 'temp/xk-row-lineage.tsv'
    with dest.open('w', newline='', encoding='utf-8') as file:
        writer = csv.writer(file, delimiter='\t')
        writer.writerow(['species', 'form', 'model_source', 'model_path', 'asset_layer', 'mesh_sha256'])
        writer.writerows(result)
    print(f'{len(result)} SV model rows with matching mesh hashes; 0 stock Z-A model rows')


if __name__ == '__main__':
    main()
