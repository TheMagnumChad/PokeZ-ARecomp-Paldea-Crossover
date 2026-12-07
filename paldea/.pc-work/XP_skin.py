"""XP: static skinning audit for Nemona (tr4003_00 slot) vs stock Z-A NPCs.  Read-only.
Tests the lead's hypothesis "some vertices get a zero/unwritten skinning matrix" (giant screen-covering planes).
Checks per model (all LODs): 1 blend index -> joint resolves, 2 zero-weight / out-of-range indices, 3 palette size,
4 inverse binds zero/NaN/singular + zero-scale nodes, 5 joints no mounted clip writes (rest transform always exists in trskl),
6 what xn-vis-01 / vy22-v3hair change vs rel-03.
Usage: XP_skin.py            -> D:/Games/Paldea/temp/xp-skin.json + short table
"""
import json, glob, os, math
import numpy as np
import W4_ground_blend as G

PRIV = 'D:/Games/Paldea/pc-agent-20261114/private/'
REL = PRIV + 'w24/chars3g-rel-03/tr0040_friend-tr0040_00/romfs/ik_chara/'
PG = PRIV + 'w24/chars3g-pg-02/tr0040_friend-tr0040_00/romfs/ik_chara/'
MD = 'model_uq/tr4003_00_friendxx/'
OUT = 'D:/Games/Paldea/temp/xp-skin.json'


def mat(j):
    m = j.get('InverseBindPoseMatrix', {})
    return np.array([[m.get(a, {}).get(c, 0.0) for c in 'XYZ'] for a in ('AxisX', 'AxisY', 'AxisZ', 'AxisW')], float)


def mesh_rows(trmsh, trmbf, nj, tag):
    m, b = G.fb_read(trmsh, 'trmsh'), G.fb_read(trmbf, 'trmbf')
    rows = []
    for mesh, buf in zip(m['Meshes'], b['TRMeshBuffers']):
        table = [w['RigIndex'] for w in mesh.get('boneWeight', [])]
        decl = mesh['vertexDeclaration'][0]
        els, stride = decl['vertexElements'], decl['vertexElementSizes'][0]['elementSize']
        bi = next((e for e in els if e['vertexUsage'] == 'BLEND_INDEX'), None)
        bw = next((e for e in els if e['vertexUsage'] == 'BLEND_WEIGHTS'), None)
        r = {'lod': tag, 'mesh': mesh['Name'], 'table': len(table), 'parts': len(mesh.get('meshParts', [])),
             'bad_table': [x for x in table if not 0 <= x < nj]}
        vb = bytes(buf['VertexBuffer'][0]['Bytes'])
        r['vb_len'], r['ib_len'] = len(vb), sum(len(i['Bytes']) for i in buf.get('IndexBuffer', []))
        if bi and bw:
            assert bi['vertexFormat'] == 'W8_X8_Y8_Z8_UNSIGNED' and bw['vertexFormat'].startswith('W16_X16_Y16_Z16'), (bi, bw)
            raw = np.frombuffer(vb, np.uint8).reshape(-1, stride)
            o = bi.get('vertexElementOffset', 0); idx = raw[:, o:o + 4].astype(int)
            o = bw.get('vertexElementOffset', 0); wts = np.ascontiguousarray(raw[:, o:o + 8]).view('<u2').astype(int)
            used = wts > 0
            ui = set(idx[used].tolist())
            r['verts'] = len(raw)
            r['zero_w'] = int((wts.sum(1) == 0).sum())
            r['wsum_min'], r['wsum_max'] = int(wts.sum(1).min()), int(wts.sum(1).max())
            r['max_idx'] = max(ui) if ui else -1
            r['idx_ge_joints'] = int(((idx >= nj) & used).any(1).sum())   # direct-joint interpretation
            r['idx_not_in_table'] = int((~np.isin(idx, table) & used).any(1).sum())   # used index absent from boneWeight list
            r['idx_ge_tablelen'] = int(((idx >= len(table)) & used).any(1).sum())   # palette interpretation
            r['joints_used'] = sorted(ui)
            o = next(e for e in els if e['vertexUsage'] == 'POSITION').get('vertexElementOffset', 0)
            pos = np.ascontiguousarray(raw[:, o:o + 12]).view('<f4')
            r['pos_bad'] = int((~np.isfinite(pos)).any(1).sum() + (np.abs(pos) > 100).any(1).sum())
        rows.append(r)
    return rows


