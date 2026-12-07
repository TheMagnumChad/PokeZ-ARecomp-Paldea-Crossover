"""Stage the Z-A event bindings for the Violet Titan victory routes."""

import argparse
from itertools import product
import json
import os
from pathlib import Path
import re
from tempfile import TemporaryDirectory

import UN_titans as un
from W9_archive import Game

HERE, PRIVATE, field = un.HERE, un.PRIVATE, un.field
LABEL = 'uw-klawf-a01'
SLOT = f'paldea-unified-za-{LABEL}'
QA = PRIVATE / 'unified-za-qa' / LABEL
BANK = 'pld_uw'
MOD = 'uw-herba'
PROBE = (9500, 20400, '70009d0114')
ABILITY_LINE = {'IWA': '04', 'HAGANE': '05', 'JIMEN': '06', 'HIKOU': '07', 'DRAGON': '08'}
HERB_LINE = {'IWA': 'a', 'HAGANE': 'b', 'HIKOU': 'c', 'JIMEN': 'd', 'DRAGON': 'e'}
PICNICS = tuple(f'legend_{n:04}' for n in range(20, 61, 10))


def stage_path(private, profile):
    return private / 'un' / f'titans-06-{profile}'


def cmd(code, *params):
    return {'code': code, 'params': list(params)}


def setflag(flag):
    return cmd(8, flag, 'TRUE')


def flag_condition(flag, enabled):
    return {'name': 'flag_condition', 'op': 1 if enabled else 2, 'params': [flag]}


def branch(conditions, commands):
    return {'conds': [conditions], 'cmds': [commands]}


def row(kind, params, branches):
    return {'kind': kind, 'params': params, 'branches': branches}


def picnic_flag(route):
    return f'CROSSOVER_UW_{route["key"]}_PICNIC'


def fed_flag(route):
    return f'CROSSOVER_UW_{route["key"]}_FED'


def script_rows(routes, message, recovery):
    """Bind cave entry to Arven and the feed choice to the exact native menu result."""
    import W25C_menu as menu

    talk, results, menus = [], [], {}
    for index, route in enumerate(routes):
        terminal = route['phases'][-1]
        herb = route['herb_received']
        ride = route['feeding_unlock']
        end = route['recovery_complete']
        picnic = picnic_flag(route)
        fed = fed_flag(route)
        discovery = route['scene_candidate']
        actor = route['scene_dispatch']['talk_actor']
        gate = [flag_condition(terminal['won_flag'], True), flag_condition(end, False)]
        others = [r['recovery_complete'] for r in routes if r is not route]

        def say(scene, suffix, speaker=actor):
            return cmd(3, speaker, BANK, message(scene, f'{scene}_{suffix}'), '1')

        def finish(ordinal):
            return ([cmd(22, 'DemoPlay', recovery), setflag(end)] if ordinal == 4
                    else [setflag(end)])

        branches = []
        for ordinal, scene in enumerate(PICNICS):
            key = menu.key(f'uw_{index}_{ordinal}')
            base = 30200 + index * 20 + ordinal * 2
            menus[key] = {
                'bank': BANK, 'base': base, 'cancel': False, 'speaker': None,
                'prompt': message(scene, f'{scene}_system_02'),
                'options': [message(scene, f'{scene}_select_{n}') for n in ('01', '02')],
            }
            combinations = [
                gate + [flag_condition(name, value) for name, value in zip(others, pattern)]
                for pattern in product((False, True), repeat=len(others)) if sum(pattern) == ordinal
            ]
            ask = cmd(22, menu.HOST, key)
            announce = say(scene, f'system_{ABILITY_LINE[route["key"]]}', '')
            found = say(scene, 'friend_03' if ordinal < 3 else 'friend_02')
            for conditions in combinations:
                branches.extend([
                    branch(conditions + [flag_condition(fed, True)], finish(ordinal)),
                    branch(conditions + [flag_condition(picnic, True)], [ask]),
                    branch(conditions + [flag_condition(herb, True)], [
                        say(scene, 'friend_06'), setflag(picnic), ask,
                    ]),
                    branch(conditions, [
                        say(discovery, 'friend_01'), say(discovery, 'friend_05'),
                        say(scene, 'friend_01'), found, say(scene, f'friend_{HERB_LINE[route["key"]]}'), setflag(herb),
                        say(scene, 'friend_06'), setflag(picnic), ask,
                    ]),
                ])
            feed = [say(scene, 'legend_04' if ordinal < 4 else 'legend_03', ''),
                    announce, setflag(ride), setflag(fed), *finish(ordinal)]
            results.append(row(10, [menu.HOST, str(base)], [
                branch(c + [flag_condition(herb, True), flag_condition(picnic, True),
                            flag_condition(fed, False)], feed) for c in combinations
            ]))
        talk.append(row(1, [actor], branches))
        route['scene_dispatch']['native_binding'] = {
            'win': [20, terminal['boss']], 'talk': [1, actor], 'feed': menu.HOST,
            'picnic_flag': picnic, 'fed_flag': fed, 'fifth_recovery_demo': recovery,
        }
    return talk, results, menus


