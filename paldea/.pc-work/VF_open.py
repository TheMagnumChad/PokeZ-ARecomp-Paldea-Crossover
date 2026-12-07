"""Stage the Teal Mask (Kitakami) opening over the retained tz-open-04 chain, privately on D: (kt-open-01).

Claude child VF, 2026-12-02. Static only. Order and text come from VD_kitakami_truth.md (SI decode of sdc01_0050..0105):
  0050  Kieran and Carmine meet the player at the Mossui approach, Carmine's battle (sister_01_01, singles), caretaker
  0060-0080  Community Center welcome, caretaker talk, overnight rest (heal)
  0090  next-day briefing (three signboards)
  0100  Kieran's first battle at the hall (brother_01_01, singles), then west to Loyalty Plaza
  0105  Dreaded Den with Kieran, brief ogre glimpse (visible then hidden), next signboard + festival hint
Everything is read from the player's own SV copy at build time (message banks script/sdc01_*, trdata) and from the private SI decode
text on D: (label order only); nothing is written to the workspace. Delta over tz-open-04 (VB_open.py): the chain's ek5 tables
are the base, so every earlier opening stage keeps working. Actors are W24 SV packs (Kieran 4037, Carmine 4042, caretaker 4065,
Briar-the-teacher 4045): SV look and animation. Battles are Fix-21 singles through the W6C talk path (E.cmd 23).
Scene links for p1_dk1b are added to the mounted release root at mount time (JY_run.link_root); wild spawns stay the W5/W16 layers.

usage: VF_open.py --stage | --check | --specs | <plan.json> [--dry-check]   (env VF_VARIANT: arrive|hall|kieran|den = QA seed)
"""
import hashlib
import json
import math
import os
from pathlib import Path
import re
import sys

import VB_open as V

U, T, S, E, QF, TF = V.U, V.T, V.S, V.E, V.QF, V.U.TF
B, trainers, trigger = T.B, T.trainers, T.trigger
qm, du, ce, scene = T.qm, T.du, T.ce, T.scene
PRIVATE, TEMP, RUNS = T.PRIVATE, T.TEMP, T.RUNS
HERE = Path(__file__).resolve().parent
BASE = V.STAGE
LAYER = {'w6c_ingredient': 'VF_open'}
AREA = os.environ.get('VF_AREA', 'p1_dk1b')      # p1_dk1b = release root (kt-open-01); p1_dlc1 = the W4D QA staging name (kt-open-01-w4)
STAGE = PRIVATE / ('kt-open-01' if AREA == 'p1_dk1b' else 'kt-open-01-w4')
VARIANT = os.environ.get('VF_VARIANT', '')
EVENTS = Path('D:/Games/Paldea/temp/si')                 # SI decode of the user's own SV copy (private)
CHAIN = ('tz-open-01', 'tz-open-02', 'tz-open-03', 'tz-open-04')
BANK = 'pld_kt'
TALK, MAP, RESULT, BATTLE = B.NPC_TALK, B.MAP_TRIGGER, B.L['result'], B.L['btl']
ASSET, PLACEMENT, TRANSFORM = (B.L[k] + '.bin' for k in ('asset', 'placement', 'transform'))
PACKS = {4042: 'tr1010_sister-tr1010_00', 4037: 'tr1000_brother-tr1000_00',
         4065: 'tr1390_janitor-tr1390_00', 4045: 'tr1030_bbteach-tr1030_00'}
