"""XA: where the navmesh holes are in a town, and why (static, read-only).
Per 2 m cell of the town's collider footprint (as XA_town_nav): walkable top surface (XU_ground) and its class:
  covered      SV navmesh face within 1.5 m / 2 m height                         (green)
  height       an SV navmesh face exists in xz but not at our height: our collider is a different surface there
               (roof, stair top, raised prop, bridge deck vs riverbed)            (orange)
  sv-lacks     no SV navmesh face at any height in xz: SV made it non-walkable (under buildings, props, ledges) (red)
  PNG per town (1 px = 2 m, north up) + counts.   XA_town_holes.py t06 t01 ...   -> D:/Games/Paldea/temp/xa/holes-<town>.png
"""
import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True
STEP = 2.0
COL = {'covered': (60, 170, 70), 'height': (240, 150, 30), 'sv-lacks': (220, 40, 40)}


def main(towns):
    import XU_ground as G
    import XA_spawn_nav as S
    from PIL import Image, ImageDraw
    idx = json.loads(Path('D:/Games/Paldea/temp/xu/col-index-v2.json').read_text())
    polys, U = S.faces()
    covered = S.covered_fn(polys, U)
    def any_height(x, y, z):                     # same probe with any height = "a face exists in xz"
        old, S.DY = S.DY, 1e9
        try:
            return covered(x, y, z)
        finally:
            S.DY = old
    rep = {}
    for code in towns:
        bs = [b for k, b in idx.items() if k.split('/')[-2].startswith(f'p1n{code}')
              or (code == 'c01' and k.split('/')[-2].startswith('p1_y'))]
        x0, z0 = min(b[0] for b in bs), min(b[2] for b in bs)
        x1, z1 = max(b[3] for b in bs), max(b[5] for b in bs)
        W, H = int((x1 - x0) / STEP) + 1, int((z1 - z0) / STEP) + 1
        img = Image.new('RGB', (W, H), (25, 25, 25))
        px = img.load()
        cnt = {k: 0 for k in COL}
        for b in bs:
            for gx in range(int((b[0] - x0) / STEP), int((b[3] - x0) / STEP) + 1):
                for gz in range(int((b[2] - z0) / STEP), int((b[5] - z0) / STEP) + 1):
                    if px[gx, H - 1 - gz] != (25, 25, 25):
                        continue
                    x, z = x0 + gx * STEP, z0 + gz * STEP
                    hs = [h for h, ny in G.surfaces(x, z, b[1] - 5, b[4] + 5) if ny >= 0.707 and abs(h - 27.0) > 0.02]
                    if not hs:
                        px[gx, H - 1 - gz] = (45, 45, 45)
                        continue
                    k = 'covered' if covered(x, max(hs), z) else 'height' if any_height(x, max(hs), z) else 'sv-lacks'
                    cnt[k] += 1
                    px[gx, H - 1 - gz] = COL[k]
        scale = max(1, 600 // max(W, H))
        big = img.resize((W * scale, H * scale), Image.NEAREST)
        out = Image.new('RGB', (big.width, big.height + 70), 'white')
        out.paste(big, (0, 0))
        d = ImageDraw.Draw(out)
        d.text((4, big.height + 4), f'{code}: x {x0:.0f}..{x1:.0f}, z {z0:.0f}..{z1:.0f}, north (+z... -z down) 1 cell = 2 m; dark = not walkable', fill='black')
        for i, (k, c) in enumerate(COL.items()):
            d.rectangle((4 + 200 * i, big.height + 26, 20 + 200 * i, big.height + 42), fill=c)
            d.text((24 + 200 * i, big.height + 28), f'{k} {cnt[k]}', fill='black')
        path = Path(f'D:/Games/Paldea/temp/xa/holes-{code}.png')
        out.save(path)
        rep[code] = dict(cnt, png=str(path))
        print(code, rep[code], flush=True)
    Path('D:/Games/Paldea/temp/xa/town-holes.json').write_text(json.dumps(rep, indent=1), encoding='utf-8')
    return 0


if __name__ == '__main__':
    raise SystemExit(main(sys.argv[1:] or ['t06', 't01', 't08', 't09']))
