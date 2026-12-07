"""VK: 881 Rushing Currents texture pass 2 (body albedo / AO / normal) for revision w18-vk-881-03.

Same UV atlas and region map as VJ (VJ_tex.py is imported, never edited). Changes against VJ -01/-02:
  1. limb stripes  - gold stripes on all four legs (and the arm/hand joints) are TRACED from the original
                     albedo through the old->new UV map (per texel old uv), not re-derived from the segmented
                     regions: VJ's region vote + small-island removal shortened the thin brushed stripes on the
                     back legs. Mask = projection of the original colour onto the blue->gold axis, lightly
                     smoothed on the surface, antialiased threshold. Per-limb old/new stripe areas + extents
                     are reported (vk/stripes.txt).
  2. stray white   - 'white' texels skinned to shell joints (waist/spine/hips/tail) are not claws: they are
                     light-teal highlights of the old paint that classified as white (the spot above the back
                     legs). They are re-labelled to their neighbours' region; shell spot discs are painted only
                     on teal texels (a disc can no longer bleed onto gold/brown).
  3. form shading  - stronger soft AO (0.78 + 0.22 ao), normal-based top light / underside falloff (SV-style
                     painted gradient), contact darkening of skin next to the shell rim.
  4. linework      - plate border lines now also around claws/spikes ('white') and skin/shell-rim; creases at
                     a 32 degree threshold (was 40) so leg folds get a line, constant width.
  5. claws/spikes  - base-to-tip value gradient (warm grey at the skin, clean white tip) + border line.
  6. cannons       - bore darkens with depth (AO), a bright inner lip on the gold rim, dark ring at the bore.
  7. normal map    - VJ grooves + soft form relief from the AO (cavities sink), so the low-poly forms read.
Run: D:/Games/Paldea/tools/vj-uv/venv/Scripts/python.exe -I VK_tex.py      -> D:/Games/Paldea/temp/vk/tex/*.png
"""
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np
from PIL import Image
from scipy.spatial import cKDTree
import VJ_tex as VT
import VJ_atlas as VA
import za_trinity as zt

OUT = Path(r'D:\Games\Paldea\temp\vk')
TEX = OUT / 'tex'
CACHE = OUT / 'cache'
LIMB_JOINTS = set(range(10, 20)) | set(range(22, 32))          # arms/hands (10-19), legs/feet (22-31)
SHELL_JOINTS = {0, 1, 2, 20, 21}                               # waist, spine_01/02, hips, tail
LIMB_NAMES = {'front_left': range(10, 15), 'front_right': range(15, 20), 'back_left': range(22, 27),
              'back_right': range(27, 32)}
CREASE_ANGLE = 32.0
STRIPE_LO, STRIPE_HI = 0.34, 0.50     # blue->gold projection thresholds (original paint, brushed edges)
SEAM_ROLES2 = ('teal_shell', 'brown_plate', 'gold_trim', 'white')


def log(*a):
    print(time.strftime('%H:%M:%S'), *a, flush=True)


def dominant_joint(mesh):
    m = zt.read_meshes(str(VT.SRC / 'pm0881_00_00.trmsh'))[0]
    J = np.asarray(m.attrs['JOINTS'])[mesh['src']]
    W = np.asarray(m.attrs['WEIGHTS'])[mesh['src']]
    dv = J[np.arange(len(J)), np.argmax(W, 1)].astype(int)
    t = mesh['tri']
    # per triangle: majority of its three vertices
    a, b, c = dv[t[:, 0]], dv[t[:, 1]], dv[t[:, 2]]
    return np.where(b == c, b, a)


