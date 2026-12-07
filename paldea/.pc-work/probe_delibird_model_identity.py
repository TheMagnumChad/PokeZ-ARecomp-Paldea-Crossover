"""Confirm the fixture species from native personal data and preflight local texture dependencies."""
import json
from pathlib import Path
from delibird_model_fixture import ROOT,FB,P_CATALOG,child_offsets,target_key,payloads

key=target_key()
source=ROOT/'catalogue-controls-02'
index=json.loads((source/'index.json').read_text())['members']
catalogue,=[r for r in index if r['path']==P_CATALOG]
raw=Path(catalogue['private_file']).read_bytes();fb=FB(raw)
rows=[]
for t in child_offsets(fb,fb.u32(0),1):
    k=fb.ind(t+fb.fields(t)[0][0]);f=fb.fields(k)
    pair=(fb.u16(k+f[0][0]) if 0 in f else 0,fb.u16(k+f[1][0]) if 1 in f else 0)
    path=fb.string(t+fb.fields(t)[1][0]) if 1 in fb.fields(t) else ''
    if pair==key or path.startswith('pm0733/'):
        rows.append(dict(key=pair,model=path))
result=dict(fletchling_key=key,catalogue_rows=rows)
print(json.dumps(result),flush=True)
native=ROOT.parent/'mega-delibird-native-04'
texture_rows=json.loads((native/'native-layout.json').read_text())['textures']
result['texture_sources']={p:[r['name'] for r in texture_rows if r['private_file']==p]
                           for p in sorted({r['private_file'] for r in texture_rows})}
from violet_scene_dependencies import fnv
retained={r['key']:r for r in json.loads((native/'reference-index.json').read_text())['za']['members']}
path='ik_pokemon/data/pm0225/pm0225_00_00/pm0225_00_00_00.bntx'
result['canonical_texture_bundle']=retained.get(f'{fnv(path):016x}')
with (ROOT/'model-target-identity.json').open('x') as stream:json.dump(result,stream,indent=2)
print(json.dumps(dict(texture_source_count=len(result['texture_sources']),
                     canonical_texture_bundle=result['canonical_texture_bundle'])),flush=True)
