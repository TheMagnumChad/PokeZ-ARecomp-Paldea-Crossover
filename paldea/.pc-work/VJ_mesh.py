"""VJ: re-unwrap the W18 881 Rushing Currents body mesh (static, private D: outputs only).

Reads the LOD0 body mesh from the w12-sv-pokemon layer, welds the old UV seams away, re-unwraps the welded
surface with xatlas (charts + packing, 2048 atlas, 8 px gutters for the mip chain), and writes the new
vertex set as D:/Games/Paldea/temp/vj/vj-mesh.npz:
  src  (n,)   original vertex index each new vertex copies (normals, weights, joints, tangent sign source)
  uv   (n,2)  new UV in [0,1], toolkit orientation (v down, as za_trinity.read_meshes returns)
  tri  (m,3)  new triangles (same order as the original index buffer)
  chart(m,)   chart id per triangle
  olduv(n,2)  the original UV of each new vertex (for texture transfer)
Also writes vj-uv-report.json: UV distortion metrics (median anisotropy, area share worse than 3:1,
density p5/p95) for the old layout, the new layout and stock SV/Z-A references.

Mirroring: only the painted eye decal is a shared (mirrored) island, kept at decal resolution. The body
mesh is not mirror-symmetric (median vertex mirror offset 0.034 of a 5-unit body, 677 triangles straddle
x=0) and its shell pattern is asymmetric, so mirrored body UVs would distort or repeat the design.
Seams are hidden by painting every map from 3D-surface data (VJ_tex.py), so both sides of a seam receive
the same colour.

Run: D:/Games/Paldea/tools/vj-uv/venv/Scripts/python.exe -I VJ_mesh.py  (xatlas 0.0.11, scipy, numpy)
"""
import json
import sys
from pathlib import Path

TK = r'D:\Games\Paldea\Lumiose-Toolkit-2.1.0-windows\Lumiose Toolkit'
sys.path.insert(0, TK + r'\source')
import numpy as np
import za_trinity as zt

SRC_DIR = Path(r'D:\Games\Paldea\pc-agent-20261114\private\w12\mods\w12-sv-pokemon\romfs\ik_pokemon\data\pm0881\pm0881_00_00')
TRMSH = SRC_DIR / 'pm0881_00_00.trmsh'
OUT = Path(r'D:\Games\Paldea\temp\vj')
REFS = {
    'flygon_sv': r'D:\Games\Paldea\pc-agent-20261114\private\w12\sv-root\pokemon\data\pm0330\pm0330_00_00\pm0330_00_00.trmsh',
    'irontreads_sv': r'D:\Games\Paldea\pc-agent-20261114\private\w12\sv-root\pokemon\data\pm0990\pm0990_00_00\pm0990_00_00.trmsh',
    'torkoal_sv': r'D:\Games\Paldea\pc-agent-20261114\private\w12\sv-root\pokemon\data\pm0324\pm0324_00_00\pm0324_00_00.trmsh',
    'blastoise_za': r'D:\Games\Paldea\pc-agent-20261114\private\w12\za-root\ik_pokemon\data\pm0009\pm0009_00_00\pm0009_00_00.trmsh',
}
RES = 2048
PAD = 8
EYE_RECT = (0.09, 0.29, 0.33, 0.45)   # old-UV box of the painted eye decal (both eyes share it)
EYE_UNITS = 2900.0                     # eye decal size in pass-2 texel units per old UV unit


