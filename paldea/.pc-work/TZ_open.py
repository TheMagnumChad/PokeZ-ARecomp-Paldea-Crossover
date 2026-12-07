"""Stage the opening after Arven over the retained TV overlay, privately on D:."""

import hashlib
import json
import math
import os
from pathlib import Path
import re
import sys

os.environ.setdefault('W6_TALK', 'tf21')

import TV_open as TV
import TZ_cast as cast
import TZ_story as S
import TZ_wild as wild
import CE_transitions as ce
import DU_interiors as du
import DY_mesagoza as dy
import EH_academy_rooms as eh
import EK5_stage as E
import QM_text as qm
import W4_scene_write as scene
import W6C_trigger as trigger
import W6T_trainers as trainers
from W9_flat_write import encode
from W17_msg import Msg
from W24_stage import OBJTEMP
from W25_gym_tests import _append_flags
from za_academy_area_registry import PATH as REGISTRY, original_registry

B, QF, TF = E.w, TV.QF, TV.TF
PRIVATE, TEMP, RUNS = TV.PRIVATE, TV.TEMP, TV.RUNS
STAGE, BASE = PRIVATE / 'tz-open-01', TV.STAGE
HERE = Path(__file__).resolve().parent
LAYER = {'w6c_ingredient': 'TZ_open'}
MAP, TALK, RESULT, BATTLE = B.MAP_TRIGGER, B.NPC_TALK, B.L['result'], B.L['btl']
ASSET, PLACEMENT, TRANSFORM = (B.L[k] + '.bin' for k in ('asset', 'placement', 'transform'))
PACKS = {S.PENNY: 'tr0050_junior-tr0050_00', S.CLAVELL: 'tr0081_principal-tr0081_00',
         S.JACQ: 'tr0090_tbattle-tr0090_00'}
ROOMS = {S.HALL: eh.HALL, S.CLASS: 'a_sch_class1a', S.DORM: 'a_sch_dorm01',
         S.OFFICE: 'a_sch_office01', S.YARD: 'a_sch_ground01'}
VARIANT = os.environ.get('TZ_VARIANT', '')


def read(path):
    return json.loads(path.read_bytes())


