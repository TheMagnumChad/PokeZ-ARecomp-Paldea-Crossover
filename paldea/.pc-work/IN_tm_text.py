import json
from contextlib import ExitStack
from pathlib import Path
import IJ_tms as ij
import HU_shop_price_build as hu
from W17_extract import LANGS, Game, fixture_or_selected
from W17_msg import Msg, write_dat, write_tbl

def stage():
    manifest = json.loads((ij.OUT / 'manifest.json').read_bytes())
    split = json.loads((ij.HU / 'sidecar/tm_split.json').read_bytes())['rows']
    rows = [row for row in split if row['tm'] in manifest['item_rows_updated']]
    shops = json.loads((ij.OUT / 'sidecar/shop_prices.json').read_bytes())['shops']
    assert hu.make_table(shops) == (ij.PRICE / 'shop_prices.bin').read_bytes()
    out = ij.OUT.parent / getattr(ij, 'TEXT', 'tm-text-01')
    files = {}
    with ExitStack() as stack:
        za, sv = [stack.enter_context(Game(k, source=fixture_or_selected())) for k in ('za','violet')]
        for lang in LANGS['za']:
            donor = 'Spanish' if lang == 'LATAM' else lang
            for name in ('itemname', 'iteminfo'):
                target = f'ik_message/dat/{lang}/common/{name}'
                source = f'message/dat/{donor}/common/{name}'
                def bank(game, path):
                    return Msg(*(game.read_required(path + ext) for ext in ('.dat','.tbl')))
                dest, src = bank(za,target), bank(sv,source)
                for row in rows:
                    label = f"{name.upper()}_{row['za_item']:03}"
                    line = src.get(f"{name.upper()}_{row['sv_item']:03}")
                    assert line and src.text(f"{name.upper()}_{row['sv_item']:03}").strip()
                    if label in dest.index:
                        dest.lines[dest.index[label]] = line
                    else:
                        dest.index[label] = len(dest.labels)
                        dest.labels.append(label)
                        dest.lines.append(line)
                dat, tbl = write_dat(dest.lines), write_tbl(dest.labels_with_max())
                check = Msg(dat,tbl)
                assert all(check.get(f"{name.upper()}_{r['za_item']:03}") == src.get(f"{name.upper()}_{r['sv_item']:03}") for r in rows)
                files[target+'.dat'], files[target+'.tbl'] = dat,tbl
    for path, body in files.items():
        dest = out / 'romfs' / path
        dest.parent.mkdir(parents=True,exist_ok=True)
        dest.write_bytes(body)
    print(len(rows),len(files),out)

if __name__ == '__main__':
    stage()