def uv_stats(P, UV, I):
    """Area-weighted UV distortion: anisotropy (ratio of the Jacobian's singular values) and density spread."""
    P = np.asarray(P, float)
    UV = np.asarray(UV, float)
    I = np.asarray(I).reshape(-1, 3)
    a = P[I[:, 1]] - P[I[:, 0]]
    b = P[I[:, 2]] - P[I[:, 0]]
    A3 = np.linalg.norm(np.cross(a, b), axis=1) / 2
    u = UV[I[:, 1]] - UV[I[:, 0]]
    v = UV[I[:, 2]] - UV[I[:, 0]]
    A2 = np.abs(u[:, 0] * v[:, 1] - u[:, 1] * v[:, 0]) / 2
    ok = (A3 > 1e-9) & (A2 > 1e-12)
    d = A2[ok] / A3[ok]
    d = d / np.median(d)
    e1, e2, U, V = a[ok], b[ok], u[ok], v[ok]
    det = U[:, 0] * V[:, 1] - U[:, 1] * V[:, 0]
    Su = (e1 * V[:, 1:2] - e2 * U[:, 1:2]) / det[:, None]
    Sv = (e2 * U[:, 0:1] - e1 * V[:, 0:1]) / det[:, None]
    E = (Su * Su).sum(1)
    F = (Su * Sv).sum(1)
    G = (Sv * Sv).sum(1)
    tr = E + G
    dd = np.sqrt(np.maximum((E - G) ** 2 + 4 * F * F, 0))
    s1 = np.sqrt((tr + dd) / 2)
    s2 = np.sqrt(np.maximum((tr - dd) / 2, 1e-18))
    an = s1 / s2
    w = A3[ok]
    order = np.argsort(an)
    cw = np.cumsum(w[order]) / w.sum()
    return {'median_aniso': round(float(np.median(an)), 3),
            'area_weighted_median_aniso': round(float(an[order][np.searchsorted(cw, 0.5)]), 3),
            'area_pct_aniso_gt3': round(float(100 * w[an > 3].sum() / w.sum()), 2),
            'area_pct_aniso_gt6': round(float(100 * w[an > 6].sum() / w.sum()), 2),
            'density_p5_p95': [round(float(x), 3) for x in np.percentile(d, [5, 95])],
            'degenerate_uv_tris': int((~ok).sum())}


def load():
    m = zt.read_meshes(str(TRMSH))
    if len(m) != 1:
        raise ValueError('expected one LOD0 body mesh, got %d' % len(m))
    m = m[0]
    return (m.attrs['POSITION'].astype(np.float64), m.attrs['TEXCOORD_0'].astype(np.float64),
            m.indices.reshape(-1, 3).astype(np.int64))


def weld_mesh(P, I):
    key = np.round(P / 1e-5).astype(np.int64)
    _, weld = np.unique(key, axis=0, return_inverse=True)
    weld = weld.reshape(-1)
    Pw = np.zeros((int(weld.max()) + 1, 3))
    Pw[weld] = P
    return Pw, weld[I]


def chart_options(cost=6.0, **chart):
    import xatlas
    co = xatlas.ChartOptions()
    co.max_cost = cost
    co.normal_deviation_weight = 0.25
    co.roundness_weight = 0.005
    co.straightness_weight = 1.0
    co.normal_seam_weight = 4.0
    co.max_iterations = 4
    for k, v in chart.items():
        setattr(co, k, v)
    return co


def pack_options(res, tpu, brute=False):
    import xatlas
    po = xatlas.PackOptions()
    po.resolution = res
    po.padding = PAD
    po.bilinear = True
    po.bruteForce = brute
    po.texels_per_unit = tpu
    po.rotate_charts = True
    return po


def eye_mask(UV, I):
    c = UV[I].mean(1)
    x0, y0, x1, y1 = EYE_RECT
    return (c[:, 0] > x0) & (c[:, 0] < x1) & (c[:, 1] > y0) & (c[:, 1] < y1)


