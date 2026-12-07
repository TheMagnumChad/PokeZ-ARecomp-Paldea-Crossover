"""VY: camera of 85c2s frame_15700 solved from objects in the frame, then the store ground's hard triangles near the
court projected onto a copy of the frame. Known positions (store scenes p1_nt01m / p1_nt01s, .trins instances):
court objects_un_t01court01 centre (2519.44, 27.49, -728.82), yaw 1.253 rad, +-11.99 x +-10.01 m, rail top +0.06;
beachbeds (2509.49, 27.38, -734.06) yaw 79.0 and (2510.52, 27.44, -737.09) yaw 65.1 (footprint local z -1.61..0);
tables with umbrellas (2519.03, 28.32, -749.99), (2514.44, 28.31, -748.16).
Image points (full 2880x1620, read off the frame): lounger footprint centre (470, 1030), umbrella pole foot (2504, 736),
court rail corner (2704, 1012), a rail point at the left edge (0, 1300) on the corner's far edge line.
Pinhole camera, roll 0, principal point at the centre; unknowns x, y, z, yaw, pitch, focal; every lounger/table
assignment tried, best fit kept. Usage: VY_frame_camera.py FRAME OUT.png
"""
import itertools, sys
import numpy as np
from PIL import Image, ImageDraw

W, H = 2880, 1620
C = np.array([2519.44, 27.49 + 0.06, -728.82]); CY = 1.253


SGN = [1]


def court_pt(sx, sz):
    lx, lz = sx * 11.99, sz * 10.01; cy = SGN[0] * CY
    return C + np.array([np.cos(cy) * lx + np.sin(cy) * lz, 0, -np.sin(cy) * lx + np.cos(cy) * lz])


def bed_centre(p, yaw_deg):
    a = SGN[0] * np.radians(yaw_deg); lz = -0.8
    return np.array([p[0] + np.sin(a) * lz, p[1], p[2] + np.cos(a) * lz])


def basis(yaw, pitch):
    f = np.array([np.cos(pitch) * np.sin(yaw), np.sin(pitch), np.cos(pitch) * np.cos(yaw)])
    r = np.cross(f, [0, 1, 0]); r /= np.linalg.norm(r); u = np.cross(r, f)
    return f, r, u


def project(q, cam):
    x, y, z, yaw, pitch, foc = cam
    f, r, u = basis(yaw, pitch); d = np.atleast_2d(q) - [x, y, z]
    zf = d @ f
    return np.stack([W / 2 + foc * (d @ r) / zf, H / 2 - foc * (d @ u) / zf], -1), zf


def residual(cam, pts3, pts2, line):
    p, zf = project(pts3, cam)
    res = list((p - pts2).ravel()) + [1e3 * min(0, z - 0.5) for z in zf]
    a, b = project(np.array(line[:2]), cam)[0]; q = np.array(line[2])        # point-to-line distance (pixels)
    n = np.array([-(b - a)[1], (b - a)[0]]); n /= np.linalg.norm(n) + 1e-9
    res.append(float((q - a) @ n))
    res.append(100 * max(0, 900 - cam[5]))                                     # focal >= 900 px (vfov <= 84 deg)
    res.append(200 * (max(0, 28.6 - cam[1]) + max(0, cam[1] - 31.6)))          # camera 1-4 m above the court
    res.append(50 * max(0, np.hypot(cam[0] - C[0], cam[2] - C[2]) - 20))        # on or near the court
    return np.array(res)


def solve(pts3, pts2, line, rng):
    best = None
    for _ in range(15):
        cam = np.array([2525 + rng.uniform(-8, 12), 29 + rng.uniform(0, 4), -735 + rng.uniform(-10, 10),
                        rng.uniform(-np.pi, np.pi), rng.uniform(-0.4, 0.1), rng.uniform(1200, 4000)])
        lam = 1e-2
        for _ in range(100):                                             # Levenberg-Marquardt, numeric Jacobian
            r0 = residual(cam, pts3, pts2, line); J = np.zeros((len(r0), 6))
            for k, h in enumerate((1e-3, 1e-3, 1e-3, 1e-5, 1e-5, 1e-1)):
                c2 = cam.copy(); c2[k] += h; J[:, k] = (residual(c2, pts3, pts2, line) - r0) / h
            step = np.linalg.solve(J.T @ J + lam * np.diag(np.diag(J.T @ J) + 1e-9), -J.T @ r0)
            r1 = residual(cam + step, pts3, pts2, line)
            if r1 @ r1 < r0 @ r0:
                cam = cam + step; lam = max(lam / 3, 1e-7)
            else:
                lam *= 5
        e = np.sqrt((residual(cam, pts3, pts2, line) ** 2).mean())
        if best is None or e < best[0]:
            best = (e, cam)
    return best