def region_weights(T1, T2, mesh):
    """VJ's soft region weights S2 (2048) and labels (cached)."""
    f = CACHE / 'S2.npz'
    if f.is_file():
        d = np.load(f)
        return d['S2'], d['lbl1'], d['col1'], d['dot1'], d['discs'], d['S1']
    alb = VT.bntx('body_a_alb')
    col1 = VA.sample(alb, T1.olduv)[:, :3]
    lbl1, _ = VT.classify(VT.to_lab(col1))
    T1.col = col1
    discs, dot1 = VT.dots_and_unknown(T1, lbl1)
    K = len(VT.ROLES)
    onehot = np.zeros((T1.n, K), np.float32)
    known = (lbl1 != VT.INK) & ~dot1
    onehot[np.where(known)[0], lbl1[known]] = 1
    S1 = VT.neighbour_vote(T1.pos, T1.nrm, onehot, T1.pos, T1.nrm, VT.R_VOTE)
    S1 /= np.maximum(S1.sum(1, keepdims=True), 1e-6)
    L1 = S1.argmax(1)
    keep = VT.small_islands(T1, L1)
    onehot = np.zeros((T1.n, K), np.float32)
    onehot[np.where(keep)[0], L1[keep]] = 1
    S1 = VT.neighbour_vote(T1.pos, T1.nrm, onehot, T1.pos, T1.nrm, VT.R_VOTE * 0.6)
    S1 /= np.maximum(S1.sum(1, keepdims=True), 1e-6)
    S2 = VT.neighbour_vote(T1.pos, T1.nrm, S1, T2.pos, T2.nrm, VT.R_UP)
    S2 /= np.maximum(S2.sum(1, keepdims=True), 1e-6)
    D = np.array([np.r_[c, n, r] for c, n, r in discs]) if discs else np.zeros((0, 7))
    np.savez_compressed(f, S2=S2, lbl1=lbl1, col1=col1, dot1=dot1, discs=D, S1=S1)
    return S2, lbl1, col1, dot1, D, S1


def stripe_mask(T2, tj2, L2, flat):
    """Gold stripes on limbs traced from the original albedo (old uv of each new texel)."""
    from scipy.ndimage import map_coordinates  # noqa: F401  (VA.sample does the lookup)
    alb = VT.bntx('body_a_alb')
    col = VA.sample(alb, T2.olduv)[:, :3]
    lab = VT.to_lab(col)
    blue = VT.to_lab(flat[VT.role('blue_body')][None])[0]
    gold = VT.to_lab(flat[VT.role('gold_trim')][None])[0]
    ax = gold - blue
    t = ((lab - blue) @ ax) / (ax @ ax)
    limb = np.isin(tj2, list(LIMB_JOINTS)) & np.isin(L2, (VT.role('blue_body'), VT.role('gold_trim')))
    idx = np.where(limb)[0]
    # light surface smoothing (1.5 texel) only to remove brush noise; shape and length stay the original's
    ts = VT.neighbour_vote(T2.pos[idx], T2.nrm[idx], t[idx, None].astype(np.float32), T2.pos[idx], T2.nrm[idx],
                           0.0095)[:, 0]
    a = np.zeros(T2.n, np.float32)
    a[idx] = np.clip((ts - STRIPE_LO) / (STRIPE_HI - STRIPE_LO), 0, 1)
    return a, t, limb


def stripe_report(T2, tj2, t_raw, a_new, a_vj, limb):
    """Per limb: stripe components of the original (t>0.5 raw) vs VJ -01 vs VK, area and longest extent."""
    import scipy.sparse as sp
    from scipy.sparse.csgraph import connected_components
    tex = 1.0 / 158.6
    rows = []
    for name, js in LIMB_NAMES.items():
        sel = limb & np.isin(tj2, list(js))
        rec = {'limb': name}
        for tag, m in (('orig', t_raw > 0.5), ('vj01', a_vj > 0.5), ('vk03', a_new > 0.5)):
            idx = np.where(sel & m)[0]
            rec[tag + '_area_cm2'] = round(len(idx) * tex * tex * 1e4, 1)
            ext = []
            if len(idx) > 3:
                pairs = cKDTree(T2.pos[idx]).query_pairs(2.0 * tex, output_type='ndarray')
                g = sp.coo_matrix((np.ones(len(pairs)), (pairs[:, 0], pairs[:, 1])), shape=(len(idx), len(idx)))
                nc, comp = connected_components(g, directed=False)
                for c in range(nc):
                    P = T2.pos[idx[comp == c]]
                    if len(P) < 12:
                        continue
                    proj = (P - P.mean(0)) @ np.linalg.svd(P - P.mean(0), full_matrices=False)[2][0]
                    ext.append(round(float(np.ptp(proj)) * 100, 1))
            rec[tag + '_stripes_cm'] = sorted(ext, reverse=True)[:6]
        rows.append(rec)
    return rows


