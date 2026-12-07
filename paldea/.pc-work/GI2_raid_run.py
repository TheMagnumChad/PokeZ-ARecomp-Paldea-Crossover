"""GI2: one pinned site of the FG 62-site raid rotation, replayed in the st02 world with the mh-16 sidecar routing.

CV_raids' replay loader wants a one-site stage, but cv-sidecar pins the aliases of the whole FG rotation. This runner
mounts the sealed FG stage read-only (all 62 sites, its aliases and triggers unchanged) and only moves the private
arrival to the chosen site's attendant ("pin site N": --site <FG site id>). Nothing in CV_raids or FG changes.

Mount order: W4X st02 p1_wrlv with BC5 (FT_light) -> W12-02 as w12-sv-pokemon + the GE texture delta -> EZ W16 ->
FG members (except the p1_wrld roots, and field_scene_area: W4's registry owns it and its ba_battle_area_0359_01
row equals FG's, as in W9X) -> FG raid container + an empty court container linked from the p1_wrlv roots ->
for an SV-only boss, the sealed W12P packs last.
Host: stock boss = za-mh-16, cv-sidecar=1. SV boss = za-mh-17, cv-sidecar=1 + w12p-packs=1 (two switches, so
MH_module_run's one-module summary does not apply; this file does its own log checks).

  GI2_raid_run.py prepare                 stage the GE texture delta on D: (hard links, once)
  GI2_raid_run.py check <plan.json>       static: pins, site, roots, collisions. No game, no lock.
  GI2_raid_run.py specs a|b [--site ID] [--label L]
  GI2_raid_run.py run <plan.json>         lead slot
"""
import argparse
import json
import os
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True
os.environ.setdefault('BX_SV_FIXTURE', '1')

import CL_raids as cl  # noqa: E402

PRIVATE = cl.PRIVATE
QA = PRIVATE / 'unified-za-qa'
FG = PRIVATE / 'chatgpt/CV/stock-violet-f63169dd71-02-tf4-fg01'
GE = PRIVATE / 'GE/w12/romfs'
W12_02 = PRIVATE / 'w12/mods/w12-sv-pokemon-02'
DELTA = PRIVATE / 'GI2/ge-delta-01'
LAYER = 'gi_raid_ingredient'
AREA, FG_AREA = 'p1_wrlv', 'p1_wrld'
EZ_SHA = 'ee83dab4440c9bb60f2829d4a236bafae73be53ae727a78afaef62f199104688'
SCENE_AREA = 'world/ik_data/field/area/field_scene_area/field_scene_area_array.bin'
RAID_LINK = f'../{FG_AREA}/sub_scene/{FG_AREA}_cv_raid_/{FG_AREA}_cv_raid.trscn'
PACKS = 'w12p-trainer-packs-03'
KINDS = {
    'a': {'boss': 'stock', 'job': 'mh-16', 'smoke': 'mh-smk-cont-17', 'site': 'paldea:RaidPoint_5_1_21',
          'label': 'gi2-raid-a01', 'env': {'LARECOMP_CV_SIDECAR': '1'}, 'markers': ('[cv-sidecar]',)},
    'b': {'boss': 'sv', 'job': 'mh-17', 'smoke': 'mh-smk-cont-18', 'site': 'paldea:RaidPoint_1_1_6',
          'label': 'gi2-raid-b01', 'env': {'LARECOMP_CV_SIDECAR': '1', 'LARECOMP_W12P_PACKS': '1'},
          'markers': ('[cv-sidecar]', '[w12p-packs]')},
}
CAPTURES = [4220, 8900, 9250, 9370, 9490, 9610, 9780, 10050, 10550, 11200, 12000, 13100, 14300, 15480]
STOP = 15500


def require(ok, message):
    if not ok:
        raise ValueError(message)


def kind_of(boss):
    found = [k for k in KINDS.values() if k['boss'] == boss]
    require(len(found) == 1, f'Unknown boss kind {boss!r}')
    return found[0]


def fg_manifest():
    from MH16_cv_build import STAGE, STAGE_MANIFEST_SHA

    require(STAGE == FG, 'mh-16 no longer pins this FG stage')
    raw = (FG / 'manifest.json').read_bytes()
    require(cl.digest(raw) == STAGE_MANIFEST_SHA, 'FG stage manifest changed')
    return json.loads(raw), STAGE_MANIFEST_SHA


def member(info, name):
    return cl.checked(FG / name, info['files'][name])


def fg_member(info, logical):
    return member(info, f'mods/cv-raid/romfs/{logical}')


