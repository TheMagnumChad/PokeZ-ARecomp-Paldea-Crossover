"""W24: Blender previews - SV original vs the converted Z-A NPC posed by its re-baked Z-A clips (and the Z-A host
in the same clip for reference). Private previews only (D:).

blender -b --factory-startup --python W24_preview.py -- <out_prefix> <spec> [<spec> ...]
spec = <trmdl abs path>|<tranm abs path or 'rest'>|<frame>
Env: W10C_VIEWS (default front,q), W24_ROOT (Z-A extraction root for shared textures).
"""
import os
import sys
from pathlib import Path

import bpy  # noqa: F401
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, r'D:\Games\Paldea\Lumiose-Toolkit-2.1.0-windows\Lumiose Toolkit\source')
import W10C_preview as V  # noqa: E402
import W24_tranm as T  # noqa: E402
import za_trinity as zt  # noqa: E402


def qmat(q):
    x, y, z, w = q
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                     [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                     [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])


def skin_matrices(skel, clip, frame):
    rig = T.Rig(skel)
    rwt, rwq = rig.world(rig.t[None], rig.q[None])
    if clip == 'rest':
        pwt, pwq = rwt, rwq
    else:
        anim = zt.Animation(clip)
        n = max(int(anim.frames), 1)
        lt, lq = T.evaluate(rig, anim, n)
        f = min(frame, n - 1)
        pwt, pwq = rig.world(lt[f:f + 1], lq[f:f + 1])
    mats = []
    for i in range(len(rig.names)):
        rp, rr = qmat(pwq[0, i]), qmat(rwq[0, i])
        m = np.eye(4)
        m[:3, :3] = rp @ rr.T
        m[:3, 3] = pwt[0, i] - m[:3, :3] @ rwt[0, i]
        mats.append(m)
    return np.array(mats)


def load_posed(path, clip, frame, offset):
    model = zt.Model(path)
    mats = skin_matrices(model.skeleton, clip, frame) if model.skeleton else None
    cache, objs, done = {}, [], {}
    for sm in model.submeshes:
        key = id(sm.attrs)
        if key not in done:
            pos = sm.attrs['POSITION'][:, :3].astype(np.float64)
            if mats is not None and 'JOINTS' in sm.attrs:
                j = sm.attrs['JOINTS'].astype(int)
                w = sm.attrs['WEIGHTS'].astype(np.float64)
                w = w / np.maximum(w.sum(1, keepdims=True), 1e-9)
                hom = np.concatenate([pos, np.ones((len(pos), 1))], 1)
                out = np.zeros_like(pos)
                for k in range(j.shape[1]):
                    out += w[:, k:k + 1] * np.einsum('nij,nj->ni', mats[j[:, k]], hom)[:, :3]
                pos = out
            done[key] = pos
        pos = done[key]
        idx = np.asarray(sm.indices).reshape(-1, 3)
        if not len(idx) or (idx == idx[:, :1]).all():
            continue                                            # degenerate (hidden) part
        me = bpy.data.meshes.new(sm.name)
        me.from_pydata(np.stack([pos[:, 0] + offset, -pos[:, 2], pos[:, 1]], 1).tolist(), [], idx.tolist())
        uv = sm.attrs.get('TEXCOORD_0')
        if uv is not None:
            lay = me.uv_layers.new()
            loops = idx.ravel()
            lay.data.foreach_set('uv', np.stack([uv[loops, 0], 1.0 - uv[loops, 1]], 1).ravel())
        for p in me.polygons:
            p.use_smooth = True
        mat = model.materials.get(sm.material)
        ck = (path, sm.material)
        if ck not in cache and mat is not None:
            try:
                lin = V.bake(mat)
            except Exception:                                   # noqa: BLE001 - a texture we can't decode
                lin = None
            bm = bpy.data.materials.new(sm.material)
            bm.use_nodes = True
            bsdf = bm.node_tree.nodes['Principled BSDF']
            bsdf.inputs['Roughness'].default_value = 0.85
            if lin is not None:
                tex = bm.node_tree.nodes.new('ShaderNodeTexImage')
                tex.image = V.image(sm.material, lin)
                bm.node_tree.links.new(tex.outputs['Color'], bsdf.inputs['Base Color'])
            cache[ck] = bm
        if ck in cache:
            me.materials.append(cache[ck])
        ob = bpy.data.objects.new(sm.name, me)
        bpy.context.scene.collection.objects.link(ob)
        objs.append(ob)
    return objs


def main(argv):
    out, specs = argv[0], argv[1:]
    zt.set_game_root(os.environ.get('W24_ROOT', r'D:\Games\Paldea\pc-agent-20261114\private\w24\za-root'))
    sc = V.setup()
    objs = []
    gap = float(os.environ.get('W24_GAP', '0.9'))
    for i, spec in enumerate(specs):
        path, clip, frame = spec.split('|')
        objs += load_posed(path, clip, int(frame), i * gap)
    views = tuple(os.environ.get('W10C_VIEWS', 'front,q').split(','))
    V.shoot(sc, objs, out, views, zooms=((1.0, ''),))


if __name__ == '__main__':
    main(sys.argv[sys.argv.index('--') + 1:])