def main():
    TEX.mkdir(parents=True, exist_ok=True)
    CACHE.mkdir(parents=True, exist_ok=True)
    VT.CACHE = Path(r'D:\Games\Paldea\temp\vj\cache')          # reuse VJ's atlas rasters (same UVs)
    mesh, N = VT.load_mesh()
    T1 = VT.Texels(VT.WRK, mesh, N)
    T2 = VT.Texels(VT.RES, mesh, N)
    tj = dominant_joint(mesh)
    tj1, tj2 = tj[T1.tri], tj[T2.tri]
    log('texels', T1.n, T2.n)
    S2, lbl1, col1, dot1, discs, S1 = region_weights(T1, T2, mesh)
    K = len(VT.ROLES)
    L2 = S2.argmax(1)
    W_, TEAL = VT.role('white'), VT.role('teal_shell')
    # ---- 2. stray white on the shell -> neighbours' region
    stray = (L2 == W_) & np.isin(tj2, list(SHELL_JOINTS))
    n_stray = int(stray.sum())
    if n_stray:
        ok = ~stray & np.isin(tj2, list(SHELL_JOINTS)) & (L2 != W_)
        tree = cKDTree(T2.pos[ok])
        _, j = tree.query(T2.pos[stray], k=8, workers=-1)
        lab_ok = L2[ok][j]
        new = np.array([np.bincount(r, minlength=K).argmax() for r in lab_ok])
        S2 = S2.copy()
        S2[stray] = 0
        S2[np.where(stray)[0], new] = 1
        # soften the replaced patch edge with the same 3D vote as VJ
        L2 = S2.argmax(1)
    stray_pos = T2.pos[stray]
    log('stray white texels re-labelled', n_stray)
    # flat palettes (as VJ)
    known = (lbl1 != VT.INK) & ~dot1
    conf = (S1.max(1) > 0.9) & known & ~T1.eye
    rcol1 = VA.sample(VT.bntx('body_a_rare_alb'), T1.olduv)[:, :3]
    flat, flat_r = np.zeros((K, 3)), np.zeros((K, 3))
    for k in range(K):
        m = conf & (lbl1 == k)
        if m.sum() < 20:
            m = lbl1 == k
        flat[k] = np.median(col1[m], 0) if m.any() else np.array(VT.ROLES[k][1]) / 255.0
        flat_r[k] = np.median(rcol1[m], 0) if m.any() else flat[k]
    # ---- 1. stripes traced from the original
    a_str, t_raw, limb = stripe_mask(T2, tj2, L2, flat)
    vj = np.load(Path(r'D:\Games\Paldea\temp\vj\cache\labels2048.npz'))
    a_vj = (vj['L2'] == VT.role('gold_trim')).astype(np.float32)
    rep_str = stripe_report(T2, tj2, t_raw, a_str, a_vj, limb)
    (OUT / 'stripes.txt').write_text('\n'.join(json.dumps(r) for r in rep_str) + '\n', encoding='utf-8')
    log('stripes', json.dumps(rep_str)[:600])
    # ---- linework (creases at 32 deg; seams incl. white)
    tex = 1.0 / 158.6
    cp, cn, ncr = VT.crease_lines(mesh, angle=CREASE_ANGLE)
    ink_a = np.zeros(T2.n)
    if len(cp):
        d, j = cKDTree(cp).query(T2.pos, k=1, distance_upper_bound=VT.CREASE_W * 2, workers=-1)
        ok = np.isfinite(d)
        jj = np.where(ok, j, 0)
        ok &= (cn[jj] * T2.nrm).sum(1) > 0.2
        ink_a = np.where(ok, np.clip((VT.CREASE_W / 2 - d) / tex + 0.5, 0, 1), 0)
    ink_a[np.isin(L2, (VT.role('cannon_bore'), VT.role('maroon_mouth')))] = 0
    ink_a[T2.eye] = 0
    VT.SEAM_ROLES = SEAM_ROLES2
    D = VT.seam_lines(T2, L2)
    seam_a = np.clip((VT.SEAM_W / 2 - (D - tex / 2)) / tex + 0.5, 0, 1)
    seam_a[~np.isfinite(D)] = 0
    seam_a[T2.eye] = 0
    log('lines: creases %d edges' % ncr)
    # ---- AO
    aof = CACHE / 'ao.npz'
    if aof.is_file():
        z = np.load(aof)
        ao1, ao2 = z['ao1'], z['ao2']
    else:
        ao1 = VT.ao_bake(T1.pos, T1.nrm, T1.pos)
        ao1 = VT.neighbour_vote(T1.pos, T1.nrm, ao1[:, None].astype(np.float32), T1.pos, T1.nrm, 0.03)[:, 0]
        ao2 = VT.neighbour_vote(T1.pos, T1.nrm, ao1[:, None].astype(np.float32), T2.pos, T2.nrm, VT.R_UP)[:, 0]
        np.savez_compressed(aof, ao1=ao1, ao2=ao2)
    ao2 = np.clip(ao2 / np.percentile(ao2, 95), 0, 1)
    # ---- helper distances: skin next to shell rim, claw base, bore/gold lip
    def dist_to(mask_from, mask_to, cap):
        out = np.full(T2.n, np.inf)
        if mask_from.any() and mask_to.any():
            d, _ = cKDTree(T2.pos[mask_to]).query(T2.pos[mask_from], k=1, distance_upper_bound=cap, workers=-1)
            out[mask_from] = d
        return out
    BLUE, GOLD, BORE = VT.role('blue_body'), VT.role('gold_trim'), VT.role('cannon_bore')
    d_skin_rim = dist_to(L2 == BLUE, (L2 == GOLD) & np.isin(tj2, list(SHELL_JOINTS)), 0.12)
    d_claw = dist_to(L2 == W_, np.isin(L2, (BLUE, VT.role('navy_under'))), 0.25)
    d_lip = dist_to(L2 == GOLD, L2 == BORE, 0.05)
    d_bore = dist_to(L2 == BORE, L2 == GOLD, 0.05)
    ny = T2.nrm[:, 1]
    outs = {}
    BETA = VT.BETA
    for tag, pal in (('alb', flat), ('rare_alb', flat_r)):
        lin = VT.srgb_to_lin(pal)
        w = np.exp(BETA * (S2 - S2.max(1, keepdims=True)))
        w /= w.sum(1, keepdims=True)
        c = w @ lin
        # stripes traced from the original (limb texels only)
        c = c * (1 - a_str[:, None]) + lin[GOLD][None] * a_str[:, None]
        # shell spots: teal only
        white = VT.srgb_to_lin(np.array(VT.SPOT_RGB) / 255.0)
        if len(discs):
            tree = cKDTree(T2.pos)
            for row in discs:
                cen, n, rad = row[:3], row[3:6], row[6]
                ids = np.asarray(tree.query_ball_point(cen, rad + tex), np.int64)
                if len(ids) == 0:
                    continue
                ids = ids[((T2.nrm[ids] @ n) > 0.5) & (L2[ids] == TEAL)]
                dd = np.linalg.norm(T2.pos[ids] - cen, axis=1)
                a = np.clip((rad - dd) / tex + 0.5, 0, 1)[:, None] * w[ids, TEAL][:, None]
                c[ids] = c[ids] * (1 - a) + white * a
        # claws/spikes: base-to-tip gradient
        cl = np.isfinite(d_claw)
        tcl = np.clip(d_claw[cl] / 0.14, 0, 1)
        c[cl] *= (0.80 + 0.20 * tcl)[:, None]
        # cannon: bore darker with depth, gold inner lip highlight, dark ring at bore edge
        bo = L2 == BORE
        c[bo] *= (0.45 + 0.55 * ao2[bo])[:, None]
        lp = np.isfinite(d_lip)
        c[lp] *= (1 + 0.22 * np.clip(1 - d_lip[lp] / 0.035, 0, 1))[:, None]
        br = np.isfinite(d_bore)
        c[br] *= (1 - 0.5 * np.clip(1 - d_bore[br] / 0.02, 0, 1))[:, None]
        # skin contact darkening beside the shell rim
        sk = np.isfinite(d_skin_rim)
        c[sk] *= (0.86 + 0.14 * np.clip(d_skin_rim[sk] / 0.12, 0, 1))[:, None]
        # lines
        line = c * VT.LINE_DARK
        c = c * (1 - seam_a[:, None]) + line * seam_a[:, None]
        c = c * (1 - ink_a[:, None]) + (c * VT.LINE_DARK) * ink_a[:, None]
        # form shading: AO + normal-based top light / underside
        shade = (0.78 + 0.22 * ao2) * (1 + 0.07 * np.clip(ny, 0, 1) - 0.10 * np.clip(-ny, 0, 1))
        c = c * shade[:, None]
        # eye decal (as VJ)
        alb_src = VT.bntx('body_a_alb' if tag == 'alb' else 'body_a_rare_alb')
        eye_m, ec = VT.eye_decal(alb_src, T2)
        dl = VT.srgb_to_lin(ec)
        el = VT.to_lab(ec)
        near = np.linalg.norm(el - VT.to_lab(pal[BLUE][None])[0], axis=1) < 25
        bg = np.median(ec[near], 0) if near.sum() > 50 else np.median(ec, 0)
        de = np.linalg.norm(el - VT.to_lab(bg[None])[0], axis=1)
        wa = np.clip((de - 8) / 10, 0, 1)[:, None]
        c[eye_m] = c[eye_m] * (1 - wa) + dl * wa
        img = T2.image(VT.lin_to_srgb(c))
        img = VA.dilate(img, T2.mask, steps=24)
        outs[tag] = img
        Image.fromarray((np.dstack([img, np.ones(img.shape[:2])]) * 255 + 0.5).astype(np.uint8), 'RGBA').save(TEX / (tag + '.png'))
        log(tag, 'written')
    ao_img = VA.dilate(T1.image(ao1 / np.percentile(ao1, 95))[..., None], T1.mask, steps=16)[..., 0]
    Image.fromarray((np.clip(ao_img, 0, 1) * 255 + 0.5).astype(np.uint8), 'L').save(TEX / 'ao.png')
    # normal: VJ grooves + soft AO relief
    from scipy.ndimage import gaussian_filter
    h = T2.image(-(0.8 * seam_a + 0.5 * ink_a) - 0.9 * (1 - ao2))
    ch = T2.image(T2.chart.astype(np.float32), fill=-1)
    hb = gaussian_filter(h, 0.8)
    hs = gaussian_filter(T2.image(-(1 - ao2)), 3.0)
    hb = hb - 0.9 * T2.image(-(1 - ao2)) + 0.9 * hs           # the AO relief only at low frequency
    gx = np.zeros_like(h); gy = np.zeros_like(h)
    same_x = (ch[:, 2:] == ch[:, :-2]) & (ch[:, 1:-1] >= 0)
    same_y = (ch[2:, :] == ch[:-2, :]) & (ch[1:-1, :] >= 0)
    gx[:, 1:-1] = np.where(same_x, (hb[:, 2:] - hb[:, :-2]) / 2, 0)
    gy[1:-1, :] = np.where(same_y, (hb[2:, :] - hb[:-2, :]) / 2, 0)
    k = 1.6
    nx, nyy = -k * gx, k * gy
    nz = np.ones_like(nx)
    ln = np.sqrt(nx ** 2 + nyy ** 2 + nz ** 2)
    nimg = np.dstack([nx / ln, nyy / ln, nz / ln]) * 0.5 + 0.5
    nimg[~T2.mask] = (0.5, 0.5, 1.0)
    nimg = nimg.reshape(VT.RES // 2, 2, VT.RES // 2, 2, 3).mean((1, 3))
    Image.fromarray((nimg * 255 + 0.5).astype(np.uint8), 'RGB').save(TEX / 'nrm.png')
    np.savez_compressed(CACHE / 'vk-labels2048.npz', L2=L2, a_str=a_str, stray_pos=stray_pos, tj2=tj2)
    rep = {'stray_white_texels': n_stray, 'stray_white_centres': [p.round(3).tolist() for p in stray_pos[::max(1, len(stray_pos) // 6)]][:6],
           'stripes': rep_str, 'crease_edges': ncr,
           'line_area_pct': round(float(100 * ((seam_a > 0.5) | (ink_a > 0.5)).mean()), 2)}
    (OUT / 'vk-tex-report.json').write_text(json.dumps(rep, indent=1), encoding='utf-8')
    log('done')


if __name__ == '__main__':
    main()
