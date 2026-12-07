"""RZ (2026-12-02): SV blink / speech mouth baked into face joints for W24 REV 04 packs (opt-in W24_OS_SVFACE=bake,
via W24_convert3; new set only, e.g. chars3g-rz-01). The fallback for RP (W24_OS_SVFACE=1) if Z-A does not play SV
'__blendShape' .tracm curves.

Why joints (static evidence, D:/Games/Paldea/temp/rz/rz_probe1..7.py):
  * Z-A: 0 of 165 cached Z-A character meshes (19 uq/cc models, LOD0) carry a TRMesh.MorphShapes entry. The host
    face clips are skeletal: tr0008 / tr0007 08000_eyeblink01.tranm move *_upper/lower_eyelid_a/b/c and eyelash
    joints, 08101..08103_mouthNN.tranm move *_lip, lower_jaw; Z-A face_mesh_shape / eyebrow / face_parts meshes are
    skinned to those joints. Z-A .tracm on face slots are material/UV curves only.
  * SV generic heads: face_base_mesh_shape carries 4 morph groups (face_m1 mouth, m2 left eye, m3 right eye, m4 brow)
    and is skinned rigidly to 'head' (641/650 verts on tr0360, 9 head+neck); the only joints under 'head' are the eye
    rig (eyescale, pupils, highlights). Same for eyelash / tooth / eyebrow / tongue. So a joint bake needs new joints
    and a skin-weight edit.

Bake, per base pack (the 4 slots of RP_svface.SLOTS; curves chosen exactly as RP: the pack's own SV eye01/mouthNN
.tracm, the RJ donor eye_close channels for the young variants):
  * morph targets decoded from the LOD0 .trmsh/.trmbf (MorphShapes[s].Metadata Index k -> morphBuffers[k], buffer 0
    = int32 vertex ids (sorted; -1 holes name no vertex and are dropped), k >= 1 = 28-byte records, f32x3 position
    delta first, then two half4 (MIN/MAX_LIMIT));
  * every animated channel with a non-zero curve: its displacement (all of its resolving binds, face + eyelash +
    tooth ...) on every vertex it moves; ONE fit over all channels (eye / mouth groups share vertices), errors
    reported per channel-name prefix group (blend_eye_l, blend_eye_r, blend_mouth);
  * fit (SSDR-style, translation-only joints): D (verts x 3C) ~ W (verts x K) T (K x 3C), W >= 0, sum_v W <= the
    vertex's head weight, at most (free influence slots) new joints per vertex; alternating projected-gradient W /
    least-squares T. Translation-only joints are linear in the channel weights, so mixed channels (mouth_a + up) stay
    exact up to the fit error;
  * 48 new joints 'rz_face_NN' (6 deterministic restarts, best quantised fit kept) appended (TransformNodes + JointInfos; parent head, identity local, head's inverse
    bind) -> rest pose bit-identical, existing indices unchanged; affected LOD0 vertices: head weight moved onto them
    (BLEND_INDEX / BLEND_WEIGHTS patched in place in the .trmbf; .trmsh boneWeight list extended); LOD1/2 vertices
    copy the skin row of their nearest LOD0 vertex of the same mesh family (<= 0.5 mm LOD1, 2 mm LOD2) when it
    was rebound;
  * each slot .tranm = RP's neutral SV-rest holds + per frame t_j(f) = R_head^T sum_c alpha_c(f) T_jc on the new
    joints (rotation identity, scale 1). Rest local transform is identity, so an absolute or a rest-additive face layer
    give the same result;
  * .tracr: the 4 slot clips lose RFiles slot 1 (no .tracm, as the host's mouth clips), the 4 slot .tracm files are
    dropped (the blend-shape curves would double the bake if Z-A did play them).
Fit error reported per group: rel = ||D - W T||_F / ||D||_F (after u16 weight quantisation), max per-vertex error in
mm at full channel weight.
"""
import json
import os
import re
import struct
import sys
import tempfile
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import RP_svface as RP  # noqa: E402  (also extends TRACS_io's schema with the .tracm / RFiles slot 1 types)
import TRACS_io as TI  # noqa: E402

SLOTS = RP.SLOTS
K_GROUP = {'face': 48}
K_DEFAULT = 8
RESTARTS = 6
MAX_NODES = 255
SHORT = {'face': 'face'}
LOD_TWIN_MM = {1: 0.5, 2: 2.0}
POSITION, BLEND_INDEX, BLEND_WEIGHTS = 1, 7, 8


