"""Build the court relocation against the sealed DK tf4 team and reward tables."""
import json
import math
from collections import defaultdict
from pathlib import Path

import DK_league as dk
import DU_interiors as du
import W25_gym_tests as tests
from DK_league import B, cl, scene, w
from W4_streaming_tree import ZA, resolve, _Budget
from W19_items import publish

ce = du.ce
RELEASE = 'w6t-league-02' + w.TFX   # W6F/W6H: -tf6/-tf7 build on DK w6t-league-01-tf6/-tf7 (DK places the NPCs)
STAGES = dk.ROOT / 'release' / RELEASE
ROOMS = ('p1_dmed', 'p1_dl02', 'p1_dl11')
GATES = ('qa-open', 'production')


def talks(actors, profile, gate, option=1, starter='kusa'):
    if gate not in GATES:
        raise ValueError(f'Unknown gym-test gate {gate}')
    rows = []
    for i, a in enumerate(actors):
        key = dk.selected_id(a['role'], profile, option, starter)
        row = dk.admission(i, a['role'], a['variants'][key]['ids']['btl'])
        if i < 8 and gate == 'production':
            for b in row['branches']:
                b['conds'].append(dk.flag(tests.passed(dk.GYMS[i][0]), True))
        rows.append(row)
    return rows


def placements(leaders):
    by_key = dict(zip(du.ROLES, du.LEADERS, strict=True))
    for key, *_ in dk.GYMS:
        mark = leaders[by_key[key]]
        area = w.AREA if mark['area'] == du.WORLD else mark['area']
        yield area, mark['sv_marker'], list(mark['xyz']), 0.
    marker = 'mp_a_pl11_battle_coat'
    point = du.named(ROOMS[2], du.event_path('a_pl11'), marker)
    x, y, z = point['xyz']
    # Keep DK's four-metre spacing about the room's battle point.
    for i in range(6):
        yield ROOMS[2], marker, [x + (i - 2.5)*4, y, z], 0.


def root_links(body, area, groups):
    root = scene.parse(body)
    for group in groups:
        link = f'../{area}/sub_scene/{group}_/{group}.trscn'
        if link not in root['deps']:
            root['deps'].append(link)
            root['objects'].append(scene.subscene(link))
    return ce.encode_scene(root)


