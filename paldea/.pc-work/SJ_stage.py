"""Stage the private SV recipe display data, RR bag layer, and controlled QA save."""

from hashlib import sha256
import json
from pathlib import Path
import struct
from tempfile import TemporaryDirectory
import sys

import IF_recipe_picker as picker
import NE_seed as seed
import RR_picnic_goods as rr
from HT_hud_assets import Bntx
from NE_picker_build import fnv64
from W17_msg import read_dat, read_tbl
from W19_items import LANGUAGES, message_stem

ROOT = picker.PRIVATE / 'SJ/sj-picker-01'
SEED = seed.QA / 'sj-pk-bag-02'
PICKER = rr.rl.PICKER
BATCH = 12
SOURCE_PROOFS = ('known_host_and_game_library', 'game_render_series_complete', 'source_romfs_unchanged')


def put(root, rel, body, files):
    dst = root / rel
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_bytes(body)
    files[rel] = sha256(body).hexdigest()


def write_json(root, rel, data, files):
    put(root, rel, (json.dumps(data, indent=2, ensure_ascii=False) + '\n').encode(), files)


def stage_data(root):
    files = {}
    source = rr.rl.sv_source.selected(fixture=True)
    base = (PICKER / 'romfs' / rr.bi.ZA_ITEMS).read_bytes()
    _, _, _, mapping, active, private, items = rr.rl.build_stock(base, source, 'compass', PICKER)
    require = picker.require
    require(len(private) == 35, 'RR private goods have changed')
    table = rr.item_table(base, mapping, private, items)
    recipes = rr.recipe_table(PICKER, mapping, table)
    base_rows = json.loads((PICKER / 'host/recipes.json').read_bytes())
    used = {item['sv_item'] for row in base_rows for item in row['ingredients']}
    require(len(used) == 58 and not used & private, 'SV recipe ingredients or RR goods changed')
    overlay = rr.presentation(source, {sv: mapping[sv] for sv in sorted(active | private)}, items,
                              lambda rel: (PICKER / 'romfs' / rel).read_bytes()
                              if (PICKER / 'romfs' / rel).is_file() else None)
    overlay[rr.bi.ZA_ITEMS] = table
    for rel, body in overlay.items():
        put(root, 'romfs/' + rel, body, files)
    put(root, 'host/recipes.bin', recipes, files)

    ui_rows = []
    for row in base_rows:
        number = row['index'] + 1
        tex = f'picnic_menu_{number:04d}'
        ui_rows.append(dict(index=row['index'], meal=row['meal_index'],
                            name=f'pokepicnic_cookname_01_{number:02d}',
                            info=f'pokepicnic_cookinfo_01_{number:02d}',
                            texture=tex, icon=f'ui/tex/picnic_menu/{tex}/{tex}.bntx'))
    require(len(ui_rows) == 151 and sum(bool(row['unlock']) for row in base_rows) == 13,
            'SV recipe count or grants changed')
    for lang in LANGUAGES:
        for bank in picker.TEXT_BANKS:
            stem = 'romfs/' + message_stem(lang, bank)
            pair = [(PICKER / (stem + ext)).read_bytes() for ext in ('.dat', '.tbl')]
            labels = read_tbl(pair[1])
            require(len(labels) == len(read_dat(pair[0])) + 1 and labels[-1] == f'msg_{bank}_max',
                    f'Broken SV message pair {lang}/{bank}')
            if bank in ('pokepicnic_cookname', 'pokepicnic_cookinfo'):
                key = 'name' if bank.endswith('name') else 'info'
                require({row[key] for row in ui_rows} <= set(labels), f'Missing SV recipe labels in {lang}/{bank}')
            for ext, body in zip(('.dat', '.tbl'), pair):
                put(root, stem + ext, body, files)

    for i in range(0, len(ui_rows), BATCH):
        batch = ui_rows[i:i + BATCH]
        paths = {row['icon'].replace('ui/', 'appli/', 1): row for row in batch}
        for path, body in rr.bi.read_members(source.romfs, list(paths)).items():
            row = paths[path]
            texture = Bntx(body)
            require([texture.name_of(t) for t in texture.textures()] == [row['texture']],
                    f'SV recipe icon name changed for {row["index"]}')
            put(root, 'romfs/' + row['icon'], body, files)
        require(all('romfs/' + row['icon'] in files for row in batch), 'Missing recipe icon')

    rows = [{**row, 'ingredients': [{**item, 'za_item': mapping[item['sv_item']]}
                                    for item in row['ingredients']]} for row in base_rows]
    write_json(root, 'host/rows.json', ui_rows, files)
    hud_rel = 'ui/data/hud_minimap/hud_minimap_field_00.arc'
    hud = picker.PRIVATE / 'HT/hud'
    body = (hud / Path(hud_rel).name).read_bytes()
    hud_receipt = json.loads((hud / 'hud-assets-01.json').read_bytes())
    require(sha256(body).hexdigest() == hud_receipt['outputs'][Path(hud_rel).name], 'Meal timer HUD changed')
    put(root, 'romfs/' + hud_rel, body, files)
    write_json(root, 'manifest.json', dict(kind=ROOT.name, private=True, native_verified=False,
                    recipe_hash=f'{fnv64(recipes):016x}', recipes=151, grants=13,
                    rr_owned_ids=sorted(mapping[sv] for sv in private), files=files), {})
    return rows, {mapping[sv] for sv in private}


