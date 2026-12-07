"""Resolve native Delibird model paths by exact member hashes, not pack-name guesses."""
from hashlib import sha256
import json
from pathlib import Path
import sys
from time import monotonic

sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from violet_scene_dependencies import Archive, _Budget, archive_members, fnv
from za_native_trace_packs import INPUT, load_archive_index

OUT=Path(r'D:\Games\Paldea\pc-agent-20261114\private\mega-delibird-native-04')


def main():
    OUT.mkdir(parents=True,exist_ok=False)
    result={}
    for title,image in [('za',INPUT/'za/romfs.bin')]:
        stamp=image.stat()
        _,labels,_,_=load_archive_index(image)
        named=[name for name in labels if name and ('0225' in name or 'delibird' in name.lower())]
        paths=set()
        for number in ('0225','0915'):
            stem=f'pm{number}_00_00'
            for folder in (f'pokemon/data/pm{number}/{stem}',f'pokemon/data/pm{number}/{stem}/model',
                           f'pokemon/model/pm{number}/{stem}',f'pokemon/model/{stem}',f'pokemon/data/{stem}'):
                paths.update(f'{folder}/{stem}.{ext}' for ext in ('trmdl','trmsh','trmbf','trskl','trmtr','trmdt'))
        paths.update('ik_'+p for p in tuple(paths))
        budget=_Budget()
        budget.deadline=monotonic()+45
        directory=archive_members(image,stamp.st_size,{fnv(path) for path in paths},budget)
        matches={path:directory[fnv(path)] for path in sorted(paths) if directory.get(fnv(path))}
        targets={owner for path,owners in matches.items() if 'pm0225' in path for owner in owners}
        folder=OUT/title
        folder.mkdir()
        members=[]
        with image.open('rb') as stream:
            archive=Archive(image,stream,budget)
            for owner in sorted(targets):
                _,_,rows=archive.read_pack(owner,maximum_width=12*1024**2)
                for key in rows:
                    meta,payload=archive.member(owner,key,decode=True)
                    if payload is None:
                        raise ValueError('Native render member failed bounded decode')
                    known=next((p for p in matches if fnv(p)==key),None)
                    file=folder/(f'{key:016x}'+(Path(known).suffix if known else '.bin'))
                    file.write_bytes(payload)
                    members.append(dict(key=f'{key:016x}',logical_path=known,private_file=str(file),bytes=len(payload),sha256=sha256(payload).hexdigest()))
        assert (image.stat().st_size,image.stat().st_mtime_ns)==(stamp.st_size,stamp.st_mtime_ns)
        result[title]=dict(named_packs=named,exact_member_matches=matches,members=members)
    (OUT/'reference-index.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({title:dict(named_packs=r['named_packs'],exact_member_matches=r['exact_member_matches'],decoded_members=len(r['members'])) for title,r in result.items()}),flush=True)


if __name__=='__main__':
    main()