def hard_triangles():
    import W4_ground_blend as G, VY_ground_pairfix as F
    from W4_area_import import TILE_TEXELS, TILE_WORLD
    texel = TILE_WORLD / TILE_TEXELS; out = []
    for tile in ('05_01', '04_01'):
        for k, base, words, size, origin, si, sj, sp, cells in F.tile_iter(tile):
            side = cells + 1; c0, r0 = si * cells, sj * cells; x0, z0 = float(origin[0]), float(origin[1])
            if not (x0 + c0 * texel - 40 < 2519 < x0 + (c0 + cells) * texel + 40 and z0 + r0 * texel - 40 < -729 < z0 + (r0 + cells) * texel + 40):
                continue
            w = G.vertex_weights(sp, c0, r0, cells)
            h = np.frombuffer(words, '<u2').reshape(size, size).astype(np.float64) * float(__import__('W4_area_import').HEIGHT_SCALE)
            a = (np.arange(cells)[:, None] * side + np.arange(cells)[None, :]).ravel(); b, c, d = a + side, a + side + 1, a + 1
            tris = np.concatenate([np.stack([a, b, c], 1), np.stack([a, c, d], 1)])
            A, B = F.pairs_old(w, tris)
            ww = w[tris]; dom = ww.argmax(2); wd = ww.max(2); s = np.maximum(ww[np.arange(len(tris))[:, None], np.arange(3)[None], A[:, None]] + ww[np.arange(len(tris))[:, None], np.arange(3)[None], B[:, None]], 1e-6)
            dr = np.where(dom == A[:, None], ww[np.arange(len(tris))[:, None], np.arange(3)[None], A[:, None]] / s, 0) + np.where((dom == B[:, None]) & (A[:, None] != B[:, None]), ww[np.arange(len(tris))[:, None], np.arange(3)[None], B[:, None]] / s, 0)
            hard = ((wd >= 0.5) & (dr < 0.5 * wd)).any(1)
            for ti in np.where(hard)[0]:
                t = tris[ti]; col, row = c0 + t % side, r0 + t // side
                pts = np.stack([x0 + col * texel, h[row, col], z0 + row * texel], -1)
                if np.hypot(pts[:, 0].mean() - 2519.4, pts[:, 2].mean() + 728.8) < 60:
                    out.append((tile, k, int(ti), pts))
    return out


if __name__ == '__main__':
    rng = np.random.default_rng(1)
    beds = [bed_centre((2509.49, 27.38, -734.06), 79.0), bed_centre((2510.52, 27.44, -737.09), 65.1)]
    tables = [np.array([2519.03, 28.32, -749.99]), np.array([2514.44, 28.31, -748.16])]
    pts2 = np.array([[470, 1030], [2504, 736], [2704, 1012]], float)
    best = None
    for sg in (1, -1):
     SGN[0] = sg
     beds = [bed_centre((2509.49, 27.38, -734.06), 79.0), bed_centre((2510.52, 27.44, -737.09), 65.1)]
     for bed, tab, (cs, far) in itertools.product(beds, tables, [((1, -1), (-1, -1)), ((-1, -1), (-1, 1)), ((1, 1), (1, -1)), ((-1, 1), (1, 1))]):
        corner, other = court_pt(*cs), court_pt(*far)
        r = solve(np.array([bed, tab, corner]), pts2, (corner, other, (0.0, 1300.0)), rng)
        if best is None or r[0] < best[0]:
            best = (r[0], r[1], bed, tab, cs, sg)
    e, cam, bed, tab, cs, sg = best; SGN[0] = sg; print('rotation sign', sg)
    print('rms px %.1f camera xyz (%.2f, %.2f, %.2f) yaw %.1f pitch %.1f focal %.0f (vfov %.1f deg) bed %s table %s corner %s' % (
        e, cam[0], cam[1], cam[2], np.degrees(cam[3]), np.degrees(cam[4]), cam[5], np.degrees(2 * np.arctan(H / 2 / cam[5])),
        np.round(bed, 2), np.round(tab, 2), cs))
    im = Image.open(sys.argv[1]).convert('RGB'); dr = ImageDraw.Draw(im)
    named = {(1162), (1289), (1416), (2180), (16786), (17546), (17673), (17800), (18182), (18564)}
    shown = 0
    for tile, k, ti, pts in hard_triangles():
        p, zf = project(pts, cam)
        if (zf <= 0.5).any() or not ((p[:, 0] > -50) & (p[:, 0] < W + 50) & (p[:, 1] > -50) & (p[:, 1] < H + 50)).all():
            continue
        main = tile == '05_01' and k == 8 and ti in named
        dr.polygon([tuple(x) for x in p], outline=(255, 0, 255) if main else (255, 255, 0), width=4 if main else 2); shown += 1
    for q, lab in ((bed, 'bed'), (tab, 'table'), (court_pt(*cs), 'corner')):
        p, _ = project(q, cam); x, y = p[0]; dr.ellipse([x - 12, y - 12, x + 12, y + 12], outline=(0, 255, 255), width=4)
    im.save(sys.argv[2]); print('hard triangles drawn', shown, '->', sys.argv[2])