# ------------------------------------------------------------------ curves
def _f32(raw_pair):
    n, b = raw_pair
    return np.frombuffer(bytes(b), '<f4', n).astype(np.float64)


def channel_alpha(ch, n):
    """MChan -> per-frame weight (n,) (kind 1 constant, 2 per-frame, 4 u8-keyed linear)."""
    kind, trk = ch.f.get(2, 0), ch.f.get(3)
    if trk is None:
        return np.zeros(n)
    if kind == 1:
        return np.full(n, struct.unpack('<f', struct.pack('<f', float(trk.f.get(0, 0.0))))[0])
    if kind == 2:
        v = _f32(trk.f[0])
        return v[np.minimum(np.arange(n), len(v) - 1)] if len(v) else np.zeros(n)
    if kind == 4:
        kn, kb = trk.f[0]
        keys = np.frombuffer(bytes(kb), np.uint8, kn).astype(np.float64)
        v = _f32(trk.f[1])
        if len(v) == 1:
            return np.full(n, v[0])
        return np.interp(np.arange(n), keys, v)
    raise ValueError(f'tracm channel {ch.f.get(0)}: track kind {kind}')


def curves(raw):
    root = RP.tracm_load(raw)
    mi = root.f[0].f
    frames, fps, loop = int(mi.get(1, 0)), int(mi.get(2, 0)) or 30, bool(mi.get(0, 0))
    out = {}
    for ch in RP.blend_channels(root):
        if not RP.animated(ch):
            continue
        a = channel_alpha(ch, max(frames, 1))
        binds = [(b.f.get(0), list(b.f.get(1, []))) for b in ch.f.get(1, [])]
        out[ch.f[0]] = (a, binds)
    return frames, fps, loop, out


# ------------------------------------------------------------------ mesh
def _tab():
    import W24_extract as X
    return X._table()