def site_info(site_id):
    """The pinned rotation row for one site: species, FG alias, trigger and attendant checked together."""
    import CV_raid_data as raid
    import W4_scene_write as scenes
    import W6C_build as w6
    import W6C_scene as pose

    info, _ = fg_manifest()
    rotation = json.loads(member(info, 'rotation.json'))
    catalogue = json.loads(member(info, 'catalogue.json'))
    sidecar = json.loads(member(info, 'cv-sidecar.json'))
    found = [(i, row) for i, row in enumerate(rotation, 1) if row['site'] == site_id]
    require(len(found) == 1, f'{site_id} is not in the FG rotation')
    index, choice = found[0]
    site = next(s for s in catalogue['sites'] if s['id'] == site_id)
    require(site['area'] == FG_AREA, 'Only Paldea sites are mounted by this runner')
    encounter = catalogue['encounters'][choice['encounter']]
    alias = 'CROSSOVER_CV_' + cl.digest(cl.json_bytes([choice, catalogue.get('day')]))[:16].upper()
    require(alias in sidecar['aliases'], f'{site_id} has no staged sidecar alias (excluded from the 62)')
    npc, boss, spawner = f'npc_cv{index:04d}', f'spn_pld_cv{index:04d}', f'spawner_cv_{index:013d}'
    result, = [r for r in w6.T.rows(fg_member(info, cl.RESULT)) if r['kind'] == 20 and r['params'] == [boss]]
    require(alias in json.dumps(result), f'The {boss} result row does not write {alias}')
    require(npc.encode() in fg_member(info, w6.MAP_TRIGGER), f'No talk row for {npc}')
    leaf = f'{w6.SCN}/{FG_AREA}/sub_scene/{FG_AREA}_cv_raid/{FG_AREA}_cv_raid_spn_/{FG_AREA}_cv_raid_spn.trscn'
    actor, = [o for o in scenes.parse(fg_member(info, leaf))['objects'] if w6.S.name(o) == spawner]
    x, y, z = site['xyz']
    xyz = raid.grounded(site['region'], (x + 1.3, y, z))
    require(all(abs(a - b) < .01 for a, b in zip(pose.pose(actor)[2], xyz, strict=True)),
            'The staged attendant is not where the catalogue puts it')
    arrival = raid.grounded(site['region'], (xyz[0], xyz[1], xyz[2] + 1.0), lift=1.5)
    model = encounter['species']['arena_model_path']
    require(model and any(p.endswith(f'/{model.split("/")[1]}_bousou.trpokecfg') for p in info['files']),
            'The FG stage has no boss config for this species')
    return {'site': site_id, 'index': index, 'alias': alias, 'npc': npc, 'boss': boss,
            'encounter': choice['encounter'], 'stars': encounter['stars'], 'species': encounter['species']['dev'],
            'model': model, 'moves': encounter['moves'], 'travel_position': [round(v, 3) for v in arrival]}


def check_boss(row, boss):
    """Stock = Z-A ships the model; SV = only the W12 port has it. Both use stock real-time move params."""
    import W9_boss_build as builder
    from FO_refcheck import default_stock

    stock = f'ik_pokemon/data/{row["model"]}' in default_stock()
    require(stock == (boss == 'stock'), f'{row["species"]} is {"a stock" if stock else "an SV-only"} model')
    if not stock:
        w12 = json.loads((W12_02 / 'overlay-manifest.json').read_bytes())['files']
        require(any(r['relative_file'] == f'romfs/ik_pokemon/data/{row["model"]}' for r in w12),
                'W12-02 does not carry the boss model')
    require(set(row['moves']) <= builder.Context().za_waza, 'A boss move needs the moves-03 layer (not mounted)')


def prepare():
    """Hard-link what GE adds to W12-02 into a small sealed folder, so the mount and the lint can name it."""
    base = {r['relative_file'] for r in json.loads((W12_02 / 'overlay-manifest.json').read_bytes())['files']}
    require(not DELTA.exists(), f'{DELTA} already exists')
    rows = []
    for directory, _, names in os.walk(GE):
        for name in names:
            source = Path(directory) / name
            logical = source.relative_to(GE).as_posix()
            if f'romfs/{logical}' in base:
                continue
            raw = source.read_bytes()
            target = DELTA / 'romfs' / logical
            target.parent.mkdir(parents=True, exist_ok=True)
            os.link(source, target)
            rows.append({'logical_path': logical, 'relative_file': f'romfs/{logical}', 'size': len(raw),
                         'sha256': cl.digest(raw)})
    require(rows, 'GE adds nothing to W12-02')
    rows.sort(key=lambda r: r['logical_path'])
    body = cl.json_bytes({'mod': 'w12-sv-pokemon', 'source': 'GE/w12 minus w12-sv-pokemon-02', 'files': rows})
    (DELTA / 'overlay-manifest.json').write_bytes(body)
    print(f'{len(rows)} files, manifest {cl.digest(body)}')


