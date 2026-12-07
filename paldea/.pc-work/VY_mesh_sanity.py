"""VY: per-mesh geometry sanity for terrain_model folders (indices past the vertex buffer, NaN/inf/huge positions,
degenerate stride vs declaration). Usage: VY_mesh_sanity.py FOLDER_NAME ...  (folders under the shared store)."""
import glob, os, sys
import numpy as np
import W4_ground_blend as G

T = 'D:/Games/Paldea/shared-build/store/violet-station-assets@9e28c73ca8/romfs/field_graphic/terrain_model/'
SIZES = {'X32_Y32_Z32_FLOAT': 12, 'W16_X16_Y16_Z16_FLOAT': 8, 'X32_Y32_FLOAT': 8, 'R8_G8_B8_A8_UNSIGNED_NORMALIZED': 4,
         'W8_X8_Y8_Z8_UNSIGNED': 4, 'W16_X16_Y16_Z16_UNSIGNED_NORMALIZED': 8, 'X32_Y32_Z32_W32_FLOAT': 16}


def check(trmsh):
    ms = G.fb_read(open(trmsh, 'rb').read(), 'trmsh')
    bf = G.fb_read(open(os.path.join(os.path.dirname(trmsh), ms['bufferFilePath']), 'rb').read(), 'trmbf')
    out = []
    for m, b in zip(ms['Meshes'], bf['TRMeshBuffers']):
        decl = m['vertexDeclaration'][0]
        st = decl['vertexElementSizes'][0]['elementSize']
        need = max(e.get('vertexElementOffset', 0) + SIZES.get(e['vertexFormat'], 0) for e in decl['vertexElements'])
        vb = bytes(b['VertexBuffer'][0]['Bytes']); n = len(vb) // st
        pos = np.frombuffer(vb, np.uint8).reshape(-1, st)[:, :12].copy().view('<f4')
        it = '<u4' if m.get('IndexType') == 'INT' else '<u2'
        idx = np.frombuffer(bytes(b['IndexBuffer'][0]['Bytes']), it)
        parts_end = max(p.get('indexOffset', 0) + p['indexCount'] for p in m['meshParts'])
        bad = []
        if len(vb) % st: bad.append(f'vb {len(vb)} not a multiple of stride {st}')
        if need > st: bad.append(f'declaration needs {need} > stride {st}')
        if idx.size and idx.max() >= n: bad.append(f'index {int(idx.max())} >= verts {n}')
        if parts_end > idx.size: bad.append(f'parts use {parts_end} > {idx.size} indices')
        if not np.isfinite(pos).all(): bad.append('NaN/inf positions')
        elif n and np.abs(pos).max() > 1e4: bad.append(f'|pos| {np.abs(pos).max():.3g}')
        out.append((os.path.basename(trmsh), m['Name'][:30], n, st, bad))
    return out


if __name__ == '__main__':
    for folder in sys.argv[1:]:
        for f in sorted(glob.glob(T + folder + '/*.trmsh')):
            for row in check(f):
                if row[4]: print('BAD ', row)
        print(folder, 'checked', len(glob.glob(T + folder + '/*.trmsh')), 'mesh files')