def message_files(game, keys):
    from EK5_stage import LANGS
    from W17_msg import Msg, write_dat, write_tbl
    from W7S_convert import LIVE_VERIFIED, convert_units, za_census

    census, _ = za_census()
    allowed = (set(census) | LIVE_VERIFIED) - {0x0101}
    stems = sorted({scene for scene, _ in keys.values()})
    paths = [f'message/dat/{lang}/{stem}.{ext}' for lang in LANGS
             for stem in [*('script/' + s for s in stems), 'common/monsname'] for ext in ('dat', 'tbl')]
    owners = game.owners(paths)

    def bank(lang, stem):
        pair = [f'message/dat/{lang}/{stem}.{ext}' for ext in ('dat', 'tbl')]
        return Msg(*(game.read(path, owners[path][0]) for path in pair))

    result = {}
    for lang in LANGS:
        source = {stem: bank(lang, 'script/' + stem) for stem in stems}
        miraidon, _ = bank(lang, 'common/monsname').get('MONSNAME_999')
        lines = []
        for scene, name in keys.values():
            entry = source[scene].get(name)
            if entry is None:
                raise ValueError(f'Missing UW message: {lang}/{scene}/{name}')
            units, _ = entry
            expanded = []
            i = 0
            while i < len(units):
                if units[i] == 0x10 and i + 2 < len(units):
                    end = i + 2 + units[i + 1]
                    expanded.extend([c for c in miraidon if c] if units[i + 2] == 0x0101 else units[i:end])
                    i = end
                else:
                    expanded.append(units[i])
                    i += 1
            lines.append((convert_units(expanded, allowed)[0], 0))
        dat, tbl = write_dat(lines), write_tbl([*keys, f'msg_{BANK}_max'])
        if not Msg(dat, tbl).roundtrip_ok(dat, tbl):
            raise ValueError(f'Bad UW bank round trip: {lang}')
        target = f'ik_message/dat/{lang}/script/{BANK}'
        result.update({target + '.dat': dat, target + '.tbl': tbl})
    return result


def build(private, routes):
    import W25C_menu as menu
    import W6C_build as za
    import W6C_trigger as trigger
    from UW_recovery import DEMO_ID, build_demo
    from PG_progression import insert

    keys = {}

    def message(scene, name):
        key = f'msg_{BANK}_{name}'
        if keys.setdefault(key, (scene, name)) != (scene, name):
            raise ValueError(f'Message collision: {key}')
        return key

    talk, results, menus = script_rows(routes, message, DEMO_ID)
    table = za.build_map_talk(talk)
    table = insert(table, results, 10)
    decoded = trigger.rows(table)
    for event in [*talk, *results]:
        if [r for r in decoded if r['kind'] == event['kind'] and r['params'] == event['params']] != [event]:
            raise ValueError(f'UW trigger readback failed: {event["params"]}')
    event = menu.patch(menu.read_stock(), menus)
    menu.check(event, menus)
    files = {za.MAP_TRIGGER: table, za.NPC_TALK: za.build_npc_talk([r['params'][0] for r in talk])[0],
             menu.EVENT: event}
    with Game('violet') as game:
        files.update(build_demo(game, private, message))
        files.update(message_files(game, keys))
    return files


