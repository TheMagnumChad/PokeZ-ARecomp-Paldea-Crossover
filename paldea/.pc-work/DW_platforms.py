"""Import just the seven SV structures supporting the outdoor League encounters."""
import json
import os

import DW_league as dw
from DW_league import ce, du, scene, w
from CI_mesagoza_stage import animation_tree, long_path
from W4_area_scene import names
from W4C_ground_models import encode_world, scene_path as tile_scene
from W4_collider_convert import Encoder
from W4Z_area_zero import surface_y
from probe_world_resources import _Budget
from violet_scene_bedroom_additive_collision import redirect_collision, source_scenes
from violet_scene_bedroom_three_parts import give_s0_distinct_name

ROOT = (w.PRIVATE / 'chatgpt/DK/release/w6t-league-02-tf7' if w.TF20 else dw.STAGES) / 'platforms'
GROUP = 'p1_wrld_dw_platforms'
SOURCES = {
    'Katy': ('town_t03_field_streaming_m','objects_un_t03treehouse01'),
    'Brassius': ('town_t04_field_streaming_m','objects_un_t04windmill01_001'),
    'Kofu': ('town_c02_field_streaming_m','objects_un_c02space01'),
    'Iono': ('town_c03_01_field_streaming_m','objects_un_c03centralbridge01_objtemp_objects_un_c03centralbridge01'),
    'Ryme': ('town_t08_field_streaming_m','objects_un_t08stage01'),
    'Tulip': ('town_t09_field_streaming_m','objects_un_t09astronomical01_001'),
    'Grusha': ('05_07','objects_un_a_w17court01')
}


def stage():
    leaders = du.door_pairs()[1]
    budget = _Budget()
    _, carrier = source_scenes(budget)
    encoder = Encoder()
    files, nodes, floors = {}, [], {}
    count = 0
    def detach(node):
        return dict(node, children=[detach(c) for c in node['children'] if c['type'] != 'trinity_CollisionComponent'])
    for name,(source, obj_name) in SOURCES.items():
        path = tile_scene(source,'m') if name == 'Grusha' else du.towns.scene_path(source)
        raw = du.towns._violet([path])[path]
        transformed, _ = du.towns.transform(raw)
        obj, = [o for o in scene.parse(transformed)['objects'] if du.towns.root_name(o)==obj_name]
        _, tris = du.towns.collision(ce.leaf([obj]))
        x,y,z = leaders[name]['xyz']
        floors[name] = [surface_y(tris, x+dx, z, y+1) for dx in (0.,1.)]
        if any(f is None or abs(f-y)>1 for f in floors[name]):
            raise ValueError(f'{name}: no supporting source surface: {floors[name]}')
        nodes.append(detach(obj))
        payloads, stats = encode_world(encoder,tris)
        if stats['refused'] or not payloads:
            raise ValueError(f'Failed source collision: {obj_name}')
        for payload in payloads:
            key, alias = names('p1_dwct', count)
            count += 1
            donor, _ = redirect_collision(carrier, budget, alias=key)
            clone, = scene.parse(give_s0_distinct_name(donor, budget, replacement=alias))['objects']
            nodes.append(clone)
            files[key] = payload
    seeds = {s for o in nodes if du.towns._types(o) & du.towns.MODEL_KINDS for s in du.towns._strings(o)
             if s.startswith(('field_graphic/','world/')) and dw.Path(s).suffix in du.source.PATH_EXTENSIONS}
    resolved, missing = du.source.closure(sorted(seeds))
    if missing or seeds-resolved.keys():
        raise ValueError(f'Missing platform assets: {missing}')
    files.update({p:v for p,(_,v) in resolved.items()})
    _, companions = animation_tree([p for p in files if p.endswith('.tracn')], files, du.source.resolve)
    files.update({p:v for p,(_,v) in companions.items()})
    if du.towns.anim_readback(files).get('missing'):
        raise ValueError('Missing platform animation dependencies')
    ce.put_scene(files, f'{w.SCN}/{w.AREA}/sub_scene/{GROUP}_/{GROUP}.trscn',
                 ce.encode_scene(dict(label=GROUP,default=scene.DEFAULT,flag=1,objects=nodes,deps=[])))
    meta = dict(floors=floors,blocks=count,sv_identity=du.source.SV_SOURCE.identity())
    if not ROOT.exists():
        du.publish(ROOT, files, meta)
    report = du.checked_files(ROOT)
    if (any(report[k]!=v for k,v in meta.items()) or
            report['files'] != {p:dict(size=len(v),sha256=w.sha(v)) for p,v in files.items()}):
        raise ValueError('Sealed court platforms disagree with source')
    print(count,'collision blocks;',len(files),'platform members')


def mount(data, stage_manifest, expected):
    if w.sha((ROOT/'manifest.json').read_bytes()) != expected:
        raise ValueError('Platform manifest changed')
    props = du.checked_files(ROOT)
    mods = list((data/'mods').iterdir())
    for key,row in props['files'].items():
        owners = [long_path(m/'romfs'/key) for m in mods if long_path(m/'romfs'/key).exists()]
        if owners:
            for existing in owners:
                ce.verified(existing, row)
            continue
        target = long_path(data/'mods'/stage_manifest['base_mod']/'romfs'/key)
        target.parent.mkdir(parents=True, exist_ok=True)
        os.link(ROOT/'romfs'/key,target)
    for rel, hashes in stage_manifest['world_patches'].items():
        if rel.endswith('.trscn'):
            target = long_path(data/rel)
            raw = target.read_bytes()
            if w.sha(raw)!=hashes['after'] or target.stat().st_nlink!=1:
                raise ValueError('Expected DW private world root')
            target.write_bytes(dw.root_links(raw, w.AREA, [GROUP]))


if __name__=='__main__':
    stage()