def seal(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def base_manifest():
    return read(BASE / 'manifest.json')


def base_files(variant=''):
    doc = base_manifest()
    result = {}
    for key, stamp in doc['files'].items():
        mod, member = key.split('/', 1)
        p = QF._target(BASE, mod, member)
        if member != MAP and variant:
            continue
        if variant:
            p = QF._target(BASE / 'variants' / variant, mod, member)
            stamp = doc['variants'][f'{variant}/{key}']
        raw = p.read_bytes()
        TV.require(hashlib.sha256(raw).hexdigest() == stamp['sha256'], f'TV member changed: {key}')
        result.setdefault(mod, {})[member] = raw
    return result


class Bank:
    name = 'pld_tz'

    def __init__(self):
        self.labels = {}

    def msg(self, *labels):
        key = 'msg_pld_tz_' + labels[0] + (f'__p{len(labels)}' if len(labels) > 1 else '')
        TV.require(self.labels.setdefault(key, labels) == labels, f'TZ text key collision: {key}')
        return key

    def build(self, lower):
        from W7S_convert import LIVE_VERIFIED, za_census

        allowed = set(za_census()[0]) | LIVE_VERIFIED
        lang_src = set(qm.SV_LANG.values())
        stems = {(lang, n): f'message/dat/{lang}/script/common_{n}' for lang in lang_src for n in S.SV_SCENES}
        raw = du.source.resolve([stem + ext for stem in stems.values() for ext in ('.dat', '.tbl')])
        banks = {}
        for key, stem in stems.items():
            dat, tbl = (raw[stem + ext][1] for ext in ('.dat', '.tbl'))
            TV.require(dat is not None and tbl is not None, f'Missing SV text bank: {stem}')
            bank = Msg(dat, tbl)
            banks[key] = {name: parts for name, (parts, _) in zip(bank.labels, bank.lines, strict=True)}
        _, bases = qm.namelist_members(allowed, lower.get)

        def parts(lang, labels):
            return [tuple(banks[lang, label.split('_')[1]][label]) for label in labels]

        return qm._bank_files(self.labels, parts, (self.name, 'msg_pld_tz_max'), allowed, bases)


def actor_rows():
    za = trainers.read_za()
    sv = trainers.read_sv()
    context = trainers.load_ctx(sv, za)
    locations = dict(S.LOCATIONS)
    entries = []
    match = (('kusa', 'rival_02_hono'), ('hono', 'rival_02_mizu'), ('mizu', 'rival_02_kusa'),
             ('star_a', 'dan_tr_01'), ('star_b', 'dan_tr_02'))
    match += tuple((f'route{i}', sv_id) for i, sv_id in enumerate(S.ROUTE))
    for key, source in match:
        stock = sv['trdata'][source]
        class_name = {'rival_01': 'sch_girl', 'star_f': 'sch_girl', 'star_m': 'sch_boy'}.get(stock['trainerType'])
        cls = trainers.za_class(class_name, None) if class_name else None
        row, team, cls = trainers.project_trainer(stock, za['donor'], context, trainers.DOUBLES, trainer_class=cls)
        who = 'gate' if key in E.CHOICES else key
        if key.startswith('route'):
            source_actor = sv['actors'][source]
            point = tuple(trainers.to_za(source_actor['source_xyz'], trainers.ground_y))
            yaw = trainers.yaw_only(source_actor['source_rot'])[1]
            model = trainers.pick_variant(source, za['families'][cls['family']])
            locations[key] = S.WORLD, point, yaw, model
        if who in ('star_a', 'star_b'):
            area, point, yaw, _ = locations[who]
            locations[who] = area, point, yaw, trainers.pick_variant(source, za['families'][cls['family']])
        trid, battle = f'pld_tz_{key}', f'btl_pld_tz_{key}'
        row['trid'] = trid
        court = f'bae_pld_tz_{who}_01'
        entries.append({'sv_id': source, 'key': key, 'who': who, 'trid': trid, 'btl': battle, 'court': court,
                        'ids': {'trid': trid, 'btl': battle, 'npc': S.actor(who), 'flag': f'PLD_TZ_{key.upper()}_WON'},
                        'name_label': stock['trNameLabel'], 'class': cls, 'za_row': row, 'team': team})
    for key, side, class_name in (('nurse', -1, 'waitress'), ('mart', 1, 'waiter')):
        area, pos, yaw, _ = locations['platos']
        family = trainers.za_class(class_name, None)['family']
        model = trainers.pick_variant(key, za['families'][family])
        locations[key] = area, (pos[0] + side * 5, pos[1], pos[2] + 3), yaw, model
    return za, entries, locations


def equipment(files, za, entries, locations):
    from W6L_party_legal import legalize_rows
    from W6S_trainer_shape import shape_rows
    from LF_trainer_names import patch_imported
    from W9_flat import Schema

    schema = za['schema']
    raw = files[B.L['trdata']]
    original = schema.decode(raw)
    previous = {r['trid']: r for r in original['values']}
    new = [entry['za_row'] for entry in entries]
    trids = [r['trid'] for r in new]
    TV.require(not (set(trids) & previous.keys()), 'TZ TrainerData collision')
    raw = B.sorted_trdata(encode(schema, dict(original, values=original['values'] + new)))
    raw, _ = shape_rows(raw, trids, slot='fix18')
    raw, _ = legalize_rows(raw, trids, drop_w12=False)
    back = {row['trid']: row for row in schema.decode(raw)['values']}
    TV.require(all(back[trid] == row for trid, row in previous.items()), 'TZ changed TV TrainerData')
    for want in new:
        for n in range(1, 7):
            key = f'poke{n}'
            expected = (want[key]['devId'], want[key]['formId'], want[key]['level'])
            got = back[want['trid']][key]
            TV.require((got['devId'], got['formId'], got['level']) == expected, f'TZ party changed: {want["trid"]}:{key}')
    files[B.L['trdata']] = raw
    old_count = len(B.FL._rows(files[BATTLE]))
    raw = trainers.build_btl(files[BATTLE], entries)
    for i in range(len(entries)):
        raw = B.set_btl_s13(raw, old_count + i, B.FIX12_TALK_S13)
    files[BATTLE] = raw

    def schema_at(path):
        return Schema(B._za(path.removesuffix('.bin') + '.bfbs'))

    ts = schema_at(OBJTEMP + '.bin')
    table = ts.decode(files[OBJTEMP + '.bin'])
    existing = {row['id']: row for row in table['root']}
    for tid, pack in PACKS.items():
        root = PRIVATE / 'w24/chars3g-full-02' / pack
        manifest = read(root / 'pack-manifest.json')
        row = manifest['template']
        TV.require(row['id'] == tid and manifest['version'] == 'w24-convert3-04' and
                   manifest['graph_fix']['mode'] == 'own', f'TZ W24 pack changed: {pack}')
        if tid in existing:
            TV.require(existing[tid] == row, f'TZ W24 template collision: {tid}')
        else:
            table['root'].append(row)
        for rel, stamp in manifest['files'].items():
            source = QF.long(root / 'romfs' / rel)
            payload = source.read_bytes()
            TV.require(hashlib.sha256(payload).hexdigest() == stamp['sha256'], f'TZ W24 member changed: {rel}')
            TV.require(files.setdefault(rel, payload) == payload, f'TZ W24 file collision: {rel}')
    files[OBJTEMP + '.bin'] = encode(ts, table)

    _, donor = B.spawner_donor()
    width = len(B.S.name(donor))
    spawners = {name: f'spn_pld_tz_{i:0{width - 11}d}' for i, name in enumerate(locations)}
    specs = [(S.actor(key), spawners[key], model) for key, (_, _, _, model) in locations.items()]
    files[ASSET], ids = B.build_asset(specs, base=files[ASSET])
    by_actor = {S.actor(key): [] for key in locations}
    for e in entries:
        cond = None
        if e['who'] == 'gate':
            cond = [{'param': [{'condition': 'work_condition', 'op': 1,
                                'param': [E.FIRST, E.CHOICES[e['key']][0]]}]}]
        by_actor[e['ids']['npc']].append((cond, e['trid'], e['court']))
    trainer_info = {n: value for n, value in by_actor.items() if value}
    B.use_stage(B.TRAINER_STAGE_20)
    files[PLACEMENT], _ = B.build_placement(specs, ids, base=files[PLACEMENT], trainer_info=trainer_info,
                                            battle_npcs=trainer_info)
    ps = schema_at(PLACEMENT)
    table = ps.decode(files[PLACEMENT])
    by_spawn = {spawners[key]: area for key, (area, _, _, _) in locations.items()}
    for group in table['values']:
        for row in group['root']:
            if row['id'] not in by_actor:
                continue
            for cond in row['appearingConditionList']:
                for spawner in cond['spawnerObjectInfoList']:
                    if by_spawn.get(spawner['objectName']) in ROOMS:
                        spawner['createScenePath'] = './'
    files[PLACEMENT] = encode(ps, table)
    patch_imported(files, {e['ids']['npc']: e['name_label'] for e in entries}, B.SV_SOURCE)
    files[TRANSFORM], _ = B.build_transform(
        [(spawners[k], xyz, [0.0, math.degrees(yaw), 0.0]) for k, (_, xyz, yaw, _) in locations.items()],
        base=files[TRANSFORM])
    return spawners


def city_reference():
    doc = read(dy.STAGE / 'manifest.json')
    prefix = 'mods/' + QF.VSA + '/romfs/'
    return {key[len(prefix):]: (dy.STAGE / key, row) for key, row in doc['files'].items()
            if key.startswith(prefix) and not key[len(prefix):].startswith(('ik_chara/', 'world/ik_obj_template/'))
            and '/p1_wrlv/' not in key and '/p1_wrlv_/' not in key}


def room_reference():
    refs = {}
    for area in ROOMS:
        root = PRIVATE / 'kn-03' / area
        for member, row in read(root / 'manifest.json')['files'].items():
            p = root / 'romfs' / member
            if member in refs:
                TV.require(seal(p) == seal(refs[member][0]), f'TZ room member collision: {member}')
            refs[member] = p, row
    return refs


def room_exit(area):
    room = ROOMS[area]
    marker = eh.markers(room)[0]
    endpoint = du.named(area, du.event_path(room), marker, offset=1)
    return S.move(area, endpoint['arrival_xyz'], math.degrees(endpoint['yaw']))


def scene_layers(base, files, entries, locations, spawners):
    city = city_reference()
    rooms = room_reference()
    out = {QF.VSA: {}, 'academy-area-registry': {}}
    roots = out[QF.VSA]
    leaf, donor = B.spawner_donor()
    for area in (S.WORLD, S.CITY, *ROOMS):
        name = f'{area}_tz_spawn'
        stem = f'{area}/sub_scene/{name}_/{name}'
        objs = [B.spawner_clone(donor, spawners[key], pos, spawners[key], (0., yaw, 0.))
                for key, (where, pos, yaw, _) in locations.items() if where == area]
        if area not in ROOMS:
            holder = f'{area}/sub_scene/{name}h_/{name}h'
            E.scene_set(files, holder, B.holder_scene())
            link = f'../{name}h_/{name}h.trscn'
            objs.insert(0, scene.subscene(link))
            deps = [link]
        else:
            deps = []
        E.scene_set(files, stem, {'label': name, 'default': scene.DEFAULT, 'objects': objs, 'deps': deps,
                                  'flag': leaf['flag']})
        path = ce.root_path(area)
        root = base[QF.VSA][path] if area == S.WORLD else QF.long((city if area == S.CITY else rooms)[path][0]).read_bytes()
        root = E.link(root, f'../{stem}.trscn')
        if area == S.CITY and B.court_container_link(area).encode() not in root:
            root = E.link(root, B.court_container_link(area))
            files.update(B.court_container_files(area))
        for alias in ce.aliases(path):
            roots[alias] = root
    for e in entries:
        area, xyz, _, _ = locations[e['who']]
        stem = f'{area}/sub_scene/{area}_event_battle_area/{e["court"]}_/{e["court"]}'
        if ce.AREA + '/' + stem + '.trscn' not in files:
            E.scene_set(files, stem, B.court(e['court'], xyz)[0])
    registry, reflection = original_registry()
    dy_registry = dy.STAGE / 'mods/academy-area-registry/romfs' / REGISTRY
    room_specs = {area: tuple(float(v) for v in room_exit(area)['params'][1:4]) for area in ROOMS if area != S.HALL}
    room_specs[E.HOUSE] = E.BED_LANDING
    if dy_registry.is_file():
        registry = dy_registry.read_bytes()
    out['academy-area-registry'][REGISTRY] = ce.add_areas(registry, reflection, room_specs, keep_all=True)
    return out


def event_tables(files, za, entries, locations):
    by_key = {e['key']: e['btl'] for e in entries}
    by_key['gate'] = {key: by_key[key] for key in E.CHOICES}
    bank = Bank()
    links = {key: room_exit(area) for key, area in
             [('hall', S.HALL), ('class', S.CLASS), ('office', S.OFFICE), ('dorm', S.DORM), ('yard', S.YARD)]}
    talk, choices, menus = S.rows(bank, by_key, links)
    routes = [e for e in entries if e['key'].startswith('route')]
    route_talk = trainers.trainer_talk_rows(routes)
    for row in route_talk:
        row['branches'][0]['conds'].insert(0, E.on(S.flag('lookout')))
    talk += B.wrap_prebattle(route_talk)
    files[TALK], _ = B.build_npc_talk([r['params'][0] for r in talk], base=files[TALK])
    files[TF.EVENT] = S.menu.patch(files[TF.EVENT], menus, extend=True)
    files.update(bank.build(files))
    new_flags = [S.flag(k) for k in S.FLAG_KEYS] + [e['ids']['flag'] for e in routes]
    files[B.L['flags']] = _append_flags(files[B.L['flags']], new_flags, za, 2048)
    result_rows = []
    for entry in entries:
        who = entry['who']
        key = who if who.startswith('star_') else 'gate_done'
        win = E.setflag(entry['ids']['flag'] if who.startswith('route') else S.flag(key))
        wins = [E.setflag(S.flag('gate_win')), win] if who == 'gate' else [win]
        result_rows.append(E.row(12, [entry['btl']], E.branch([E.always()], *wins)))
        if who.startswith('route'):
            continue
        pos, yaw = locations[who][1:3]
        commands = [E.cmd(61, *(str(v) for v in pos), str(math.degrees(yaw))),
                    E.cmd(27, 'BATTLE_LOSE_STAY')]
        if who == 'gate':
            commands.append(E.setflag(S.flag('gate_done')))
        result_rows.append(E.row(13, [entry['btl']], E.branch([E.always()], *commands)))
    current = trigger.rows(files[RESULT])
    default = next(i for i, row in enumerate(current) if row['kind'] in (12, 13) and not row['params'])
    files[RESULT] = trigger.append(files[RESULT], result_rows, before=default)
    return talk, choices


def map_table(raw, talk, choices):
    return trigger.append(B.build_map_talk(talk, base=raw), choices)


def qa_variant(raw, key, locations):
    target, flags = S.QA_SEEDS[key]
    target = 'route0' if target == 'route' else target
    area, xyz, yaw, _ = locations[target]
    landing = (xyz[0] + 1.6 * math.sin(yaw), xyz[1] + .08, xyz[2] + 1.6 * math.cos(yaw))
    commands = [E.setflag(S.flag(f)) for f in flags] + [S.move(area, landing, math.degrees(yaw) + 180)]
    rows = trigger.rows(raw)
    index, = (i for i, row in enumerate(rows) if row['kind'] == 1 and row['params'] == [QF.PK.NEMONA_PO])
    seed = rows[index]
    for group in seed['branches'][0]['cmds']:
        TV.require(group[-1]['code'] == 6, 'TV lighthouse seed hop moved')
        group[-1:] = commands
    return trigger.append(raw, [seed], before=index)


def build():
    base = base_files()
    files = dict(base['ek5'])
    B.use_stage(B.TRAINER_STAGE_20)
    za, entries, locations = actor_rows()
    spawners = equipment(files, za, entries, locations)
    mods = scene_layers(base, files, entries, locations, spawners)
    talk, choices = event_tables(files, za, entries, locations)
    files[MAP] = map_table(files[MAP], talk, choices)
    seed = map_table(base_files('lhb')['ek5'][MAP], talk, choices)
    variants = {key: {'ek5': {MAP: qa_variant(seed, key, locations)}} for key in S.QA_SEEDS}
    mods['ek5'] = {k: raw for k, raw in files.items() if raw != base['ek5'].get(k)}
    report = {'base': BASE.name, 'base_sha256': seal(BASE / 'manifest.json'),
              'scene_areas': sorted({row[0] for row in locations.values()}),
              'battles': {entry['key']: {'id': entry['btl'], 'source': entry['sv_id'], 'court': entry['court'],
                                        'team': entry['team']} for entry in entries},
              'flags': [S.flag(k) for k in S.FLAG_KEYS], 'native_verified': False}
    return mods, variants, report


def publish(check=False):
    mods, variants, report = build()
    members = QF._manifest(mods)
    variant_members = {f'{variant}/{key}': stamp for variant, tree in variants.items()
                       for key, stamp in QF._manifest(tree).items()}
    doc = {'kind': 'tz_opening', 'files': members, 'variants': variant_members, 'report': report,
           'native_verified': False}
    if check:
        TV.require(read(STAGE / 'manifest.json') == doc, 'TZ stage manifest differs from rebuild')
        for key, stamp in members.items():
            mod, rel = key.split('/', 1)
            TV.require(seal(QF._target(STAGE, mod, rel)) == stamp['sha256'], f'TZ member changed: {key}')
        for key, stamp in variant_members.items():
            variant, mod, rel = key.split('/', 2)
            TV.require(seal(QF._target(STAGE / 'variants' / variant, mod, rel)) == stamp['sha256'],
                       f'TZ variant changed: {key}')
        return doc
    TV.require(not STAGE.exists(), f'TZ stage already exists: {STAGE.name}')
    for root, tree in [(STAGE, mods), *((STAGE / 'variants' / key, tree) for key, tree in variants.items())]:
        for mod, members in tree.items():
            for rel, body in members.items():
                target = QF._target(root, mod, rel)
                target.parent.mkdir(parents=True, exist_ok=True)
                with target.open('xb') as stream:
                    stream.write(body)
    (STAGE / 'manifest.json').write_text(json.dumps(doc, indent=1), encoding='utf-8')
    return doc


def tv_baseline():
    QF.STAGE, QF.VARIANT, QF.staged = BASE, '', TV.staged
    TF.staged = TV.staged


def preflight():
    from ST_open_preflight import _require_file, _stage_members

    TV.require(not VARIANT or VARIANT in S.QA_SEEDS, f'Unknown TZ variant: {VARIANT}')
    tv_baseline()
    QF.preflight()
    doc = _stage_members(STAGE, QF.long, VARIANT)
    TV.require(doc['report']['base_sha256'] == seal(BASE / 'manifest.json'), 'TV stage changed after TZ')
    wild.manifests()
    for source, _ in (*city_reference().values(), *room_reference().values()):
        _require_file(source, QF.long)
    for source, _ in cast.inputs()[2].values():
        _require_file(source, QF.long)
    return doc


def staged(doc):
    files = dict(doc['files'])
    if VARIANT:
        prefix = VARIANT + '/'
        files.update({key[len(prefix):]: stamp for key, stamp in doc['variants'].items() if key.startswith(prefix)})
    for key, stamp in files.items():
        mod, member = key.split('/', 1)
        root = STAGE / 'variants' / VARIANT if VARIANT and VARIANT + '/' + key in doc['variants'] else STAGE
        src = QF._target(root, mod, member)
        TV.require(seal(src) == stamp['sha256'], f'TZ staged file changed: {key}')
        yield mod, member, src


def mount(value, data):
    from W9X_titan import present, private_write

    doc = preflight()
    report = TV.mount(value, data)
    data = Path(data)
    changed = {member for _, member, _ in staged(doc)}
    refs = city_reference()
    refs.update(room_reference())
    shared = set(base_manifest()['files'])
    for rel, (src, _) in refs.items():
        if rel in changed or f'ek5/{rel}' in shared:
            continue
        target = QF._target(data, QF.VSA, rel)
        if not target.exists():
            target.parent.mkdir(parents=True, exist_ok=True)
            os.link(QF.long(src), target)
    for mod, member, src in staged(doc):
        installed = present(data, member)
        if member == REGISTRY:
            for owner in installed:
                if owner != mod:
                    QF._target(data, owner, member).unlink()
        private_write(QF._target(data, mod, member), src.read_bytes())
    def ek5(member):
        return QF._target(data, 'ek5', member)

    for member, raw in cast.tables(lambda member: ek5(member).read_bytes()).items():
        private_write(ek5(member), raw)
    for member, raw in cast.verified_files():
        target = ek5(member)
        if target.is_file():
            TV.require(target.read_bytes() == raw, f'TZ cast collided with active W24 member: {member}')
        else:
            private_write(target, raw)
    return dict(report, tz=STAGE.name, tz_variant=VARIANT or 'walk', tz_references=len(refs),
                tz_wild=wild.mount(data))


select = TV.select


def specs():
    from W6C_run import fight, talk_close

    src = TEMP / 'tv'
    stock = 'tv-open-b1-win-a01'
    plan, spec = (read(src / (stock + suffix + '.json')) for suffix in ('', '-spec'))
    folder = TEMP / 'tz'
    folder.mkdir(exist_ok=True)
    paths = []
    for key in (*S.QA_SEEDS, 'wild'):
        label = f'tz-{key.replace("_", "-")}-a01'
        TV.require(not (RUNS / label).exists() and not (PRIVATE / 'unified-za-qa' / label).exists(),
                   f'TZ QA label already used: {label}')
        pp = folder / (label + '.json')
        sp = folder / (label + '-spec.json')
        scripted = QF._head()
        if key != 'wild':
            scripted += talk_close(13600)
        if key == 'wild':
            scripted += ['14300:RSTICK_LEFT:30', '15400:RSTICK_RIGHT:60', '16500:RSTICK_LEFT:30']
        elif key in ('route', 'gate', 'star_a', 'star_b'):
            scripted += [f'{frame}:A:8' for frame in range(14040, 15000, 56)] + fight(15050, 17080)
        else:
            scripted += [f'{frame}:A:8' for frame in range(14040, 17190, 56)]
        updated = dict(plan, label=label, input=','.join(scripted),
                       capture_frames=[13100, 13700, 14100, 14400, 14700, 15000, 15400, 15800, 16200, 16600, 17100],
                       fo_host=dict(plan['fo_host'], layers=LAYER))
        env = dict(spec['env'], TZ_VARIANT='route' if key == 'wild' else key)
        env.pop('TV_VARIANT', None)
        command = [*spec['command'][:2], (HERE / 'TZ_open.py').as_posix(), pp.as_posix()]
        proof = ('Review the stock Violet wild spawner, its W16 behavior and a visible Route 1 wild Pokémon.'
                 if key == 'wild' else
                 'Review the expected actor and SV dialogue or native battle, then the completion flag.')
        purpose = (f'Hidden muted TZ QA on a private save, seeded {key} checkpoint. {proof} '
                   'Requires the lead-assigned TF gift host. See SI_opening_truth.md.')
        for path, data in ((pp, updated), (sp, dict(spec, label=label, env=env, purpose=purpose, command=command))):
            path.write_text(json.dumps(data, indent=1) + '\n', encoding='utf-8')
        paths.append(sp.as_posix())
    (TEMP / 'tz-new-specs.txt').write_text('\n'.join(paths) + '\n', encoding='utf-8')
    return len(paths)


def main(argv):
    if argv in (['--stage'], ['--check']):
        doc = publish(check=argv == ['--check'])
        print(STAGE.name, len(doc['files']), 'members', len(doc['variants']), 'variants')
        return 0
    if argv == ['--specs']:
        print(specs(), 'fresh TZ specs')
        return 0
    TV.require(len(argv) in (1, 2) and argv[1:] in ([], ['--dry-check']),
               'Expected <plan.json> [--dry-check]')
    path = Path(argv[0])
    plan = read(path)
    TV.require(plan['fo_host']['layers'] == LAYER, 'Unexpected TZ plan layer')
    doc = preflight()
    dry = argv[1:] == ['--dry-check']
    if dry:
        report = TV.SU.dry_check(plan)
        cast_tables = cast.tables(lambda member: QF._target(STAGE, 'ek5', member).read_bytes())
        print(json.dumps({'stage': STAGE.name, 'tv': report['qf'], 'variant': VARIANT,
                          'members': sum(1 for _ in staged(doc)), 'wild_members': len(wild.merge()),
                          'cast_tables': len(cast_tables),
                          'native': False}))
        return 0
    host = os.environ.get('TF_GIFT_HOST', '')
    TV.require(re.fullmatch(r'mh-\d{2,3}', host), 'Set TF_GIFT_HOST to the lead-assigned gift resolver label')
    runner = TV.SU.mh17()
    runner.LAYERS['w6c_ingredient'] |= {'TZ_open'}
    runner.MODULES[TF.HOST_MODULE] = '[tf-open]'
    runner.run.HOST_JOB, runner.run.HOST_DIR = host, 'za-' + host
    runner.run.INSTALL_LINES[TF.HOST_MODULE] = r'\[tf-open\] installed'
    runner.run.VALUES[TF.HOST_ENV] = {'1'}
    return runner.main([str(path)])


if __name__ == '__main__':
    sys.modules['TZ_open'] = sys.modules[__name__]
    raise SystemExit(main(sys.argv[1:]))
