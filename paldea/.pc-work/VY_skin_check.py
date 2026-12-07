"""VY: static skinning check for a character model (mesh bone tables vs skeleton, vertex indices/weights, inverse binds).
Usage: VY_skin_check.py   (rel-03, pg-02, vy22/xn overlays where they touch the model, stock Lida tr0007 + 2 stock NPCs)
For each model: per mesh, bone-table size; RigIndex outside JointInfos; vertices whose blend index >= table size or
whose weights sum to 0; JointInfos with an all-zero inverse bind; joints referenced but InfluenceSkinning false.
"""
import json, sys
import numpy as np
import W4_ground_blend as G


def check(trmsh, trmbf, trskl):
    m, b, s = G.fb_read(trmsh, 'trmsh'), G.fb_read(trmbf, 'trmbf'), G.fb_read(trskl, 'trskl')
    joints = s['JointInfos']; nj = len(joints)
    jname = {n.get('JointInfoIndex', -1): n['Name'] for n in s['TransformNodes'] if n.get('JointInfoIndex', -1) >= 0}
    zero_ibp = [jname.get(i, i) for i, j in enumerate(joints)
                if not any(abs(v) > 1e-9 for row in j.get('InverseBindPoseMatrix', {}).values() for v in row.values())]
    noskin = [jname.get(i, i) for i, j in enumerate(joints) if not j.get('InfluenceSkinning', False)]
    out = {'joints': nj, 'zero_inverse_bind': zero_ibp[:5], 'n_zero_ibp': len(zero_ibp), 'meshes': []}
    for mesh, buf in zip(m['Meshes'], b['TRMeshBuffers']):
        table = [w['RigIndex'] for w in mesh.get('boneWeight', [])]
        els = mesh['vertexDeclaration'][0]['vertexElements']
        stride = mesh['vertexDeclaration'][0]['vertexElementSizes'][0]['elementSize']
        bi = next((e for e in els if e['vertexUsage'] == 'BLEND_INDEX'), None)
        bw = next((e for e in els if e['vertexUsage'] == 'BLEND_WEIGHTS'), None)
        row = {'mesh': mesh['Name'][:28], 'table': len(table), 'bad_rig': [r for r in table if not 0 <= r < nj][:5],
               'noskin_ref': sorted({jname.get(r, r) for r in table if 0 <= r < nj and not joints[r].get('InfluenceSkinning', False)})[:5]}
        if bi and bw:
            raw = np.frombuffer(bytes(buf['VertexBuffer'][0]['Bytes']), np.uint8).reshape(-1, stride)
            idx = raw[:, bi.get('vertexElementOffset', 0):bi.get('vertexElementOffset', 0) + 4].astype(int)
            wts = raw[:, bw.get('vertexElementOffset', 0):bw.get('vertexElementOffset', 0) + 8].view('<u2').astype(int)
            used = wts > 0
            row['verts'] = len(raw)
            row['idx_past_table'] = int(((idx >= len(table)) & used).any(1).sum())
            row['zero_weight_verts'] = int((wts.sum(1) == 0).sum())
        out['meshes'].append(row)
    out['max_table'] = max(r['table'] for r in out['meshes'])
    out['problems'] = sum(bool(r['bad_rig']) + bool(r.get('idx_past_table')) + bool(r.get('zero_weight_verts')) for r in out['meshes'])
    return out


if __name__ == '__main__':
    P = 'D:/Games/Paldea/pc-agent-20261114/private/w24/'
    M = '/tr0040_friend-tr0040_00/romfs/ik_chara/model_uq/tr4003_00_friendxx/tr4003_00.'
    rows = {}
    for pk in ('chars3g-rel-03', 'chars3g-pg-02'):
        rows[pk] = check(*(open(P + pk + M + e, 'rb').read() for e in ('trmsh', 'trmbf', 'trskl')))
    from W4_streaming_tree import resolve, ZA
    from probe_world_resources import _Budget
    for folder, stem in (('tr0007_00_friend_f', 'tr0007_00'), ('tr0020_00_future', 'tr0020_00'), ('tr0050_00_friend_m', 'tr0050_00')):
        ps = [f'ik_chara/model_uq/{folder}/{stem}.{e}' for e in ('trmsh', 'trmbf', 'trskl')]
        got = resolve(ZA, ps, _Budget(), limit=64 << 20)
        if all(got.get(p) is not None for p in ps):
            rows['stock ' + folder] = check(*(bytes(got[p]) for p in ps))
        else:
            rows['stock ' + folder] = 'not found'
    json.dump(rows, open('D:/Games/Paldea/temp/vy-skin-check.json', 'w'), indent=1, default=str)
    for k, v in rows.items():
        if isinstance(v, str): print(k, v); continue
        bad = [r for r in v['meshes'] if r['bad_rig'] or r.get('idx_past_table') or r.get('zero_weight_verts')]
        print(f"{k}: joints {v['joints']} meshes {len(v['meshes'])} max table {v['max_table']} zero-ibp {v['n_zero_ibp']} {v['zero_inverse_bind']} problem meshes {len(bad)} {[(r['mesh'], r['bad_rig'], r.get('idx_past_table'), r.get('zero_weight_verts')) for r in bad][:3]}")
