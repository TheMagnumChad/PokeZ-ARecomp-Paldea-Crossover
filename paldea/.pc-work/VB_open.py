"""Stage and mount Academy choices, classroom actors, and the W19 Tera Orb."""

import json
import os
import re
import sys
from pathlib import Path

import DT_town_npcs as town
import UY_open as U
import UR_materials as items
from W19_items import ORB_SLOT, ORB_SV, icon_path

T, S, E, QF = U.T, U.S, U.E, U.QF
build_uy = U.build
effective_uy = U.effective
STAGE = U.PRIVATE / 'tz-open-06'
BASE = U.PRIVATE / 'tz-open-03'
ITEMS = U.PRIVATE / 'w19/vb/items-07'
LAYER = {'w6c_ingredient': 'VB_open'}
CAST_SOURCE = ('world/scene/parts/event/event_scenario/main_scenario/'
               'common_0240_/common_0240_always_0.trsog')
CAST_SHA = 'ad8ba9667c518d7f3b3d09e7a0311911f2051d03a04382804b59cd2b8669bb93'
PREFIX = 'event_npc_common_0240_'


def classroom():
    raw = T.du.source.resolve([CAST_SOURCE])[CAST_SOURCE][1]
    U.require(raw and T.du.ce.digest(raw) == CAST_SHA, 'SV classroom cast source changed')
    models = town.model_map()
    locations, packs, lines = {}, {}, {}
    for obj in T.du.scene.parse(raw)['objects']:
        if obj['type'] != 'trinity_ObjectTemplate':
            continue
        key = T.du.towns.root_name(obj).removeprefix(PREFIX)
        if key != 'rival' and not key.startswith('student_'):
            continue
        actor, = town.humans(obj)
        pack, template = models[actor['descriptor'], actor['appearance']]
        key = 'class_' + key
        locations[key] = (S.CLASS, actor['xyz'], actor['yaw'], template)
        packs[template] = pack
        for line in actor['lines']:
            if line['kind'] == 'talk' and line['bank'] == 'common_0240':
                lines[key] = line['label'].removeprefix('common_0240_')
    U.require(len(locations) == 23 and len(lines) == 6, 'SV classroom cast or talk count changed')
    return locations, packs, lines


def commands(row):
    group, = row['branches'][0]['cmds']
    return group


def revise_rows(original, lines):
    def rows(bank, battles, links):
        talk, choices, menus = original(bank, battles, links)
        by_actor = {row['params'][0]: row for row in talk if row['kind'] == 1}

        def say(who, scene, *labels):
            return U.say(bank, who, scene, *labels)

        def choice(scene, prompt, options, base, arms):
            name = S.menu.key(f'tz_{scene}_{prompt}')
            U.require(name not in menus, f'Menu already exists: {name}')
            msg = lambda label: bank.msg(f'common_{scene}_{label}')
            menus[name] = {'prompt': msg(prompt), 'options': [msg(label) for label in options],
                           'bank': bank.name, 'speaker': None, 'base': base, 'cancel': False}
            for i, body in enumerate(arms):
                if body:
                    choices.append(E.row(10, [S.menu.HOST, str(base + i)], E.branch([E.always()], *body)))
            return E.cmd(22, S.menu.HOST, name)

        def line_index(group, scene, label):
            prefix = f'msg_pld_tz_common_{scene}_{label}'
            index, = (i for i, cmd in enumerate(group) if cmd['code'] == 3 and
                      cmd['params'][2].split('__p')[0] == prefix)
            return index

        group = commands(by_actor[S.actor('penny')])
        U.require(group[-1] == E.setflag(S.flag('penny')), 'Penny help flag moved')
        group[-1] = choice('0225', 'botanl_02', ('select_01', 'select_02'), 29450, [[group[-1]], []])

        group = commands(by_actor[S.actor('star_b')])
        at = line_index(group, '0225', 'rival_02')
        group[at:] = [say('stairs', '0225', 'rival_02'),
                      choice('0225', 'rival_03', ('select_03', 'select_04'), 29460,
                             [[say('stairs', '0225', 'rival_04', 'rival_05'), *group[at + 1:]]] * 2)]

        rival, early, questioner = 'class_rival', 'class_student_m_a', 'class_student_m_k'
        group = commands(by_actor[S.actor('class')])
        at = line_index(group, '0240', U.FIRST[0])
        goal = group[at + 1]
        second = choice('0240', 'student_m_02', ('select_06', 'select_07', 'select_08', 'select_14'), 29480,
                        [[say(questioner, '0240', 'student_m_03'), say('class', '0240', 'teacher_07'),
                          say(rival, '0240', 'rival_01', 'rival_02'), goal]] * 4)
        first = choice('0240', 'teacher_04', ('select_01', 'select_02'), 29470,
                       [[say(early, '0240', reply), say('class', '0240', 'teacher_05', 'teacher_06'),
                         say(questioner, '0240', 'student_m_01'), second] for reply in ('student_03a', 'student_03b')])
        group[at:] = [say(early, '0240', 'student_06'), say('class', '0240', 'teacher_00', 'teacher_01'),
                      say('class_student_f_b', '0240', 'student_07'), say('class', '0240', 'teacher_02'),
                      say(early, '0240', 'student_01', 'student_02'), say('class', '0240', 'teacher_03'), first]
        for row in choices:
            if row['params'] not in ([S.menu.HOST, str(U.MENU_BASE + i)] for i in range(3)):
                continue
            group = commands(row)
            group[0]['params'][0] = S.actor(rival)
            at = line_index(group, '0240', U.AFTER[0])
            group[at:at + 1] = [say('class', '0240', *U.AFTER[:-1]), say(early, '0240', U.AFTER[-1])]
        for who, label in lines.items():
            talk.append(E.row(1, [S.actor(who)], E.branch([E.always()], say(who, '0240', label))))
        return talk, E.w.wrap_prebattle(choices), S.menu.mark_prebattle(menus, choices)
    return rows


