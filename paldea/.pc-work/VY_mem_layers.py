"""VY: data-only memory cuts (unmounted).

  vy55-tex-dedupe  Textures with identical pixel data (format, size, mips, payload) under different files: every
                   material binding to a non-canonical copy is repointed to one canonical file (the canonical keeps its
                   own internal name). Scope: terrain_model materials + the 100 LOD tiles' materials (store; effective
                   bytes vy53 > vy50 > vy42 > store, so it supersedes those for files it touches).
  vy56-ground-c8   vy54-ground-tile meshes: vertex COLOR f32x4 (16 B, only R used = the layer blend) -> R8G8B8A8_UNORM
                   (4 B); stride 52 -> 40 (-23 % of ground vertex memory, GPU buffer pool). Same attribute, same order.
Usage: VY_mem_layers.py counts | build OUT_PARENT
"""
import hashlib, json, posixpath, sys
from collections import defaultdict
from pathlib import Path

import numpy as np

import W4_ground_blend as G
from VY_budget_layers import write

P = Path('D:/Games/Paldea/pc-agent-20261114/private')
S = Path('D:/Games/Paldea/shared-build/store/violet-station-assets@9e28c73ca8/romfs')
ROOTS = [P / 'vy53-placeholder/romfs', P / 'vy50-shadow-proxy/romfs', P / 'vy42-ground-refs/romfs', S]
READS = P / 'unified-za-qa/vhn-90r/romfs-reads.log'


def eff(rel):
    for r in ROOTS:
        if (r / rel).exists():
            return r / rel
    return None


def dedupe():
    import W12_env
    W12_env.toolkit()
    import za_formats as zf
    mtrs = set()
    for r in ROOTS:
        mtrs |= {p.relative_to(r).as_posix() for p in (r / 'field_graphic/terrain_model').glob('*/*.trmtr')}
        mtrs |= {p.relative_to(r).as_posix() for p in (r / 'field_graphic/p1').glob('p1_wrld_lod_tile_*/*.trmtr')}
    key_of, groups = {}, defaultdict(list)
    def key(trel):
        if trel not in key_of:
            p = eff(trel); k = None
            if p is not None:
                t = zf.Bntx(p.read_bytes()).textures[0]
                d = t.to_dds()
                k = hashlib.sha256(d).hexdigest()
                groups[k].append((trel, p.stat().st_size))
            key_of[trel] = k
        return key_of[trel]
    tables = {}
    for rel in sorted(mtrs):
        t = G.fb_read(eff(rel).read_bytes(), 'trmtr'); tables[rel] = t
        base = posixpath.dirname(rel)
        for m in t['Materials']:
            for x in m['Textures']:
                key(posixpath.normpath(posixpath.join(base, x['File'])))
    canon = {k: sorted(v)[0][0] for k, v in groups.items()}
    out, rebound = {}, 0
    for rel, t in tables.items():
        base = posixpath.dirname(rel); ch = False
        for m in t['Materials']:
            for x in m['Textures']:
                trel = posixpath.normpath(posixpath.join(base, x['File']))
                k = key_of.get(trel)
                if k and canon[k] != trel:
                    x['File'] = posixpath.relpath(canon[k], base); ch = True; rebound += 1
        if ch:
            out[rel] = G.fb_write(t, 'trmtr')
    dup_mb = sum(s for k, v in groups.items() for (trel, s) in v if trel != canon[k]) / 2 ** 20
    read = {l.split()[0] for l in READS.read_text(errors='ignore').splitlines() if l.split()}
    court_mb = sum(s for k, v in groups.items() for (trel, s) in v if trel != canon[k] and trel in read) / 2 ** 20
    return out, {'material_files': len(mtrs), 'files_changed': len(out), 'bindings_rebound': rebound,
                 'textures': len(key_of), 'dup_groups': sum(1 for v in groups.values() if len(v) > 1),
                 'dup_MB_all': round(dup_mb, 1), 'dup_MB_read_in_90r': round(court_mb, 1)}


def ground_c8():
    src = P / 'vy54-ground-tile/romfs'
    out, before, after = {}, 0, 0
    for msh in src.glob('field_graphic/p1/m*/a_sch_studio01.trmsh'):
        m = G.fb_read(msh.read_bytes(), 'trmsh')
        if not m['Meshes']:
            continue
        bf = G.fb_read(msh.with_suffix('.trmbf').read_bytes(), 'trmbf')
        for me, buf in zip(m['Meshes'], bf['TRMeshBuffers']):
            d = me['vertexDeclaration'][0]
            els = d['vertexElements']
            col = [e for e in els if e['vertexUsage'] == 'COLOR']
            assert d['vertexElementSizes'][0]['elementSize'] == 52 and col and col[0]['vertexFormat'] == 'W32_X32_Y32_Z32_FLOAT'   # memory[0] = the blend R (as written by W4_ground_blend)
            off = col[0]['vertexElementOffset']; assert off == 36
            v = np.frombuffer(bytes(buf['VertexBuffer'][0]['Bytes']), np.uint8).reshape(-1, 52)
            c = v[:, 36:52].copy().view('<f4').reshape(-1, 4)
            c8 = np.clip(np.round(c * 255), 0, 255).astype(np.uint8)
            nv = np.concatenate([v[:, :36], c8], 1)
            before += v.nbytes; after += nv.nbytes
            col[0]['vertexFormat'] = 'R8_G8_B8_A8_UNSIGNED_NORMALIZED'
            d['vertexElementSizes'][0]['elementSize'] = 40
            buf['VertexBuffer'][0]['Bytes'] = list(nv.tobytes())
        rel = msh.relative_to(src).as_posix()
        out[rel] = G.fb_write(m, 'trmsh'); out[rel[:-5] + 'trmbf'] = G.fb_write(bf, 'trmbf')
    return out, {'vertex_MB_before': round(before / 2 ** 20, 1), 'after': round(after / 2 ** 20, 1)}


if __name__ == '__main__':
    dd, drep = dedupe()
    print('vy55 dedupe', drep)
    gc, grep = ground_c8()
    print('vy56 ground colour u8 (all tiles)', grep)
    if sys.argv[1:2] != ['build']:
        sys.exit()
    out = Path(sys.argv[2])
    for name, f in (('vy55-tex-dedupe', dd), ('vy56-ground-c8', gc)):
        r = write(out / name, f); print(name, len(r), 'files', sum(x['bytes'] for x in r.values()) // 2 ** 20, 'MB')
