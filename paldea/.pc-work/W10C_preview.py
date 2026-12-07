"""W10C: Blender preview of player garments (rest pose, baked palette colour) from front/side/back/neck views.

blender -b --factory-startup --python W10C_preview.py -- <out_prefix> <root> <trmdl>[:mode[:row,row]] ...
Rows listed after the second ':' are hidden (short names such as jacket, or full mesh names).
mode picks a .trmmt set (default 'normal'). Private previews only; nothing here is packaged.
"""
import math
import os
import sys
from pathlib import Path

import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import W10C_tex as T  # noqa: E402
import za_trinity as zt  # noqa: E402

_DEC = {}
TEX_OVERRIDE = {}   # basename of a .bntx -> path of a replacement .bntx (candidate textures)


def dec(path):
    real = TEX_OVERRIDE.get(os.path.basename(path), path)
    if real not in _DEC:
        _DEC[real] = T.decode(zt.read_file(real))[0].astype(np.float32) / 255.0
    return _DEC[real]


def resize(a, h, w):
    if a.shape[:2] == (h, w):
        return a
    ys = np.arange(h) * a.shape[0] // h
    xs = np.arange(w) * a.shape[1] // w
    return a[ys][:, xs]


def tints(mat):
    path = mat.texture('ColorTableMap')
    n = mat.ints.get('ColorTableDivideNumber', 0)
    if not path or not n:
        return None
    a = dec(path)[..., :3]
    h, w = a.shape[:2]
    out = []
    for i in range(1, 5):
        idx = mat.ints.get('BaseColorIndex%d' % i)
        if idx is None or idx < 1:
            out.append(None)
            continue
        x = int(min(w - 1, (min(idx, n) - 0.5) * w / n))
        out.append(zt._srgb_to_linear(a[0:max(1, h // 2), x].mean(0)))
    return out


def exists(p):
    return p and (os.path.basename(p) in TEX_OVERRIDE or os.path.isfile(zt.resolve(p)))


def bake(mat):
    """IkCharacter base colour (toolkit/GFTool logic) in linear RGB."""
    bc = mat.texture('BaseColorMap', suffixes=('_alb.bntx',))
    t = dec(bc) if exists(bc) else None
    layers = int(float(mat.options.get('NumMaterialLayer', '1') or 1))
    lym = mat.texture('LayerMaskMap')
    m = dec(lym) if layers > 1 and exists(lym) else None
    if t is None and m is None:
        return None
    if t is None:
        t = np.ones(m.shape[:2] + (4,), np.float32)
    h, w = t.shape[:2]
    if m is not None and m.shape[0] > h:
        h, w = m.shape[:2]
    t = resize(t, h, w)
    rgb = zt._srgb_to_linear(t[..., :3])
    base = rgb * np.array(mat.vec4.get('BaseColor', (1, 1, 1, 1)), np.float32)[:3]
    if m is not None:
        m = resize(m, h, w)
        scale = np.array([mat.floats.get('LayerMaskScale%d' % i, 1.0) for i in range(1, 5)], np.float32)
        wts = np.clip(m * scale, 0, 1)
        mult = mat.options.get('BaseColorMultiply', 'False') == 'True'
        pal = tints(mat)

        def tint(i):
            t = pal[i] if pal and pal[i] is not None else np.array(
                mat.vec4.get('BaseColorLayer%d' % (i + 1), (1, 1, 1, 1))[:3], np.float32)
            return rgb * t if mult else np.broadcast_to(t, rgb.shape)
        # Z-A IkCharacter blends R, G, B and then A on top, each weighted by LayerMaskScale1-4 (toolkit/GFTool
        # order; confirmed in game by w10d-uva-01: a mask A=255 under a material LayerMaskScale4=1 covers the R
        # layer with the A cell, so Chino trousers and the Winter blazer rendered white). Applying A first (the
        # W10C/W10D-01 previewer) hid that and showed the R colour instead.
        for i in range(4):
            if layers >= i + 2:
                wi = wts[..., i:i + 1]
                base = base * (1 - wi) + tint(i) * wi
    sat = mat.floats.get('SaturationPower', 1.0)
    dark = mat.floats.get('BaseColorDarkness', 0.0)
    lum = (base * np.array([0.2126, 0.7152, 0.0722], np.float32)).sum(-1, keepdims=True)
    base = np.maximum((lum + (base - lum) * sat) * (1 - dark), 0)
    return np.concatenate([base, np.ones_like(base[..., :1])], -1)


def image(name, lin):
    h, w = lin.shape[:2]
    img = bpy.data.images.new(name, w, h, float_buffer=True)
    img.pixels.foreach_set(np.ascontiguousarray(lin[::-1], np.float32).ravel())
    return img


def load(path, mode='normal', hide=(), offset=0.0, overrides=None):
    trmmt = os.path.splitext(path)[0] + '.trmmt'
    mats, ov, rows = None, {}, None
    if os.path.isfile(zt.resolve(trmmt)):
        for st in zt.read_trmmt(trmmt):
            if st['name'] == mode:
                mats = st['trmtr'] or None
                for g, ms in st['groups'].items():
                    for mn, params in ms.items():
                        for pn, vals in params.items():
                            if vals and pn.startswith('BaseColorIndex'):
                                ov.setdefault(mn, {})[pn] = vals[0]
    for mn, params in (overrides or {}).items():
        ov.setdefault(mn, {}).update(params)
    model = zt.Model(path, material_paths=mats, overrides=ov)
    cache, objs = {}, []
    for sm in model.submeshes:
        short = sm.name.replace('_mesh_shape', '').split('_', 1)[-1]
        if short in hide or sm.name in hide:
            continue
        pos = sm.attrs['POSITION'][:, :3]
        idx = np.asarray(sm.indices).reshape(-1, 3)
        uv = sm.attrs.get('TEXCOORD_0')
        me = bpy.data.meshes.new(sm.name)
        verts = np.stack([pos[:, 0] + offset, -pos[:, 2], pos[:, 1]], 1)
        me.from_pydata(verts.tolist(), [], idx.tolist())
        if uv is not None:
            lay = me.uv_layers.new()
            loops = idx.ravel()
            vv = 1.0 - uv[loops, 1]   # reader returns image rows; Blender UV y points up
            lay.data.foreach_set('uv', np.stack([uv[loops, 0], vv], 1).ravel())
        for p in me.polygons:
            p.use_smooth = True
        # W10C_BIND=bottoms=body,necktie=body draws those parts with another material of the same model: the
        # binding the game used for the multi-material W10D models with a cloth skeleton (w10d-*-02, see W10D_uniforms.md)
        bind = dict(kv.split('=', 1) for kv in os.environ.get('W10C_BIND', '').split(',') if '=' in kv)
        key = bind.get(sm.material, sm.material)
        mat = model.materials.get(key)
        if key not in cache and mat is not None:
            lin = bake(mat)
            bm = bpy.data.materials.new(os.path.basename(path) + key)
            bm.use_nodes = True
            bm.use_backface_culling = False
            bsdf = bm.node_tree.nodes['Principled BSDF']
            bsdf.inputs['Roughness'].default_value = 0.85
            if lin is not None:
                tex = bm.node_tree.nodes.new('ShaderNodeTexImage')
                tex.image = image(key, lin)
                bm.node_tree.links.new(tex.outputs['Color'], bsdf.inputs['Base Color'])
            cache[key] = bm
        if key in cache:
            me.materials.append(cache[key])
        ob = bpy.data.objects.new(sm.name, me)
        bpy.context.scene.collection.objects.link(ob)
        objs.append(ob)
    return objs


def setup():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    engines = [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items]
    sc.render.engine = 'BLENDER_EEVEE_NEXT' if 'BLENDER_EEVEE_NEXT' in engines else 'BLENDER_EEVEE'
    sc.render.resolution_x = sc.render.resolution_y = 800
    sc.view_settings.view_transform = 'Standard'
    world = bpy.data.worlds.new('w')
    sc.world = world
    world.use_nodes = True
    world.node_tree.nodes['Background'].inputs['Color'].default_value = (0.5, 0.52, 0.56, 1)
    world.node_tree.nodes['Background'].inputs['Strength'].default_value = 0.8
    for rot, e in (((50, 0, 30), 2.6), ((60, 0, 200), 1.0)):
        light = bpy.data.lights.new('sun', 'SUN')
        light.energy = e
        o = bpy.data.objects.new('sun', light)
        o.rotation_euler = [math.radians(a) for a in rot]
        sc.collection.objects.link(o)
    return sc


def shoot(sc, objs, out, views=('front', 'side', 'back', 'q'), zooms=None):
    zooms = zooms or ((1.0, ''), (float(os.environ.get('W10C_NECK_ZOOM', '0.3')), '_neck'))
    pts = np.array([tuple(ob.matrix_world @ v.co) for ob in objs for v in ob.data.vertices])
    lo, hi = pts.min(0), pts.max(0)
    c = (lo + hi) / 2
    cam = bpy.data.cameras.new('cam')
    cam.type = 'ORTHO'
    co = bpy.data.objects.new('cam', cam)
    sc.collection.objects.link(co)
    sc.camera = co
    dirs = {'front': (0, -1, 0), 'side': (1, 0, 0), 'back': (0, 1, 0), 'q': (0.7, -0.7, 0), 'lside': (-1, 0, 0)}
    height = hi[2] - lo[2]
    for name in views:
        d = np.array(dirs[name], float)
        d /= np.linalg.norm(d)
        for zoom, label in zooms:
            drop = float(os.environ.get('W10C_NECK_DROP', '0.13'))
            target = np.array([c[0] + float(os.environ.get('W10C_NECK_X', '0')), c[1],
                               hi[2] - height * drop if zoom < 1 else c[2]])
            cam.ortho_scale = max(height, hi[0] - lo[0]) * 1.08 * zoom
            co.location = tuple(target + d * 10)
            co.rotation_euler = (math.radians(90), 0, math.atan2(d[0], -d[1]))
            sc.render.filepath = f'{out}_{name}{label}.png'
            bpy.ops.render.render(write_still=True)


def main(argv):
    out, root, specs = argv[0], argv[1], argv[2:]
    zt.set_game_root(root)
    sc = setup()
    objs = []
    side = float(os.environ.get('W10C_SIDE', '0'))
    for i, spec in enumerate(specs):
        base = root
        if '=' in spec:
            base, spec = spec.split('=', 1)
        parts = spec.split(':')
        mode = parts[1] if len(parts) > 1 and parts[1] else 'normal'
        hide = set(parts[2].split(',')) if len(parts) > 2 and parts[2] else set()
        objs += load(os.path.join(base, parts[0]), mode, hide, i * side)
    views = tuple(os.environ.get('W10C_VIEWS', 'front,side,back,q').split(','))
    shoot(sc, objs, out, views)


if __name__ == '__main__':
    main(sys.argv[sys.argv.index('--') + 1:])
