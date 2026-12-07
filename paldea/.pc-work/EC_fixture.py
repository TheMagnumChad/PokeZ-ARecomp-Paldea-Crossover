"""Read staged EC binaries and compare them with private Violet and W6T inputs."""
import json
import math
from collections import Counter
from W9_flat import Schema

import EC_dlc_trainers as ec
import W6C_flat as flat
import W6C_scene as sc
from W9_flat import Buf
from W22_build import booster_item

B, w = ec.B, ec.w


def check():
    receipt = json.loads((ec.OUT/'receipt.json').read_bytes())
    root = ec.OUT/'romfs'
    def read(key):
        return ec.dk.cl.checked(root/key, receipt['files'][key])
    entries = receipt['entries']
    sv, za = w.read_sv(), w.read_za()
    rows = za['schema'].decode(read(B.L['trdata']))['values']
    keys = [r['trid'].casefold() for r in rows]
    assert keys == sorted(keys) and len(keys) == len(set(keys))
    by_id = {r['trid']:r for r in rows}
    templates = Schema(B._za(ec.OBJTEMP+'.bfbs')).decode(read(ec.OBJTEMP+'.bin'))['root']
    template_by_id = {r['id']:r for r in templates}
    assert len(template_by_id) == len(templates)
    transforms = [(e['spawner'],e['za_xyz'],list(map(math.degrees,e['za_rot']))) for e in entries]
    path = B.L['transform']+'.bin'
    B.check_transform((w.ROMFS/path).read_bytes(),read(path),transforms)
    gkey = B.L['talk']                       # W6H -tf7 stages no trigger_global (base W6T's, else stock)
    global_raw = (read(gkey) if gkey in receipt['files'] else
                  (w.ROMFS/gkey).read_bytes() if (w.ROMFS/gkey).is_file() else B._za(gkey))
    global_rows = B.T.rows(global_raw)[:B.T.wildcard_talk_index(global_raw)]
    maps = B.T.rows(read(B.MAP_TRIGGER))
    placement = {r['id']:r for g in Schema(B._za(B.L['placement']+'.bfbs')).decode(read(B.L['placement']+'.bin'))['values']
                 for r in g['root']}
    raw = read(B.NPC_TALK)
    buf = Buf(raw)
    talks = Counter(buf.string(buf.table(at).field_at(0)) for at in flat._rows(raw))
    booster, item = booster_item()
    assert item['family'] == 'held'
    assert sum(e['sv_id'].startswith('sp_trainer_') for e in entries) == 8
    doubles = members = held = 0
    for e in entries:
        ids, area = e['ids'], e['area']
        src, dst = sv['trdata'][e['sv_id']], by_id[ids['trid']]
        assert src != sv['stock_trdata'].get(e['sv_id'])
        pack_id = ec.cast(e['sv_id'], src)[1]
        pack, = (w.PRIVATE/'w24/chars2').glob(pack_id + '_*-' + pack_id + '_00')
        template = json.loads((pack/'pack-manifest.json').read_bytes())['template']
        assert template_by_id[e['model_id']] == template
        read(template['path'].removesuffix('.trsot') + '_0.trsot')
        doubles += src['battleType'] != '_1vs1'
        assert not dst['aiDouble']
        for n in range(1,7):
            a,b = src[f'poke{n}'],dst[f'poke{n}']
            if a['devId'] == 'DEV_NULL':
                assert b['devId'] == 'DEV_NULL'
                continue
            members += 1
            info = e['team'][n-1]
            assert info['sv'] == a['devId'] and b['level'] == a['level']
            assert za['enums']['DevID'].get(b['devId'],b['devId']) == za['enums']['DevID'].get(info['za'],info['za'])
            if a['item'] != 'ITEMID_NONE':
                target = za['enums']['ItemID'].get(b['item'], b['item'])
                assert target == info['held_item']
                held += target == booster
        talk, = w.trainer_talk_rows([e])
        for table in (maps,global_rows):
            want = 0 if w.TF7 and table is global_rows else 1     # W6H -tf7: map_t2 only (Fix 4)
            assert sum(r['params']==talk['params'] and r['branches']==talk['branches'] for r in table)==want
        if w.TF7:                                                    # W6H Fix 7: the placed NPC carries the trainer
            infos = [s['placementNpcInfo'] for c in placement[ids['npc']]['appearingConditionList'] or []
                     for s in c['spawnerObjectInfoList'] or [] if s.get('placementNpcInfo')]
            assert any(i['trainerId'] == ids['trid'] for i in infos), ids['npc']
        assert talks[ids['npc']]==1
        for path,data in B.court_container_files(area).items():
            assert read(path)==data
        leaf = f"{area}_placement_npc_spawner_w6t_{e['tile']}"
        for suffix in ('','_0'):
            path = f"{w.SCN}/{area}/sub_scene/{area}_w6t_npc/{leaf}_/{leaf}{suffix}.trscn"
            objects = ec.scene.parse(read(path))['objects']
            obj, = [o for o in objects if sc.name(o)==e['spawner']]
            B.check_spawner(obj,e['spawner'])
    print(f'{len(entries)} encounters, {members} party slots, {doubles} doubles converted, {held} Booster Energy holders; Fixes 2-' + ('7' if w.TF7 else '6') + ' passed')


if __name__ == '__main__':
    check()
