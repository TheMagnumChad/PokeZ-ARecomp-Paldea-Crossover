"""VY: vy56-ground-h16 = the vy56 fix candidate (green triangles if vy56 is the cause). Same as vy56-ground-c8 (vy54
ground meshes, colour shrunk), but the colour becomes W16_X16_Y16_Z16_FLOAT (half floats in the ORIGINAL W-X-Y-Z
component order, stride 52 -> 44, -15 %) instead of R8_G8_B8_A8_UNORM (stride 40).
Why: static checks of 9 Cabo Poco tiles show vy56's 8-bit rounding is tiny (max error 0.002, nothing outside 0..1),
but the float element is declared W32_X32_Y32_Z32 with the blend in memory slot 0, while R8_G8_B8_A8 names slot 0 R:
if the engine maps components by name the blend moves channel. Half floats keep the declared order and are within
0.0005 of every value. Usage: VY_ground_h16.py OUT_DIR
"""
import hashlib, json, sys
from pathlib import Path

import numpy as np

import W4_ground_blend as G

SRC = Path('D:/Games/Paldea/pc-agent-20261114/private/vy54-ground-tile/romfs')


def main(out):
    out = Path(out); assert not out.exists(), out
    rows, before, after = {}, 0, 0
    for msh in sorted(SRC.glob('field_graphic/p1/m*/a_sch_studio01.trmsh')):
        m = G.fb_read(msh.read_bytes(), 'trmsh')
        if not m['Meshes']:
            continue
        bf = G.fb_read(msh.with_suffix('.trmbf').read_bytes(), 'trmbf')
        for me, buf in zip(m['Meshes'], bf['TRMeshBuffers']):
            d = me['vertexDeclaration'][0]; col = [e for e in d['vertexElements'] if e['vertexUsage'] == 'COLOR']
            assert d['vertexElementSizes'][0]['elementSize'] == 52 and col[0]['vertexFormat'] == 'W32_X32_Y32_Z32_FLOAT' and col[0]['vertexElementOffset'] == 36
            v = np.frombuffer(bytes(buf['VertexBuffer'][0]['Bytes']), np.uint8).reshape(-1, 52)
            h = v[:, 36:52].copy().view('<f4').reshape(-1, 4).astype('<f2').view(np.uint8).reshape(-1, 8)
            nv = np.concatenate([v[:, :36], h], 1); before += v.nbytes; after += nv.nbytes
            col[0]['vertexFormat'] = 'W16_X16_Y16_Z16_FLOAT'; d['vertexElementSizes'][0]['elementSize'] = 44
            buf['VertexBuffer'][0]['Bytes'] = list(nv.tobytes())
        rel = msh.relative_to(SRC).as_posix()
        for r, b in ((rel, G.fb_write(m, 'trmsh')), (rel[:-5] + 'trmbf', G.fb_write(bf, 'trmbf'))):
            p = out / 'romfs' / r; p.parent.mkdir(parents=True, exist_ok=True); p.write_bytes(b)
            rows[r] = {'sha256': hashlib.sha256(b).hexdigest(), 'bytes': len(b)}
    rep = {'vertex_MB_before': round(before / 2 ** 20, 1), 'after': round(after / 2 ** 20, 1), 'files': len(rows)}
    (out / f'{out.name}.json').write_text(json.dumps({'src': 'VY_ground_h16.py (vy54 ground colour -> half float WXYZ)', 'report': rep, 'files': rows}, indent=1))
    print(rep)


if __name__ == '__main__':
    main(sys.argv[1])
