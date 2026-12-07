"""Resolve nested native catalogue and model rows from the already-private decoded files."""
import json
from pathlib import Path
import struct
import sys

sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from violet_scene_dependencies import _Reader,_Budget
from inspect_delibird_form_tables import describe
from story_avatar_rest_probe import inline_spans

ROOT=Path(r'D:\Games\Paldea\pc-agent-20261114\private\mega-delibird-integration-01/catalogue-controls-02')


def texts(table):
    result={}
    for slot,off in enumerate(table.slots):
        if not off:continue
        try:
            at=table.pointer(slot,required=True)
            raw=table.reader.raw_string(at)
            if all(32<=c<127 for c in raw):result[slot]=raw.decode('utf8')
        except (ValueError,UnicodeError):pass
    return result


def main():
    index=json.loads((ROOT/'index.json').read_text())
    result={}
    for entry in index['members']:
        if not entry['path'] or not any(t in entry['path'] for t in ('poke_model_param_array.bin','poke_resource_table.trpmcatalog','megaevo_data.bin')):continue
        raw=Path(entry['private_file']).read_bytes();reader=_Reader(memoryview(raw),_Budget())
        found=[];first=[];groups=[];todo=[('root',reader.root,0)];seen=set()
        while todo:
            route,table,depth=todo.pop()
            if table.at in seen:continue
            seen.add(table.at)
            words={slot:reader.unpack('H' if width<4 else 'I',at)
                   for slot,(at,width) in inline_spans(table).items() if width>=2}
            names=texts(table)
            match=(any('0225' in s or '0460_51' in s or '0362_51' in s for s in names.values())
                   or any((n&65535) in (225,460,362) for slot,n in words.items() if slot in (0,1)))
            if match:
                found.append(dict(route=route,at=table.at,strings=names,layout=describe(table)))
            if depth<3:
                for slot,off in enumerate(table.slots):
                    if not off or slot in names:continue
                    try:
                        targets=table.vector(slot,4096,required=True)
                        children=[reader.table(at) for at in targets]
                        if not children:continue
                        groups.append(dict(route=route+'/'+str(slot),count=len(children)))
                        if depth<2:
                            first.extend(dict(route=route+'/'+str(slot)+'/'+str(i),at=t.at,strings=texts(t),layout=describe(t)) for i,t in enumerate(children[:2]))
                        todo.extend((route+'/'+str(slot)+'/'+str(i),t,depth+1) for i,t in enumerate(children))
                    except ValueError:pass
        result[entry['path']]=dict(root=describe(reader.root),root_strings=texts(reader.root),groups=groups,first=first,selected=found)
    native=(ROOT.parent.parent/'mega-delibird-native-04').resolve(strict=True)
    source=json.loads((native/'reference-index.json').read_text())['za']['members']
    from violet_scene_dependencies import fnv
    prefix='ik_pokemon/data/pm0225/pm0225_00_00/'
    cfg_path=prefix+'pm0225_00_00.trpokecfg'
    cfg=next((e for e in source if e['key']==f'{fnv(cfg_path):016x}'),None)
    if cfg:
        raw=Path(cfg['private_file']).read_bytes();r=_Reader(memoryview(raw),_Budget())
        result[cfg_path]=dict(private_file=cfg['private_file'],root=describe(r.root),root_strings=texts(r.root))
    else:result[cfg_path]=dict(status='not_in_retained_model_pack')
    dest=ROOT/'selected-catalogue-rows-02.json';assert not dest.exists()
    dest.write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps({k:dict(root_strings=v.get('root_strings'),groups=v.get('groups',[])[:6],selected=len(v.get('selected',[]))) for k,v in result.items()}),flush=True)


if __name__=='__main__':main()
