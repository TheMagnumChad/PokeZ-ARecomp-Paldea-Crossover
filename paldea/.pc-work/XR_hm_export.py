"""XR: height chain step 1 (workspace copy of temp/xr/hm/export.py): export every row of height-accuracy-02.json
(XR_height.py) as a posed-idle GLB (no textures) for XR_blender_measure.py. Stock rows read the Z-A root, ported rows
the W12 mod. Usage (Codex python): XR_hm_export.py [W12_ROMFS]   (default: the store pin)"""
import json, os, sys
sys.path.insert(0, r'D:\Games\Paldea\Lumiose-Toolkit-2.1.0-windows\Lumiose Toolkit\source')
from za_trinity import Model, Animation, export_glb  # noqa: E402
Z = 'D:/Games/Paldea/pc-agent-20261114/private/w12/za-root/ik_pokemon/data/'
S = (sys.argv[1] if len(sys.argv) > 1 else 'D:/Games/Paldea/shared-build/store/w12-sv-pokemon@e83ebd8ddf/romfs') + '/ik_pokemon/data/'
OUT = 'D:/Games/Paldea/temp/xr/hm/glb'
rows = json.load(open('D:/Games/Paldea/temp/xr/height-accuracy-02.json'))
os.makedirs(OUT, exist_ok=True)
bad = []
for i, r in enumerate(rows):
    f = r['folder']
    d = (Z if r['src'] == 'stock' else S) + f[:6] + '/' + f + '/'
    out = f"{OUT}/{r['src']}_{f}.glb"
    if os.path.exists(out):
        continue
    clip = next((d + f + c for c in ('_00000_defaultwait01_loop.tranm', '_00001_battlewait01_loop.tranm')
                 if os.path.isfile(d + f + c)), None)
    try:
        export_glb(Model(d + f + '.trmdl'), [Animation(clip)] if clip else [], out, with_textures=False)
    except Exception as e:  # noqa: BLE001
        bad.append((f, str(e)[:60]))
    if i % 100 == 0:
        print(i, flush=True)
print('done bad', bad)
