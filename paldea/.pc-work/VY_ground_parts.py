"""VY round 6: Paldea ground renders as one grass layer -> per-layer-pair meshes like stock Lumiose.

Cause (static): each converted ground sub-mesh (field_graphic/p1/mXXX/a_sch_studio01) is ONE mesh with
~8-25 parts, one GroundVertexBlend3MT row per Violet layer pair. Row 0 is always a 00_xx pair (layer 00 =
grass) and single-layer parts carry vertex weight R = 0 (= layer A). In game every part shows layer 00 grass,
i.e. all parts draw with row 0. Stock Z-A (t1_g21_1) keeps its vertex-blend ground in a separate mesh
named `nomerge_t1_g21_1_vrt_col_shape` with exactly ONE part and its own buffer; the main mesh's parts
(um_..., single-texture materials) are mergeable. So the engine merges parts of non-`nomerge_` meshes.

Variants (trmsh + trmbf only; trmdl/trmtr/textures unchanged):
  nomerge : rename the mesh to nomerge_... (cheapest test of the merge theory).
  parts   : one `nomerge_` mesh + buffer per layer-pair part (stock shape). Vertex ranges are contiguous
            per part in our buffers, so no vertex is duplicated.
Usage: VY_ground_parts.py OUT | --check     (tiles 04_01 + 05_01 = m290-m29f, m330-m33f)
"""
import hashlib
import json
import sys
from copy import deepcopy
from pathlib import Path

import numpy as np

import W4_ground_blend as G
from VY_surface_first import SRC

DIRS = [f'm{b:02x}{k:x}' for b in (0x29, 0x33) for k in range(16)]
REL = 'field_graphic/p1/{d}/a_sch_studio01.{e}'


def load(d):
    return {e: G.fb_read((Path(SRC) / REL.format(d=d, e=e)).read_bytes(), e) for e in ('trmsh', 'trmbf')}


def nomerge(m):
    msh = deepcopy(m['trmsh'])
    assert len(msh['Meshes']) == 1
    msh['Meshes'][0]['Name'] = 'nomerge_' + msh['Meshes'][0]['Name']
    return msh, m['trmbf']


def parts(m):
    msh, buf = m['trmsh'], m['trmbf']
    mesh, = msh['Meshes']
    tb, = buf['TRMeshBuffers']
    idx = np.frombuffer(bytes(tb['IndexBuffer'][0]['Bytes']), '<u2')
    vtx = np.frombuffer(bytes(tb['VertexBuffer'][0]['Bytes']), np.uint8).reshape(-1, G.STRIDE)
    pos = vtx.view('<f4')[:, :3]
    meshes, bufs, prev_hi = [], [], 0
    for n, p in enumerate(mesh['meshParts']):
        off = p.get('indexOffset', 0)
        sl = idx[off:off + p['indexCount']].astype(np.int64)
        lo, hi = int(sl.min()), int(sl.max()) + 1
        assert lo == prev_hi, 'part vertex ranges must be contiguous and ordered'
        prev_hi = hi
        pts = pos[lo:hi].astype(float)
        a, b = pts.min(0), pts.max(0)
        c = (a + b) / 2
        v3 = lambda v: {'X': float(v[0]), 'Y': float(v[1]), 'Z': float(v[2])}
        meshes.append(dict(deepcopy(mesh), Name=f"nomerge_{mesh['Name']}_{n:02d}",
                           boundingBox={'MinBound': v3(a), 'MaxBound': v3(b)},
                           clipSphere={**v3(c), 'Radius': float(np.linalg.norm(pts - c, axis=1).max())},
                           meshParts=[{k: v for k, v in p.items() if k != 'indexOffset'}]))
        bufs.append({'IndexBuffer': [{'Bytes': list((sl - lo).astype('<u2').tobytes())}],
                     'VertexBuffer': [{'Bytes': list(vtx[lo:hi].tobytes())}], 'MorphTargets': []})
    assert prev_hi == len(vtx)
    return dict(msh, Meshes=meshes), dict(buf, TRMeshBuffers=bufs)


def files():
    out = {'nomerge': {}, 'parts': {}}
    for d in DIRS:
        m = load(d)
        for name, f in (('nomerge', nomerge), ('parts', parts)):
            msh, buf = f(m)
            out[name][REL.format(d=d, e='trmsh')] = G.fb_write(msh, 'trmsh')
            out[name][REL.format(d=d, e='trmbf')] = G.fb_write(buf, 'trmbf')
    return out


def check():
    m = load('m338')
    msh, buf = parts(m)
    n = len(m['trmsh']['Meshes'][0]['meshParts'])
    assert len(msh['Meshes']) == len(buf['TRMeshBuffers']) == n
    assert sum(x['meshParts'][0]['indexCount'] for x in msh['Meshes']) == sum(
        p['indexCount'] for p in m['trmsh']['Meshes'][0]['meshParts'])
    back = G.fb_read(G.fb_write(msh, 'trmsh'), 'trmsh')
    assert all(x['Name'].startswith('nomerge_') for x in back['Meshes'])
    print(f'VY6 self-check passed: m338 -> {n} single-part nomerge meshes, index total preserved')


if __name__ == '__main__':
    if sys.argv[1:] in ([], ['--check']):
        check()
    else:
        out, report = Path(sys.argv[1]), {}
        for name, fs in files().items():
            for rel, body in fs.items():
                dst = out / name / 'romfs' / rel
                dst.parent.mkdir(parents=True, exist_ok=True)
                dst.write_bytes(body)
                report.setdefault(name, {})[rel] = {
                    'src_sha256': hashlib.sha256((Path(SRC) / rel).read_bytes()).hexdigest(),
                    'sha256': hashlib.sha256(body).hexdigest(), 'bytes': len(body)}
        (out / 'vy6-overlay.json').write_text(json.dumps({'src': SRC, 'variants': report}, indent=1))
        print({k: len(v) for k, v in report.items()})
