"""Read settlement non-human holders and the static vehicle models they reference."""
from functools import lru_cache
import json
from pathlib import PurePosixPath
from posixpath import dirname, join, normpath

import DT3_settlements as settlements
import DT_town_npcs as dt
from za_trinity import Table

SOURCE = dt.za.SV_SOURCE


def census():
    inv = json.loads(dt.towns.INVENTORY.read_bytes())
    if inv.get('sv_identity') != SOURCE.identity():
        raise ValueError('W4Town inventory source mismatch')
    towns = {r['name']: code for code, rr in inv['npc']['towns'].items() for r in rr}
    result, sources = [], {}
    for area, prefix in [(dt.AREA, ''), (settlements.KITAKAMI, 'su1_'), (settlements.TERARIUM, 'su2_')]:
        path = dt.towns.WORLD_NPC.replace('/world_npc', '/'+prefix+'world_npc')
        raw = dt.towns._violet([path])[path]
        sources[path] = dt.digest(raw)
        if not prefix and sources[path] != inv['npc']['sha256']:
            raise ValueError('W4Town source hash mismatch')
        for i, obj in enumerate(dt.sw.parse(raw)['objects']):
            name = dt.towns.root_name(obj)
            town = towns.get(name) if not prefix else next((t.replace('-', '_') for t,(a, starts,_) in
                                                            settlements.DLC.items() if a==area and name.startswith(starts)), None)
            if town is None or obj['type'] != 'trinity_ObjectTemplate':
                continue
            template = dt.bz.string(dt.bz.reader(obj['payload']).root, 2)
            srt = dt.pose.pose(obj)
            key = dt.digest(f'{area}/{path}/{i}/{name}'.encode())[:13]
            row = dict(name=name, area=area, town=town, scene=path, ordinal=i, template=template,
                       id='npc_dx_'+key, spawner='spawner_dx_'+key, scale=srt[0], rot=srt[1], xyz=srt[2])
            if 'no_trespassing_collision' in template:
                result.append(dict(row, kind='barrier', reason='SV player-only collision filter has no verified Z-A mapping'))
                continue
            model = [c for c in obj['children'] if c['type']=='ti_PokemonModelComponent']
            if model:
                c, = model
                t = dt.bz.reader(c['payload']).root
                prop, = [dt.bz.map_change(dt.bz.reader(c['payload']).root) for c in obj['children']
                         if c['type']=='trinity_PropertySheet' and dt.towns.root_name(c)=='event_category_npc_pokemon']
                result.append(dict(row, kind='companion', dev=t.scalar(0,'H'), form=t.scalar(1,'B'),
                                   sex=t.scalar(2,'B'), size=t.scalar(5,'f') if t.field(5,4) else None,
                                   motion=prop.get('appearances',{}).get('motion',{}), script=prop.get('scriptInfo',{})))
                continue
            for c in obj['children']:
                strings = dt.probe.strings(c['payload'])
                if c['type']=='trinity_CharacterCreationMasterComponent' and any('savm_ob/' in p for p in strings):
                    descriptor, = [p for p in strings if p.endswith('.ccdatam')]
                    models = list(prop_models(descriptor,strings[0]))
                    models.extend(p for child in obj['children'] if child['type']=='trinity_ModelComponent'
                                  for p in dt.probe.strings(child['payload']) if p.endswith('.trmdl'))
                    riders = [dict(id='npc_dt_'+dt.digest(f"{area}/{name}/{human['node']}".encode())[:13],
                                   xyz=human['xyz']) for human in dt.humans(obj)]
                    result.append(dict(row, kind='prop', descriptor=descriptor, appearance=strings[0],
                                       models=models, riders=riders))
    if len(result)!=len({r['id'] for r in result}):
        raise ValueError('Duplicate DX holder identity')
    return result, sources


def relative(owner, ref):
    path = normpath(join(dirname(owner), ref))
    if PurePosixPath(path).is_absolute() or path.startswith('../'):
        raise ValueError(f'Invalid model path {path}')
    return path


@lru_cache()
def prop_models(descriptor, appearance):
    master = Table.root(dt.towns._violet([descriptor])[descriptor])
    entry, = [r for r in master.tables(0) if r.string(0)==appearance]
    path = relative(descriptor, entry.string(1))
    parts = Table.root(dt.towns._violet([path])[path]).tables(0)
    return tuple(relative(path,p.string(2)) for p in parts if p.has(2) and p.string(2))


def model_files(models):
    """Read referenced static model files directly from the selected SV image."""
    files = {}
    def read(paths):
        wanted = set(paths) - files.keys()
        if wanted:
            got = dt.towns._violet(sorted(wanted))
            missing = sorted(p for p in wanted if not got.get(p))
            if missing:
                raise ValueError(f'Missing prop dependencies {missing}')
            files.update(got)
    for path in sorted(models):
        read([path])
        root = Table.root(files[path])
        meshes = [relative(path,m.string(0)) for m in root.tables(1)]
        mats = {relative(path,p) for p in root.strings(3)}
        mmt = path.removesuffix('.trmdl')+'.trmmt'
        variant = dt.towns._violet([mmt]).get(mmt)
        if variant:
            files[mmt] = variant
            for group in Table.root(variant).tables(2):
                mats.update(relative(mmt,p) for p in group.strings(1))
        read([*meshes, *mats, relative(path,root.table(2).string(0))])
        read(relative(m,Table.root(files[m]).string(2)) for m in meshes)
        read(relative(m,t.string(1)) for m in mats for r in Table.root(files[m]).tables(1)
             for t in r.tables(2) if t.string(1))
    return files

