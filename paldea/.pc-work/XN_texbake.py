"""XN: texture-side rules for W24 packs (used by XN_char_fix_all; also standalone for previews).
detail_bake(): SV fabric/leather detail normals (NormalMap1/2 tiled by UVScaleOffset4/5, strength NormalHeight1/2,
    masked by DetailMaskMap R/G) added into the garment's main normal map, only on texels the material's own UV
    triangles cover. Z-A has no detail-normal slot. The detail map is box-filtered down to its on-garment tile size
    (e.g. 35x70 repeats on 512x1024 = ~15 px per tile) so the bake does not alias; at the main map's resolution only the
    weave's grain survives, not single threads. Output keeps the main map's size and format (BC5): no size growth.
emission_mask(): SV EmissionColorMap -> a layer-mask texture (glow in one channel, others kept/zero) for the stock
    opaque emission-layer variant (pad00: EnableEmissionLayer, BaseColorMultiply); new file with a unique internal name.
"""
import io, os, posixpath, sys, tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, r'D:\Games\Paldea\Lumiose-Toolkit-2.1.0-windows\Lumiose Toolkit\source')
import numpy as np  # noqa: E402
from PIL import Image, ImageDraw  # noqa: E402
import W24_convert as V  # noqa: E402
import za_formats as zf  # noqa: E402
import za_trinity as zt  # noqa: E402


def decode(raw):
    return np.asarray(zf.Bntx(raw).textures[0].decode(0, 0, apply_comp_sel=False).convert('RGBA'), np.float32) / 255


def encode_like(template_raw, rgba01, keep_size=True):
    """New BNTX bytes: rgba01 (H,W,4 in 0..1) encoded into the template's format (toolkit texconv path)."""
    import za_modding as zm
    with tempfile.TemporaryDirectory() as td:
        p = os.path.join(td, 'x.png')
        Image.fromarray(np.clip(rgba01 * 255 + 0.5, 0, 255).astype(np.uint8), 'RGBA').save(p)
        out, _ = zm.import_png(p, template_raw, keep_size=keep_size, raw_channels=True)
    return out


def sv_tex(sv_model_rel, file):
    return V.sv_path(posixpath.normpath(posixpath.join(sv_model_rel.rsplit('/', 1)[0], file)))


def uv_coverage(trmdl, material, size):
    """Mask (H,W) of texels covered by `material`'s LOD0 UV triangles."""
    w, h = size
    img = Image.new('L', (w, h), 0)
    d = ImageDraw.Draw(img)
    m = zt.Model(str(trmdl))
    for s in m.submeshes:
        if s.material != material:
            continue
        uv = s.attrs['TEXCOORD_0'] % 1.0
        for tri in s.indices.reshape(-1, 3):
            d.polygon([(float(uv[i, 0] * w), float(uv[i, 1] * h)) for i in tri], fill=255)
    return np.asarray(img, np.float32) / 255


def tiled(detail_rgba, tiles_xy, size):
    """Detail map box-filtered to its tile size on the target, then tiled to `size` (W,H)."""
    w, h = size
    tw, th = max(1, int(round(w / max(tiles_xy[0], 1e-3)))), max(1, int(round(h / max(tiles_xy[1], 1e-3))))
    small = Image.fromarray((detail_rgba * 255).astype(np.uint8), 'RGBA').resize((tw, th), Image.BOX)
    a = np.asarray(small, np.float32) / 255
    reps = (int(np.ceil(h / th)) + 1, int(np.ceil(w / tw)) + 1, 1)
    return np.tile(a, reps)[:h, :w]


def detail_bake(main_nrm_raw, layers, cover):
    """layers: [(detail rgba (h,w,4), tiles (sx,sy), strength, mask (H,W))]; returns (new rgba, mean |delta| in xy)."""
    base = decode(main_nrm_raw)
    H, W = base.shape[:2]
    xy = base[..., :2] * 2 - 1
    add = np.zeros_like(xy)
    for det, tiles, strength, mask in layers:
        t = tiled(det, tiles, (W, H))
        add += (t[..., :2] * 2 - 1) * strength * (mask * cover)[..., None]
    new = np.clip(xy + add, -0.98, 0.98)
    out = base.copy()
    out[..., :2] = (new + 1) / 2
    return out, float(np.abs(new - xy).mean())


def resize_mask(img, size):
    return np.asarray(Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8), 'L').resize(size, Image.BILINEAR),
                      np.float32) / 255


def emission_mask(emv_raw, base_lym_raw, channel, size):
    """(H,W,4) mask: the base layer mask (or zeros) with SV's emission strength (max RGB) in `channel`."""
    e = decode(emv_raw)
    glow = e[..., :3].max(-1)
    if base_lym_raw is not None:
        m = decode(base_lym_raw)
        if m.shape[:2] != (size[1], size[0]):
            m = np.stack([resize_mask(m[..., c], size) for c in range(4)], -1)
    else:
        m = np.zeros((size[1], size[0], 4), np.float32)
    m = m.copy()
    m[..., channel] = resize_mask(glow, size)
    on = glow > 0.1
    colour = e[..., :3][on].mean(0) if on.any() else np.zeros(3)
    return m, colour, float(on.mean())


def rename_unique(raw, tag):
    """Same-length unique internal name (Z-A resolves textures by internal name): last 3 chars -> tag (3 chars)."""
    from VY_tex_names import rename
    old = zf.Bntx(raw).textures[0].name
    new = old[:-3] + tag
    assert len(tag) == 3 and len(new) == len(old)
    return rename(raw, old, new) if new != old else raw, new
