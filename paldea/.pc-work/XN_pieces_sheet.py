"""XN round 26: before/after contact sheet for outfit pieces, rendered from the real packs (no game run).
The toolkit exports each pack's LOD0 model to GLB after dropping the shapes the pack's own .trmmt hides (no flag in
its first set), as Z-A does; Blender only imports and renders the GLBs. Race packs are deltas: their files are hard-linked over
their base pack's into D:/Games/Paldea/temp/xn/sheet/<set>/<key>/romfs first (prep, plain python).

    python XN_pieces_sheet.py prep <set> <key> ...                 -> prints each merged .trmdl path
    python XN_pieces_sheet.py glb <out_prefix> <trmdl> ...          -> <out_prefix>-<i>.glb (toolkit export)
    blender -b --factory-startup --python XN_pieces_sheet.py -- <out_prefix> <glb> ...   -> _front.png, _q.png
Colours are the toolkit's baked albedo under Blender light, not Z-A's shader: compare pieces and tone, not shading."""
import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, r'D:\Games\Paldea\Lumiose-Toolkit-2.1.0-windows\Lumiose Toolkit\source')
W24 = Path('D:/Games/Paldea/pc-agent-20261114/private/w24')
OUT = Path('D:/Games/Paldea/temp/xn/sheet')


def prep(set_name, keys):
    for key in keys:
        man = json.loads((W24 / set_name / key / 'pack-manifest.json').read_text(encoding='utf-8'))
        dst = OUT / set_name / key / 'romfs'
        for k in ([man['base']] if man.get('base') else []) + [key]:
            m = json.loads((W24 / set_name / k / 'pack-manifest.json').read_text(encoding='utf-8'))
            for rel in m['files']:
                t = dst / rel
                t.parent.mkdir(parents=True, exist_ok=True)
                if t.exists():
                    t.unlink()
                os.link(W24 / set_name / k / 'romfs' / rel, t)
        tid = man['template']['id']
        print(next(dst.rglob(f'tr{tid:04d}_00.trmdl')).as_posix())


def glb(out, paths):
    """Toolkit GLB per model (plain python: the toolkit needs PIL), shapes the .trmmt hides dropped first."""
    import za_trinity as zt
    zt.set_game_root(r'D:\Games\Paldea\pc-agent-20261114\private\w24\za-root')
    for i, path in enumerate(paths):
        m = zt.Model(path)
        mm = path[:-6] + '.trmmt'
        s = zt.Table.root(open(mm, 'rb').read()).tables(2)[0]
        hidden = {e.string(0) for e in s.tables(2) if not (e.has(1) and e.u32(1))}
        for mat in m.materials.values():               # Z-A cuts by the EnableAlphaTest switch (pad02), not the blend mode
            if (getattr(mat, 'options', {}) or {}).get('EnableAlphaTest') == 'True':
                mat.alpha = 'AlphaTest'
        n0 = len(m.submeshes)
        m.submeshes = [sm for sm in m.submeshes if sm.name not in hidden]
        dst = f'{out}-{i}.glb'
        zt.export_glb(m, out_path=dst, texture_size=1024)
        print(dst, n0, '->', len(m.submeshes), 'meshes; dropped', sorted({sm for sm in hidden if 'lod' not in sm})[:8])


def blender(argv):
    """Import the GLBs side by side and render front + 3/4 (Workbench, texture colours, studio light)."""
    import math
    import bpy
    out, files = argv[0], argv[1:]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    objs = []
    for i, f in enumerate(files):
        before = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=f)
        new = [o for o in bpy.data.objects if o not in before]
        for o in new:
            if o.parent is None:
                o.location.x += i * 0.9
        objs += [o for o in new if o.type == 'MESH']
    sc.render.engine = 'BLENDER_WORKBENCH'
    sc.display.shading.light = 'STUDIO'
    sc.display.shading.color_type = 'TEXTURE'
    sc.render.resolution_x, sc.render.resolution_y = 1500, 1000
    sc.render.film_transparent = False
    sc.world = bpy.data.worlds.new('w')
    sc.world.color = (0.8, 0.8, 0.8)
    bpy.context.view_layer.update()
    pts = [o.matrix_world @ v.co for o in objs for v in o.data.vertices]
    lo = [min(p[k] for p in pts) for k in range(3)]
    hi = [max(p[k] for p in pts) for k in range(3)]
    c = [(a + b) / 2 for a, b in zip(lo, hi)]
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))
    sc.collection.objects.link(cam)
    sc.camera = cam
    cam.data.type = 'ORTHO'
    cam.data.ortho_scale = max(hi[0] - lo[0], (hi[2] - lo[2]) * 1.5) * 1.08
    for name, yaw in (('front', 0.0), ('q', 35.0)):
        r = 10.0
        a = math.radians(yaw)
        cam.location = (c[0] + r * math.sin(a), c[1] - r * math.cos(a), c[2])
        cam.rotation_euler = (math.radians(90), 0, a)
        sc.render.filepath = f'{out}_{name}.png'
        bpy.ops.render.render(write_still=True)
        print('wrote', sc.render.filepath)


if __name__ == '__main__':
    if '--' in sys.argv:
        blender(sys.argv[sys.argv.index('--') + 1:])
    elif sys.argv[1] == 'glb':
        glb(sys.argv[2], sys.argv[3:])
    elif sys.argv[1] == 'prep':
        prep(sys.argv[2], sys.argv[3:])
