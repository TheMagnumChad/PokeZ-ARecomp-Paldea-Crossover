"""VY: unique internal BNTX names for the staged DLC ground (vy36-dlc1-tex, vy37-dlc2-tex). Same method as VY_tex_names (vy7):
same-length rename of the single texture + its _DIC bit; pixels, formats, sizes, paths, materials unchanged.
Collision (staged W4D stages p1_dlc1 / p1_dlc2, overlay/mods/violet-station-assets/romfs):
  layers : Kitakami p1_k1/p1_tl_NN_E.bntx (31 layers, 93 files), Blueberry p1_b2/... (40 layers, 120 files): every file is
           internally t1_g_ground01_E (Lumiose's own name, also Paldea's before vy7) -> p1_k1_layerNN_E / p1_b2_layerNN_E
  lod    : p1_dlcN_lod_tile_XXYY/a_sch_studio01_wall_E.bntx (16 tiles x 5): a_sch_studio01_wall_E -> a_sch_lodtXXYY_wall_E
           (XXYY 10_00..13_03 / 20_00..23_03: no clash with Paldea's 0000..0909)
Usage: VY_dlc_tex_names.py --check | OUT_ROOT   (OUT_ROOT/vy36-dlc1-tex, OUT_ROOT/vy37-dlc2-tex)
"""
import hashlib, json, re, sys
from pathlib import Path

from VY_tex_names import rename

STAGE = Path('D:/Games/Paldea/pc-agent-20261114/private/claude2/w4-staging')
ROMFS = 'overlay/mods/violet-station-assets/romfs'
REGIONS = {'dlc1': ('p1_dlc1', 'p1_k1', 'vy36-dlc1-tex'), 'dlc2': ('p1_dlc2', 'p1_b2', 'vy37-dlc2-tex')}


def jobs(region):
    stage, ldir, _ = REGIONS[region]
    root = STAGE / stage / ROMFS
    for f in sorted((root / f'field_graphic/p1/{ldir}').glob('p1_tl_*_*.bntx')):
        k, e = re.fullmatch(r'p1_tl_(\d\d)_([a-z]+)\.bntx', f.name).groups()
        yield root, f, f't1_g_ground01_{e}', f'{ldir}_layer{k}_{e}'
    for f in sorted((root / 'field_graphic/p1').glob(f'{stage}_lod_tile_*/a_sch_studio01_wall_*.bntx')):
        t = f.parent.name[-4:]; e = f.stem.split('_wall_')[1]
        yield root, f, f'a_sch_studio01_wall_{e}', f'a_sch_lodt{t}_wall_{e}'


def files(region):
    out, names = {}, set()
    for root, f, old, new in jobs(region):
        assert new not in names, new
        names.add(new)
        out[f.relative_to(root).as_posix()] = rename(f.read_bytes(), old, new)
    return out, names


if __name__ == '__main__':
    built = {r: files(r) for r in REGIONS}
    a, b = built['dlc1'][1], built['dlc2'][1]
    assert not a & b
    for r, (f, n) in built.items():
        print(r, len(f), 'files', sum(len(v) for v in f.values()) // 2 ** 20, 'MB', 'layers', sum(1 for x in n if '_layer' in x),
              'lod', sum(1 for x in n if 'lodt' in x))
    if sys.argv[1:] in ([], ['--check']):
        print('VY36/37 self-check passed (all names unique across both regions)'); sys.exit()
    for r, (f, _) in built.items():
        out = Path(sys.argv[1]) / REGIONS[r][2]; assert not out.exists(); rows = {}
        for rel, body in f.items():
            d = out / 'romfs' / rel; d.parent.mkdir(parents=True, exist_ok=True); d.write_bytes(body)
            rows[rel] = {'sha256': hashlib.sha256(body).hexdigest(), 'bytes': len(body)}
        (out / f'{REGIONS[r][2]}.json').write_text(json.dumps({'src': 'VY_dlc_tex_names.py', 'stage': REGIONS[r][0], 'files': rows}, indent=1))
        print(out)
