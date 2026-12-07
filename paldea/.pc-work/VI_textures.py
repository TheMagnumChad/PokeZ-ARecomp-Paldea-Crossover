"""VI: W18 Rushing Currents (881) texture revision, new overlay mod w18-vi-textures-01 (never edits sealed stages).

Diagnosis (measured, see D:/Games/Paldea/temp/vi/): the mod ships one 38k-vertex body mesh with a single UV
layout whose stretch is far above stock Z-A/SV (median UV anisotropy 2.16 vs 1.05, 15 % of surface area worse
than 3:1, texel density p5/p95 0.36/3.38) and the 1024 albedo is magnified on screen with 1-2 px ink lines that were
already smeared in the source. The texture headers also lie about mip counts (alb 10/11, emi/lym/mtl 10/9,
ao 11/5, nrm 11/6), so the lowest mips read past the real chain.
Fix: albedo (normal + rare) rebuilt at 2048 with Lanczos upsampling and a halo-clamped unsharp mask on RGB
(line pixels keep their darkness, no ringing), and every small map rebuilt with a correct mip chain.
Design colours untouched. Static tool: python VI_textures.py [--build] ; run with the venv python that has
Pillow+numpy (D:/Games/Paldea/tools/ar-pillow/venv/Scripts/python.exe -I).
"""
import json, os, sys, shutil
from hashlib import sha256
from pathlib import Path

TK = r'D:\Games\Paldea\Lumiose-Toolkit-2.1.0-windows\Lumiose Toolkit'
sys.path.insert(0, TK + r'\source')
import numpy as np
from PIL import Image, ImageFilter
import za_formats as zf
import za_modding as zm
zm.TEXCONV = TK + r'\tools\texconv\texconv.exe'

MODS = Path(r'D:\Games\Paldea\pc-agent-20261114\private\w12\mods')
SRC = MODS / 'w12-sv-pokemon' / 'romfs' / 'ik_pokemon' / 'data' / 'pm0881' / 'pm0881_00_00'
NAME = 'w18-vi-textures-01'
OUT = MODS / NAME
REL = 'romfs/ik_pokemon/data/pm0881/pm0881_00_00'
STEM = 'pm0881_00_00_'
UPSCALE = ('body_a_alb', 'body_a_rare_alb')                     # -> 2048, sharpened
REMIP = ('body_a_ao', 'body_a_nrm', 'body_a_emi', 'body_a_lym', 'body_a_mtl')   # same pixels, correct mip chain
CMP = Path(r'D:\Games\Paldea\temp\vi')


def sharpen(img):
    """Lanczos x2 then halo-clamped unsharp on RGB; alpha untouched."""
    w, h = img.size
    up = img.resize((w * 2, h * 2), Image.LANCZOS)
    rgb = up.convert('RGB')
    blur = rgb.filter(ImageFilter.GaussianBlur(1.4))
    a = np.asarray(rgb).astype(np.float32)
    b = np.asarray(blur).astype(np.float32)
    s = a + 1.1 * (a - b)
    lo = np.asarray(rgb.filter(ImageFilter.MinFilter(5))).astype(np.float32)
    hi = np.asarray(rgb.filter(ImageFilter.MaxFilter(5))).astype(np.float32)
    s = np.clip(s, lo, hi)
    out = np.dstack([s, np.asarray(up)[..., 3:4].astype(np.float32)]).clip(0, 255).astype(np.uint8)
    return Image.fromarray(out, 'RGBA')


def build(dry=False):
    d = OUT / REL
    rep = []
    if not dry:
        d.mkdir(parents=True, exist_ok=False)
    for nm in UPSCALE + REMIP:
        raw = (SRC / (STEM + nm + '.bntx')).read_bytes()
        t = zf.Bntx(raw).textures[0]
        fmt = zm.TEXCONV_FMT[(t.ftype, t.variant)]
        cur = t.decode(0, 0, apply_comp_sel=False)
        cur = cur if hasattr(cur, 'save') else Image.fromarray(cur)
        cur = cur.convert('RGBA')
        img = sharpen(cur) if nm in UPSCALE else cur
        src = np.asarray(img).copy()
        if nm not in UPSCALE and t.ftype == 0x1E:
            src[..., 2] = 0
        import struct
        raw = bytearray(raw)
        struct.pack_into('<H', raw, zm._brti_offset(raw, 0) + 0x16, 16)   # let resize_bntx build the full chain
        out, mips = zm.resize_bntx(bytes(raw), img.size[0], img.size[1], lambda n: zm._encode_mips(src, t, fmt, n))
        nt = zf.Bntx(out).textures[0]
        chk = np.asarray(nt.decode(0, 0, apply_comp_sel=False)).astype(np.int32)
        stored = {0x1D: [0], 0x1E: [0, 1]}.get(t.ftype, [0, 1, 2])
        err = float(np.abs(chk[..., stored] - src[..., stored].astype(np.int32)).mean())
        full = img.size[0].bit_length()
        ok = nt.mip_count == full and err < 3.0
        rep.append({'tex': nm, 'old': [t.width, t.height, t.mip_count], 'new': [nt.width, nt.height, nt.mip_count],
                    'fmt': fmt, 'err': round(err, 2), 'ok': ok})
        if not ok:
            raise ValueError('check failed: %s' % rep[-1])
        if not dry:
            (d / (STEM + nm + '.bntx')).write_bytes(out)
            if nm in UPSCALE:
                Image.fromarray(chk[..., :4].astype(np.uint8)).save(CMP / ('after_%s.png' % nm))
    if dry:
        return rep
    (OUT / 'mod.json').write_text(json.dumps({'name': NAME, 'author': 'W18 VI (private)', 'version': '0.1',
        'description': 'Rushing Currents 881 texture revision: 2048 sharpened albedo, correct mips'}, indent=1), encoding='utf-8')
    old = json.loads((MODS / 'w18-w12-textures-01' / 'overlay-manifest.json').read_text(encoding='utf-8'))
    rows = []
    for p in sorted(x for x in OUT.rglob('*') if x.is_file() and x.name != 'overlay-manifest.json'):
        body = p.read_bytes()
        rows.append({'relative_file': p.relative_to(OUT).as_posix(), 'size': len(body), 'sha256': sha256(body).hexdigest()})
    receipt = {'mod': NAME, 'files': rows}
    if 'sv_identity' in old:
        receipt['sv_identity'] = old['sv_identity']
    (OUT / 'overlay-manifest.json').write_text(json.dumps(receipt, indent=1), encoding='utf-8')
    (CMP / 'vi-textures-report.json').write_text(json.dumps(rep, indent=1), encoding='utf-8')
    return rep


if __name__ == '__main__':
    for r in build(dry='--build' not in sys.argv):
        print(r)
