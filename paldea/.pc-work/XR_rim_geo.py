"""XR14: rim masks v2, baked from the mesh (PROPOSAL layers; static; Codex python with PIL/numpy).
Why: XR13's masks (XR_rim_masks.py) threshold the AO texture per texel -> blobs that cut across UV islands. Stock Z-A
rim masks are flat or softly graded per body region and change sharply only at UV-island borders.
Fit over 44 stock body materials (temp/xr/xr14/rim_fit.py, vertices each submesh uses): stock rim vs per-vertex AO
r 0.52 (median); vs convexity / outward normal / up-facing ~0.0 -> geometry adds no signal, AO stays the driver.
Rule: per-vertex AO (the part's own AO map at the vertex UV; no AO -> albedo lightness), smoothed over the welded mesh
(SMOOTH Laplacian steps, so regions follow the surface across seams), ranked to stock median coverage, soft ramp
(RAMP in rank units) -> rasterized into UV by barycentric fill (gradients inside islands, hard at island borders),
PAD px edge padding for mips. Encoded like XR13 (import_png BC4, same-length stock rim template).
  XR_rim_geo.py sheet                        stock | XR13 AO | v2, for 3 stock species and 3 similar ports + stats
  XR_rim_geo.py build NAME [folders|all]     layer private/NAME (default: the 11 first-area ports)"""
import hashlib, json, re, sys, tempfile
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import XR_rim_masks as R1  # noqa: E402  (gray, encode, templates, cover, STACK, FIRST, TK, ZA)
from W12_env import TOOLKIT  # noqa: E402
sys.path.insert(0, str(TOOLKIT / 'source'))
from za_trinity import Model  # noqa: E402

OUT = Path('D:/Games/Paldea/temp/xr/xr14')
SMOOTH, RAMP, PAD = 6, 0.55, 8
PAIRS = [('pm0133_00_00', 'pm1010_00_00'), ('pm0025_00_00', 'pm0418_00_00'), ('pm0152_00_00', 'pm1013_00_00')]


def samp(T, uv):
    h, w = T.shape
    return T[np.clip((uv[:, 1] % 1) * h, 0, h - 1).astype(int), np.clip((uv[:, 0] % 1) * w, 0, w - 1).astype(int)]


def smooth(P, I, v, it):
    _, wid = np.unique(np.round(P, 4), axis=0, return_inverse=True)
    wid = wid.ravel()
    k = wid.max() + 1
    t = wid[I.reshape(-1, 3)]
    a = np.concatenate([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]])
    a = np.concatenate([a, a[:, ::-1]])
    cnt = np.maximum(np.bincount(a[:, 0], minlength=k), 1)
    x = np.bincount(wid, v, k) / np.maximum(np.bincount(wid, minlength=k), 1)
    for _ in range(it):
        x = 0.5 * x + 0.5 * np.bincount(a[:, 0], x[a[:, 1]], k) / cnt
    return x[wid]


def raster(uv, I, val, w, h):
    img, cov = np.zeros((h, w), np.float32), np.zeros((h, w), bool)
    p = np.stack([(uv[:, 0] % 1) * w, (uv[:, 1] % 1) * h], 1) - 0.5
    for tri in I.reshape(-1, 3):
        a, b, c = p[tri]
        x0, x1 = int(max(min(a[0], b[0], c[0]), 0)), int(min(max(a[0], b[0], c[0]) + 1, w - 1))
        y0, y1 = int(max(min(a[1], b[1], c[1]), 0)), int(min(max(a[1], b[1], c[1]) + 1, h - 1))
        if x1 < x0 or y1 < y0:
            continue
        den = (b[1] - c[1]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[1] - c[1])
        if abs(den) < 1e-9:
            continue
        X, Y = np.meshgrid(np.arange(x0, x1 + 1), np.arange(y0, y1 + 1))
        l0 = ((b[1] - c[1]) * (X - c[0]) + (c[0] - b[0]) * (Y - c[1])) / den
        l1 = ((c[1] - a[1]) * (X - c[0]) + (a[0] - c[0]) * (Y - c[1])) / den
        l2 = 1 - l0 - l1
        ins = (l0 >= -1e-4) & (l1 >= -1e-4) & (l2 >= -1e-4)
        img[Y[ins], X[ins]] = (l0 * val[tri[0]] + l1 * val[tri[1]] + l2 * val[tri[2]])[ins]
        cov[Y[ins], X[ins]] = True
    return img, cov


def box(z):
    p = np.pad(z, 1, mode='edge')
    return sum(p[i:i + z.shape[0], j:j + z.shape[1]] for i in range(3) for j in range(3))


