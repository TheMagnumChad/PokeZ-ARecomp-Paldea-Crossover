"""Inspect the retained native buffer envelope before writing its replacement."""
import json
from pathlib import Path
import sys

sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from add_delibird_form_data import FB
from build_delibird_native_assets import child_offsets
from inspect_delibird_form_tables import describe
from violet_scene_dependencies import _Reader,_Budget

root=Path(r'D:\Games\Paldea\pc-agent-20261114\private')
native=root/'mega-delibird-native-04'
index=json.loads((native/'reference-index.json').read_text())['za']['members']
entry=next(r for r in index if r.get('logical_path','') and r['logical_path'].endswith('.trmbf'))
raw=Path(entry['private_file']).read_bytes();fb=FB(raw);r=_Reader(memoryview(raw),_Budget())
table=fb.u32(0);meshes=child_offsets(fb,table,1)
result={'root':describe(r.root),'mesh':describe(r.table(meshes[0])),
        'wrapper':describe(r.table(child_offsets(fb,meshes[0],0)[0]))}
out=root/'mega-delibird-integration-01/buffer-envelope.json'
with out.open('x') as stream:json.dump(result,stream,indent=2)
print(json.dumps(result),flush=True)
