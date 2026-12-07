import csv
import json
from collections import Counter
from pathlib import Path
import EH_academy_rooms as eh
import UF_doors as uf

T = Path('D:/Games/Paldea/temp/xb')
P = Path('D:/Games/Paldea/pc-agent-20261114/private')


def main():
    with (T/'sv-real-entrances.tsv').open(encoding='utf-8', newline='') as f:
        reader=csv.DictReader(f,delimiter='\t')
        cols=reader.fieldnames
        real=list(reader)
    with (T/'sv-entrance-script-references-xb8.tsv').open(encoding='utf-8', newline='') as f:
        refs=list(csv.DictReader(f,delimiter='\t'))
    for r in refs:
        key=r['trigger_and_interaction']
        if r['region']=='Paldea':
            r['source_evidence']='Placed Academy event hook map_change_school -> main 0.30822.1150; menu selectors in 0.3272/0.3276; individual mapID -> room unresolved'
        elif key=='Teal Mask group travel':
            r['source_evidence']='main 0.8470 pc157 dispatches Field_1/resident_map_change/su1_bus_stop; retail invocation unresolved'
        elif key=='Indigo Disk group travel':
            r['source_evidence']='main 0.8470 pc255 dispatches Field_2/a_sch_2_entrance01_event/su2_biodome_entrance; retail invocation unresolved'
            r['imported_port_room']='p1_eben'
        elif key=='Terarium destination selection':
            r['source_evidence']='Placed Blueberry event hook map_change_school_b_b -> main 0.30822.410; Dome option in 0.1809 and candidate map dispatch at 0.8470 pc265; exact option routing unresolved'
        else:
            r['source_evidence']='Blueberry menu and reciprocal named arrival anchors located; exact Terarium caller unresolved'
            r['imported_port_room']='p1_eben'
    with (T/'sv-real-entrances-xb9.tsv').open('x',encoding='utf-8',newline='') as f:
        w=csv.DictWriter(f,cols+['caller_status'],delimiter='\t'); w.writeheader()
        for r in sorted(real+refs,key=lambda r:(int(r['progress_band']),r['region'],r['destination_id'])):
            w.writerow(dict(r,caller_status='unresolved individual destination' if r in refs else 'source-backed'))
    gaps=[]
    shell=P/'vp-overlays/xj2-ek5-out/romfs'
    world_room='p1_ekhm'
    collider_cache={}
    for r in real:
        region,room,stage,area=(r[k] for k in ('region','destination_id','port_stage','imported_port_room'))
        physical=stage not in ('Room only','No confirmed port entrance','UV Area Zero progression fixture')
        if area and area not in collider_cache:
            root=P/'kn-03'/area/'romfs'
            matching=[q for q in root.rglob('*.trcol')] if root.is_dir() else []
            if area==world_room:
                matching += [q for q in shell.rglob('*.trcol') if 'ekhm' in q.as_posix()]
            collider_cache[area]='yes' if matching else 'unverified'
        collider=collider_cache.get(area,'n/a' if not area else 'unverified')
        # A staged physical return may still depend on progression or a scripted resolver.
        reciprocal=physical and r['source_evidence'].startswith('Placed reciprocal')
        readiness=('fully ready (static)' if reciprocal and area and collider=='yes' else
                   'partly' if physical or area or stage=='UV Area Zero progression fixture' else 'missing')
        gaps.append([r['progress_band'],region,room,'yes' if physical else 'no',stage,
                     'yes' if area else 'no',area,collider,'yes' if reciprocal else 'unverified',
                     readiness])
    with (T/'sv-port-gaps-xb9.tsv').open('x',encoding='utf-8',newline='') as f:
        w=csv.writer(f,delimiter='\t')
        w.writerow(['progress_band','region','entrance','staged_physical_pair','pair_layer',
                    'imported_room','room_area','room_collider_present','static_reciprocal_return','readiness'])
        w.writerows(gaps)
    pairs,_=uf.endpoints()
    provenance=[]
    for outer,inner in pairs:
        nodes=uf.du.parsed(outer['scene'])['objects']
        kinds=[]
        for i in outer['node_path']:
            node=nodes[i]; kinds.append(node['type']); nodes=node['children']
        provenance.append([inner['source_zone'],outer['name'],outer['scene'],'/'.join(kinds),outer['source_xyz']])
    with (T/'door-source-provenance-xb9.tsv').open('x',encoding='utf-8',newline='') as f:
        w=csv.writer(f,delimiter='\t'); w.writerow(['room','entry','source_scene','node_chain','xyz']); w.writerows(provenance)
    assert len(gaps)==53 and len(refs)==20 and len(provenance)==38
    print(dict(Counter(x[-1] for x in gaps)))
    print(dict(Counter(x[3] for x in provenance)))


if __name__=='__main__':
    main()