def unwrap(P, UV, I, **chart):
    """Pass 1: xatlas charts for the body (eye decal faces excluded), 224 texels/unit on a 4096 page.
    Pass 2: pack those charts plus ONE copy of the eye decal (old UVs: it is a flat, undistorted decal)
    into a single 2048 page; the other eye reuses the same island (mirrored, like stock eyes)."""
    import xatlas
    import scipy.sparse as sp
    from scipy.sparse.csgraph import connected_components
    Pw, W = weld_mesh(P, I)
    E = eye_mask(UV, I)
    side = P[I].mean(1)[:, 0] > 0
    e1 = np.where(E & side)[0]
    e2 = np.where(E & ~side)[0]
    body = np.where(~E)[0]
    a1 = xatlas.Atlas()
    a1.add_mesh(Pw.astype(np.float32), W[body].astype(np.uint32))
    a1.generate(chart_options(**chart), pack_options(4096, 224.0))
    if a1.atlas_count != 1:
        raise ValueError('pass 1 split into pages')
    vmap, idx, uvs = a1[0]
    idx = np.asarray(idx, np.int64).reshape(-1, 3)
    if len(idx) != len(body) or not (np.asarray(vmap)[idx] == W[body]).all():
        raise ValueError('xatlas changed the face order')
    tex1 = np.asarray(uvs, np.float64) * 4096.0                      # texel units at 224 / unit
    ev, einv = np.unique(I[e1].reshape(-1), return_inverse=True)
    uvm = np.concatenate([tex1, UV[ev] * EYE_UNITS])
    ind = np.concatenate([idx, einv.reshape(-1, 3) + len(tex1)])
    s = 0.80
    while True:
        a2 = xatlas.Atlas()
        a2.add_uv_mesh(uvm.astype(np.float32), ind.astype(np.uint32))
        a2.generate(chart_options(), pack_options(RES, s))
        if a2.atlas_count == 1:
            break
        s *= 0.97
        if s < 0.4:
            raise ValueError('cannot fit one page')
    vmap2, idx2, uv2 = a2[0]
    idx2 = np.asarray(idx2, np.int64).reshape(-1, 3)
    if len(idx2) != len(ind) or not (np.asarray(vmap2)[idx2] == ind).all():
        raise ValueError('xatlas pass 2 changed the face order')
    cuv = np.asarray(uv2, np.float64)[idx2]                           # per-corner new uv
    corner = np.zeros((len(I), 3, 2))
    corner[body] = cuv[:len(body)]
    corner[e1] = cuv[len(body):]
    # second eye: same old UVs -> same island through the affine map fitted on eye 1
    X = np.c_[UV[I[e1]].reshape(-1, 2), np.ones(3 * len(e1))]
    A, *_ = np.linalg.lstsq(X, corner[e1].reshape(-1, 2), rcond=None)
    res1 = np.abs(X @ A - corner[e1].reshape(-1, 2)).max() * RES
    X2 = np.c_[UV[I[e2]].reshape(-1, 2), np.ones(3 * len(e2))]
    corner[e2] = (X2 @ A).reshape(-1, 3, 2)
    span = UV[I[e2]].reshape(-1, 2)
    lo, hi = UV[I[e1]].reshape(-1, 2).min(0), UV[I[e1]].reshape(-1, 2).max(0)
    if res1 > 0.05 or not ((span >= lo - 1e-3) & (span <= hi + 1e-3)).all():
        raise ValueError('eye decal map not affine (%.3f px) or eye 2 outside eye 1 island' % res1)
    key = np.c_[I.reshape(-1), np.round(corner.reshape(-1, 2) * (1 << 22)).astype(np.int64)]
    uniq, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True)
    tri = inv.reshape(-1, 3)
    nv = len(uniq)
    g = sp.coo_matrix((np.ones(tri.size), (tri.reshape(-1), np.roll(tri, 1, 1).reshape(-1))), shape=(nv, nv))
    _, vlab = connected_components(g, directed=False)
    return {'src': uniq[:, 0], 'uv': corner.reshape(-1, 2)[first], 'tri': tri, 'chart': vlab[tri[:, 0]],
            'charts': int(vlab.max() + 1), 'scale': s, 'eye_faces': [int(len(e1)), int(len(e2))],
            'utilization': float(np.asarray(a2.utilization).reshape(-1)[0])}


def main():
    P, UV, I = load()
    rep = {'old': uv_stats(P, UV, I)}
    r = unwrap(P, UV, I)
    tpu = 224.0 * r['scale']
    E = eye_mask(UV, I)
    body = ~E
    uv = r['uv']
    rep['new'] = uv_stats(P[r['src']], uv, r['tri'][body])
    rep['new'].update(texels_per_unit_2048=round(tpu, 1), charts=r['charts'], utilization=round(r['utilization'], 3),
                      verts=int(len(r['src'])), old_verts=int(len(P)), tris=int(len(r['tri'])),
                      eye_faces=r['eye_faces'], eye_px=round(float(np.ptp(uv[r['tri'][E]].reshape(-1, 2), 0).max() * RES), 1))
    for k, p in REFS.items():
        try:
            ms = zt.read_meshes(p)
            big = max(ms, key=lambda s: len(s.indices))
            rep[k] = uv_stats(big.attrs['POSITION'], big.attrs['TEXCOORD_0'], big.indices)
        except Exception as e:  # noqa: BLE001 - reference only
            rep[k] = {'error': str(e)[:120]}
    np.savez(OUT / 'vj-mesh.npz', src=r['src'], uv=uv, tri=r['tri'], chart=np.asarray(r['chart']),
             olduv=UV[r['src']], P=P[r['src']], eye=E)
    (OUT / 'vj-uv-report.json').write_text(json.dumps(rep, indent=1), encoding='utf-8')
    for k in ('old', 'new'):
        print(k, json.dumps(rep[k]))


if __name__ == '__main__':
    main()