def pad(img, cov, n):
    v, c = img * cov, cov.astype(np.float32)
    for _ in range(n):
        bv, bc = box(v), box(c)
        new = (c == 0) & (bc > 0)
        v[new], c[new] = bv[new] / bc[new], 1
    return v, c > 0


def parts(root_of, folder):
    """{rim part name: [(submesh, ao_or_alb_path)]} for body IkCharacter materials of one model folder."""
    d = f'ik_pokemon/data/{folder[:6]}/{folder}'
    mats = {}
    for tr in sorted({p.name for p in (root_of(f'{d}/{folder}.trmdl') / d).glob('*.trmtr')}):
        for m in json.loads(R1.TK.to_json(str(root_of(f'{d}/{tr}') / d / tr)))['Materials']:
            if R1.EYE.search(m['Name']) or m['Shader'][0]['Name'] != 'IkCharacter':
                continue
            tx = {t['Name']: t['File'] for t in m['Textures']}
            src = tx.get('OcclusionMap', '') if tx.get('OcclusionMap', '').endswith('_ao.bntx') else tx.get('BaseColorMap', '')
            if src:
                mats.setdefault(m['Name'], (src, tx.get('RimLightMaskMap', '')))
    out = {}
    for s in Model(str(root_of(f'{d}/{folder}.trmdl') / d / f'{folder}.trmdl')).submeshes:
        if s.material in mats:
            src, rim = mats[s.material]
            part = re.sub(r'_(ao|alb)$', '', Path(src).stem)[len(folder) + 1:] or 'body'
            out.setdefault(part, {'src': root_of(f'{d}/{src}') / d / src, 'rim': rim, 'subs': []})['subs'].append(s)
    return out


def bake(info, size, cov):
    g = R1.gray(info['src'])
    vals, uvs, Is = [], [], []
    for s in info['subs']:
        u = np.unique(s.indices.astype(int))
        P = s.attrs['POSITION'].astype(float)
        v = np.zeros(len(P))
        v[u] = samp(g, s.attrs['TEXCOORD_0'][u])
        v = smooth(P, s.indices.astype(int), v, SMOOTH)
        vals.append(v), uvs.append(s.attrs['TEXCOORD_0']), Is.append(s.indices.astype(int))
    used = np.concatenate([v[np.unique(i)] for v, i in zip(vals, Is)])
    # soft rank ramp: score -> 0..1 around the (1-cov) quantile, RAMP wide in rank units
    lo, hi = np.quantile(used, [max(0, 1 - cov - RAMP / 2), min(1, 1 - cov + RAMP / 2)])
    w, h = size
    img, c = np.zeros((h, w), np.float32), np.zeros((h, w), bool)
    for v, uv, I in zip(vals, uvs, Is):
        m = np.clip((v - lo) / max(hi - lo, 1e-6), 0, 1)
        m = m * m * (3 - 2 * m)
        a, b = raster(uv, I, m, w, h)
        img[b], c[b] = a[b], True
    img, c = pad(img, c, PAD)
    return (np.clip(img, 0, 1) * 255).astype(np.uint8), c


def stat(m, c):
    x = m[c].astype(np.float32) / 255
    gy, gx = np.gradient(m.astype(np.float32) / 255)
    return {'cover': round(float((x > 0.5).mean()), 3), 'mean': round(float(x.mean()), 3),
            'mid': round(float(((x > 0.1) & (x < 0.9)).mean()), 3),
            'grad': round(float(np.hypot(gx, gy)[c].mean() * 100), 2)}


def za_root(rel):
    return R1.ZA.parent.parent


