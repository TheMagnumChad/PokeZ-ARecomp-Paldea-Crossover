"""W10D: posed clearance check for layered Z-A garment parts (tie, pin, crest patch) - Blender-side, static.

The Blender previews show garments in the bind (A) pose. In game the Outfit preview and the field idle hold
the arms down, which moves every chest vertex weighted to shoulders / arm roll joints. A transplanted part
whose skin weights differ from the shirt under it then sinks into the shirt (W10C: only the tie tip showed).

This module skins meshes with the Z-A base rig (p0_base.trskl inverse bind matrices; garment cloth joints
from the garment .trskl stay at rest, i.e. relative to their spine parent) in a few arms-down poses and
reports the signed clearance of an overlay part against the surface under it.

Usage (inside Blender):  W10D_pose.clearance(za_root, garment_stem, lod, overlay_part_material, under_mesh_names)
"""
import json
from pathlib import Path

import numpy as np

SCHEMAS = Path(r'D:\Games\Paldea\pc-agent-20261114\private\w12\schemas\tree\trinity')
BASE_SKEL = 'ik_chara/model_pc_base/model/p0_base.trskl'
POSES = {'bind': 0.0, 'arms_down_45': 45.0, 'arms_down_70': 70.0}     # extra lowering of both upper arms


def _zm():
    import W10C_tex as T
    return T.zm


def fb(path):
    return json.loads(_zm().to_json(str(path), str(SCHEMAS / (Path(path).suffix[1:] + '.fbs'))))


def rest_world(za_root):
    """JointInfoIndex -> (rest world 4x4 row-vector matrix, inverse bind, node name, children indices)."""
    sk = fb(Path(za_root) / BASE_SKEL)
    ibp = []
    for ji in sk['JointInfos']:
        m = ji['InverseBindPoseMatrix']
        a = np.eye(4)
        for r, k in enumerate(('AxisX', 'AxisY', 'AxisZ', 'AxisW')):
            v = m.get(k, {})
            a[r, :3] = [v.get('X', 0.0), v.get('Y', 0.0), v.get('Z', 0.0)]
        ibp.append(a)
    nodes = sk['TransformNodes']
    by_name = {n['Name']: n for n in nodes}
    joint_of = {n['Name']: n['JointInfoIndex'] for n in nodes if n.get('JointInfoIndex') is not None}
    parent = {n['Name']: n.get('ParentNodeName') for n in nodes}
    return ibp, joint_of, parent, by_name


def descendants(parent, root):
    out = {root}
    changed = True
    while changed:
        changed = False
        for n, p in parent.items():
            if p in out and n not in out:
                out.add(n)
                changed = True
    return out


def pose_mats(za_root, angle_deg):
    """Per JointInfoIndex skinning matrix (row vectors): rotate each arm_01 chain down about the forward axis."""
    ibp, joint_of, parent, _ = rest_world(za_root)
    mats = [np.eye(4) for _ in ibp]
    if not angle_deg:
        return mats
    for side, sign in (('left', -1.0), ('right', 1.0)):
        pivot_j = joint_of[f'{side}_arm_01']
        pivot = np.linalg.inv(ibp[pivot_j])[3, :3]
        t = np.radians(angle_deg) * sign
        c, s = np.cos(t), np.sin(t)
        R = np.eye(4)
        R[:2, :2] = [[c, s], [-s, c]]          # row-vector rotation about +Z (forward)
        T1, T2 = np.eye(4), np.eye(4)
        T1[3, :3], T2[3, :3] = -pivot, pivot
        M = T1 @ R @ T2
        for name in descendants(parent, f'{side}_arm_01'):
            if name in joint_of:
                mats[joint_of[name]] = M
        # roll joints and shoulders move half way (they share the deltoid)
        for name in (f'{side}_arm_01_roll',):
            if name in joint_of:
                th = t * 0.5
                R2 = np.eye(4)
                R2[:2, :2] = [[np.cos(th), np.sin(th)], [-np.sin(th), np.cos(th)]]
                mats[joint_of[name]] = T1 @ R2 @ T2
    return mats


def read_mesh(za_root, stem, lod, mesh_name):
    """(positions, rig indices Nx4, weights Nx4, triangles, parts[(material, first_tri, tri_count)])."""
    sm = fb(Path(za_root) / (stem + lod + '.trmsh'))
    sb = fb(Path(za_root) / (stem + lod + '.trmbf'))
    i = [k for k, m in enumerate(sm['Meshes']) if m['Name'] == mesh_name + lod][0]
    m = sm['Meshes'][i]
    stride = m['vertexDeclaration'][0]['vertexElementSizes'][0]['elementSize']
    vb = np.frombuffer(bytes(sb['TRMeshBuffers'][i]['VertexBuffer'][0]['Bytes']), np.uint8).reshape(-1, stride)
    pos = vb[:, 0:12].copy().view('<f4').reshape(-1, 3).astype(np.float64)
    bi = vb[:, 36:40].astype(np.int64)
    bw = vb[:, 40:48].copy().view('<u2').reshape(-1, 4).astype(np.float64) / 65535.0
    rig = bi                    # BLEND_INDEX holds global rig (JointInfo) indices; boneWeight lists the used ones
    tri = np.frombuffer(bytes(sb['TRMeshBuffers'][i]['IndexBuffer'][0]['Bytes']), '<u2').reshape(-1, 3).astype(np.int64)
    parts = [(p.get('MaterialName'), p.get('indexOffset', 0) // 3, p['indexCount'] // 3) for p in m['meshParts']]
    return pos, rig, bw, tri, parts


def skin(pos, rig, bw, ibp, mats):
    """Linear blend skinning; rig indices >= len(ibp) are garment cloth joints -> rest (identity)."""
    out = np.zeros_like(pos)
    hp = np.concatenate([pos, np.ones((len(pos), 1))], 1)
    for k in range(4):
        w = bw[:, k]
        for j in np.unique(rig[:, k]):
            sel = (rig[:, k] == j) & (w > 0)
            if not sel.any():
                continue
            M = mats[j] if j < len(mats) else np.eye(4)
            out[sel] += (hp[sel] @ M)[:, :3] * w[sel, None]
    s = bw.sum(1)
    return out / np.maximum(s, 1e-6)[:, None]


def signed_clearance(over_pos, under_pos, under_tri, reach=0.03):
    """Signed distance of each overlay vertex along the under-surface normal (positive = in front)."""
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    tree = BVHTree.FromPolygons([Vector(v) for v in under_pos], under_tri.tolist(), all_triangles=True)
    d = np.full(len(over_pos), np.nan)
    for i, v in enumerate(over_pos):
        loc, nrm, _, dist = tree.find_nearest(Vector(v), reach)
        if loc is not None:
            d[i] = (Vector(v) - loc).dot(nrm)
    return d