def model(files, clips):
    s = G.fb_read(files['trskl'], 'trskl')
    joints, nodes = s['JointInfos'], s['TransformNodes']; nj = len(joints)
    jname = {n.get('JointInfoIndex', -1): n['Name'] for n in nodes if n.get('JointInfoIndex', -1) >= 0}
    out = {'joints': nj, 'nodes': len(nodes), 'joint_no_node': [i for i in range(nj) if i not in jname][:5]}
    ibp_bad = []
    for i, j in enumerate(joints):
        M = mat(j); A = M[:3]
        if not np.isfinite(M).all() or abs(np.linalg.det(A)) < 1e-6:
            ibp_bad.append(jname.get(i, i))
    out['ibp_bad'] = ibp_bad
    zs = [n['Name'] for n in nodes if any(abs(n['Transform_']['Scale'][c]) < 1e-6 for c in 'XYZ')]
    out['zero_scale_nodes'] = zs
    names = {n['Name'] for n in nodes}
    out['parent_missing'] = [n['Name'] for n in nodes if n.get('ParentNodeName') and n['ParentNodeName'] not in names][:5]
    rows = []
    for tag in ('', '_lod1', '_lod2'):
        if files.get('trmsh' + tag) and files.get('trmbf' + tag):
            rows += mesh_rows(files['trmsh' + tag], files['trmbf' + tag], nj, tag or 'lod0')
    out['meshes'] = rows
    used = set().union(*[set(r.get('joints_used', [])) for r in rows])
    out['unresolved'] = sorted(str(jname.get(i, i)) for i in used if not (0 <= i < nj and i in jname))
    out['noskin_used'] = sorted(jname.get(i, i) for i in used if 0 <= i < nj and not joints[i].get('InfluenceSkinning', False))
    out['used_zero_scale'] = sorted(jname[i] for i in used if i in jname and jname[i] in zs)
    if clips:
        written = set()
        for c in clips:
            try:
                d = G.fb_read(c, 'tranm')
                written |= {t['BoneName'] for t in d['SkeletalAnimation_']['Tracks']}
            except Exception as e:
                out.setdefault('clip_err', []).append(str(e)[:60])
        out['clips'] = len(clips)
        out['used_not_animated'] = sorted(jname[i] for i in used if i in jname and jname[i] not in written)
        out['anim_unknown_bones'] = sorted(written - names)[:5]
    return out


def pack(root, override=None):
    f = {}
    for e in ('trmsh', 'trmbf', 'trskl', 'trmsh_lod1', 'trmbf_lod1', 'trmsh_lod2', 'trmbf_lod2'):
        stem, _, lod = e.partition('_')
        p = root + MD + 'tr4003_00' + ('_' + lod if lod else '') + '.' + stem
        if override and os.path.basename(p) in override: p = override[os.path.basename(p)]
        f[stem + ('_' + lod if lod else '')] = open(p, 'rb').read() if os.path.exists(p) else None
    clips = [open(c, 'rb').read() for c in sorted(glob.glob(root + 'motion_uq/tr4003_00_friendxx/*.tranm'))]
    return {k: v for k, v in f.items() if v}, clips


def layer_files(name):
    return {os.path.basename(p): p for p in glob.glob(PRIV + name + '/romfs/**/*.*', recursive=True)}


def stock():
    from W4_streaming_tree import resolve, ZA
    from probe_world_resources import _Budget
    res = {}
    for folder, stem in (('tr4003_00_friendxx', 'tr4003_00'), ('tr0007_00_friend_f', 'tr0007_00'),
                         ('tr4145_00_syouthfx', 'tr4145_00')):
        names = {'trmsh': f'{stem}.trmsh', 'trmbf': f'{stem}.trmbf', 'trskl': f'{stem}.trskl',
                 'trmsh_lod1': f'{stem}_lod1.trmsh', 'trmbf_lod1': f'{stem}_lod1.trmbf',
                 'trmsh_lod2': f'{stem}_lod2.trmsh', 'trmbf_lod2': f'{stem}_lod2.trmbf'}
        ps = {k: f'ik_chara/model_uq/{folder}/{v}' for k, v in names.items()}
        got = resolve(ZA, list(ps.values()), _Budget(), limit=64 << 20)
        f = {k: bytes(got[p]) for k, p in ps.items() if got.get(p) is not None}
        res['stock ' + folder] = model(f, []) if {'trmsh', 'trmbf', 'trskl'} <= set(f) else 'not found'
    return res


if __name__ == '__main__':
    R = {}
    R['rel-03'] = model(*pack(REL))
    R['pg-02'] = model(*pack(PG))
    for lay in ('xn-vis-01', 'vy22-v3hair', 'vy19-nospring', 'xn-face-03', 'xn-eyes-pg02'):
        ov = layer_files(lay)
        R['rel-03+' + lay] = {'layer_files': sorted(ov)}
        if any(n.endswith(('.trmsh', '.trmbf', '.trskl', '.tranm')) for n in ov):
            f, clips = pack(REL, ov)
            clips = [open(ov.get(os.path.basename(c), c), 'rb').read() for c in sorted(glob.glob(REL + 'motion_uq/tr4003_00_friendxx/*.tranm'))]
            R['rel-03+' + lay].update(model(f, clips))
    try:
        R.update(stock())
    except Exception as e:
        R['stock'] = 'error ' + str(e)[:200]
    json.dump(R, open(OUT, 'w'), indent=1, default=str)
    for k, v in R.items():
        if not isinstance(v, dict) or 'meshes' not in v: print(k, v if not isinstance(v, dict) else v.get('layer_files')); continue
        ms = v['meshes']; l0 = [r for r in ms if r['lod'] == 'lod0']
        s = lambda key: sum(r.get(key, 0) for r in ms)
        print(f"{k}: j{v['joints']} unres {len(v['unresolved'])} zero_w {s('zero_w')} ge_joints {s('idx_ge_joints')} "
              f"not_in_table {s('idx_not_in_table')} ge_tablelen {s('idx_ge_tablelen')} max_table {max(r['table'] for r in ms)} "
              f"max_idx {max(r.get('max_idx', -1) for r in ms)} ibp_bad {len(v['ibp_bad'])} zscale {len(v['zero_scale_nodes'])} "
              f"used_zs {len(v['used_zero_scale'])} noskin_used {len(v['noskin_used'])} pos_bad {s('pos_bad')} "
              f"unanim {len(v.get('used_not_animated', [])) if 'clips' in v else '-'}")
