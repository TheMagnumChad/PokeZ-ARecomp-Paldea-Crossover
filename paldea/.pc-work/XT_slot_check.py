"""XT round 5: species-slot agreement of a wild layer's added encounters with the shared build. Static.
A (devNo, formNo) is present when Z-A ships it (W12 za-catalog-walk.json, as AO uses) or the shared build's
w12-sv-pokemon mod has the species' W12 model_folder (species-keys-01; form 0 only, other forms listed). Lists mismatches with Violet names
(species-keys-01 + species-remap-01 for slots that hold a >1010 species).
Usage: XT_slot_check.py LAYER_JSON
"""
import json, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import W5R_build as w5r  # noqa: E402

PRIV = Path('D:/Games/Paldea/pc-agent-20261114/private')
W12MOD = Path('D:/Games/Paldea/shared-build/store/w12-sv-pokemon@e83ebd8ddf/romfs/ik_pokemon/data')


def main(layer):
    j = Path(layer)
    files = json.loads(j.read_text())['files']
    enc, = [p for p in files if p.endswith('encount_data_array.bin')]
    schema, stock, _ = w5r.table('encount')
    stock_ids = {r['id'] for r in w5r.rows_of(stock)}
    rows = [r for r in w5r.rows_of(schema.decode((j.parent / 'romfs' / enc).read_bytes(), enum_names=False))
            if r['id'] not in stock_ids]
    cat = json.loads((PRIV / 'w12/za-catalog-walk.json').read_text())
    za = {(r['f0'].get('f0', 0), r['f0'].get('f1', 0)) for r in cat['f1'] if r.get('f1')}
    names = json.loads((PRIV / 'w12/species-keys-01.json').read_text())['species']
    inv = {v: int(k) for k, v in json.loads((PRIV / 'w12/species-remap-01.json').read_text())['map'].items()}
    seen, bad = {}, {}
    for r in rows:
        key = (r['devNo'], r['formNo'])
        seen[key] = seen.get(key, 0) + 1
        nat = inv.get(key[0], key[0])
        info = names.get(str(nat), {}).get('w12') or {}
        folder = info.get('model_folder') or ''
        # W12 folders are internal model ids (Lechonk 915 -> pm1019_00_00), not slots; form 0 checked by folder
        w12 = bool(info.get('ported')) and (W12MOD / folder[:6] / folder).is_dir() and key[1] == 0
        if key not in za and not w12:
            bad[key] = (names.get(str(nat), {}).get('name', nat), seen[key])
    print(len(rows), 'added encounters,', len(seen), 'species/forms;', len(bad), 'missing in Z-A + shared W12:')
    for (d, f), (n, c) in sorted(bad.items()):
        print(f'  slot {d} form {f} ({n})')
    return bad


if __name__ == '__main__':
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    main(sys.argv[1])
