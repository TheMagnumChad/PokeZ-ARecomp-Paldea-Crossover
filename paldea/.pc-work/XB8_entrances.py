"""Join source-backed SV entrances to the current private port inventory."""
import collections
import csv
import json
from pathlib import Path

import EH_academy_rooms as eh
import UF_doors as uf

P = Path('D:/Games/Paldea/pc-agent-20261114/private')
OUT = Path('D:/Games/Paldea/temp/xb')
BZ = P / 'chatgpt/BZ/BZ_transition_table.csv'


def load(path):
    return json.loads(path.read_bytes())


def main():
    du = uf.du
    found, missing = uf.endpoints()
    sv = du.inventory()
    staged = {}
    imported = {}
    for name in ('oy-doors-05', 'uv-area-doors-01'):
        for key, ends in load(P / name / 'manifest.json')['routes'].items():
            staged[key] = name
            if key in sv['room_labels']:
                imported[key] = ends[1]['area']
    for row in load(P / 'kn-03/fo-rooms.json'):
        if not row['fo_missing']:
            imported[row['room']] = row['area']
    for key, ends in load(OUT / 'mesagoza-door-pairs-xb6.json')['routes'].items():
        staged[key] = 'xb-city-01 + XB6 endpoints; XB7 landings for shops 02/05'
        imported[key] = ends[1]['area']
    staged.update(a_t01_i01='oy-poco-door-01', a_w23_i01='uv-area-doors-01',
                  a_pl02='VC league-03', a_pl11='VC league-03', league_roof='VC league-03')
    imported.update(a_t01_i01='p1_ekhm', a_w23_i01='p1_uvg1')
    if (P / 'chatgpt/EA/grounded-contacts-04/manifest.json').is_file():
        staged.update(a_w23_d10='EA cave contact fixture', a_w23_d11='EA cave contact fixture')
    for room, area in eh.rooms().items():
        if room != eh.HALL and (eh.BASE / 'contacts/manifest.json').is_file() and room in imported:
            staged[room] = 'EH Academy contact fixture'
    rows = []

    def add(order, region, room, origin, xyz, trigger, destination, arrival, back, gate, evidence, status=None):
        rows.append([order, region, room, origin, xyz, trigger, destination, arrival, back, gate, evidence,
                     status or staged.get(room, 'Room only' if room in imported else 'No confirmed port entrance'),
                     imported.get(room, '')])

    def ordered(room):
        if room.startswith('a_t01_i'):
            return 10
        if room == 'a_w01_i01':
            return 15
        if room.startswith('a_sch_') or room.startswith('a_c01_'):
            return 20
        if room.startswith('a_w23_'):
            return 60
        if room.startswith('a_t10_'):
            return 70
        return 30

    for outer, inner in found:
        room = inner['source_zone']
        go, back = uf.info(outer), uf.info(inner)
        kind = 'Walk into position contact' if go['type'] == 'Pos' else 'Door interaction (A)'
        gate = '; '.join(str(go[k]) for k in ('stopperId','stopperFlag') if go.get(k))
        if room == 'a_t01_i01' and not gate:
            gate = 'Opening story changes access; no stopper on this sheet'
        add(ordered(room), outer['region'], room, outer['scene'], outer['source_xyz'],
            f"{kind}: {outer['name']} [{go['type']}]", go['destScene'], go['destLocation'],
            f"{inner['name']} -> {back['destScene']}/{back['destLocation']} offset {back['destOffset']}",
            gate or 'No stopper on source contact; story access not independently certified',
            'Placed reciprocal BZ sheets with both target names verified')

    for row in sv['transitions']:
        info = uf.info(row)
        if row['source_zone'] not in ('a_w23_d10','a_w23_d11') or info.get('type') != 'Pos':
            continue
        dest = info.get('destScene','')
        if not dest.startswith(('a_w23_d10','a_w23_d11')) or dest.removesuffix('_event') == row['source_zone']:
            continue
        room = dest.removesuffix('_event')
        peer, = [r for r in sv['transitions'] if r['source_zone'] == room and r['name'] == info['destLocation']]
        add(65,'Area Zero',room,row['scene'],row['source_xyz'],row['name'],dest,info['destLocation'],
            peer['name'],'DLC story access to Underdepths','Placed reciprocal cave connection')

    # The decoded League scripts bind these scene markers; use SV markers, not port fixture coordinates.
    markers = [
        ('a_pl02','mp_poke_league','p1_wrld','0.2297 gatekeeper talk dispatch','a_pl02_event',
         'pos_event_a_pl02_front_entrance','Interview failure -> mp_poke_league','Eight badges'),
        ('a_pl11','pos_event_a_pl02_rear_entrance','room','0.2299 rear passage','a_pl11_event',
         'pos_event_a_pl11_front_entrance','Front stopper / defeat reset; no unconditional return','Pass Rika interview'),
        ('league_roof','pos_event_a_pl11_rear_entrance','room','0.2301 elevator confirmation','League rooftop (field)',
         'mp_poke_league_rooftop','Geeta result -> outside','Defeat Elite Four'),
    ]
    for room, marker, frame, trigger, target, arrival, back, gate in markers:
        candidates = [r for r in sv['anchor_candidates'] if r['name'] == marker and r['frame'] == frame]
        if not candidates and frame == 'room':
            path = du.event_path('a_pl02' if room == 'a_pl11' else 'a_pl11')
            pos = du.named('source',path,marker)['xyz']
        else:
            anchor, = candidates
            path, pos = anchor['scene'], anchor['xyz']
        add(50,'Paldea',room,path,pos,trigger,target,arrival,back,gate,'Decoded SV controller in VC2 and placed anchor')

    for room in sorted(eh.rooms().keys() - {eh.HALL}):
        add(21,'Paldea',room,'Academy room-selection interface','Variable menu origin',
            'Room selection / Academy story access',room+'_event','SV room marker name varies',
            'Academy room-selection interface','Per-room/story availability unresolved',
            'EH source room labels and markers; individual live menu option not decoded')

    with BZ.open(encoding='utf-8-sig',newline='') as stream:
        for r in csv.DictReader(stream):
            klass, region = r['SV load class'],r['region']
            if klass not in ('Scripted transition reference','Separate Area Zero scene'):
                continue
            order = 60 if region in ('Paldea','Area Zero') else 70 if region == 'Kitakami' else 80
            gate = 'Area Zero story / unlocks' if order == 60 else 'DLC story'
            tag = ('Placed field volume' if klass == 'Separate Area Zero scene' else
                   'Decoded SV script + source anchor' if region == 'Area Zero' and r['SV XYZ'] else
                   'Script/arrival reference; source caller or position unresolved')
            stage = 'UV Area Zero progression fixture' if order == 60 else 'No confirmed port route for this reference'
            add(order,region,r['destination scene or menu'],r['source scene'] or r['source zone'],r['SV XYZ'],
                r['trigger'],r['destination scene or menu'],r['destination point'],
                'Reverse through corresponding field passage, story or menu; see source route',
                gate,tag + ': ' + r['evidence'],stage)

    unresolved = [r for r in rows if 'individual live menu option not decoded' in r[10] or r[10].startswith('Script/arrival reference')]
    rows = [r for r in rows if r not in unresolved]
    rows.sort(key=lambda r: (r[0],r[1],r[2],r[4] if isinstance(r[4],str) else str(r[4])))
    with (OUT/'sv-real-entrances.tsv').open('w',encoding='utf-8',newline='') as f:
        w = csv.writer(f,delimiter='\t')
        w.writerow(['progress_band','region','destination_id','source_scene_or_context','SV_source_xyz',
                    'trigger_and_interaction','destination_scene','arrival_anchor','return','gate',
                    'source_evidence','port_stage','imported_port_room'])
        w.writerows(rows)
    with (OUT/'sv-entrance-script-references-xb8.tsv').open('w',encoding='utf-8',newline='') as f:
        writer = csv.writer(f,delimiter='	')
        writer.writerow(['progress_band','region','destination_id','source_scene_or_context','SV_source_xyz','trigger_and_interaction','destination_scene','arrival_anchor','return','gate','source_evidence','port_stage','imported_port_room'])
        writer.writerows(unresolved)
    print('unresolved script/menu destinations',len(unresolved))
    print('confirmed rows by region',dict(collections.Counter(r[1] for r in rows)))
    assert len(found)==38 and len(missing)==14
    print('placed exterior-to-room',dict(collections.Counter(a['region'] for a,b in found)))
    print('return-only with no matched placed entrance',len(missing),'unique rooms',len({x['source_zone'] for x in missing}))
    print('rows',len(rows),'staged',sum(r[11] != 'No confirmed port entrance' and r[11] != 'Room only' for r in rows))
    outer,inner = next((a,b) for a,b in found if b['source_zone']=='a_t01_i02')
    print('second Cabo Poco',outer['name'],outer['source_xyz'],uf.info(outer)['type'],
          uf.info(outer)['stopperId'],uf.info(outer)['stopperFlag'],inner['name'])


if __name__ == '__main__':
    main()


