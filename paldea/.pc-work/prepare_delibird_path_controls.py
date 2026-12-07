"""Preflight original-file and original-path controls and resolve shared names in the retained pack."""
import json
from pathlib import Path

from delibird_model_fixture import ROOT,payloads
from violet_scene_dependencies import fnv

native=ROOT.parent/'mega-delibird-native-04'
rows=json.loads((native/'reference-index.json').read_text())['za']['members']
by_key={r['key']:r for r in rows}
stem='pm0225_00_00'
folders=('',f'pm0225/{stem}/',f'{stem}/','ik_pokemon/data/',f'ik_pokemon/data/pm0225/{stem}/')
matches=[]
for folder in folders:
    for suffix in ('.tracn','_00000.trskl','_20000.trskl'):
        path=folder+stem+suffix;key=f'{fnv(path):016x}'
        if key in by_key:matches.append(dict(path=path,member=by_key[key]))
controls={mode:dict(files=len(files),bytes=sum(map(len,files.values())))
          for mode in ('vanilla-new','inplace') for files in (payloads(mode),)}
out=ROOT/'path-controls-preflight.json'
with out.open('x') as stream:json.dump(dict(controls=controls,retained_shared_path_matches=matches),stream,indent=2)
print(json.dumps(dict(controls=controls,shared_matches=[r['path'] for r in matches])),flush=True)