def stage(profile):
    from DK_run import verify
    raw = (dk.STAGES/profile/'manifest.json').read_bytes()
    old, m = verify(profile, w.sha(raw))
    base = dk.base_overlay(profile)
    base_raw = (base/'overlay-manifest.json').read_bytes()
    if w.sha(base_raw) != m['base_sha256'] or not m['base_stage'].endswith(w.TFX or '-tf4'):
        raise ValueError('Expected sealed DK tf4/tf6 base')
    bm = json.loads(base_raw)
    base_rom = base/'mods'/m['base_mod']/'romfs'
    def original(path):
        return cl.checked(base_rom/path, bm['files'][path])
    files = {p: cl.checked(old/'romfs'/p, v) for p, v in m['files'].items()
             if not p.startswith(w.SCN + '/') or v['before']}
    pairs, leaders = du.door_pairs()
    areas = defaultdict(list)
    transforms = []
    for a, (area, marker, xyz, yaw) in zip(m['actors'], placements(leaders), strict=True):
        a.update(position=xyz, area=area, anchor=marker)
        areas[area].append(dict(tile=w.tile_of(xyz[0], xyz[2]) if area == w.AREA else 'room',
                                za_xyz=xyz, za_rot=[0.,yaw,0.], spawner=a['spawner'], court=a['court']))
        transforms.append((a['spawner'], xyz, [0., math.degrees(yaw), 0.]))
    transform = B.L['transform'] + '.bin'
    files[transform], _ = B.build_transform(transforms, base=original(transform))
    B.check_transform(original(transform), files[transform], transforms)
    room_reports = {a: du.checked_files(du.PRIVATE/'rooms-01'/a) for a in ROOMS}
    for area, entries in areas.items():
        additions, _ = w.scene_files(entries, area, namespace='dkl')
        files.update(additions)
        group = area + '_event_battle_area'
        path = f'{w.SCN}/{area}/sub_scene/{group}_/{group}.trscn'
        if not (w.TF6 and area == w.AREA):     # -tf6: the W6T base carries the p1_wrld container (W6C -08)
            ce.put_scene(files, path, ce.encode_scene(B.court_container_scene(area)))
        if area != w.AREA:
            for root in ce.aliases(ce.root_path(area)):
                body = ce.verified(du.PRIVATE/'rooms-01'/area/'romfs'/root, room_reports[area]['files'][root])
                files[root] = root_links(body, area, [area+'_dkl_npc', group])
    routes = {key: [dict(p, area=w.AREA if p['area']==du.WORLD else p['area']) for p in pairs[key]]
              for key in ('a_t06_g10','league-interview','league-battle')}
    source = f'{ce.AREA}/{ce.DOOR}'
    donor = resolve(ZA, [source], _Budget())[source]
    if ce.digest(donor) != ce.DOOR_SHA:
        raise ValueError('DU door donor changed')
    obj, = scene.parse(donor)['objects']
    for area, entries in ce.record_doors(routes, obj, prefix='dw_door').items():
        ce.put_scene(files, ce.leaf_path(area), ce.leaf([r['object'] for r in entries]))
    world, wm = ce.read_w4(w.AREA)
    registry = wm['registry_file']
    reg = (world/registry).read_bytes()
    if ce.digest(reg) != wm['registry_sha256']:
        raise ValueError('W4 registry changed')
    patches = {registry: du.room_registry(reg, room_reports)}
    before = {registry: ce.digest(reg)}
    for rel in w._root_targets(wm['files'], w.AREA):
        rec, = [r for r in wm['files'] if r['relative_file'] == rel]
        mounted = w.patch_root(ce.verified(world/rel, rec), w.AREA)
        before[rel] = ce.digest(mounted)
        patches[rel] = ce.add_leaf(root_links(mounted, w.AREA, [w.AREA+'_event_battle_area']), w.AREA)
    if len(before) != 3:
        raise ValueError('Expected two exterior root aliases')
    syskey = B.L['flags']
    passed = [tests.passed(k) for k,*_ in dk.GYMS]
    files[syskey] = tests._append_flags(files[syskey], passed, w.read_za(), 2048)
    qa_rows = talks(m['actors'], profile, 'qa-open')
    if files[B.MAP_TRIGGER] != B.build_map_talk(qa_rows, base=original(B.MAP_TRIGGER)):
        raise ValueError('QA admission differs from DK')
    production = B.build_map_talk(talks(m['actors'], profile, 'production'), base=original(B.MAP_TRIGGER))
    m.update(stage=RELEASE, parent_sha256=w.sha(raw), gates=list(GATES),
             room_manifests={a:w.sha((du.PRIVATE/'rooms-01'/a/'manifest.json').read_bytes()) for a in ROOMS},
             production_trigger=w.sha(production),
             world_patches={p:dict(before=before[p], after=w.sha(v)) for p,v in patches.items()},
             files={k:dict(bytes=len(v),sha256=w.sha(v),before=bm['files'].get(k,{}).get('sha256'))
                    for k,v in files.items()})
    if w.TF6:
        m['fix6'] = dict(w.fix6_block(files, [w.AREA]), battle_containers={
            a: B.court_container_link(a) for a in (w.AREA, *ROOMS) if a != 'p1_dl02' or a in areas})
    out = {f'romfs/{p}':v for p,v in files.items()}
    out.update({f'world/{p}':v for p,v in patches.items()})
    out.update({'production-trigger.bin':production, 'manifest.json':cl.json_bytes(m)})
    STAGES.mkdir(parents=True, exist_ok=True)
    publish(out, STAGES/profile)
    print(profile, RELEASE, len(files), 'members')


if __name__ == '__main__':
    stage(w.PROFILE)

def mount_world(stage, manifest, data):
    import os
    from CI_mesagoza_stage import long_path
    target_rom = data/'mods'/manifest['base_mod']/'romfs'
    for area, expected in manifest['room_manifests'].items():
        folder = du.PRIVATE/'rooms-01'/area
        if w.sha((folder/'manifest.json').read_bytes()) != expected:
            raise ValueError(f'DU room manifest changed: {area}')
        report = du.checked_files(folder)
        for key, row in report['files'].items():
            if key in manifest['files']:
                if key not in ce.aliases(ce.root_path(area)):
                    raise ValueError(f'Unexpected room override: {key}')
                continue
            owners = [long_path(mod/'romfs'/key) for mod in (data/'mods').iterdir()]
            owners = [p for p in owners if p.is_file()]
            if owners:
                for p in owners:
                    ce.verified(p, row)
                continue
            dest = long_path(target_rom/key)
            dest.parent.mkdir(parents=True, exist_ok=True)
            os.link(folder/'romfs'/key, dest)
    for rel, hashes in manifest['world_patches'].items():
        target = long_path(data/rel)
        patched = (stage/'world'/rel).read_bytes()
        if (target.stat().st_nlink != 1 or w.sha(target.read_bytes()) != hashes['before']
                or w.sha(patched) != hashes['after']):
            raise ValueError(f'Unexpected private W4 root or registry: {rel}')
        target.write_bytes(patched)