SV_KEY = {'tr1010_sister': 'carmine', 'tr1000_brother': 'kieran', 'tr1390_janitor': 'caretaker', 'tr1030_bbteach': 'briar'}
SCENES = ('0050', '0060', '0070', '0080', '0090', '0100', '0105')
FLAG_KEYS = ('arrive', 'village', 'stay', 'brief', 'kieran', 'post', 'den', 'ogre')
FLAG_VERSION = 1
# key: (SV x, SV y guess, SV z, yaw degrees, W24 template). Y is re-sampled from the W4D tile at build time.
LOCATIONS = {
    'kieran_a': (1139.84, 111.0, -493.10, 0, 4037),         # sdc01_0050 approach to Mossui
    'carmine_a': (1139.84, 111.0, -490.43, 0, 4042),
    'caretaker_a': (1141.97, 111.0, -489.67, 90, 4065),
    'carmine_h': (1140.64, 111.0, -503.74, -10.84, 4042),   # sdc01_0090/0100 Community Center
    'kieran_h': (1139.50, 111.0, -503.50, 8.26, 4037),
    'briar_h': (1142.00, 111.0, -503.50, 0, 4045),
    'caretaker_h': (1143.10, 111.0, -503.43, 0, 4065),
    'kieran_d': (1131.15, 111.0, -895.75, 170, 4037),       # sdc01_0105 Dreaded Den
}
WHO = {'a': ('carmine_a', 'kieran_a', 'caretaker_a'), 'h': ('carmine_h', 'kieran_h', 'caretaker_h', 'briar_h'),
       'd': ('kieran_d',)}
BATTLES = {'carmine_a': 'sister_01_01', 'kieran_h': 'brother_01_01'}
CLASSES = {'carmine_a': 'SCARYSISTER', 'kieran_h': 'SCARYBRAOTHER'}   # W6T DLC_CLASS_MAP young-adult trainer types (battle class only; the actor is the W24 SV model)
HALL_LANDING = (1140.8, 111.0, -499.4)
DEN_LANDING = (1130.6, 111.0, -894.6)
SEEDS = {'arrive': (None, ()), 'hall': ('hall', ('arrive', 'village')),
         'kieran': ('hall', ('arrive', 'village', 'stay', 'brief')),
         'den': ('den', ('arrive', 'village', 'stay', 'brief', 'kieran', 'post'))}


def require(ok, message):
    if not ok:
        raise ValueError(f'VF: {message}')