def delta_manifest():
    raw = (DELTA / 'overlay-manifest.json').read_bytes()
    return json.loads(raw)['files'], cl.digest(raw)


def patch_root(raw):
    import W4_scene_write as scenes
    import W6C_build as w6

    value = scenes.parse(raw)
    links = [RAID_LINK]
    if not any(d.endswith('_event_battle_area.trscn') for d in value['deps']):
        links.append(w6.court_container_link(AREA))
    for link in links:
        require(link not in value['deps'], f'{AREA} already links {link}')
        value['objects'].append(scenes.subscene(link))
        value['deps'].append(link)
    body = scenes.write(value)
    require(scenes.parse(body) == value, 'Root patch round trip failed')
    return body


def world_preflight():
    import W4_area_mount
    from CH_services import world_roots

    manifest = json.loads((W4_area_mount.STAGING / AREA / 'overlay/overlay-manifest.json').read_bytes())
    require(manifest.get('w4v', {}).get('plans', {}).get('w4t', {}).get('revision') == 'w4t-2',
            'p1_wrlv is not the W4X st02 (w4t-2) composition')
    overlay, roots = world_roots(AREA)
    for name, row in roots.items():
        patch_root(cl.checked(overlay / name, {'bytes': row['size'], 'sha256': row['sha256']}))
    return manifest, roots


def fg_links(info):
    """FG members this world mounts: everything under mods/ except its p1_wrld roots and the area registry."""
    skip = set(info['world_roots'][FG_AREA]) | {f'mods/cv-raid/romfs/{SCENE_AREA}'}
    require(skip <= set(info['files']), 'FG roots or registry member missing')
    return [name for name in info['files'] if name.startswith('mods/') and name not in skip]


def ingredient(value):
    require(isinstance(value, dict) and value.get('link_readonly_w4_assets') is True, f'Bad {LAYER}')
    kind = kind_of(value.get('boss'))
    keys = {'boss', 'site', 'alias', 'travel_position', 'stage_manifest_sha256', 'ge_manifest_sha256',
            'link_readonly_w4_assets'} | ({'w12p'} if kind['boss'] == 'sv' else set())
    require(set(value) == keys, f'{LAYER} keys differ: {sorted(set(value) ^ keys)}')
    row = site_info(value['site'])
    require(row['alias'] == value['alias'] and row['travel_position'] == value['travel_position'],
            'The plan does not match the pinned site')
    info, stamp = fg_manifest()
    delta, delta_sha = delta_manifest()
    require(value['stage_manifest_sha256'] == stamp and value['ge_manifest_sha256'] == delta_sha, 'Stage pin changed')
    return kind, row, info, delta


def mount(value, data):
    import EZ_w16 as ez
    import FT_light
    import W4_area_mount
    import W6C_build as w6
    from W17_w12_02 import mount_w12

    kind, row, info, delta = ingredient(value)
    data = Path(data).resolve(strict=True)
    require(data.parent.parent == QA.resolve() and data.name == 'data', 'Only a private QA data root is mounted')
    require(FT_light.enabled(AREA), 'This replay needs FT_BC=on')
    _, roots = world_preflight()

    world = FT_light.mount({'area': AREA, 'travel_position': row['travel_position']}, data, link_readonly_assets=True)
    models = mount_w12(data)
    for item in delta:
        source = DELTA / item['relative_file']
        cl.checked(source, item)
        target = data / 'mods/w12-sv-pokemon' / item['relative_file']
        target.parent.mkdir(parents=True, exist_ok=True)
        os.link(source, target)
    ez.di.verified(ez.REV / 'overlay-manifest.json', EZ_SHA)
    ez.mount(data)

    names = fg_links(info)
    for name in names:
        member(info, name)
        logical = name.split('/romfs/', 1)[1]
        require(not any((mod / 'romfs' / logical).is_file() for mod in (data / 'mods').iterdir()),
                f'Two layers provide {logical}')
        target = data / name
        target.parent.mkdir(parents=True, exist_ok=True)
        os.link(FG / name, target)
    for logical, raw in w6.court_container_files(AREA).items():
        target = data / 'mods/cv-raid/romfs' / logical
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open('xb') as stream:
            stream.write(raw)
    for name, root in roots.items():
        target = data / name
        require(target.stat().st_nlink == 1, 'The p1_wrlv root must be a private copy')
        target.write_bytes(patch_root(cl.checked(target, {'bytes': root['size'], 'sha256': root['sha256']})))

    packs = None
    if kind['boss'] == 'sv':
        import W12P_pack as P

        revision = value['w12p']
        packs = P.mount(data, revision)
        (data / 'mods' / revision / 'romfs').mkdir(exist_ok=False)
        table = json.loads((P.mods_root() / revision / P.PAYLOAD / 'w12p.json').read_text(encoding='utf-8'))
        folder = row['model'].rsplit('/', 1)[0]
        require(any(f['path'].startswith(f'ik_pokemon/data/{folder}/') for p in table['packs'] for f in p['files']),
                f'{revision} does not pack {folder}')
        bad = P.qa_overrides(data=data, r=table)
        require(not bad, f'Mounted layers change packed members: {bad[:3]}')
    return {'mode': 'gi2-raid', 'w4': world, 'w12': models, 'ge_files': len(delta), 'fg_files': len(names),
            'site': row['site'], 'alias': row['alias'], 'species': row['species'], 'w12p': packs}


