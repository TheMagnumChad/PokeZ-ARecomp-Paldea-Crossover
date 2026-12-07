"""WA: item sheets for item-icons-wa-07 (read-only): changed count vs -06 + dotted-rim count (WA_za_item_style4.dotted), blind row (same 14 cells/key as sheet-5) on Z-A's
real bag backgrounds (icon tile 244,244,243 and unselected row 118,121,128 sampled from docs/screenshots/bag.jpg) + dark,
all converted icons on the bag tile.   python -B WA_item_sheet6.py
"""
import json
from pathlib import Path
import numpy as np
from PIL import Image

P = Path('D:/Games/Paldea/pc-agent-20261114/private')
I = Path('D:/Games/Paldea/temp/wa/items')
BG = {'bag tile': (244, 244, 243), 'bag row': (118, 121, 128), 'dark': (30, 32, 40)}


def cell(im, bg, s=160):
    t = Image.new('RGBA', (s, s), bg + (255,)); t.alpha_composite(im.convert('RGBA').resize((s, s))); return t.convert('RGB')


def main():
    m5 = json.loads((P / 'item-icons-wa-05/manifest.json').read_text())['files']
    conv = sorted({f"item_{r['za_item']:04d}" for r in m5.values() if r['method'].startswith('convert')})
    changed = sum(not np.array_equal(np.asarray(Image.open(P / f'item-icons-wa-06/png/{n}.png')), np.asarray(Image.open(P / f'item-icons-wa-07/png/{n}.png'))) for n in conv)
    key = json.loads((I / 'sheet-items-5-blind-key.json').read_text())
    by_sv = {f"item_{r['sv_item']:04d}": f"item_{r['za_item']:04d}" for r in m5.values()}
    ims = []
    for r in key:
        n = r['what'].split()[-1].replace('.png', '')
        ims.append(Image.open(I / 'za_all' / f'{n}.png') if r['kind'] == 'stock' else
                   Image.open(P / 'item-icons-wa-07/png' / f"{[za for za, v in ((f'item_{x['za_item']:04d}', x) for x in m5.values()) if v['method'] == f'convert SV {n}'][0]}.png"))
    W = Image.new('RGB', (len(ims) * 164, len(BG) * 164), (0, 0, 0))
    for j, bg in enumerate(BG.values()):
        for i, im in enumerate(ims):
            W.paste(cell(im, bg), (i * 164, j * 164))
    W.save(I / 'sheet-items-7-blind.png')
    cols = 14; S = 110
    A = Image.new('RGB', (cols * S, -(-len(conv) // cols) * S), BG['bag tile'])
    for i, n in enumerate(conv):
        A.paste(cell(Image.open(P / f'item-icons-wa-07/png/{n}.png'), BG['bag tile'], S), ((i % cols) * S, (i // cols) * S))
    A.save(I / 'sheet-items-7-all.png')
    import sys; sys.path.insert(0, str(Path(__file__).resolve().parent))
    import WA_za_item_style4 as Z4
    Z4.PARAMS['jump'] = 45.0
    dots = {v: [Z4.dotted(np.asarray(Image.open(P / f'item-icons-wa-0{v}/png/{n}.png'))) for n in conv] for v in (6, 7)}
    print(json.dumps({'converted': len(conv), 'changed_vs_06': int(changed),
                      'flagged_dotted_(>16)': {f'wa-0{v}': sum(x > 16 for x in d) for v, d in dots.items()},
                      'dotted_p50_p90': {f'wa-0{v}': np.percentile(d, [50, 90]).tolist() for v, d in dots.items()}}))


if __name__ == '__main__':
    main()