def stage(private, profile):
    from W7_sv_registration import append_rows

    base = un.stage_path(private, profile)
    if not base.exists():
        un.seal(private, profile)
    base, manifest, _, stamp = un.check(private, profile)
    out = stage_path(private, profile)
    if out.exists():
        return check(private, profile)[0]

    inherited = {row['relative_file']: row for row in manifest['files']}
    routes = json.loads(un.read_member(base, inherited['routes.json']))
    changes = {f'mods/{MOD}/romfs/{logical}': body for logical, body in build(private, routes).items()}
    flags, = [row for row in inherited.values() if row.get('logical_path') == un.FLAGS]
    markers = [flag for route in routes for flag in (picnic_flag(route), fed_flag(route))]
    changes[flags['relative_file']] = append_rows(un.read_member(base, flags), markers)
    changes['routes.json'] = field.jbytes(routes)

    entries = dict(inherited)
    for name, body in changes.items():
        entries[name] = {'relative_file': name, 'size': len(body), 'sha256': field.digest(body)}
        if name.startswith('mods/'):
            entries[name]['logical_path'] = name.split('/romfs/', 1)[1]
    inventory = sorted(entries.values(), key=lambda row: row['relative_file'])
    logicals = [row['logical_path'] for row in inventory if 'logical_path' in row]
    if len(logicals) != len(set(logicals)):
        raise ValueError('UW overlays two versions of the same RomFS member')
    revised = dict(manifest, kind='uw-titan-herba-qa', un_manifest_sha256=stamp, files=inventory)
    out.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix='uw-', dir=out.parent) as scratch:
        root = Path(scratch) / 'seal'
        for entry in [*inventory, *manifest['scene_sources']]:
            name = entry['relative_file']
            target = root / name
            if name in changes:
                field.private_write(target, changes[name])
            else:
                target.parent.mkdir(parents=True, exist_ok=True)
                os.link(base / name, target)
        field.private_write(root / 'overlay-manifest.json', field.jbytes(revised))
        read_stage(root, profile, stamp)
        root.rename(out)
    return out


def read_stage(out, profile, base_sha):
    import W6C_trigger as trigger
    from W7_sv_registration import rows

    raw = (out / 'overlay-manifest.json').read_bytes()
    manifest = json.loads(raw)
    if (manifest['kind'], manifest['profile'], manifest['un_manifest_sha256']) != (
        'uw-titan-herba-qa', profile, base_sha
    ):
        raise ValueError('Unexpected UW stage or UN base')
    files = {}
    for entry in [*manifest['files'], *manifest['scene_sources']]:
        payload = un.read_member(out, entry)
        key = entry.get('logical_path', entry['relative_file'])
        if key in files:
            raise ValueError(f'Duplicate UW inventory path: {key}')
        if key in (un.FLAGS, un.RESULT, 'routes.json'):
            files[key] = payload
        else:
            files[key] = None
    routes = json.loads(files['routes.json'])
    flags = set(rows(files[un.FLAGS])[1])
    results = {r['params'][0]: r['branches'] for r in trigger.rows(files[un.RESULT])
               if r['kind'] == 20 and r['params']}
    for route in routes:
        terminal = route['phases'][-1]
        writes = results[terminal['boss']][0]['cmds'][0]
        if writes != [cmd(9, route['clear_work'], '1'), setflag(terminal['won_flag'])]:
            raise ValueError(f'Unexpected W9 terminal result for {route["key"]}')
        if not {picnic_flag(route), fed_flag(route), route['feeding_unlock'], route['herb_received'],
                route['recovery_complete'], terminal['won_flag']} <= flags:
            raise ValueError(f'Missing W7 flag for {route["key"]}')
    return manifest, field.digest(raw)


def check(private, profile):
    _, _, stock, stamp = un.check(private, profile)
    out = stage_path(private, profile)
    manifest, digest = read_stage(out, profile, stamp)
    return out, manifest, stock, digest


def mount(value, data):
    return un.mount_stage(value, data, QA, check(PRIVATE, 'stock'))


