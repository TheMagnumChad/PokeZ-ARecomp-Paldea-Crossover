"""XN: census of SV body/outfit material features across W24 packs and what the Z-A conversion keeps (read-only).
    XN_body_census.py [set]   -> D:/Games/Paldea/temp/xn/body-census.json + summary lines"""
import collections, json, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import W24_convert as V  # noqa: E402

W24 = Path('D:/Games/Paldea/pc-agent-20261114/private/w24')


def features(m):
    sw = {v['Name']: v['Value'] for v in m['Shader'][0].get('Values', [])}
    fl = {f['Name']: float(f.get('Value') or 0) for f in m.get('FloatParams', [])}
    vec = {v['Name']: [float(v['Value'].get(c, 0)) for c in 'XYZ'] for v in m.get('Vec4fParams', []) if 'Value' in v}
    tex = {t['Name'] for t in m.get('Textures', [])}
    sh = m['Shader'][0]['Name']
    out = []
    if sw.get('EnableMetallicMap') == 'True' or 'MetallicMap' in tex:
        out.append('metallic map')
    elif any(v > 0.05 for k, v in fl.items() if k.startswith('Metallic')):
        out.append('metallic constant')
    if sw.get('EnableRoughnessMap') == 'True' or 'RoughnessMap' in tex:
        out.append('roughness map')
    if sw.get('EnableEmissionColorMap') == 'True' or 'EmissionColorMap' in tex:
        out.append('emission map')
    elif fl.get('EmissionIntensity', 0) > 0 and any(fl.get(f'EmissionIntensityLayer{k}', 0) > 0 and any(vec.get(f'EmissionColorLayer{k}', [0, 0, 0]))
                                                    for k in range(1, 5)) and m['Name'] not in ('eye',):
        out.append('emission layers')
    if int(float(sw.get('NumDetailLayer', '0') or 0)) > 0 or any(t.startswith(('NormalMap1', 'DetailMaskMap')) for t in tex):
        out.append('detail normal (fabric tiling)')
    if sw.get('EnableVertexBaseColor') == 'True':
        out.append('vertex colour')
    if sh == 'Hair':
        out.append('hair shader')
    if sh == 'Transparent':
        out.append('transparent')
    if sw.get('EnableAlphaTest') == 'True':
        out.append('alpha test')
    if sh == 'SSS' and m['Name'] not in ('face', 'face_skin'):
        out.append('limb/body skin (SSS)')
    if sh not in ('Standard', 'SSS', 'Hair', 'Transparent'):
        out.append(f'other shader {sh}')
    return out


def main(set_name='chars3g-rel-03'):
    _, pm = V.toolkit()
    cnt, packs, ex = collections.Counter(), collections.defaultdict(set), collections.defaultdict(list)
    for man in sorted((W24 / set_name).glob('*/pack-manifest.json')):
        d = json.loads(man.read_text(encoding='utf-8'))
        if d.get('base') or not d.get('v3_material_calls'):
            continue
        seen = {}
        for sv in sorted({c[0] for c in d['v3_material_calls']}):        # every SV part file (composed packs list several)
            p = V.sv_path(sv)
            if p.is_file():
                for m in V.fb_json(p, pm.TRMTR)['Materials']:
                    seen.setdefault(m['Name'], m)                       # one entry per material name (colour sets repeat)
        cnt['_packs_read'] += bool(seen)
        for m in seen.values():
            for f in features(m):
                cnt[f] += 1
                packs[f].add(d.get('name') or d['key'])
                if len(ex[f]) < 6:
                    ex[f].append(f"{d.get('name') or d['key']}:{m['Name']}")
    rep = {f: {'materials': cnt[f], 'packs': len(packs[f]), 'examples': ex[f]} for f in cnt}
    Path('D:/Games/Paldea/temp/xn/body-census.json').write_text(json.dumps(rep, indent=1), encoding='utf-8')
    for f, r in sorted(rep.items(), key=lambda kv: -kv[1]['packs']):
        print(f"{r['packs']:4d} packs {r['materials']:5d} mats  {f:32s} {r['examples'][:3]}")


if __name__ == '__main__':
    main(*sys.argv[1:2])