def mesh_info(trmsh_raw, trmbf_raw):
    """[{name, nverts, pos, stride, vb (start in trmbf), idx_off, w_off, morph{shape: (ids, {target: delta})}}]."""
    Table = _tab()
    root, broot = Table.root(trmsh_raw), Table.root(trmbf_raw)
    bufs = broot.tables(1)
    out = []
    for i, mesh in enumerate(root.tables(1)):
        d = {'name': mesh.string(0), 'morph': {}}
        out.append(d)
        if i >= len(bufs):
            continue
        decls = mesh.tables(3)
        if not decls:
            continue
        dis = {max(p.scalar(4, 'i', -1), 0) for p in mesh.tables(4)}
        if dis != {0}:
            d['multi_decl'] = sorted(dis)
            continue
        sizes = [s.u32(0) for s in decls[0].tables(1)]
        els = [(e.scalar(0, 'i', -1), e.u32(1), e.u32(2), e.u32(3), e.u32(4)) for e in decls[0].tables(0)]
        vts = bufs[i].tables(1)

        def col(usage):
            e = next((e for e in els if e[1] == usage), None)
            if e is None:
                return None
            si = 0 if e[0] == -1 else e[0]
            start, n = vts[e[2]].vector(0)
            return e, sizes[si], start, n
        pe, ie, we = col(POSITION), col(BLEND_INDEX), col(BLEND_WEIGHTS)
        if pe is None:
            continue
        (_, _, _, pfmt, poff), pstride, pstart, pn = pe
        if pfmt != 51:
            continue
        nv = pn // pstride
        a = np.frombuffer(trmbf_raw, np.uint8, pstride * nv, pstart).reshape(nv, pstride)
        d['nverts'] = nv
        d['pos'] = np.ascontiguousarray(a[:, poff:poff + 12]).view('<f4').reshape(nv, 3).astype(np.float64)
        if ie and we and ie[0][3] == 22 and we[0][3] == 39 and ie[0][2] == we[0][2]:
            d['skin'] = {'stride': ie[1], 'start': ie[2], 'idx_off': ie[0][4], 'w_off': we[0][4], 'nv': ie[3] // ie[1]}
        shapes = mesh.tables(14)
        mts = bufs[i].tables(2)
        for s, mt in zip(shapes, mts):
            bl = [b.bytes(0) for b in mt.tables(0)]
            ids = np.frombuffer(bl[0], '<i4').astype(np.int64)
            tg = {}
            for m in s.tables(1):
                k, nm = m.u32(0), m.string(1)
                if 0 < k < len(bl) and len(bl[k]) == 28 * len(ids):
                    rec = np.frombuffer(bl[k], np.uint8).reshape(len(ids), 28)
                    tg[nm] = np.ascontiguousarray(rec[:, :12]).view('<f4').reshape(len(ids), 3).astype(np.float64)
            # id -1 entries name no vertex (sorted id lists with holes; SV ships deltas on some of them): dropped
            keep = (ids >= 0) & (ids < d['nverts'])
            d['morph'][s.string(2)] = (ids[keep], {k: v[keep] for k, v in tg.items()})
            d.setdefault('morph_dropped_ids', 0)
            d['morph_dropped_ids'] += int((~keep).sum())
    return out


def skin_read(raw, sk):
    a = np.frombuffer(raw, np.uint8, sk['stride'] * sk['nv'], sk['start']).reshape(sk['nv'], sk['stride'])
    idx = a[:, sk['idx_off']:sk['idx_off'] + 4].astype(np.int64)
    w = np.ascontiguousarray(a[:, sk['w_off']:sk['w_off'] + 8]).view('<u2').reshape(sk['nv'], 4).astype(np.int64)
    return idx, w


def skin_write(buf, sk, rows, idx, w):
    for v in rows:
        p = sk['start'] + int(v) * sk['stride']
        buf[p + sk['idx_off']:p + sk['idx_off'] + 4] = bytes(int(x) for x in idx[v])
        buf[p + sk['w_off']:p + sk['w_off'] + 8] = struct.pack('<4H', *(int(x) for x in w[v]))


# ------------------------------------------------------------------ fit
def _proj(W, mask, h):
    """Rows onto {w >= 0, w[~mask] = 0, sum w <= h}."""
    W = np.where(mask, np.maximum(W, 0.0), 0.0)
    s = W.sum(1)
    over = s > h + 1e-12
    if over.any():
        X = W[over]
        hh = h[over]
        U = -np.sort(-X, 1)
        css = np.cumsum(U, 1) - hh[:, None]
        k = np.arange(1, X.shape[1] + 1)
        cond = U - css / k > 0
        r = cond.shape[1] - 1 - np.argmax(cond[:, ::-1], 1)
        theta = css[np.arange(len(r)), r] / (r + 1)
        W[over] = np.where(mask[over], np.maximum(X - theta[:, None], 0.0), 0.0)
    return W


def _wstep(D, T, W, mask, h, iters):
    G = T @ T.T
    L = 2.0 * max(np.linalg.eigvalsh(G).max(), 1e-12)
    DT = D @ T.T
    for _ in range(iters):
        W = _proj(W - (2.0 * (W @ G - DT)) / L, mask, h)
    return W


def fit(D, h, kfree, K, outer=120, start=None, rng=None):
    """D (V, M) displacements, h (V,) movable weight, kfree (V,) allowed new influences -> W (V,K), T (K,M)."""
    V, M = D.shape
    K = max(1, min(K, V))
    norms = np.linalg.norm(D, axis=1)
    if start is None:
        chosen = [int(np.argmax(norms))]
    else:
        chosen = [int(start)]
    dist = np.linalg.norm(D - D[chosen[0]], axis=1)
    while len(chosen) < K:
        score = np.minimum(dist, norms * 4)
        if rng is not None:
            p = score ** 2 / max((score ** 2).sum(), 1e-30)
            j = int(rng.choice(V, p=p))
        else:
            j = int(np.argmax(score))
        chosen.append(j)
        dist = np.minimum(dist, np.linalg.norm(D - D[j], axis=1))
    T = D[chosen].copy()
    full = np.ones((V, K), bool)
    W = _wstep(D, T, np.zeros((V, K)), full, h, 150)
    for it in range(outer):
        mask = full
        if it >= outer // 2:                             # enforce the influence budget in the second half
            score = W * np.linalg.norm(T, axis=1)[None]
            order = np.argsort(-score, 1)
            rank = np.empty_like(order)
            rank[np.arange(V)[:, None], order] = np.arange(K)[None]
            mask = rank < kfree[:, None]
            W = np.where(mask, W, 0.0)
        W = _wstep(D, T, W, mask, h, 60)
        A = W.T @ W + 1e-9 * np.eye(K)
        T = np.linalg.solve(A, W.T @ D)
    W = _wstep(D, T, W, mask, h, 200)
    return W, T


def fit_best(D, h, kfree, K, restarts=RESTARTS):
    """Deterministic multi-start fit; the quantised result with the lowest Frobenius error wins."""
    rng = np.random.default_rng(0)
    best = None
    for r in range(restarts):
        W, Tm = fit(D, h, kfree, K, rng=None if r == 0 else rng,
                    start=None if r == 0 else int(rng.choice(len(D), p=_pnorm(D))))
        Wq = quantise(W, h, kfree)
        Tm = np.linalg.lstsq(Wq, D, rcond=None)[0] if np.any(Wq) else Tm
        e = float(np.linalg.norm(D - Wq @ Tm))
        if best is None or e < best[0]:
            best = (e, Wq, Tm, r)
    return best[1], best[2], best[3]


def _pnorm(D):
    n = np.linalg.norm(D, axis=1) ** 2
    return n / max(n.sum(), 1e-30)


def quantise(W, h, kfree):
    """u16 weights (65535 = 1) with the per-vertex budget; returns float W after quantisation."""
    q = np.floor(W * 65535.0 + 0.5)
    hq = np.floor(h * 65535.0 + 0.5)
    s = q.sum(1)
    over = s > hq
    if over.any():
        j = np.argmax(q[over], 1)
        q[np.where(over)[0], j] -= (s - hq)[over]
    if ((q > 0).sum(1) > kfree).any():
        raise ValueError('influence budget exceeded after fit')
    return q / 65535.0


# ------------------------------------------------------------------ skeleton
def add_joints(trskl_raw, names):
    """Append leaf joints under 'head' (identity local, head's inverse bind). Returns (raw, first joint index)."""
    import W24_convert as V1
    _, pm = V1.toolkit()
    with tempfile.TemporaryDirectory() as td:
        p = Path(td) / 'x.trskl'
        p.write_bytes(trskl_raw)
        sk = V1.fb_json(p, pm.TRSKL)
    nodes, joints = sk['TransformNodes'], sk['JointInfos']
    have = {n['Name'] for n in nodes}
    if have & set(names):
        raise ValueError(f'joint names already present: {sorted(have & set(names))[:3]}')
    hi = next(i for i, n in enumerate(nodes) if n['Name'] == 'head')
    hj = joints[nodes[hi]['JointInfoIndex']]
    tmpl = next(n for n in nodes if n['Name'] == 'eyescale')
    first = len(joints)
    for k, nm in enumerate(names):
        n = json.loads(json.dumps(tmpl))
        n['Name'] = nm
        n['Transform_'] = {'Scale': {'X': 1.0, 'Y': 1.0, 'Z': 1.0}, 'Rotate': {'X': 0.0, 'Y': 0.0, 'Z': 0.0},
                           'Translate': {'X': 0.0, 'Y': 0.0, 'Z': 0.0}}
        n['ScalePivot'] = {'X': 0.0, 'Y': 0.0, 'Z': 0.0}
        n['RotatePivot'] = {'X': 0.0, 'Y': 0.0, 'Z': 0.0}
        n['ParentNodeIndex'] = hi
        n['JointInfoIndex'] = first + k
        if 'ParentNodeName' in tmpl:
            n['ParentNodeName'] = tmpl['ParentNodeName'] and 'head'
        nodes.append(n)
        j = json.loads(json.dumps(hj))
        j['InfluenceSkinning'] = True
        joints.append(j)
    if first + len(names) > 255:
        raise ValueError('joint index above u8 BLEND_INDEX range')
    return V1.fb_bytes(sk, pm.TRSKL, 'x.trskl'), first, nodes[hi]['JointInfoIndex']


def extend_boneweights(trmsh_raw, entries, _unused=None):
    """TRMesh.boneWeight: stock entries kept as they are, the new joints appended (RigWeight = summed weight)."""
    import W24_convert as V1
    _, pm = V1.toolkit()
    sch = os.path.dirname(pm.TRMTR) + '/trmsh.fbs'
    with tempfile.TemporaryDirectory() as td:
        p = Path(td) / 'x.trmsh'
        p.write_bytes(trmsh_raw)
        m = V1.fb_json(p, sch)
    for i, ent in entries.items():
        bw = m['Meshes'][i].setdefault('boneWeight', [])
        have = {b.get('RigIndex', 0) for b in bw}
        bw += [{'RigIndex': int(r), 'RigWeight': round(float(w), 4)} for r, w in ent if int(r) not in have]
    return V1.fb_bytes(m, sch, 'x.trmsh')


def boneweights(idx, w):
    tot = {}
    for r, x in zip(idx.reshape(-1), w.reshape(-1)):
        if x > 0:
            tot[int(r)] = tot.get(int(r), 0.0) + x / 65535.0
    return sorted(tot.items())


# ------------------------------------------------------------------ main
def slot_tracms(files, info, mesh_names):
    """{slot: (raw .tracm, source)} exactly as RP picks them."""
    import W24_convert as V1
    import W24_extract as X
    sv_face = info['motion']['sv_face']
    face = V1.sv_face_clips({'sv_face': sv_face}) if sv_face else {}
    out = {}
    for slot in SLOTS:
        fs = V1.FACE[slot]
        if (fs, 'tranm') in face:
            out[slot] = (None, 'SV skeletal clip present')
            continue
        raw = face.get((fs, 'tracm'))
        if raw is not None:
            out[slot] = (raw, f'sv-own {fs}')
        elif slot == '08000_eyeblink01' and info.get('folder') in RP.DONOR:
            donor = RP.DONOR[info['folder']]
            raw, _ = RP.transfer_eye_close(X.fetch('sv', [donor])[donor], mesh_names)
            out[slot] = (raw, f'donor {donor} eye_close only')
        else:
            out[slot] = (None, f'no SV {fs}.tracm')
    return out


def fix(files, info, row, new_dir, new_mot, stem, eyes):
    import W24_convert2 as C2
    import W24_extract as X
    import W24_tranm as T
    rep = {'slots': {}, 'groups': {}}
    msh_rel, mbf_rel, skl_rel = (f'{new_dir}/{stem}.trmsh', f'{new_dir}/{stem}.trmbf', f'{new_dir}/{stem}.trskl')
    mesh_names = set(X.strings(files[msh_rel]))
    for rel, raw in files.items():
        if rel.startswith(new_dir + '/') and rel.endswith('.trmsh') and not re.search(r'_lod\d\.trmsh$', rel):
            mesh_names.update(X.strings(raw))
    meshes = mesh_info(files[msh_rel], files[mbf_rel])
    shape_at = {s: mi for mi, d in enumerate(meshes) for s in d['morph']}
    picks = slot_tracms(files, info, mesh_names)
    # channel curves per slot
    slot_c = {}
    for slot, (raw, src) in picks.items():
        if raw is None:
            rep['slots'][slot] = {'skipped': src}
            continue
        frames, fps, loop, ch = curves(raw)
        slot_c[slot] = (frames, fps, loop, ch)
        rep['slots'][slot] = {'tracm': src, 'frames': [frames, fps, loop]}
    if not slot_c:
        rep['skipped'] = 'no slot with an SV curve'
        return rep
    # displacement of every channel with a non-zero curve: {group: {chan: {(mesh, vid): delta}}}
    groups = {}
    for slot, (_, _, _, ch) in slot_c.items():
        for name, (a, binds) in ch.items():
            if np.abs(a).max() < 1e-5:
                continue
            g = name.split(':')[0]
            disp = groups.setdefault(g, {}).setdefault(name, {})
            if disp:
                continue
            for shape, targets in binds:
                mi = shape_at.get(shape)
                if mi is None:
                    continue
                ids, tg = meshes[mi]['morph'][shape]
                for t in targets:
                    if t not in tg:
                        continue
                    for v, dv in zip(ids, tg[t]):
                        if np.abs(dv).max() > 1e-7:
                            disp[(mi, int(v))] = disp.get((mi, int(v)), 0.0) + dv
    groups = {g: {c: d for c, d in cs.items() if d} for g, cs in groups.items()}
    groups = {g: cs for g, cs in groups.items() if cs}
    if not groups:
        rep['skipped'] = 'no channel moves a vertex'
        return rep
    # one joint fit over every channel: eye / mouth groups share a few vertices (tr0360: 1 vertex in all three), and
    # separate fits would starve the later group's influence budget on them; errors are still reported per group
    sub = {g: (sorted(cs), {k for d in cs.values() for k in d}) for g, cs in groups.items()}
    groups = {'face': {c: d for cs in groups.values() for c, d in cs.items()}}
    # skin state of the LOD0 meshes
    rig0 = C2.rig_from_bytes(files[skl_rel])
    names_new, plan = [], {}
    for g in sorted(groups):
        # keep the skeleton within 255 nodes (stock Z-A max seen: 193 nodes / 169 joints; tr0450 has 210)
        K = min(K_GROUP.get(g, K_DEFAULT), MAX_NODES - len(rig0.names))
        if K < 16:
            raise ValueError(f'{len(rig0.names)} skeleton nodes leave {K} face joints')
        short = SHORT.get(g, re.sub(r'[^a-z0-9]', '', g.replace('blend_', ''))[:8])
        plan[g] = [f'rz_{short}_{k:02d}' for k in range(K)]
        names_new += plan[g]
    new_skl, first, head_j = add_joints(files[skl_rel], names_new)
    jidx = {n: first + k for k, n in enumerate(names_new)}
    trmbf = bytearray(files[mbf_rel])
    skin = {mi: skin_read(files[mbf_rel], meshes[mi]['skin']) for mi in {m for cs in groups.values() for d in cs.values()
                                                                    for (m, _) in d}
            if 'skin' in meshes[mi]}
    R = _head_rot(files[skl_rel])
    joint_t = {}                                    # joint -> (C chans, 3) model-space translation per unit weight
    chan_of = {}
    touched = {}
    for g, cs in sorted(groups.items()):
        chans = sorted(cs)
        verts = sorted({k for d in cs.values() for k in d})
        D = np.zeros((len(verts), 3 * len(chans)))
        row = {k: r for r, k in enumerate(verts)}
        for c_i, c in enumerate(chans):
            for k, dv in cs[c].items():
                D[row[k], 3 * c_i:3 * c_i + 3] = dv
        h = np.zeros(len(verts))
        kfree = np.zeros(len(verts), np.int64)
        for r, (mi, v) in enumerate(verts):
            if mi not in skin:
                continue
            idx, w = skin[mi]
            cur_w = w[v].copy()
            # weight already moved by an earlier group is no longer head weight
            hw = int(cur_w[idx[v] == head_j].sum())
            h[r] = hw / 65535.0
            kfree[r] = int((cur_w == 0).sum())
        Wq, Tm, restart = fit_best(D, h, np.maximum(kfree, 0), len(plan[g]))
        E = D - Wq @ Tm
        per = np.linalg.norm(E.reshape(len(verts), len(chans), 3), axis=2)
        rep['groups'][g] = {
            'channels': chans, 'verts': len(verts), 'joints': len(plan[g]),
            'rel_err': round(float(np.linalg.norm(E) / max(np.linalg.norm(D), 1e-12)), 4),
            'max_err_mm': round(float(per.max() * 1000.0), 3),
            'max_disp_mm': round(float(np.linalg.norm(D.reshape(len(verts), len(chans), 3), axis=2).max() * 1000.0), 3),
            'unmovable_verts': int((h <= 0).sum()), 'restart': restart, 'by_group': {}}
        for sg, (sch, sv) in sorted(sub.items()):
            rr = [row[k] for k in sorted(sv)]
            cc = [3 * chans.index(c) + x for c in sch for x in range(3)]
            Eg, Dg = E[np.ix_(rr, cc)], D[np.ix_(rr, cc)]
            rep['groups'][g]['by_group'][sg] = {
                'channels': len(sch), 'verts': len(rr),
                'rel_err': round(float(np.linalg.norm(Eg) / max(np.linalg.norm(Dg), 1e-12)), 4),
                'max_err_mm': round(float(np.linalg.norm(Eg.reshape(len(rr), -1, 3), axis=2).max() * 1000.0), 3),
                'max_disp_mm': round(float(np.linalg.norm(Dg.reshape(len(rr), -1, 3), axis=2).max() * 1000.0), 3)}
        for k, nm in enumerate(plan[g]):
            joint_t[nm] = Tm[k].reshape(len(chans), 3)
            chan_of[nm] = chans
        # write skin
        for r, (mi, v) in enumerate(verts):
            if mi not in skin or not np.any(Wq[r] > 0):
                continue
            idx, w = skin[mi]
            free = [s for s in range(4) if w[v][s] == 0]
            hs = [s for s in range(4) if idx[v][s] == head_j and w[v][s] > 0]
            q = np.floor(Wq[r] * 65535.0 + 0.5).astype(np.int64)
            take = int(q.sum())
            if len(np.nonzero(q)[0]) > len(free):
                raise ValueError(f'{g}: mesh {mi} vertex {v}: {len(np.nonzero(q)[0])} new joints, {len(free)} free '
                                 f'slots (kfree {kfree[r]}, w {w[v].tolist()}, q {q[q != 0].tolist()})')
            for k in np.nonzero(q)[0]:
                s = free.pop(0)
                idx[v][s], w[v][s] = jidx[plan[g][k]], q[k]
            for s in hs:                            # remove 'take' from the head slot(s)
                d_ = min(take, int(w[v][s]))
                w[v][s] -= d_
                take -= d_
            if take:
                raise ValueError(f'{g}: head weight short on mesh {mi} vertex {v}')
            for s in range(4):
                if w[v][s] == 0:
                    idx[v][s] = 0
            touched.setdefault(mi, set()).add(v)
    for mi, vs in touched.items():
        idx, w = skin[mi]
        vs_ = sorted(vs)
        if (w[vs_].sum(1) != skin_read(files[mbf_rel], meshes[mi]['skin'])[1][vs_].sum(1)).any():
            raise ValueError(f'mesh {mi}: weight sums changed')
        skin_write(trmbf, meshes[mi]['skin'], sorted(vs), idx, w)
    orig_mbf = files[mbf_rel]
    files[mbf_rel] = bytes(trmbf)
    files[msh_rel] = extend_boneweights(files[msh_rel], {mi: boneweights(*skin[mi]) for mi in touched},
                                        files[msh_rel])
    files[skl_rel] = new_skl
    orig = {mi: skin_read(orig_mbf, meshes[mi]['skin']) for mi in touched}
    rep['lod'] = lod_transfer(files, new_dir, stem, meshes, skin, touched, orig, head_j, first)
    rep['joints_added'] = len(names_new)
    rep['morph_ids_dropped'] = {d['name']: d['morph_dropped_ids'] for d in meshes if d.get('morph_dropped_ids')}
    rep['rebound_verts'] = {meshes[mi]['name']: len(vs) for mi, vs in touched.items()}
    # clips
    tracr_rel = f'{new_mot}/{stem}_base.tracr'
    tr = TI.load(files[tracr_rel], 'RRoot')
    clips = {c.f.get(0): c for c in tr.f[0].f[0]}
    Rt = R.T
    for slot, (frames, fps, loop, ch) in slot_c.items():
        n = max(frames, 1)
        clip = clips.get(slot)
        if clip is None or 3 not in clip.f:
            raise ValueError(f'{slot}: not a clip of the .tracr')
        rf = clip.f[3]
        an = rf.f[0].f[0]
        if an != f'{stem}_{slot}.tranm':
            raise ValueError(f'{slot}: .tracr names {an}')
        dropped = None
        if 1 in rf.f:
            dropped = rf.f[1].f.get(0)
            del rf.f[1]
        base_raw, neutral = RP.neutral_tranm(rig0, set(eyes or ()), n, fps, loop)
        tracks = []
        for nm in neutral:
            i = rig0.index[nm]
            tracks.append((nm, {'s': (None, rig0.s[i][None]), 'r': (None, rig0.q[i][None]), 't': (None, rig0.t[i][None])}))
        moved = 0
        for nm in names_new:
            tt = np.zeros((n, 3))
            for c_i, c in enumerate(chan_of[nm]):
                if c in ch:
                    tt += ch[c][0][:n, None] * joint_t[nm][c_i][None]
            tt = tt @ Rt.T                       # model-space delta -> head-local
            if np.abs(tt).max() > 1e-7:
                moved += 1
            tracks.append((nm, {'s': (None, np.ones((1, 3))), 'r': (None, np.array([[0.0, 0.0, 0.0, 1.0]])),
                                't': (list(range(n)), tt) if np.ptp(tt, 0).max() > 1e-7 else (None, tt[:1])}))
        files[f'{new_mot}/{an}'] = T.write_tranm(n, fps, loop, tracks)
        cm = f'{new_mot}/{stem}_{slot}.tracm'
        r = rep['slots'][slot]
        r.update({'tranm_tracks': len(tracks), 'moving_joints': moved, 'tracr_slot1_dropped': dropped})
        if cm in files:
            del files[cm]
            r['tracm_removed'] = True
    files[tracr_rel] = TI.dump(tr)
    back = TI.load(files[tracr_rel], 'RRoot')
    named = set()
    for c in back.f[0].f[0]:
        for p in (c.f.get(3).f.values() if 3 in c.f else ()):
            named.add(p.f[0])
    missing = sorted(nm for nm in named if f'{new_mot}/{nm}' not in files)
    if missing:
        raise ValueError(f'.tracr names {len(missing)} clips absent from the pack, first {missing[0]}')
    rep['fit'] = summary(rep)
    return rep


def summary(rep):
    g = rep['groups']
    if not g:
        return None
    return {'rel_err_max': max(x['rel_err'] for x in g.values()),
            'max_err_mm': max(x['max_err_mm'] for x in g.values()),
            'max_disp_mm': max(x['max_disp_mm'] for x in g.values())}


def _head_rot(trskl_raw):
    import za_trinity as zt
    with tempfile.TemporaryDirectory() as td:
        p = Path(td) / 'x.trskl'
        p.write_bytes(trskl_raw)
        sk = zt.Skeleton(str(p))
        return np.asarray(sk.world_matrices()[sk.index['head']], np.float64)[:3, :3]


def lod_transfer(files, new_dir, stem, meshes0, skin0, touched, orig0, head_j, first):
    """LOD1/2: a skinned vertex of a LOD mesh of the same family (first name token, e.g. 'face' for
    face_m1_mesh_shape_lod1 <- face_base_mesh_shape) whose nearest LOD0 vertex of that family lies within
    LOD_TWIN_MM[lod] and was rebound gets that vertex's rz joints: their weights scaled by (own head weight / twin's
    original head weight), at most its free influence slots (largest kept), taken from its own head weight; its other
    influences stay as they are."""
    out = {}
    fam = {}
    for mi, vs in touched.items():
        fam.setdefault(meshes0[mi]['name'].split('_')[0], []).append(mi)
    for lod in (1, 2):
        msh, mbf = f'{new_dir}/{stem}_lod{lod}.trmsh', f'{new_dir}/{stem}_lod{lod}.trmbf'
        if msh not in files or mbf not in files:
            continue
        ms = mesh_info(files[msh], files[mbf])
        buf = bytearray(files[mbf])
        ents, n_lod = {}, 0
        for li, d in enumerate(ms):
            mis = fam.get(d['name'].split('_')[0])
            if not mis or 'skin' not in d or 'pos' not in d:
                continue
            p0 = np.concatenate([meshes0[mi]['pos'] for mi in mis])
            src = [(mi, v) for mi in mis for v in range(len(meshes0[mi]['pos']))]
            idx, w = skin_read(files[mbf], d['skin'])
            rows = []
            for c in range(0, d['nverts'], 256):
                P = d['pos'][c:c + 256]
                dd = np.linalg.norm(P[:, None, :] - p0[None], axis=2)
                j = np.argmin(dd, 1)
                for r_, (jj, dist) in enumerate(zip(j, dd[np.arange(len(j)), j])):
                    mi, v0 = src[jj]
                    if dist * 1000.0 <= LOD_TWIN_MM[lod] and v0 in touched[mi]:
                        v = c + r_
                        if _lod_move(idx[v], w[v], skin0[mi][0][v0], skin0[mi][1][v0], orig0[mi], v0, head_j, first):
                            rows.append(v)
            if rows:
                skin_write(buf, d['skin'], rows, idx, w)
                ents[li] = boneweights(idx, w)
                n_lod += len(rows)
        if ents:
            files[mbf] = bytes(buf)
            files[msh] = extend_boneweights(files[msh], ents)
        out[f'lod{lod}'] = n_lod
    return out


def _lod_move(idx, w, tidx, tw, orig, v0, head_j, first):
    """In place: move part of this vertex's head weight onto the twin's rz joints (see lod_transfer)."""
    h = int(w[idx == head_j].sum())
    h0 = int(orig[1][v0][orig[0][v0] == head_j].sum())
    pairs = sorted(((int(q), int(j)) for j, q in zip(tidx, tw) if q > 0 and j >= first), reverse=True)
    free = [s for s in range(4) if w[s] == 0]
    pairs = pairs[:len(free)]
    if not h or not h0 or not pairs:
        return False
    q = [int(x * h / h0) for x, _ in pairs]
    if sum(q) > h:
        q = [int(x * h / sum(q)) for x in q]
    take = sum(q)
    if not take:
        return False
    for (x, j), qq, s in zip(pairs, q, free):
        if qq:
            idx[s], w[s] = j, qq
    for s in range(4):
        if idx[s] == head_j and w[s] > 0 and take:
            d = min(take, int(w[s]))
            w[s] -= d
            take -= d
    for s in range(4):
        if w[s] == 0:
            idx[s] = 0
    return True