def build():
    locations, packs, lines = classroom()
    actor_rows, patched_rows, grants = T.actor_rows, U.patched_rows, U.GRANTS
    material_grants = U.K.MATERIAL_GRANTS

    def actors():
        za, battles, current = actor_rows()
        U.require(not current.keys() & locations.keys(), 'VB classroom actor collision')
        return za, battles, current | locations

    T.actor_rows = actors
    original_packs = T.PACKS
    T.PACKS = original_packs | packs
    U.patched_rows = lambda original: revise_rows(patched_rows(original), lines)
    U.GRANTS = 'host'
    U.K.MATERIAL_GRANTS = False
    try:
        mods, variants, report = build_uy()
    finally:
        T.actor_rows, T.PACKS, U.patched_rows, U.GRANTS = actor_rows, original_packs, patched_rows, grants
        U.K.MATERIAL_GRANTS = material_grants
    report['vb'] = {'base': BASE.name, 'base_sha256': U.seal(BASE / 'manifest.json'),
                    'items_sha256': U.seal(ITEMS / 'manifest.json'), 'cast_source_sha256': CAST_SHA,
                    'cast': sorted(locations), 'native_verified': False}
    return mods, variants, report


def effective():
    files, variants = effective_uy()
    base = U.read(BASE / 'manifest.json')
    return files | base['files'], variants | base['variants']


def publish(check):
    saved = U.STAGE, U.build, U.effective
    U.STAGE, U.build, U.effective = STAGE, build, effective
    try:
        return U.publish(check)
    finally:
        U.STAGE, U.build, U.effective = saved


def orb_items():
    manifest = U.read(ITEMS / 'manifest.json')
    U.require(manifest['kind'] == 'w19-items-07' and manifest['orb_presentation_sv_id'] == ORB_SV,
              'VB W19 Tera Orb stage absent')
    paths = ['W19_item_slots.json',
             *(items.PREFIX + stem + ext for _, stem in items.STEMS for ext in ('.dat', '.tbl')),
             items.PREFIX + icon_path(f'item_{ORB_SLOT:04d}')]
    files = {}
    for path in paths:
        source = ITEMS / path
        U.require(U.seal(source) == manifest['files'][path]['sha256'], f'VB W19 member changed: {path}')
        files[path] = source.read_bytes()
    row, = [row for row in json.loads(files['W19_item_slots.json']) if row['sv_item'] == ORB_SV]
    U.require(row['za_item'] == ORB_SLOT, 'VB W19 Orb slot changed')
    return [row], files


def preflight():
    from ST_open_preflight import _stage_members

    U.require(U.K.GRANTS == 'flags' and U.STAGE == BASE, 'VB mounts the sealed flags-only UK and UY parents')
    U.preflight()
    doc = _stage_members(STAGE, QF.long, T.VARIANT)
    for root, key in ((BASE, 'base_sha256'), (ITEMS, 'items_sha256')):
        U.require(U.seal(root / 'manifest.json') == doc['report']['vb'][key], f'VB dependency changed: {root.name}')
    orb_items()
    return doc


def staged(doc):
    stage = U.STAGE
    U.STAGE = STAGE
    try:
        return list(U.staged(doc))
    finally:
        U.STAGE = stage