def stage_seed(out, rows, goods):
    _, _, contract, authenticate = seed.save_context()
    source = (seed.SOURCE / 'save/save_0/main').read_bytes()
    receipt = json.loads((seed.SOURCE / 'receipt.json').read_bytes())
    picker.require(receipt.get('exit_code') == 0 and all(receipt.get(k) is True for k in SOURCE_PROOFS)
                   and authenticate(source[:-32]) == source[-32:],
                   'Invalid base QA copy')
    picked = {'PEANUT_BUTTER': 1, 'MARMALADE': 1}
    rows = {row['symbol']: row for row in rows}
    items = {**seed.wanted(rows, picked), **dict.fromkeys(goods, 1)}
    main, bag = seed.build(source, contract, authenticate, items)
    picker.require(set(seed.makeable(rows, bag)) == set(picked), 'RR goods changed makeable recipes')
    picker.require(all(struct.unpack_from('<iI', bag, item * seed.RECORD) == (seed.POCKET, 1)
                       for item in goods), 'RR bag slots did not round-trip')
    for name in ('main', 'backup'):
        put(out, 'save/save_0/' + name, main, {})
    write_json(out, 'receipt.json', dict(exit_code=0, seeded_qa_save=True, fresh_private_save=True,
               supplied_save=False, source_seed=seed.SOURCE_SEED, source_main_sha256=sha256(source).hexdigest(),
               main_sha256=sha256(main).hexdigest(), bag=dict(items=items, recipes=picked, rr_count=len(goods)),
               **{k: receipt[k] for k in SOURCE_PROOFS}), {})


def check():
    manifest = json.loads((ROOT / 'manifest.json').read_bytes())
    for rel, expected in manifest['files'].items():
        picker.require(sha256((ROOT / rel).read_bytes()).hexdigest() == expected, f'Stage drift: {rel}')
    binary = (ROOT / 'host/recipes.bin').read_bytes()
    picker.require(f'{fnv64(binary):016x}' == manifest['recipe_hash'], 'Recipe table drift')
    receipt = json.loads((SEED / 'receipt.json').read_bytes())
    main = (SEED / 'save/save_0/main').read_bytes()
    picker.require(sha256(main).hexdigest() == receipt['main_sha256'] and
                   (SEED / 'save/save_0/backup').read_bytes() == main and
                   all(receipt.get(k) is True for k in SOURCE_PROOFS), 'QA seed drift')
    print(f'{ROOT.name}: {manifest["recipes"]} recipes, {manifest["grants"]} grants, '
          f'{receipt["bag"]["rr_count"]} owned RR goods; table FNV {manifest["recipe_hash"]}')


def main(mode):
    if mode == 'stage':
        picker.require(not ROOT.exists() and not SEED.exists(), 'Choose fresh stage and seed names')
        ROOT.parent.mkdir(parents=True, exist_ok=True)
        with TemporaryDirectory(prefix='sj-', dir=ROOT.parent) as tmp:
            data, save = Path(tmp) / ROOT.name, Path(tmp) / SEED.name
            rows, goods = stage_data(data)
            stage_seed(save, rows, goods)
            data.rename(ROOT)
            save.rename(SEED)
    elif mode == 'seed':
        picker.require(not SEED.exists(), 'Choose a fresh seed name')
        manifest = json.loads((ROOT / 'manifest.json').read_bytes())
        rows = json.loads((PICKER / 'host/recipes.json').read_bytes())
        plates = json.loads((PICKER / 'host/plates.json').read_bytes())['plate_of']
        if isinstance(plates, dict):
            plates = {int(k): v for k, v in plates.items()}
        picker.require(picker.host_table(rows, plates) == (ROOT / 'host/recipes.bin').read_bytes(),
                       'RR remapping changed; use a fresh full stage')
        with TemporaryDirectory(prefix='sj-seed-', dir=ROOT.parent) as tmp:
            save = Path(tmp) / SEED.name
            stage_seed(save, rows, set(manifest['rr_owned_ids']))
            save.rename(SEED)
    elif mode != 'check':
        raise SystemExit('SJ_stage.py stage|seed|check')
    check()


if __name__ == '__main__':
    main(sys.argv[1])