def sheet():
    cov, tiles, st = R1.cover(), [], {}
    for pair in PAIRS:
        for folder in pair:
            root_of = za_root if folder == pair[0] else (lambda rel: R1.served(rel))
            ps = parts(root_of, folder)
            part = max(ps, key=lambda k: sum(len(s.indices) for s in ps[k]['subs']))
            info = ps[part]
            g = R1.gray(info['src'])
            size = (g.shape[1], g.shape[0])
            new, c = bake(info, size, cov)
            old = R1.derive(g, size, cov, None)
            d = info['src'].parent
            stock = (R1.gray(d / info['rim']) * 255).astype(np.uint8) if folder == pair[0] else None
            row = [('stock', stock), ('XR13 AO', old), ('v2 mesh', new)]
            st[f'{folder} {part}'] = {k: stat(m if m.shape == c.shape else np.asarray(Image.fromarray(m).resize(size)), c)
                                     for k, m in row if m is not None}
            tiles.append((f'{folder} {part}' + (' (stock Z-A)' if stock is not None else ' (port)'), row))
    S, G = 300, 24
    sh = Image.new('L', (3 * S + 2 * G, len(tiles) * (S + 2 * G)), 255)
    dr = ImageDraw.Draw(sh)
    for i, (lab, row) in enumerate(tiles):
        y = i * (S + 2 * G)
        dr.text((4, y + 4), lab + '   |   stock painted  |  old: XR13 AO threshold  |  new: v2 mesh bake', fill=0)
        for j, (k, m) in enumerate(row):
            if m is not None:
                sh.paste(Image.fromarray(m).resize((S, S)), (j * (S + G), y + G))
            else:
                dr.text((j * (S + G) + 90, y + G + S // 2), '(port: no stock mask)', fill=0)
    OUT.mkdir(parents=True, exist_ok=True)
    sh.save(OUT / 'rim-sheet-v2.png')
    (OUT / 'rim-stats-v2.json').write_text(json.dumps(st, indent=1))
    for k, v in st.items():
        print(k, v)


def build(name, folders):
    out = R1.PRIV / name
    assert not out.exists(), out
    cov, tb, files, rows = R1.cover(), R1.templates(), {}, []
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        for folder in folders:
            d = f'ik_pokemon/data/{folder[:6]}/{folder}'
            try:
                ps = parts(R1.served, folder)
            except StopIteration:
                continue
            made = set()
            for tr in sorted({p.name for s in R1.STACK for p in (s / d).glob('*.trmtr')}):
                rel = f'{d}/{tr}'
                j = json.loads(R1.TK.to_json(str(R1.served(rel) / rel)))
                n = 0
                for m in j['Materials']:
                    if R1.EYE.search(m['Name']) or m['Shader'][0]['Name'] != 'IkCharacter':
                        continue
                    tx = {t['Name']: t for t in m['Textures']}
                    if 'RimLightMaskMap' not in tx or not tx['RimLightMaskMap']['File'].endswith('_white_msk.bntx'):
                        continue
                    ao = tx.get('OcclusionMap', {}).get('File', '')
                    srcf = ao if ao.endswith('_ao.bntx') else tx.get('BaseColorMap', {}).get('File', '')
                    part = re.sub(r'_(ao|alb)$', '', Path(srcf).stem)[len(folder) + 1:] or 'body'
                    if part not in ps:
                        continue  # material not drawn by any submesh: leave it
                    mname = f'{folder}_{part}_rim_msk'
                    if mname not in made:
                        g = R1.gray(ps[part]['src'])
                        mask, c = bake(ps[part], (g.shape[1], g.shape[0]), cov)
                        body, wh = R1.encode(mask, mname, tb, tmp)
                        files[f'{d}/{mname}.bntx'] = body
                        s = stat(mask, c)
                        rows.append(f"{folder}\t{part}\t{wh[0]}x{wh[1]}\t{s['cover']}\t{s['mid']}\t{s['grad']}")
                        Image.fromarray(mask).save(OUT / f'{mname}.png')
                        made.add(mname)
                    tx['RimLightMaskMap']['File'] = f'{mname}.bntx'
                    n += 1
                if n:
                    files[rel] = None
                    dst = out / 'romfs' / rel
                    dst.parent.mkdir(parents=True, exist_ok=True)
                    R1.TK.from_json(json.dumps(j), R1.TK.schema_for(str(R1.served(rel) / rel)), str(dst))
                    assert json.loads(R1.TK.to_json(str(dst))) == j, rel
    man = {}
    for rel, body in sorted(files.items()):
        dst = out / 'romfs' / rel
        if body is not None:
            dst.parent.mkdir(parents=True, exist_ok=True)
            dst.write_bytes(body)
        b = dst.read_bytes()
        man[rel] = {'bytes': len(b), 'sha256': hashlib.sha256(b).hexdigest()}
    mj = json.dumps({'source': 'XR_rim_geo.py', 'proposal': True, 'cover': cov, 'smooth': SMOOTH, 'ramp': RAMP,
                     'mount_after': ['xr-first-areas-01', 'xr-mat-masks-all-01'], 'files': man}, indent=0)
    (out / f'{name}.json').write_text(mj)
    (OUT / f'{name}.tsv').write_text('folder\tpart\tsize\tcover\tmidtone\tgrad\n' + '\n'.join(rows) + '\n')
    print(name, len(man), 'files,', len(rows), 'masks; sha256', hashlib.sha256(mj.encode()).hexdigest())


if __name__ == '__main__':
    a = sys.argv[1:]
    if a[0] == 'sheet':
        sheet()
    else:
        fl = R1.FIRST if len(a) < 3 else ([p.name for p in sorted(R1.STACK[-1].glob('ik_pokemon/data/pm*/pm*_??_??'))]
                                         if a[2] == 'all' else a[2].split(','))
        build(a[1], fl)
