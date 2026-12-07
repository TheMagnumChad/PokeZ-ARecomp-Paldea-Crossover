"""WK3 three isolated 881 deltas over the sealed VJ revision."""
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import json
import shutil

import VK_build as vk

VJ = vk.MODS / 'w18-vj-881-01' / vk.REL
TANK = vk.MODS / 'w18-vk-881-04b' / vk.REL
STEM = vk.STEM
BODY = 'body_a_00'
SHAPE = STEM + '_body_mesh_shape'
KINDS = ('glass', 'inner', 'scroll')


def build(kind):
    zm = vk.toolkit()
    root = vk.MODS / ('w18-wk3-' + kind)
    if root.exists():
        raise FileExistsError(root)
    dst = root / vk.REL

    def load(path):
        return json.loads(zm.to_json(str(path)))

    def write(name, doc, template):
        target = dst / name
        zm.from_json(json.dumps(doc), zm.schema_for(str(template)), str(target))
        assert load(target) == doc, name

    def mat(path, name):
        return next(m for m in load(path)['Materials'] if m['Name'] == name)

    def texture(binding, source):
        dest = STEM + '_wk_' + source.name.removeprefix(source.parent.name + '_')
        if not (dst / dest).exists():
            shutil.copyfile(source, dst / dest)
        binding['File'] = dest

    dst.mkdir(parents=True)
    if kind in ('glass', 'inner'):
        for ext in ('.trmtr', '_rare.trmtr'):
            source = vk.SRC / (STEM + ext)
            doc = load(source)
            body = next(m for m in doc['Materials'] if m['Name'] == BODY)
            if kind == 'glass':
                dew = mat(vk.DEW / (vk.DEW.name + '.trmtr'), 'body_a_02')
                glass = deepcopy(dew)
                glass['Name'] = BODY
                for slot in glass['Textures']:
                    texture(slot, vk.DEW / slot['File'])
                assert {k: v for k,v in glass.items() if k not in ('Name','Textures')} == {
                    k: v for k,v in dew.items() if k not in ('Name','Textures')}
                assert [s['Name'] for s in dew['Textures']] == [s['Name'] for s in glass['Textures']]
                doc['Materials'][doc['Materials'].index(body)] = glass
            else:
                assert body['AlphaType'] not in ('Blend', 'Transparent')
                for name, suffix in ((vk.MAT_WATER, 'water_rare_alb' if 'rare' in ext else 'water_alb'),
                                     (vk.MAT_BUB, 'bubbles_alb')):
                    opaque = deepcopy(body)
                    opaque['Name'] = name
                    texture(next(t for t in opaque['Textures'] if t['Name']=='BaseColorMap'),
                            TANK / (STEM + '_' + suffix + '.bntx'))
                    assert {k: v for k,v in opaque.items() if k not in ('Name','Textures')} == {
                        k: v for k,v in body.items() if k not in ('Name','Textures')}
                    doc['Materials'].append(opaque)
            write(source.name, doc, source)

    if kind == 'inner':
        meshname, bufname = STEM + '.trmsh', STEM + '.trmbf'
        msh, tank_msh = load(VJ / meshname), load(TANK / meshname)
        mbf, tank_mbf = load(VJ / bufname), load(TANK / bufname)
        mesh, tank_mesh = msh['Meshes'][0], tank_msh['Meshes'][0]
        buf, tank_buf = mbf['TRMeshBuffers'][0], tank_mbf['TRMeshBuffers'][0]
        assert mesh['vertexDeclaration'] == tank_mesh['vertexDeclaration']
        assert mesh.get('IndexType') == tank_mesh.get('IndexType')
        assert len(mesh['meshParts']) == 1 and mesh['meshParts'][0]['MaterialName'] == BODY
        vertex = buf['VertexBuffer'][0]['Bytes']
        vertex.extend(tank_buf['VertexBuffer'][0]['Bytes'][len(vertex):])
        index = buf['IndexBuffer'][0]['Bytes']
        index_width = 4 if mesh.get('IndexType') == 'INT' else 2
        outer = mesh['meshParts'][0]['indexCount']
        assert len(index) == index_width * outer
        tank_parts = tank_mesh['meshParts']
        assert sum(x['indexCount'] for x in tank_parts[:2]) == outer
        assert [x['MaterialName'] for x in tank_parts[2:]] == [vk.MAT_WATER,vk.MAT_BUB]
        mesh['meshParts'].extend(tank_parts[2:])
        index.extend(tank_buf['IndexBuffer'][0]['Bytes'][len(index):])
        for part in mesh['meshParts'][1:]:
            start = index_width * part['indexOffset']
            end = start + index_width * part['indexCount']
            assert end <= len(index) and part['indexOffset'] >= outer
        write(meshname, msh, VJ / meshname)
        write(bufname, mbf, VJ / bufname)

    if kind == 'scroll':
        stock = next(vk.DEW.glob('*10000_defaultwait01_loop.tracm'))
        tracks = load(stock)['Tracks']
        stock_uv = next(t['MaterialAnimation'] for t in tracks
                        if t.get('TrackPath', '').endswith('_eye_a_mesh_shape'))
        for ext in ('.trmtr','_rare.trmtr'):
            body = mat(vk.SRC / (STEM + ext), BODY)
            assert 'UVScaleOffset' in {v['Name'] for v in body['Vec4fParams']}
        for source in sorted(vk.SRC.glob(STEM + '_*.tracm')):
            doc = load(source)
            bound = [t for t in doc['Tracks'] if t.get('TrackPath') == SHAPE]
            if not bound:
                continue
            assert len(bound) == 1
            target = bound[0]
            animation = target.setdefault('MaterialAnimation', deepcopy(stock_uv))
            if 'MaterialAnimation' not in load(source)['Tracks'][doc['Tracks'].index(target)]:
                animation['MaterialTrack'] = []
            assert all(t['Name'] != BODY for t in animation['MaterialTrack'])
            track = deepcopy(stock_uv['MaterialTrack'][0])
            track['Name'] = BODY
            end = float(max(doc.get('Info', {}).get('FrameCount', 2) - 1, 1))
            channels = track['AnimValues'][0]['List']
            assert track['AnimValues'][0]['Name'] == 'UVScaleOffset'
            for axis, values in channels.items():
                keys = values['Values']
                assert len(keys) == 2
                keys[-1]['Time'] = end
                if axis == 'W':
                    keys[-1]['Value'] = 1.0
            animation['MaterialTrack'].append(track)
            write(source.name, doc, source)
        assert any(dst.glob('*.tracm'))

    # The variant selector remains the source .trmmt and keeps the same shape
    # names and material table filenames. Only body ranges/entries change.
    assert SHAPE.encode() in (vk.SRC / (STEM + '.trmmt')).read_bytes()
    assert (STEM + '_rare.trmtr').encode() in (vk.SRC / (STEM + '.trmmt')).read_bytes()
    (root / 'mod.json').write_text(json.dumps({'name': root.name, 'version': '0.1'}))
    rows = [{'relative_file': p.relative_to(root).as_posix(),'size': p.stat().st_size,
             'sha256': sha256(p.read_bytes()).hexdigest()}
            for p in sorted(root.rglob('*')) if p.is_file()]
    baseline = vk.MODS / 'w18-vj-881-01' / 'overlay-manifest.json'
    receipt = {'mod':root.name,'files':rows}
    baseline_receipt = json.loads(baseline.read_bytes())
    if 'sv_identity' in baseline_receipt:
        receipt['sv_identity'] = baseline_receipt['sv_identity']
    (root/'overlay-manifest.json').write_text(json.dumps(receipt,indent=1))
    print(root.name,len(rows))


if __name__ == '__main__':
    import sys
    build(sys.argv[1])