def seal(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read(path):
    return json.loads(Path(path).read_bytes())


def flag(key):
    require(key in FLAG_KEYS, f'unknown flag {key}')
    return 'PLD_KT_' + key.upper()


def actor(key):
    return f'npc_pld_kt_{key}'


# ------------------------------------------------------------------ SV event order (SI decode text, label order only)
def event_items(scene_id):
    path = EVENTS / f'ev-sdc01_{scene_id}.txt'
    require(path.is_file(), f'SI decode missing: {path.name}')
    seen, items = set(), []
    for line in path.read_text('utf-8', 'replace').splitlines():
        comment = line.split('#', 1)[1].strip() if '#' in line else ''
        pair = re.search(r"\('([^']*)',\s*'([^']*)'", line)
        if comment.startswith(('TALK(', 'YESNO(')) and pair:
            who, label = pair.groups()
            if not label.startswith('sdc01_'):
                label = f'sdc01_{scene_id}_{label}'
            hit = re.search(r'(tr\d{4}_[a-z]+)', who)
            if label not in seen:
                seen.add(label)
                items.append(('say', SV_KEY.get(hit.group(1)) if hit else None, label))
        elif comment.startswith('TRAINER_BATTLE(') and pair:
            items.append(('battle', pair.group(2), None))
        elif 'poke_oni' in line and comment.startswith('SET_VISIBLE'):
            items.append(('ogre', 'true' in line.rsplit('#', 1)[0].lower().split(',')[-1], None))
    return items


def timeline():
    """{scene: items}; every scene must yield text, the two battles and the ogre pair must be found."""
    out = {s: event_items(s) for s in SCENES}
    battles = [i[1] for s in SCENES for i in out[s] if i[0] == 'battle']
    require(battles == ['sister_01_01', 'brother_01_01'], f'battle order changed: {battles}')
    ogre = [i for i in out['0105'] if i[0] == 'ogre']
    require([i[1] for i in ogre] == [True, False, False], 'ogre glimpse show/hide/cleanup sequence changed')
    out['0105'] = [i for i in out['0105'] if i[0] != 'ogre' or i is not ogre[2]]       # drop the end-of-event cleanup hide
    require(all(any(i[0] == 'say' for i in out[s]) for s in SCENES if s != '0080'), 'a scene has no dialogue')
    return out


def sources():
    names = sorted({i[2].split('_')[1] for items in timeline().values() for i in items if i[0] == 'say'})
    return names


# ------------------------------------------------------------------ text bank
class Bank:
    name = BANK

    def __init__(self):
        self.labels = {}

    def msg(self, *labels):
        key = f'msg_{BANK}_' + labels[0] + (f'__p{len(labels)}' if len(labels) > 1 else '')
        require(self.labels.setdefault(key, labels) == labels, f'text key collision: {key}')
        return key

    def build(self, lower):
        from W17_msg import Msg
        from W7S_convert import LIVE_VERIFIED, za_census

        allowed = set(za_census()[0]) | LIVE_VERIFIED
        stems = {(lang, n): f'message/dat/{lang}/script/sdc01_{n}' for lang in set(qm.SV_LANG.values()) for n in sources()}
        raw = du.source.resolve([stem + ext for stem in stems.values() for ext in ('.dat', '.tbl')])
        banks = {}
        for key, stem in stems.items():
            dat, tbl = (raw[stem + ext][1] for ext in ('.dat', '.tbl'))
            require(dat is not None and tbl is not None, f'SV text bank missing: {stem}')
            bank = Msg(dat, tbl)
            banks[key] = {name: parts for name, (parts, _) in zip(bank.labels, bank.lines, strict=True)}
        _, bases = qm.namelist_members(allowed, lower.get)

        def parts(lang, labels):
            return [tuple(banks[lang, label.split('_')[1]][label]) for label in labels]

        return qm._bank_files(self.labels, parts, (self.name, f'msg_{BANK}_max'), allowed, bases)


# ------------------------------------------------------------------ chain base
def chain_ek5():
    """tz-open-04's effective ek5 members: TV base, then each stage's delta in order."""
    files = dict(T.base_files()['ek5'])
    for name in CHAIN:
        root = PRIVATE / name
        doc = read(root / 'manifest.json')
        for key, stamp in doc['files'].items():
            mod, member = key.split('/', 1)
            if mod != 'ek5':
                continue
            path = QF._target(root, mod, member)
            require(seal(path) == stamp['sha256'], f'chain member changed: {name}/{key}')
            files[member] = path.read_bytes()
    return files


def ground(xyz):
    try:
        x, y, z = trainers.dlc_ground(AREA, *xyz)
        return (round(x, 3), round(y, 3), round(z, 3))
    except Exception:                                    # tile or heightfield absent: keep the SV height, note in report
        return xyz


def resolved():
    return {key: (AREA, ground((x, y, z)), math.radians(deg), model)
            for key, (x, y, z, deg, model) in LOCATIONS.items()}


# ------------------------------------------------------------------ trainers and equipment
def actor_rows(locations):
    za, sv = trainers.read_za(), trainers.read_sv()
    context = trainers.load_ctx(sv, za)
    entries = []
    for who, source in BATTLES.items():
        stock = sv['trdata'][source]
        require(stock['battleType'] == '_1vs1', f'{source} is not a singles trainer')
        row, team, cls = trainers.project_trainer(stock, za['donor'], context, trainers.DOUBLES, trainer_class=trainers.za_class(CLASSES[who], None))
        trid, battle = f'pld_kt_{who}', f'btl_pld_kt_{who}'
        row['trid'] = trid
        entries.append({'sv_id': source, 'key': who, 'who': who, 'trid': trid, 'btl': battle,
                        'court': f'bae_pld_kt_{who}_01',
                        'ids': {'trid': trid, 'btl': battle, 'npc': actor(who), 'flag': flag('arrive')},
                        'name_label': stock['trNameLabel'], 'class': cls, 'za_row': row, 'team': team})
    return za, entries


def equipment(files, za, entries, locations):
    from LF_trainer_names import patch_imported
    from W6L_party_legal import legalize_rows
    from W6S_trainer_shape import shape_rows
    from W9_flat import Schema

    schema = za['schema']
    original = schema.decode(files[B.L['trdata']])
    previous = {r['trid']: r for r in original['values']}
    new = [entry['za_row'] for entry in entries]
    trids = [r['trid'] for r in new]
    require(not (set(trids) & previous.keys()), 'TrainerData collision')
    raw = B.sorted_trdata(T.encode(schema, dict(original, values=original['values'] + new)))
    raw, _ = shape_rows(raw, trids, slot='fix18')
    raw, _ = legalize_rows(raw, trids, drop_w12=False)
    back = {row['trid']: row for row in schema.decode(raw)['values']}
    require(all(back[trid] == row for trid, row in previous.items()), 'VF changed earlier TrainerData')
    files[B.L['trdata']] = raw
    old_count = len(B.FL._rows(files[BATTLE]))
    raw = trainers.build_btl(files[BATTLE], entries)
    for i in range(len(entries)):
        raw = B.set_btl_s13(raw, old_count + i, B.FIX12_TALK_S13)
    files[BATTLE] = raw

    def schema_at(path):
        return Schema(B._za(path.removesuffix('.bin') + '.bfbs'))

    ts = schema_at(T.OBJTEMP + '.bin')
    table = ts.decode(files[T.OBJTEMP + '.bin'])
    existing = {row['id']: row for row in table['root']}
    for tid, pack in PACKS.items():
        root = PRIVATE / 'w24/chars3g-full-02' / pack
        manifest = read(root / 'pack-manifest.json')
        row = manifest['template']
        require(row['id'] == tid and manifest['version'] == 'w24-convert3-04' and manifest['graph_fix']['mode'] == 'own',
                f'W24 pack changed: {pack}')
        if tid in existing:
            require(existing[tid] == row, f'W24 template collision: {tid}')
        else:
            table['root'].append(row)
        for rel, stamp in manifest['files'].items():
            payload = QF.long(root / 'romfs' / rel).read_bytes()
            require(hashlib.sha256(payload).hexdigest() == stamp['sha256'], f'W24 member changed: {rel}')
            require(files.setdefault(rel, payload) == payload, f'W24 file collision: {rel}')
    files[T.OBJTEMP + '.bin'] = T.encode(ts, table)

    _, donor = B.spawner_donor()
    width = len(B.S.name(donor))
    spawners = {name: f'spn_pld_kt_{i:0{width - 11}d}' for i, name in enumerate(locations)}
    specs = [(actor(key), spawners[key], model) for key, (_, _, _, model) in locations.items()]
    files[ASSET], ids = B.build_asset(specs, base=files[ASSET])
    trainer_info = {e['ids']['npc']: [(None, e['trid'], e['court'])] for e in entries}
    B.use_stage(B.TRAINER_STAGE_20)
    files[PLACEMENT], _ = B.build_placement(specs, ids, base=files[PLACEMENT], trainer_info=trainer_info,
                                            battle_npcs=trainer_info)
    ps = schema_at(PLACEMENT)
    table = ps.decode(files[PLACEMENT])
    mine = {actor(key) for key in locations}
    for group in table['values']:
        for row in group['root']:
            if row['id'] in mine:
                for cond in row['appearingConditionList']:
                    for spawner in cond['spawnerObjectInfoList']:
                        spawner['createScenePath'] = E.create_scene_path(AREA)
    files[PLACEMENT] = T.encode(ps, table)
    patch_imported(files, {e['ids']['npc']: e['name_label'] for e in entries}, B.SV_SOURCE)
    files[TRANSFORM], _ = B.build_transform(
        [(spawners[k], xyz, [0.0, math.degrees(yaw), 0.0]) for k, (_, xyz, yaw, _) in locations.items()],
        base=files[TRANSFORM])
    return spawners


def scenes(files, entries, locations, spawners):
    """Spawn container for the area (holder + one leaf) and one battle court per fight; the root links go in at mount."""
    leaf, donor = B.spawner_donor()
    name = f'{AREA}_kt_spawn'
    stem = f'{AREA}/sub_scene/{name}_/{name}'
    holder = f'{AREA}/sub_scene/{name}h_/{name}h'
    E.scene_set(files, holder, B.holder_scene())
    hlink = f'../{name}h_/{name}h.trscn'
    objs = [scene.subscene(hlink)] + [B.spawner_clone(donor, spawners[key], pos, spawners[key], (0., yaw, 0.))
                                      for key, (_, pos, yaw, _) in locations.items()]
    E.scene_set(files, stem, {'label': name, 'default': scene.DEFAULT, 'objects': objs, 'deps': [hlink],
                              'flag': leaf['flag']})
    links = [f'../{stem}.trscn']
    for e in entries:
        pos = locations[e['who']][1]
        court = f'{AREA}/sub_scene/{AREA}_event_battle_area/{e["court"]}_/{e["court"]}'
        E.scene_set(files, court, B.court(e['court'], pos)[0])
    files.update(B.court_container_files(AREA))
    return links


# ------------------------------------------------------------------ story rows
def groups(items, default, suffix):
    """Consecutive lines of one speaker become one text window; returns [(who_key, [labels])]."""
    out = []
    for kind, who, label in items:
        if kind != 'say':
            continue
        key = f'{who or default}_{suffix}'
        if key not in LOCATIONS:
            key = f'{default}_{suffix}'
        if out and out[-1][0] == key:
            out[-1][1].append(label)
        else:
            out.append((key, [label]))
    return out


def rows(bank, battles, locations):
    tl = timeline()
    talk = []
    heal = E.cmd(22, 'DemoPlay', S.HEAL)

    def say(key, labels):
        return E.cmd(3, actor(key), bank.name, bank.msg(*labels), '1')

    def speak(items, default, suffix):
        return [say(k, l) for k, l in groups(items, default, suffix)]

    def row(who, before, after, *commands):
        conds = ([E.on(flag(before))] if before else []) + [E.off(flag(after))]
        branch = E.branch(conds, *commands)
        for existing in talk:                          # one row per actor, one branch per story step
            if existing['params'] == [actor(who)]:
                existing['branches'].append(branch)
                return
        talk.append(E.row(1, [actor(who)], branch))

    def split(items, battle):
        at = next(i for i, item in enumerate(items) if item == ('battle', battle, None))
        return items[:at], items[at + 1:]

    def moved(point, deg):
        return S.move(AREA, point, deg)

    pre_a, post_a = split(tl['0050'], 'sister_01_01')
    row('kieran_a', None, 'arrive', *speak(pre_a, 'kieran', 'a'), heal, E.cmd(23, battles['carmine_a']))
    row('carmine_a', 'arrive', 'village', *speak(post_a, 'carmine', 'a'), E.setflag(flag('village')),
        moved(HALL_LANDING, 180))
    row('caretaker_h', 'village', 'stay', *speak(tl['0060'] + tl['0070'] + tl['0080'], 'caretaker', 'h'), heal,
        E.setflag(flag('stay')))
    row('briar_h', 'stay', 'brief', *speak(tl['0090'], 'briar', 'h'), E.setflag(flag('brief')))
    pre_k, post_k = split(tl['0100'], 'brother_01_01')
    row('kieran_h', 'brief', 'kieran', *speak(pre_k, 'carmine', 'h'), heal, E.cmd(23, battles['kieran_h']))
    row('kieran_h', 'kieran', 'post', *speak(post_k, 'kieran', 'h'), E.setflag(flag('post')), moved(DEN_LANDING, 20))
    den = []
    for kind, value, label in tl['0105']:
        if kind == 'ogre':             # SV: the ogre actor shows, then hides again; hosted by the PLD_KT_OGRE flag edge
            den.append(E.setflag(flag('ogre')) if value else E.cmd(8, flag('ogre'), 'FALSE'))
        elif kind == 'say':
            den.append(say('kieran_d', [label]))
    row('kieran_d', 'post', 'den', *den, E.setflag(flag('den')))
    return B.wrap_prebattle(talk), talk


def result_rows(entries, locations):
    out = []
    for e in entries:
        win = E.setflag(flag('arrive') if e['who'] == 'carmine_a' else flag('kieran'))
        out.append(E.row(12, [e['btl']], E.branch([E.always()], win)))
        pos, yaw = locations[e['who']][1:3]
        out.append(E.row(13, [e['btl']], E.branch([E.always()], E.cmd(61, *(str(v) for v in pos), str(math.degrees(yaw))),
                                                   E.cmd(27, 'BATTLE_LOSE_STAY'))))
    return out


def seeded(talk, key):
    """QA seed: the first row (Kieran at the approach) sets the earlier flags and hops to the scene instead of talking."""
    target, flags = SEEDS[key]
    if target is None:
        return talk
    out = list(talk)
    point, deg = (HALL_LANDING, 180) if target == 'hall' else (DEN_LANDING, 20)
    first = out[0]
    first = dict(first, branches=[E.branch([E.off(flag('arrive'))], *[E.setflag(flag(f)) for f in flags],
                                           S.move(AREA, point, deg))])
    out[0] = first
    return out


def build():
    files = chain_ek5()
    base = dict(files)
    B.use_stage(B.TRAINER_STAGE_20)
    locations = resolved()
    za, entries = actor_rows(locations)
    spawners = equipment(files, za, entries, locations)
    links = scenes(files, entries, locations, spawners)
    bank = Bank()
    battles = {e['key']: e['btl'] for e in entries}
    talk, plain = rows(bank, battles, locations)
    files[TALK], _ = B.build_npc_talk([r['params'][0] for r in talk], base=files[TALK])
    files.update(bank.build(files))
    files[B.L['flags']] = T._append_flags(files[B.L['flags']], [flag(k) for k in FLAG_KEYS], za, 2048)
    current = trigger.rows(files[RESULT])
    default = next(i for i, r in enumerate(current) if r['kind'] in (12, 13) and not r['params'])
    files[RESULT] = trigger.append(files[RESULT], result_rows(entries, locations), before=default)
    files[MAP] = trigger.append(B.build_map_talk(talk, base=files[MAP]), [])
    variants = {}
    for key in SEEDS:
        if SEEDS[key][0] is None:
            continue
        seed = B.wrap_prebattle(seeded(plain, key))
        variants[key] = {'ek5': {MAP: trigger.append(B.build_map_talk(seed, base=base[MAP]), [])}}
        # the seeded table must still hold every later row: rows were built from `plain`, only row 0 differs
    mods = {'ek5': {k: raw for k, raw in files.items() if raw != base.get(k)}}
    report = {'base': BASE.name, 'base_sha256': seal(BASE / 'manifest.json'), 'area': AREA, 'root_links': {AREA: links},
              'flags': [flag(k) for k in FLAG_KEYS], 'flag_version': FLAG_VERSION,
              'events': {s: sum(1 for i in items if i[0] == 'say') for s, items in timeline().items()},
              'event_sources': {s: seal(EVENTS / f'ev-sdc01_{s}.txt') for s in SCENES},
              'battles': {e['key']: {'id': e['btl'], 'source': e['sv_id'], 'court': e['court'], 'team': e['team']}
                          for e in entries},
              'actors': {k: {'xyz': list(v[1]), 'yaw': v[2], 'template': v[3]} for k, v in locations.items()},
              'ogre': 'flag PLD_KT_OGRE set then cleared around sdc01_0105 brother_13..14; visibility host pending (VF_merge.md)',
              'native_verified': False}
    return mods, variants, report


# ------------------------------------------------------------------ stage files
def publish(check=False):
    mods, variants, report = build()
    members = QF._manifest(mods)
    variant_members = {f'{variant}/{key}': stamp for variant, tree in variants.items()
                       for key, stamp in QF._manifest(tree).items()}
    doc = {'kind': 'vf_opening', 'files': members, 'variants': variant_members, 'report': report, 'native_verified': False}
    if check:
        require(read(STAGE / 'manifest.json') == doc, 'VF stage manifest differs from rebuild')
        for key, stamp in members.items():
            mod, rel = key.split('/', 1)
            require(seal(QF._target(STAGE, mod, rel)) == stamp['sha256'], f'VF member changed: {key}')
        for key, stamp in variant_members.items():
            variant, mod, rel = key.split('/', 2)
            require(seal(QF._target(STAGE / 'variants' / variant, mod, rel)) == stamp['sha256'], f'VF variant changed: {key}')
        return doc
    require(not STAGE.exists(), f'VF stage already exists: {STAGE.name}')
    for root, tree in [(STAGE, mods), *((STAGE / 'variants' / key, tree) for key, tree in variants.items())]:
        for mod, files in tree.items():
            for rel, body in files.items():
                target = QF._target(root, mod, rel)
                target.parent.mkdir(parents=True, exist_ok=True)
                with target.open('xb') as stream:
                    stream.write(body)
    (STAGE / 'manifest.json').write_text(json.dumps(doc, indent=1), encoding='utf-8')
    return doc


# ------------------------------------------------------------------ preflight / mount (ST convention: all checks first)
def preflight():
    from ST_open_preflight import _stage_members

    require(not VARIANT or VARIANT in SEEDS, f'unknown VF variant: {VARIANT}')
    V.preflight()                                    # the whole tz-open chain, ST's early mount checks included
    doc = _stage_members(STAGE, QF.long, VARIANT)
    require(doc['report']['base_sha256'] == seal(BASE / 'manifest.json'), 'tz-open-04 changed after VF staged')
    for scene_id, stamp in doc['report']['event_sources'].items():
        require(seal(EVENTS / f'ev-sdc01_{scene_id}.txt') == stamp, f'SI event decode changed: {scene_id}')
    for pack in PACKS.values():
        require((PRIVATE / 'w24/chars3g-full-02' / pack / 'pack-manifest.json').is_file(), f'W24 pack missing: {pack}')
    return doc


def staged(doc):
    files = dict(doc['files'])
    if VARIANT in SEEDS and SEEDS[VARIANT][0]:
        prefix = VARIANT + '/'
        files.update({key[len(prefix):]: stamp for key, stamp in doc['variants'].items() if key.startswith(prefix)})
    for key, stamp in files.items():
        mod, member = key.split('/', 1)
        root = STAGE / 'variants' / VARIANT if VARIANT and VARIANT + '/' + key in doc['variants'] else STAGE
        src = QF._target(root, mod, member)
        require(seal(src) == stamp['sha256'], f'VF staged file changed: {key}')
        yield mod, member, src


def link_area(data, links):
    """Add the spawn container (and the court container, once) to the one mounted copy of the area root."""
    import JY_run as J
    from EA_area_zero_rooms import replace_private

    for path in ce.aliases(ce.root_path(AREA)):
        found = J.holders(data, path)
        require(len(found) == 1, f'{path}: expected one mounted holder, found {[m.name for m in found]}')
        target = Path(E.long_path(found[0] / 'romfs' / path))
        body = target.read_bytes()
        for link in [*links, B.court_container_link(AREA)]:
            if link.encode() not in body:
                body = E.link(body, link)
        replace_private(target, body)


def mount(value, data):
    from W9X_titan import private_write

    doc = preflight()
    report = V.mount(value, data)
    data = Path(data)
    for mod, member, src in staged(doc):
        private_write(QF._target(data, mod, member), src.read_bytes())
    for member, body in T.cast.tables(lambda member: QF._target(data, 'ek5', member).read_bytes()).items():
        private_write(QF._target(data, 'ek5', member), body)   # W24 aliases over the expanded tables, as VB does
    link_area(data, doc['report']['root_links'][AREA])
    return dict(report, vf=STAGE.name, vf_variant=VARIANT or 'walk')


select = T.select


# ------------------------------------------------------------------ specs
def specs():
    from W6C_run import fight

    require(AREA == 'p1_dlc1', 'run --specs with VF_AREA=p1_dlc1: the QA area mount is the W4D p1_dlc1 staging')
    folder = TEMP / 'vf'
    folder.mkdir(exist_ok=True)
    template = TEMP / 'vb' / 'vb-homeroom-a01'
    plan0, spec0 = read(template.with_suffix('.json')), read(template.with_name(template.name + '-spec.json'))
    caps = [13100, 13700, 14100, 14400, 14700, 15000, 15400, 15800, 16200, 16600, 17100]
    what = {
        'arrive': ('Start at the Mossui approach: talk to Kieran (sdc01_0050 lines, heal), Carmine battle sister_01_01 singles '
                   '(Fix-21 pre-battle call, native battle), then PLD_KT_ARRIVE; talk to Carmine for the after-battle lines '
                   'and the hop to the Community Center.', True),
        'hall': ('Seeded at the Community Center (arrive, village set): caretaker talk (0060/0070/0080 text, heal, '
                 'PLD_KT_STAY), then Briar-the-teacher briefing (0090, PLD_KT_BRIEF).', False),
        'kieran': ('Seeded after the briefing: talk to Kieran, 0100 lines, Kieran battle brother_01_01 singles, '
                   'PLD_KT_KIERAN; talk again for the west-to-Loyalty-Plaza lines and the hop to the Dreaded Den.', True),
        'den': ('Seeded at the Dreaded Den: Kieran 0105 lines; PLD_KT_OGRE set then cleared (ogre actor needs the visibility '
                'host, see VF_merge.md); PLD_KT_DEN at the end.', False)}
    paths = []
    for key, (text, battle) in what.items():
        label = f'vf-{key}-a01'
        require(not (RUNS / label).exists() and not (PRIVATE / 'unified-za-qa' / label).exists(),
                f'VF QA label already used: {label}')
        keys = QF._head() + [f'{f}:A:8' for f in range(14040, 15000 if battle else 17190, 56)]
        if battle:
            keys += fight(15050, 17080)
        plan = dict(plan0, label=label, input=','.join(keys), capture_frames=caps)
        plan['fo_host'] = dict(plan0['fo_host'], layers=LAYER)
        plan['w4_area_ingredient'] = {'area': 'p1_dlc1', 'travel_position': list(ground((1139.84, 111.0, -480.0))),
                                      'link_readonly_w4_assets': True}
        env = dict(spec0['env'], VF_VARIANT='' if key == 'arrive' else key, VF_AREA='p1_dlc1')
        pp, sp = folder / (label + '.json'), folder / (label + '-spec.json')
        command = [*spec0['command'][:2], (HERE / 'VF_open.py').as_posix(), pp.as_posix()]
        purpose = (f'Hidden muted VF QA on a private save, {STAGE.name}, scene {key}. {text} Requires the lead-assigned '
                   'TF_GIFT_HOST. See JN_house_hang.md "## VF" and VF_merge.md.')
        pp.write_text(json.dumps(plan, indent=1) + '\n', encoding='utf-8')
        sp.write_text(json.dumps(dict(spec0, label=label, env=env, purpose=purpose, command=command), indent=1) + '\n',
                      encoding='utf-8')
        paths.append(sp.as_posix())
    (TEMP / 'vf-new-specs.txt').write_text('\n'.join(paths) + '\n', encoding='utf-8')
    return len(paths)


def main(argv):
    if argv in (['--stage'], ['--check']):
        doc = publish(check=argv == ['--check'])
        print(STAGE.name, len(doc['files']), 'members', len(doc['variants']), 'variants')
        return 0
    if argv == ['--specs']:
        print(specs(), 'fresh VF specs')
        return 0
    require(len(argv) in (1, 2) and argv[1:] in ([], ['--dry-check']), 'Expected <plan.json> [--dry-check]')
    path = Path(argv[0])
    plan = read(path)
    require(plan['fo_host']['layers'] == LAYER, 'Unexpected VF plan layer')
    doc = preflight()                                          # early: before the runner touches anything
    if argv[1:] == ['--dry-check']:
        report = U.TV.SU.dry_check(plan)
        print(json.dumps({'stage': STAGE.name, 'tv': report['qf'], 'variant': VARIANT,
                          'members': sum(1 for _ in staged(doc)), 'native': False}))
        return 0
    host = os.environ.get('TF_GIFT_HOST', '')
    require(re.fullmatch(r'mh-\d{2,3}', host), 'Set TF_GIFT_HOST to the lead-assigned Orb-aware gift resolver label')
    runner = U.TV.SU.mh17()
    runner.LAYERS['w6c_ingredient'] |= {'VF_open'}
    runner.MODULES[TF.HOST_MODULE] = '[tf-open]'
    runner.run.HOST_JOB, runner.run.HOST_DIR = host, 'za-' + host
    runner.run.INSTALL_LINES[TF.HOST_MODULE] = r'\[tf-open\] installed'
    runner.run.VALUES[TF.HOST_ENV] = {'1'}
    return runner.main([str(path)])


if __name__ == '__main__':
    sys.modules['VF_open'] = sys.modules[__name__]
    raise SystemExit(main(sys.argv[1:]))
