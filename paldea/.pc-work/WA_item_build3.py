"""WA item icon builder v3 (install step; player's own SV + Z-A copies; output never shipped).

Rows: every W19 item addition (W19_item_slots.json: TMs, held, key, evolution, Tera Shards, balls, Herba Mystica) plus
the picnic ingredients (SV -> Z-A id map). For each row the art is chosen by a same-object rule:
  1. SV's icon id (W19 row `sv_icon`; picnic: item_<sv id>) also exists as a stock Z-A icon file -> reuse Z-A's file.
     Both games share icon numbering for shared objects (197 same-id pairs are the same painting); TMs use one icon
     per move type under the same ids in both (e.g. Dragon = item_0329 in SV's TM rows and Z-A's TM002).
  2. a hand-checked same object under another Z-A number (REUSE) -> that file.
  3. otherwise SV's own painting converted to Z-A's treatment (WA_za_item_style2: outline removed, numpy only).
  The behaviour donor (`donor`) is never used for art.
Output   <out>/romfs/ui/tex/icon_item/item_NNNN/item_NNNN.bntx (160x160 BC7 1 mip) + png/ + manifest.json + table.tsv
Command  <project python> -B WA_item_build3.py --out <dir> --w19 <W19_item_slots.json> [--picnic <map or IF manifest>]
         [--families tm,held,...] [--only SV_ID ...]
"""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import WA_za_item_style2 as Z

EXTRACT = Path('D:/Games/Paldea/pc-agent-20261114/private/riding/extract')
PY = os.environ.get('WA_EXTRACT_PY', r'C:/Users/sjbel/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe')
REUSE = {1902: 'item_2609', 1895: 'item_2607', 1892: 'item_2601'}   # Olive Oil, Salt, Butter (checked by eye)


def rows(w19, picnic=None, families=None):
    out = []
    for r in json.loads(Path(w19).read_text()):
        if not families or r['family'] in families:
            out.append({'sv': r['sv_item'], 'za': r['za_item'], 'family': r['family'], 'sv_icon': r['sv_icon']})
    if picnic and (not families or 'picnic' in families):
        raw = json.loads(Path(picnic).read_text())
        have = {r['sv'] for r in out}
        for k, za in raw.get('item_map', raw).items():
            if int(k) not in have:
                out.append({'sv': int(k), 'za': za, 'family': 'picnic', 'sv_icon': f'item_{int(k):04d}'})
    return out


def extract(title, sub, paths):
    for k in range(0, len(paths), 100):
        subprocess.run([PY, '-B', str(HERE / 'W8_extract.py'), title, sub, *paths[k:k + 100]], check=True, capture_output=True)
    return EXTRACT / title / sub


def decode(path):
    import W12_env
    sys.path.insert(0, str(W12_env.TOOLKIT / 'source'))
    import za_formats as zf
    return np.asarray(zf.Bntx(Path(path).read_bytes()).textures[0].decode().convert('RGBA'))


def build(out, w19, picnic=None, families=None, only=()):
    if out.exists():
        raise FileExistsError(out)
    todo = [r for r in rows(w19, picnic, families) if not only or r['sv'] in only]
    names = sorted({REUSE.get(r['sv'], r['sv_icon']) for r in todo} | {'item_0080'})
    zad = extract('za', 'wa-b3-za', [f'ui/tex/icon_item/{n}/{n}.bntx' for n in names])
    stock = lambda n: zad / f'ui__tex__icon_item__{n}__{n}.bntx'
    need_sv = sorted({r['sv_icon'] for r in todo if r['sv'] not in REUSE and not stock(r['sv_icon']).is_file()})
    svd = extract('violet', 'wa-b3-sv', [f'appli/tex/icon_item/{n}/{n}.bntx' for n in need_sv])
    import WA_stage_icons as S
    from AR_stage_icons import TOOLS_TMP
    template = ('item_0080', stock('item_0080').read_bytes())
    tmp = out.with_name(out.name + '.tmp')
    files, table, cache = {}, [], {}
    with TemporaryDirectory(dir=TOOLS_TMP, prefix='WA_ib3_') as td:
        for r in todo:
            if r['sv'] in REUSE:
                src, method = stock(REUSE[r['sv']]), f"reuse stock Z-A {REUSE[r['sv']]} (same object, other number)"
            elif stock(r['sv_icon']).is_file():
                src, method = stock(r['sv_icon']), f"reuse stock Z-A {r['sv_icon']} (same icon id = same object)"
            else:
                src, method = svd / f"appli__tex__icon_item__{r['sv_icon']}__{r['sv_icon']}.bntx", f"convert SV {r['sv_icon']}"
            if src not in cache:
                rgba = decode(src)
                cache[src] = rgba if method.startswith('reuse') else Z.convert(rgba)
            png = tmp / 'png' / f"item_{r['za']:04d}.png"
            png.parent.mkdir(parents=True, exist_ok=True)
            Image.fromarray(cache[src], 'RGBA').save(png)
            rel = f"romfs/ui/tex/icon_item/item_{r['za']:04d}/item_{r['za']:04d}.bntx"
            body = S._bntx(png, f"item_{r['za']:04d}", Path(td), template)[0]
            (tmp / rel).parent.mkdir(parents=True, exist_ok=True)
            (tmp / rel).write_bytes(body)
            files[rel] = {'sv_item': r['sv'], 'za_item': r['za'], 'family': r['family'], 'method': method,
                          'source_sha256': sha256(src.read_bytes()).hexdigest(), 'sha256': sha256(body).hexdigest(), 'bytes': len(body)}
            table.append(f"{r['family']}\t{r['sv']}\t{r['za']}\t{r['sv_icon']}\t{method}")
    (tmp / 'table.tsv').write_text('family\tsv_item\tza_item\tsv_icon\tmethod\n' + '\n'.join(table) + '\n', encoding='utf-8')
    (tmp / 'manifest.json').write_text(json.dumps({'layer': out.name, 'mounted': False, 'built_from': 'player copies (never shipped)',
                                                   'converter': 'WA_za_item_style2.py ' + json.dumps(Z.PARAMS), 'files': files}, indent=1))
    tmp.rename(out)
    return files


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--out', required=True)
    ap.add_argument('--w19', required=True)
    ap.add_argument('--picnic')
    ap.add_argument('--families')
    ap.add_argument('--only', nargs='*', type=int, default=())
    a = ap.parse_args()
    f = build(Path(a.out), a.w19, a.picnic, set(a.families.split(',')) if a.families else None, set(a.only))
    print(json.dumps({'out': a.out, 'icons': len(f), 'reused': sum(r['method'].startswith('reuse') for r in f.values())}))