def write_spec():
    if QA.exists() or (PRIVATE / 'runs' / SLOT).exists():
        raise ValueError('UW QA slot label already used')
    _, _, _, stamp = check(PRIVATE, 'stock')
    plan = json.loads((HERE / f'UN_{un.LABEL}.json').read_bytes())
    plan['label'] = LABEL
    del plan['un_titans']
    plan['uw_titans'] = {'manifest_sha256': stamp}
    plan['stop_frame'] = 20600
    plan['capture_frames'] = [*plan['capture_frames'][::2], 17150, 17600, 18300, 19000, 19800, 20400]
    plan['input'] += ''.join(f',{frame}:A:10' for frame in range(17200, 20400, 120))
    plan_path = HERE / f'UW_{LABEL}.json'
    spec_path = HERE / f'UW_{LABEL}-spec.json'
    plan_path.write_bytes(field.jbytes(plan))
    spec_path.write_bytes(field.jbytes({
        'label': SLOT, 'cwd': HERE.as_posix(), 'timeout_seconds': 2400,
        'purpose': 'Hidden muted Klawf field KO, Arven Herba dialogue, and Dash unlock replay.',
        'qa_checks': [
            'Capture both Klawf field knockouts. Require exactly one native command-8 true write to each '
            'distinct phase-win flag, in order and after the corresponding KO.',
            'Show Arven and Herba dialogue, then accept the first picnic menu choice. '
            'Require food and picnic marker writes after the second boss result.',
            'Require Dash true after the picnic marker and EVENT_END after Dash. '
            'A RomFS table read or a visual KO alone does not pass.',
        ],
        'command': [field.PY, '-B', Path(__file__).as_posix(), 'run', plan_path.as_posix()],
        'env': {'FT_BC': 'on', 'W4T_IDX': 'keep'},
    }))
    return spec_path


def verify_trace(log, route):
    from W7S_beat1 import fnv

    flags = [p['won_flag'] for p in route['phases']] + [
        route['herb_received'], picnic_flag(route), route['feeding_unlock'], fed_flag(route),
        route['recovery_complete'],
    ]
    writes = list(re.finditer(r'^\[var\] f(\d+) g 700610df00 lr 7000487a28 hash ([0-9a-f]{16}) '
                              r'val 0*1[ \t\r]*$', log, re.M))
    frames = {}
    latest = -1
    for flag in flags:
        matched = [hit for hit in writes if hit[2] == f'{fnv(flag):016x}']
        if len(matched) != 1 or not PROBE[0] < int(matched[0][1]) < PROBE[1]:
            raise ValueError(f'Expected one in-window native command-8 true write for {flag}: '
                             f'{[hit[1] for hit in matched]}')
        hit, = matched
        if hit.start() <= latest:
            raise ValueError(f'Native Klawf flag written out of order: {flag}')
        latest = hit.start()
        frames[flag] = int(hit[1])
    if frames[flags[0]] >= frames[flags[1]]:
        raise ValueError('Klawf phase wins must happen on distinct frames in order')
    return frames


def run(plan_path):
    import run_unified_za_qa as qa

    plan = json.loads(plan_path.read_bytes())
    if plan['label'] != LABEL:
        raise ValueError('Expected the fresh UW Klawf plan')
    qa.LAYERS['uw_titans'] = 'UW_titans'
    if result := qa.main(plan_path, profile_var=PROBE):
        return result
    root = stage_path(PRIVATE, 'stock')
    routes = json.loads((root / 'routes.json').read_bytes())
    route, = [r for r in routes if r['key'] == 'IWA']
    frames = verify_trace((QA / 'game.log').read_text(encoding='utf-8', errors='replace'), route)
    field.private_write(QA / 'uw-flag-trace.json', field.jbytes(frames))
    print('UW native Klawf result, Herba picnic and Dash write trace passed')
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command', choices=('stage', 'check', 'spec', 'run'))
    parser.add_argument('plan', nargs='?', type=Path)
    parser.add_argument('--private', type=Path, default=PRIVATE)
    parser.add_argument('--profile', choices=('stock', 'compass'), default='stock')
    args = parser.parse_args()
    if args.command == 'run':
        return run(args.plan)
    if args.command == 'spec':
        print(write_spec())
    elif args.command == 'stage':
        print(stage(args.private, args.profile))
    else:
        root, manifest, _, digest = check(args.private, args.profile)
        print(root, len(manifest['files']), digest)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