def mount(value, data):
    from W9X_titan import private_write

    doc = preflight()
    report = U.mount(value, data)
    data = Path(data)
    for mod, member, source in staged(doc):
        private_write(QF._target(data, mod, member), source.read_bytes())
    # The new classroom tables supersede TZ's staged tables. Reapply the
    # lower mount's W24 aliases to these expanded tables.
    for member, body in T.cast.tables(lambda member: QF._target(data, 'ek5', member).read_bytes()).items():
        private_write(QF._target(data, 'ek5', member), body)
    items.mount(data, orb_items())
    return dict(report, vb=STAGE.name)


select = T.select


def specs():
    folder = U.TEMP / 'vb'
    folder.mkdir(exist_ok=True)
    paths = []
    for key in U.SPECS:
        label = f'vb-{key}-a03'
        U.require(not (U.RUNS / label).exists() and not (U.PRIVATE / 'unified-za-qa' / label).exists(),
                  f'VB QA label already used: {label}')
        source = U.TEMP / 'uy' / f'uy-{key}-a01'
        plan = U.read(source.with_suffix('.json'))
        spec = U.read(source.with_name(source.name + '-spec.json'))
        plan['label'], plan['fo_host']['layers'] = label, LAYER
        pp, sp = folder / (label + '.json'), folder / (label + '-spec.json')
        if key == 'orb':
            # Keep the inherited battle attempts through f16375, then open Bag
            # from the field and sweep its tabs within the shared frame cap.
            field = [tap for tap in plan['input'].split(',') if int(tap.split(':', 1)[0]) <= 16375]
            tabs = list(range(16680, 17101, 70))
            plan['input'] = ','.join([*field, '16420:X:8', '16500:DOWN:8', '16580:A:8',
                                      *(f'{frame}:R:6' for frame in tabs), '17115:DOWN:55'])
            plan['capture_frames'] = sorted({*plan['capture_frames'], *(frame + 26 for frame in tabs)})
        purpose = ('Seed at the Mesagoza stairs after the first grunt. Verify the Orb and Tera permission flags, '
                   'gift resolution to item 2714, and one localized Orb with its icon in Key Items after battle.'
                   if key == 'orb' else
                   'Seed in Class 1-A after the lobby. Verify the cast at SV positions, both flavour prompts, '
                   'the first goal reply flag, and the path to the office.')
        spec.update(label=label, purpose=f'Hidden muted {STAGE.name} QA on a private save. {purpose} '
                    'Requires the lead-assigned Orb-aware TF_GIFT_HOST.',
                    command=[*spec['command'][:2], Path(__file__).resolve().as_posix(), pp.as_posix()])
        for path, doc in ((pp, plan), (sp, spec)):
            path.write_text(json.dumps(doc, indent=1) + '\n', encoding='utf-8')
        paths.append(sp.as_posix())
    (U.TEMP / 'vb-new-specs.txt').write_text('\n'.join(paths) + '\n', encoding='utf-8')
    return len(paths)


def main(argv):
    if argv in (['--stage'], ['--check']):
        doc = publish(check=argv == ['--check'])
        print(STAGE.name, len(doc['files']), 'members', len(doc['variants']), 'variants')
        return 0
    if argv == ['--specs']:
        print(specs(), 'fresh VB specs')
        return 0
    U.require(len(argv) in (1, 2) and argv[1:] in ([], ['--dry-check']), 'Expected <plan.json> [--dry-check]')
    path = Path(argv[0])
    plan = U.read(path)
    U.require(plan['fo_host']['layers'] == LAYER, 'Unexpected VB layer')
    doc = preflight()
    if argv[1:] == ['--dry-check']:
        U.TV.SU.dry_check(plan)
        print(STAGE.name, len(staged(doc)), 'sealed members checked')
        return 0
    host = os.environ.get('TF_GIFT_HOST', '')
    U.require(re.fullmatch(r'mh-\d{2,3}', host), 'Set TF_GIFT_HOST to the built Orb-aware host label')
    runner = U.TV.SU.mh17()
    runner.LAYERS['w6c_ingredient'].add('VB_open')
    runner.run.HOST_JOB, runner.run.HOST_DIR = host, 'za-' + host
    for module, env, log in ((U.TF.HOST_MODULE, U.TF.HOST_ENV, 'tf-open'), ('uy-orb', 'LARECOMP_UY_ORB', 'uy-orb')):
        runner.MODULES[module] = f'[{log}]'
        runner.run.INSTALL_LINES[module] = rf'\[{log}\] installed'
        runner.run.VALUES[env] = {'1'}
    return runner.main([str(path)])


if __name__ == '__main__':
    sys.modules['VB_open'] = sys.modules[__name__]
    raise SystemExit(main(sys.argv[1:]))