def read_plan(path):
    plan = json.loads(Path(path).read_text(encoding='utf-8-sig'))
    value = plan.get(LAYER)
    require(isinstance(value, dict), f'No {LAYER} block')
    kind = kind_of(value.get('boss'))
    require(re.fullmatch(r'gi2-raid-[a-z0-9-]{1,20}', plan.get('label', '')), 'Bad GI2 label')
    if kind['boss'] == 'stock' and plan.get('host', {}).get('job') == 'mh-17':
        kind = {**kind, 'job': 'mh-17', 'smoke': 'mh-smk-cont-18d'}
    require(plan.get('host') == {'job': kind['job'], 'env': kind['env']}, 'Host block differs from the boss kind')
    require(plan.get('stop_frame', 0) <= 15800, 'stop_frame is capped at 15800')
    return plan, kind


def check(path):
    from za_w4_area_layer import route

    plan, kind = read_plan(path)
    value = plan[LAYER]
    _, row, info, delta = ingredient(value)
    check_boss(row, kind['boss'])
    manifest, roots = world_preflight()
    route(AREA, row['travel_position'])
    logical = {name.split('/romfs/', 1)[1] for name in fg_links(info)}
    world = {r['relative_file'].split('/romfs/', 1)[-1] for r in manifest['files']}
    ez_rows = json.loads((PRIVATE / 'w16/EZ-v6-01/overlay-manifest.json').read_bytes())['files']
    w12_rows = json.loads((W12_02 / 'overlay-manifest.json').read_bytes())['files']
    other = world | {r['logical_path'] for r in ez_rows} | {r['relative_file'][len('romfs/'):] for r in w12_rows}
    require(not logical & other, f'Two layers provide {sorted(logical & other)[:4]}')
    for item in delta:
        cl.checked(DELTA / item['relative_file'], item)
    for name in fg_links(info):
        member(info, name)
    print(json.dumps({'gi2_check': 'passed', 'label': plan['label'], **{k: row[k] for k in
                      ('site', 'index', 'alias', 'species', 'stars', 'model', 'travel_position')},
                      'fg_files': len(logical), 'ge_files': len(delta), 'roots': len(roots)}))


def specs(which, site=None, label=None):
    from W6C_run import BOOT, talk_close

    kind = KINDS[which]
    label = label or kind['label']
    row = site_info(site or kind['site'])
    check_boss(row, kind['boss'])
    require(not (QA / label).exists() and not (PRIVATE / 'runs' / f'paldea-unified-za-{label}').exists(),
            f'Label already used: {label}')
    value = {'boss': kind['boss'], 'site': row['site'], 'alias': row['alias'],
             'travel_position': row['travel_position'], 'stage_manifest_sha256': fg_manifest()[1],
             'ge_manifest_sha256': delta_manifest()[1], 'link_readonly_w4_assets': True}
    if kind['boss'] == 'sv':
        value['w12p'] = PACKS
    plan = {'label': label, 'stop_frame': STOP, 'capture_frames': CAPTURES, 'trace_reads': True,
            'supplied_save_seed': 'lumiose-open-01', 'input': ','.join([BOOT, *talk_close(9200)]),
            LAYER: value, 'host': {'job': kind['job'], 'env': kind['env']}}
    hold = (f'Run after the {kind["job"]} build and both smokes ({kind["smoke"]}) pass.' if which == 'a' else
            f'Hold for mh-17 (build, smokes) and the sealed {PACKS} revision.')
    spec = {'label': f'paldea-unified-za-{label}',
            'purpose': (f'GI2 (GI_raids.md): {row["stars"]}-star {row["species"]} raid at {row["site"]} (rotation row '
                        f'{row["index"]} of the FG sidecar stage), p1_wrlv st02 + BC5, {kind["job"]} with '
                        f'{", ".join(kind["env"])}. {hold} Pass: crystal and attendant visible, talk admits the boss '
                        f'arena (intro, boss model, attacks), [cv-sidecar] "get alias=" at the talk. The replay does '
                        f'not win, so it checks no result write, latch, Save or Continue.'),
            'cwd': HERE.as_posix(), 'timeout_seconds': 3600,
            'command': [cl.PY, '-B', Path(__file__).resolve().as_posix(), 'run', (HERE / f'GI2_{label}.json').as_posix()],
            'env': {'BX_SV_FIXTURE': '1', 'PYTHONIOENCODING': 'utf-8', 'FT_BC': 'on'}}
    for path, body in ((HERE / f'GI2_{label}.json', plan), (HERE / f'GI2_{label}-spec.json', spec)):
        with path.open('xb') as stream:
            stream.write(cl.json_bytes(body))
        print(path.name)


