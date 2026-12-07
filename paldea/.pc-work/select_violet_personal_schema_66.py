"""Select only the installed Violet personal-data schema through the existing bounded archive reader."""
import argparse,hashlib,json,sys
from pathlib import Path
sys.dont_write_bytecode=True
P=Path(r'D:\Games\Paldea\pc-agent-20261114')
parser=argparse.ArgumentParser()
parser.add_argument('--needle',default='personal_array')
parser.add_argument('--tag',default='66')
args=parser.parse_args()
assert args.tag.replace('-','').isalnum() and args.needle in ('personal_array','personal')
S=P/'private/window-source-5755364'
sys.path.insert(0,str(S))
from tools.select_trinity_schemas import select
root=Path(r'C:\Games\Paldea\KarPur\game\romfs')
index_path=root/'index.json';index_before=index_path.read_bytes()
index=json.loads(index_before);assert index['status']=='pass'
image=root/'romfs.bin'
assert image.stat().st_size==index['romfs_size']
rows={row['path']:row for row in index['files']}
archive,directory=(rows[name] for name in ('arc/data.trpfs','arc/data.trpfd'))
O=P/'private'/('violet-personal-schema-'+args.tag)
assert not O.exists()
report=select(image,archive_offset=archive['offset'],archive_size=archive['size'],
    directory=image,directory_offset=directory['offset'],directory_size=directory['size'],
    name_contains=args.needle,output_dir=O,seconds=60)
assert index_path.read_bytes()==index_before
report.update(selection_completed=True,original_index_preserved=True,
    private_index_sha256=hashlib.sha256(index_before).hexdigest(),game_started=False,
    data_values_not_read_or_exported=True)
(P/'reports'/('violet-personal-schema-selection-'+args.tag+'.json')).write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({k:v for k,v in report.items() if k not in ('schemas','private_index_sha256')}),flush=True)
assert report['counts']['schemas_selected']>0 and not report['pack_name_match_limit_reached']
