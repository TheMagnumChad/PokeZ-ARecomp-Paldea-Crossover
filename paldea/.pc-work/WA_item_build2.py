"""WA item icon builder v2 (numpy-only converter + rim despeckle; install step; runs on the player's PC from their own SV and Z-A copies; output never shipped).

Inputs   the player's Violet/Scarlet romfs (appli/tex/icon_item/item_NNNN) and Z-A romfs (ui/tex/icon_item), read via
         W8_extract.py; the id tables below (SV id -> Z-A slot: HJ shop_item_map.json picnic rows, W19 slot rows).
Method   Z-A item icons are SV's paintings without the black outline (WA_za_item_style.convert, fitted on the 197
         items both games ship). Where stock Z-A already has an icon of the same object, its art is used instead.
Output   <out>/romfs/ui/tex/icon_item/item_NNNN/item_NNNN.bntx (160x160 BC7, 1 mip, stock item_0080 layout) + png/ +
         manifest.json (source, method, sha256 per file). Unmounted.
Command  <project python> -B WA_item_build.py --out D:/Games/Paldea/pc-agent-20261114/private/item-icons-wa-03 [--only SV_ID ...]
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

PRIVATE = Path('D:/Games/Paldea/pc-agent-20261114/private')
EXTRACT = PRIVATE / 'riding/extract'
PICNIC = PRIVATE / 'HJ/shop_item_map.json'
W19 = PRIVATE / 'w19/items-02-violet-reference-1146d59de12a57b4/W19_item_slots.json'
EVOLUTION = (235, 321, 322, 323, 325, 327, 2482, 2481)     # + Glimmering Charm
REUSE = {1902: 2609, 1895: 2607, 1892: 2601}              # Olive Oil -> Arboliva Oil, Salt -> Hoennian Salt, Butter -> Lumiosian Butter
PY312 = os.environ.get('WA_EXTRACT_PY', r'C:/Users/sjbel/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe')   # W8_extract needs the project's pinned Python


def items(picnic=None, w19=None):
    raw = json.loads(Path(picnic or PICNIC).read_text())
    m = {int(k): v for k, v in raw.get('item_map', raw).items()}   # IF picker manifest (item_map) or HJ shop_item_map.json
    slots = {r['sv_item']: r['za_item'] for r in json.loads(Path(w19 or W19).read_text())}
    for sv in EVOLUTION:
        m[sv] = slots[sv]
    return dict(sorted(m.items()))


def extract(title, sub, paths):
    for k in range(0, len(paths), 100):
        subprocess.run([PY312, '-B', str(HERE / 'W8_extract.py'), title, sub, *paths[k:k + 100]], check=True, capture_output=True)
    return EXTRACT / {'violet': 'violet', 'za': 'za'}[title] / sub


def decode(path):
    sys.path.insert(0, str(HERE))
    import W12_env
    sys.path.insert(0, str(W12_env.TOOLKIT / 'source'))
    import za_formats as zf
    return np.asarray(zf.Bntx(Path(path).read_bytes()).textures[0].decode().convert('RGBA'))


def build(out, only=(), picnic=None, w19=None):
    if out.exists():
        raise FileExistsError(out)
    todo = {sv: za for sv, za in items(picnic, w19).items() if not only or sv in only}
    svd = extract('violet', 'wa-build-sv', [f'appli/tex/icon_item/item_{sv:04d}/item_{sv:04d}.bntx' for sv in todo if sv not in REUSE])
    zad = extract('za', 'wa-build-za', [f'ui/tex/icon_item/item_{i:04d}/item_{i:04d}.bntx' for i in {*REUSE.values(), 80}])
    import WA_stage_icons as S
    from AR_stage_icons import TOOLS_TMP
    template = ('item_0080', (zad / 'ui__tex__icon_item__item_0080__item_0080.bntx').read_bytes())
    tmp = out.with_name(out.name + '.tmp')
    files = {}
    with TemporaryDirectory(dir=TOOLS_TMP, prefix='WA_ibuild_') as td:
        raw, conv = Path(td) / 'sv', Path(td) / 'conv'
        raw.mkdir()
        for sv in todo:
            if sv not in REUSE:
                Image.fromarray(decode(svd / f'appli__tex__icon_item__item_{sv:04d}__item_{sv:04d}.bntx'), 'RGBA').save(raw / f'{sv}.png')
        import WA_za_item_style2 as Z   # numpy + Pillow only: runs on the project's own Python
        conv.mkdir()
        for f in sorted(raw.glob('*.png')):
            Image.fromarray(Z.convert(np.asarray(Image.open(f).convert('RGBA'))), 'RGBA').save(conv / f.name)
        cfg = Z.PARAMS
        for sv, za in todo.items():
            if sv in REUSE:
                src = zad / f'ui__tex__icon_item__item_{REUSE[sv]:04d}__item_{REUSE[sv]:04d}.bntx'
                rgba, method = decode(src), f'stock Z-A item_{REUSE[sv]:04d} (same object)'
            else:
                src = svd / f'appli__tex__icon_item__item_{sv:04d}__item_{sv:04d}.bntx'
                rgba, method = np.asarray(Image.open(conv / f'{sv}.png')), 'SV art -> Z-A treatment (outline removed, line work recoloured)'
            png = tmp / 'png' / f'item_{za:04d}.png'
            png.parent.mkdir(parents=True, exist_ok=True)
            Image.fromarray(rgba, 'RGBA').save(png)
            rel = f'romfs/ui/tex/icon_item/item_{za:04d}/item_{za:04d}.bntx'
            body = S._bntx(png, f'item_{za:04d}', Path(td), template)[0]
            (tmp / rel).parent.mkdir(parents=True, exist_ok=True)
            (tmp / rel).write_bytes(body)
            files[rel] = {'sv_item': sv, 'za_item': za, 'method': method, 'source_sha256': sha256(src.read_bytes()).hexdigest(),
                          'sha256': sha256(body).hexdigest(), 'bytes': len(body)}
    (tmp / 'manifest.json').write_text(json.dumps({'layer': out.name, 'mounted': False, 'built_from': 'player copies (never shipped)',
                                                   'converter': 'WA_za_item_style2.py ' + json.dumps(cfg), 'files': files}, indent=1))
    tmp.rename(out)
    return files


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--out', required=True)
    ap.add_argument('--only', nargs='*', type=int, default=())
    ap.add_argument('--picnic', help='SV->Z-A picnic id map (HJ shop_item_map.json)')
    ap.add_argument('--w19', help='W19 slot rows (W19_item_slots.json of the w19-items output)')
    a = ap.parse_args()
    f = build(Path(a.out), set(a.only), a.picnic, a.w19)
    print(json.dumps({'out': a.out, 'icons': len(f), 'reused_stock': sum('stock' in r['method'] for r in f.values())}))