def run(path):
    import MH_module_run as host

    plan, kind = read_plan(path)
    label = plan['label']
    require(not (QA / label).exists(), f'{label} already used')
    # 2026-12-01 lead: accept the smoke under its fresh-label reruns too (e.g. mh-smk-cont-18 + suffix).
    stem = re.sub(r'[a-z]+$', '', kind['smoke'])
    smokes = sorted(PRIVATE.joinpath('runs').glob(stem + '*'))
    ok = any((p / 'profile.json').is_file() and json.loads((p / 'profile.json').read_bytes()).get('status') == 'passed'
             for p in smokes if re.fullmatch(re.escape(stem) + r'[a-z]{0,2}', p.name))
    require(ok, f'{kind["smoke"]} (or a fresh-label rerun) has not passed')
    host.HOST_JOB, host.HOST_DIR = kind['job'], 'za-' + kind['job']
    require(host.host_pin() is not None, f'Build za-{kind["job"]} first')
    exe = (host.PRIVATE / host.HOST_DIR / 'lasrecomp.exe').read_bytes()
    require(all(marker.encode() in exe for marker in kind['markers']), 'The host lacks a needed module')
    check(path)
    scope = host.runner(kind['env'])
    scope['LAYERS'][LAYER] = 'GI2_raid_run'
    status = scope['main'](Path(path))
    if status:
        return status
    out = QA / label
    log = (out / 'game.log').read_text(encoding='utf-8', errors='replace')
    count = len(kind['env'])
    gate = re.findall(rf'\[mh-gate\] {kind["job"]} merged host, (\d+) module switches set', log)
    require(gate and all(int(n) == count for n in gate), f'Boot gate reports other switches: {gate}')
    for key, val in kind['env'].items():
        require(f'[mh-gate] module switch {key}={val}' in log, f'Gate did not log {key}')
    for marker in kind['markers']:
        require(f'{marker} installed 1' in log, f'No "{marker} installed 1" line')
    reads = out / 'romfs-reads.log'
    text = reads.read_text(encoding='utf-8', errors='replace') if reads.is_file() else ''
    row = site_info(plan[LAYER]['site'])
    stem = row['model'].split('/')[1]
    summary = {'label': label, 'host': host.HOST_DIR, 'alias': row['alias'], 'species': row['species'],
               'sidecar_lines': [x for x in log.splitlines() if x.startswith('[cv-sidecar]')][:12],
               'w12p_lines': [x for x in log.splitlines() if x.startswith('[w12p-packs]')][:6],
               'boss_cfg_reads': text.count(f'{stem}_bousou.trpokecfg'), 'boss_model_reads': text.count(stem),
               'raid_scene_reads': text.count(f'{FG_AREA}_cv_raid_spn')}
    (out / 'gi-raid-run.json').write_text(json.dumps(summary, indent=1), encoding='utf-8')
    print(json.dumps(summary))
    return 0


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    sub = cli.add_subparsers(dest='command', required=True)
    sub.add_parser('prepare')
    for name in ('check', 'run'):
        sub.add_parser(name).add_argument('plan', type=Path)
    command = sub.add_parser('specs')
    command.add_argument('which', choices=KINDS)
    command.add_argument('--site')
    command.add_argument('--label')
    args = cli.parse_args()
    if args.command == 'prepare':
        prepare()
    elif args.command == 'check':
        check(args.plan)
    elif args.command == 'specs':
        specs(args.which, args.site, args.label)
    else:
        return run(args.plan)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
