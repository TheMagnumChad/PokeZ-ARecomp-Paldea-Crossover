"""Write the original partial-route handoff and reconcile world-space fixture contacts."""
import csv
import re
from pathlib import Path

import DU_interiors as du
import XU_ground as xu
from XB10_early import P,T,STAGE

ce=du.ce


def read(path):
    with path.open(encoding='utf-8-sig',newline='') as f:
        return list(csv.DictReader(f,delimiter='\t'))


def write(path,header,rows):
    with path.open('x',encoding='utf-8',newline='') as f:
        out=csv.writer(f,delimiter='\t')
        out.writerow(header)
        out.writerows(rows)


def main():
    ov=ce.read_json(P/'oy-doors-05/manifest.json')
    prior=read(T/'sv-port-gaps-xb9.tsv')
    census=read(T/'sv-real-entrances.tsv')
    catalog={}
    for r in census:
        catalog.setdefault(r['destination_id'],[]).append(r)
    count={}
    handoff=[]
    for r in prior:
        if r['readiness']!='partly':
            continue
        key=r['entrance']
        n=count.get(key,0);count[key]=n+1
        source=catalog[key][n]
        layer,area=r['pair_layer'],r['room_area']
        collider=sum(path.endswith('.trcol') and f'/{area}_terrain/' in path
                     for path in ov['files']) if area else 0
        if key=='a_t01_i02':
            item,owner='Add p1_um06 registry row to winning city/world registry; collider members present','VX composition / XB3_proof.room_registry'
        elif key=='a_w01_i01':
            item,owner='Bind original legend_0100 stopper/demo to guarded lighthouse route','SI/TZ opening / UV_doors.lighthouse_stopper'
        elif layer=='oy-doors-05' and collider:
            item,owner=f'Closed static collision gap: {collider} staged {area} collider members; native crossing still unverified','UM/UF / oy-doors-05'
        elif key=='a_pl02':
            item,owner='Qualify eight-badge gatekeeper admission in VC fixture','VC2_league / VC_gate'
        elif key=='a_pl11':
            item,owner='Qualify post-interview passage and defeat/reset return','VC2_league / VC_gate'
        elif key=='league_roof':
            item,owner='Qualify rooftop elevator arrival and Geeta return','VC2_league / VC_gate'
        elif key=='a_w23_i21_2':
            item,owner='Bind unlocked Zero Lab stopper and group switch','UV / UV_area_progression'
        elif key=='a_w23_i01':
            item,owner='Bind actual Zero Gate and its registry to effective world','UV / uv-area-doors-01'
        elif key=='a_t10_i01':
            item,owner='Merge Mossui exterior contact with active Kitakami root','EB / W4D2_dlc_parity'
        elif 'warppanel' in source['trigger_and_interaction']:
            item,owner='Bind current station panel menu result to unlocked-room request','UV / UV_area_progression'
        else:
            item,owner='Bind exact placed volume/story trigger to native field request','UV / UV_area_progression'
        handoff.append([r['progress_band'],key,source['trigger_and_interaction'],layer,area,collider,item,owner])
    assert sum(count.values())==29
    write(T/'xb10-partial-route-owners.tsv',['progress','entrance','source_trigger','layer','room','named_collider_members','single_blocker_or_closed_gap','owner'],handoff)

    ground=[]
    for r in census:
        if r['source_evidence'].startswith('Placed reciprocal'):
            continue
        xyz=[float(n) for n in re.findall(r'-?\d+(?:\.\d+)?',r['SV_source_xyz'])]
        src=r['source_scene_or_context']
        if len(xyz)!=3:
            result='No source position; caller placement unresolved'
        elif '/room/' in src or '/a_w23_field' in src:
            result='Room/crater-local coordinates; excluded from overworld XU index; room-specific collider needed'
        else:
            x,y,z=xyz
            heights=xu.surfaces(x,z,y-2.0,y+1.5)
            snapped,status=xu.snap(x,z,y)
            result=f'{status}, y={snapped:.3f}; hits {heights[:8]}; vertical footprint clearance unverified'
        ground.append([r['destination_id'],r['trigger_and_interaction'],src,xyz,result])
    write(T/'xb10-fixture-ground.tsv',['route','contact','source_scene','xyz','ground_result'],ground)
    print(len(handoff),'partial rows;',len(ground),'script/volume positions')


if __name__=='__main__':
    main()
