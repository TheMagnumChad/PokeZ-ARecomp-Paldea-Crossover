"""XN: offline before/after face crops of named characters: the W24 set (before) vs the same pack with an XN layer's
files laid over it (after). Rest pose, XN_render shading (approximate: no blend shapes, no alpha test).
    XN_render12.py <layer name> <out.png> [--body] <pack key> [...]   (--body: upper-body outfit view)"""
import json, os, shutil, sys, tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import numpy as np  # noqa: E402
import XN_render as XR  # noqa: E402
import VJ_render as R  # noqa: E402
import za_trinity as zt  # noqa: E402
from PIL import Image, ImageDraw  # noqa: E402

PRIV = Path('D:/Games/Paldea/pc-agent-20261114/private')


def model_dirs(layer, key):
    doc = json.loads((PRIV / layer / f'{layer}.json').read_text(encoding='utf-8'))
    src = Path(doc['source'])
    man = json.loads((src / key / 'pack-manifest.json').read_text(encoding='utf-8'))
    new = man['template']['path'].split('/')[-2][:-1]
    before = src / key / 'romfs' / 'ik_chara' / 'model_uq' / new
    after = Path(tempfile.mkdtemp(prefix='xn12_', dir='D:/Games/Paldea/temp/xn'))   # same drive: hard links
    for f in before.iterdir():
        os.link(f, after / f.name)
    for member, r in doc['files'].items():
        if r['pack'] == key and member.startswith(f'ik_chara/model_uq/{new}/'):
            (after / Path(member).name).unlink(missing_ok=True)
            shutil.copyfile(PRIV / layer / 'romfs' / member, after / Path(member).name)
    return before / f'{new[:9]}.trmdl', after / f'{new[:9]}.trmdl', man.get('name') or key


def head_cam(trmdl, yaw):
    import W24_secondary as S
    rig = S.rig_of(Path(trmdl).with_suffix('.trskl').read_bytes())
    wt, _ = rig.world(rig.t[None], rig.q[None])
    h = wt[0, rig.index['head']]
    tgt = h + np.array([0, 0.09, 0.03])
    return R.camera_for(np.zeros((2, 3)), yaw, 3, fov=28, target=tgt, radius=0.13)


def tagged(path):
    """XR.meshes plus, per mesh, the albedo alpha when its material is AlphaType Blend (same filter/order)."""
    ms = XR.meshes(path)
    model = zt.Model(str(path))
    keep = [s for s in model.submeshes if model.materials.get(s.material) is not None
            and s.material not in XR.SKIP and len(s.indices)]
    assert len(keep) == len(ms)
    alphas = []
    for s, m in zip(keep, ms):
        mat = model.materials[s.material]
        alphas.append(m['tex'][..., 3].copy() if mat.alpha == 'Blend' else None)
    return ms, alphas


def render_blend(path, cam, size, light=(-0.35, 0.8, 0.5)):
    """Approximate alpha blending (VJ_render is opaque only): scene without the Blend parts, with them, and a
    coverage mask from their albedo alpha; composite = without*(1-a) + with*a. Single blend layer, no sorting."""
    ms, alphas = tagged(path)
    full = XR.render(ms, cam, size=(size, size), ss=2, light=light).astype(np.float32)
    if not any(a is not None for a in alphas):
        return full.astype(np.uint8)
    opaque = [m for m, a in zip(ms, alphas) if a is None]
    base = XR.render(opaque, cam, size=(size, size), ss=2, light=light).astype(np.float32)
    mask_ms = []
    for m, a in zip(ms, alphas):
        mm = dict(m)
        t = np.ones_like(m['tex']) * (0.0 if a is None else 1.0)
        if a is not None:
            t[..., :3] = a[..., None]
        mm.update(tex=t, _schain=R.mips(np.asarray(t[..., :3], np.float32)), rimk=0.0)
        mm.pop('_chain', None); mm.pop('ao', None); mm.pop('nrm', None)
        mask_ms.append(mm)
    cov = XR.render(mask_ms, cam, size=(size, size), ss=2, light=(0, 0, 1), bg=(0, 0, 0)).astype(np.float32) / 255
    cov = np.clip(cov.mean(-1, keepdims=True), 0, 1)
    return (base * (1 - cov) + full * cov).astype(np.uint8)


def body_cam(trmdl, yaw=20):
    import W24_secondary as S
    rig = S.rig_of(Path(trmdl).with_suffix('.trskl').read_bytes())
    wt, _ = rig.world(rig.t[None], rig.q[None])
    c = wt[0, rig.index.get('spine_03', rig.index['head'])] - np.array([0, 0.12, 0])
    return R.camera_for(np.zeros((2, 3)), yaw, 5, fov=28, target=c, radius=0.5)


def sheet(layer, out, keys, size=300, cam_fn=None):
    W = Image.new('RGB', (size * 4, (size + 16) * ((len(keys) + 1) // 2)), (40, 40, 40))
    d = ImageDraw.Draw(W)
    for n, key in enumerate(keys):
        b, a, name = model_dirs(layer, key)
        cam = cam_fn(b) if cam_fn else head_cam(b, 0)
        for j, (lab, path) in enumerate((('before', b), ('after', a))):
            img = render_blend(path, cam, size)
            x, y = ((n % 2) * 2 + j) * size, (n // 2) * (size + 16)
            W.paste(Image.fromarray(img), (x, y + 16))
            d.text((x + 3, y + 2), f'{name} {lab}', fill=(255, 255, 255))
    W.save(out)
    return out


if __name__ == '__main__':
    a = sys.argv[1:]
    body = '--body' in a
    a = [x for x in a if x != '--body']
    assert len(a) >= 3, __doc__
    print(sheet(a[0], a[1], a[2:], cam_fn=body_cam if body else None))
