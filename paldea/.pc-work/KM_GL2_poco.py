"""GL2: GL's W11-filtered Poco carrier on the W4T st02 world (p1_wrlv), run once at noon and once at night.

GL's stage registers area p1_0501. GL2 renames it to p1_wrlv (equal width, so the scenes are byte renames), keeps
the zone p1_wrlv_wild_w501 in W5R's convention and links its container from the p1_wrlv roots (W9X.patch_root).
Positions are unchanged (SV frame; p1_0501 and the seamless world share it).

All nine GL-filtered rows draw Violet ordinals with phase mask 15, so by themselves they cannot show a time gate.
GL2 therefore turns three of W5R's nearby Fletchling control points into a time-gate FIXTURE: Violet ordinal 69
(Espeon, mask 7) and 70 (Umbreon, mask 8) with the W11 conditions. These are not their Violet habitats.
Expected: noon shows Espeon and no Umbreon; night shows Umbreon and no Espeon.

Clock: the private save copy's field-seconds record (DQ_capture) is rewritten in main and backup. Noon uses the
post-dawn mh-smk-play-09 save (a Royale-night save forces dawn when moved to day); night uses lumiose-open-01.

  GL2_poco.py build           stage private/GL/poco-02 (never overwrites)
  GL2_poco.py check [plans]   rebuild and compare, verify roots/seeds/host; no mount, no game
  GL2_poco.py spec            write both controls, slot specs and D:/Games/Paldea/temp/gl-ready.txt
  GL2_poco.py run <plan>      lead slot (host mh-08: w5r-lottery + w11-bc)
  GL2_poco.py summary <qa>    re-read a run folder
"""
import argparse
from copy import deepcopy
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import sys
from tempfile import NamedTemporaryFile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True

PRIVATE = Path('D:/Games/Paldea/pc-agent-20261114/private')
QA = PRIVATE / 'unified-za-qa'
SOURCE = PRIVATE / 'GL/zone'
STAGE = PRIVATE / 'GL/poco-02'
READY = Path('D:/Games/Paldea/temp/gl-ready.txt')
PY = 'C:/Users/sjbel/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe'

AREA, OLD_AREA, MOD, LAYER = 'p1_wrlv', 'p1_0501', 'gl2-poco', 'gl2_ingredient'
ZONE, CARRIER = f'{AREA}_wild_w501', 'w501'
ARRIVAL = (2662.0, 11.27, -753.0)       # ground 9.77 + 1.5; gated points at 11, 23 and 36 m
GATE_OBJECTS = ('spn_p0501_w01_v01_022', 'spn_p0501_w01_v01_032', 'spn_p0501_w01_v01_052')
GATES = ((69, 196, 7, 'Espeon'), (70, 197, 8, 'Umbreon'))     # Violet ordinal, devNo, phase mask, name
TEMPLATE = 'ect_ao_100000_024_15_16'
EZ_SHA = 'ee83dab4440c9bb60f2829d4a236bafae73be53ae727a78afaef62f199104688'
DELTA = PRIVATE / 'GI2/ge-delta-01'
HOST = 'mh-08'
ENV = {'LARECOMP_CLOCK_START': '1796040000', 'LARECOMP_QA_BC_WRLD': '1', 'LARECOMP_W5R_ZONE_LOTTERY': '1'}

# phase -> (label, runner seed key, seed, pinned main sha256, hour written)
PHASES = {
    'noon': ('k0l', 'qa_save_seed', 'mh-smk-play-09', None, 10.0),   # seed sha pinned into the control
    'night': ('k0m', 'supplied_save_seed', 'lumiose-open-01',
              '668dd40e7946ea42539ea807ee5a985231266d83a32429752a578f5a3f93dc0d', 21.0),
}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(raw):
    return sha256(raw).hexdigest()


def jbytes(value):
    return (json.dumps(value, indent=2) + '\n').encode('utf-8')


def seed_dir(phase):
    _, key, seed, _, _ = PHASES[phase]
    return (QA / '_supplied-saves' / seed if key == 'supplied_save_seed' else QA / seed) / 'save' / 'save_0'


# ------------------------------------------------------------------ stage
def build():
    import W4_scene_write as scenes
    import W5R_build as w5r
    import W9_boss_build as B
    from AO_build_spawns import time_blocks, regions
    from W9_archive import Game
    from W9_flat import Schema
    from W9_flat_write import encode
    from W11_spawn_filters import eligibility

    source = SOURCE / 'romfs'
    files = {}
    table_names = {w5r.TABLE_PATHS[k] + '.bin': k for k in w5r.TABLE_PATHS}
    schemas, trees = {}, {}
    for path in sorted(p for p in source.rglob('*') if p.is_file()):
        logical = path.relative_to(source).as_posix()
        if logical in table_names:
            key = table_names[logical]
            schemas[key] = Schema((B.ZA / (w5r.TABLE_PATHS[key] + '.bfbs')).read_bytes())
            trees[key] = schemas[key].decode(path.read_bytes(), enum_names=False)
            continue
        require(logical.endswith('.trscn') and f'/{OLD_AREA}/sub_scene/' in logical, f'Unexpected GL member {logical}')
        body = path.read_bytes().replace(OLD_AREA.encode(), AREA.encode())
        scenes.parse(body)
        files[logical.replace(OLD_AREA, AREA)] = body
    require(set(trees) == set(w5r.TABLE_PATHS) and len(files) == 12, 'The GL stage inventory changed')

    # W11 masks of the player's Violet roster
    with Game('sv', source=w5r.SV_SOURCE) as game:
        roster = regions(game, ['paldea'])[0]['paldea'][1]
    require(w5r.SV_SOURCE.edition == 'violet', 'GL2 is pinned to the Violet fixture')
    masks = {row['ordinal']: row['phase_mask'] for row in eligibility(roster, 'violet')}
    for ordinal, species, mask, _ in GATES:
        require(roster[ordinal]['devid'] == species and masks[ordinal] == mask, f'Violet ordinal {ordinal} changed')

    # zone tables -> p1_wrlv
    wzd, = [r for r in w5r.rows_of(trees['wzd']) if r['zoneId'] == CARRIER]
    require(wzd['areaSceneName'] == OLD_AREA, 'GL zone row changed')
    wzd['areaSceneName'] = AREA
    fwz, = [r for r in w5r.rows_of(trees['fwz']) if r['zoneID'] == CARRIER]
    fwz['areaInfo']['subAreaName'] = 'PLACENAME_p1_wrld'

    # spawners: rename the holder, check GL's nine W11 rows, add the fixture gate on three controls
    encounters = {r['id']: r for r in w5r.rows_of(trees['encount'])}
    added = []
    for ordinal, species, _, _ in GATES:
        row = deepcopy(encounters[TEMPLATE])
        row.update(id=f'ect_gl2_{ordinal:03}', devNo=species, formNo=0)
        added.append(row)
    w5r.append_rows(trees['encount'], added, 'id', TEMPLATE)

    objects, filtered, gated, renamed = {}, [], [], 0
    for row in w5r.rows_of(trees['spawner']):
        infos = row['appearanceSpawnerObjectInfoList']
        names = [o['objectName'] for o in infos]
        if not names[0].startswith('spn_p0501_'):
            continue
        for info in infos:
            require(info['createScenePath'] == f'{OLD_AREA}_wild_{CARRIER}_pokemon_object', 'GL holder changed')
            info['createScenePath'] = f'{ZONE}_pokemon_object'
            renamed += 1
        entries = row['encountDataInfoList']
        if entries[0]['encountDataId'].startswith('ect_ao_'):
            for entry in entries:
                ordinal = int(re.match(r'ect_ao_100000_(\d{3,})_', entry['encountDataId'])[1])
                require(masks[ordinal] == 15 and entry['appearedTimeCondition'] == 0
                        and entry['activationCondition'] == w5r.FORCE,    # the schema's decoded defaults
                        'A GL row is no longer all-day; review the fixture plan')
            filtered.append(names[0])
        if names[0] in GATE_OBJECTS:
            base = entries[0]
            entries = []
            for ordinal, _, mask, _ in GATES:
                activation, ui, appeared = time_blocks(mask, None)
                entry = deepcopy(base)
                entry.update(encountDataId=f'ect_gl2_{ordinal:03}', weight=50, activationCondition=activation,
                             activationConditionForUi=ui, appearedTimeCondition=appeared)
                entries.append(entry)
            row['encountDataInfoList'] = entries
            gated.append(names[0])
        objects[names[0]] = [e['encountDataId'] for e in row['encountDataInfoList']]
    require(len(filtered) == 9 and sorted(gated) == sorted(GATE_OBJECTS), 'Unexpected carrier rows')

    positions = {r['Name']: r['Position'] for r in w5r.rows_of(trees['transform']) if r['Name'] in objects}
    for key, tree in trees.items():
        body = encode(schemas[key], tree)
        back = schemas[key].decode(body, enum_names=False)
        require(encode(schemas[key], back) == body, f'{key} round trip failed')
        if key == 'spawner':
            read = {r['appearanceSpawnerObjectInfoList'][0]['objectName']: r['encountDataInfoList']
                    for r in w5r.rows_of(back) if r['appearanceSpawnerObjectInfoList']}
            for name in GATE_OBJECTS:
                got = [json.dumps(e['activationCondition']) for e in read[name]]
                require(len(got) == 2 and 'time_noon_condition' in got[0] and 'time_night_condition' in got[1],
                        f'{name}: time gate lost in the round trip')
        files[w5r.TABLE_PATHS[key] + '.bin'] = body
    for logical, body in files.items():
        require(OLD_AREA.encode() not in body, f'{OLD_AREA} left in {logical}')

    receipt = {
        'kind': 'gl2_poco_timegate', 'stage': STAGE.name, 'mod': MOD, 'area': AREA, 'zone': ZONE,
        'travel_position': list(ARRIVAL), 'runtime_verified': False,
        'gl_filtered_objects_all_day': sorted(filtered),
        'fixture_gate_objects': {n: [positions[n][a] for a in 'XYZ'] for n in GATE_OBJECTS},
        'fixture_gates': [{'ordinal': o, 'devNo': d, 'phase_mask': m, 'species': s} for o, d, m, s in GATES],
        'holder_references_renamed': renamed,
        'files': [{'logical_path': logical, 'relative_file': f'mods/{MOD}/romfs/{logical}', 'size': len(body),
                   'sha256': digest(body)} for logical, body in sorted(files.items())],
    }
    out = {f'mods/{MOD}/romfs/{logical}': body for logical, body in files.items()}
    out['overlay-manifest.json'] = jbytes(receipt)
    return out


def sealed():
    raw = (STAGE / 'overlay-manifest.json').read_bytes()
    receipt = json.loads(raw)
    require(receipt['kind'] == 'gl2_poco_timegate' and receipt['travel_position'] == list(ARRIVAL),
            'Unexpected GL2 stage')
    members = {}
    for row in receipt['files']:
        body = (STAGE / row['relative_file']).read_bytes()
        require((len(body), digest(body)) == (row['size'], row['sha256']), f'GL2 member changed: {row["relative_file"]}')
        members[row['relative_file']] = body
    return receipt, members, digest(raw)


def delta_rows():
    return json.loads((DELTA / 'overlay-manifest.json').read_bytes())['files']


def preflight():
    import W9X_titan as w9x
    import W4_area_mount
    from CH_services import world_roots
    from W17_w12_02 import checked_manifest
    from za_w4_area_layer import route

    receipt, members, stamp = sealed()
    world = json.loads((W4_area_mount.STAGING / AREA / 'overlay' / 'overlay-manifest.json').read_bytes())
    require(world.get('w4v', {}).get('plans', {}).get('w4t', {}).get('revision') == 'w4t-2',
            'p1_wrlv is not the W4T st02 (w4t-2) composition')
    _, roots = world_roots(AREA)
    for name in roots:
        w9x.patch_root((W4_area_mount.STAGING / AREA / 'overlay' / name).read_bytes())
    route(AREA, list(ARRIVAL))
    # no other mounted layer may already provide a carrier path
    mine = {row['logical_path'] for row in receipt['files']}
    others = [r['relative_file'] for r in world['files']]
    others += [r['relative_file'] for r in checked_manifest()[0]['files']]
    others += [r['relative_file'] for r in delta_rows()]
    others += [r['relative_file'] for r in json.loads((PRIVATE / 'w16/EZ-v6-01/overlay-manifest.json').read_bytes())['files']]
    clash = mine & {('/' + rel).split('/romfs/', 1)[-1].lstrip('/') for rel in others}
    require(not clash, f'Another layer already provides {sorted(clash)[:3]}')
    return receipt, members, stamp, roots


# ------------------------------------------------------------------ clock
def retime(raw, hour):
    """DQ_capture.timed_copy without its Poco-only pins: rewrite the field-seconds record and re-sign."""
    from struct import pack
    import DQ_capture as dq

    at, seconds, play, area = dq.save_state(raw)
    body = bytearray(raw[:-32])
    for i, (old, new) in enumerate(zip(pack('<f', seconds), pack('<f', hour * 3600))):
        body[at + i] ^= old ^ new
    result = bytes(body) + dq.signature(body)
    require(dq.save_state(result) == (at, hour * 3600, play, area), 'Private hour failed readback')
    return result


def clock_of(path):
    import DQ_capture as dq

    _, seconds, play, area = dq.save_state(path.read_bytes())
    return {'hour': round(seconds % 86400 / 3600, 3), 'play': play, 'area': area}


def set_clock(out, phase, main_sha):
    """Rewrite main and backup of the private copy only; the seed itself is read and compared."""
    hour = PHASES[phase][4]
    done = {}
    for name in ('main', 'backup'):
        target = out / 'save' / 'save_0' / name
        original = seed_dir(phase) / name
        if name == 'backup' and not original.is_file():
            continue
        raw = target.read_bytes()
        require(target.stat().st_nlink == 1 and not target.samefile(original) and raw == original.read_bytes(),
                f'Expected an independent private copy of {name}')
        require(name != 'main' or digest(raw) == main_sha, 'The pinned seed changed')
        done[name] = {'seed_hour': clock_of(target)['hour'], 'set_hour': hour}
        with NamedTemporaryFile(dir=target.parent, prefix='gl2-', delete=False) as temp:
            temp.write(retime(raw, hour))
        Path(temp.name).replace(target)
    return done


# ------------------------------------------------------------------ mount
def mount(value, data):
    import EZ_w16 as ez
    import FT_light
    import W9X_titan as w9x
    from W17_w12_02 import mount_w12

    receipt, members, stamp, roots = preflight()
    data = Path(data).resolve(strict=True)
    phase = value['phase']
    label = PHASES[phase][0]
    require(data == (QA / label / 'data').resolve(), 'GL2 mounts only its own private QA copy')
    require(value['manifest_sha256'] == stamp and value['travel_position'] == list(ARRIVAL), 'GL2 control is stale')
    require(FT_light.enabled(AREA), 'This replay needs FT_BC=on')

    world = FT_light.mount({'area': AREA, 'travel_position': list(ARRIVAL)}, data, link_readonly_assets=True)
    models = mount_w12(data)
    for item in delta_rows():
        source = DELTA / item['relative_file']
        require(source.stat().st_size == item['size'], f'GE delta changed: {item["relative_file"]}')
        target = data / 'mods/w12-sv-pokemon' / item['relative_file']
        target.parent.mkdir(parents=True, exist_ok=True)
        os.link(source, target)
    ez.di.verified(ez.REV / 'overlay-manifest.json', EZ_SHA)
    ez.mount(data)
    for row in receipt['files']:
        require(not w9x.present(data, row['logical_path']), f'Two layers provide {row["logical_path"]}')
        w9x.private_write(data / row['relative_file'], members[row['relative_file']])
    for name, root in roots.items():
        target = data / name
        raw = target.read_bytes()
        require(digest(raw) == root['sha256'], f'p1_wrlv root differs from its manifest: {name}')
        w9x.private_write(target, w9x.patch_root(raw))
    clock = set_clock(data.parent, phase, value['seed_main_sha256'])
    return {'mode': 'gl2', 'phase': phase, 'w4': world, 'w12': models, 'carrier_files': len(receipt['files']),
            'clock': clock}


# ------------------------------------------------------------------ controls
BOOT = '900:A:10,1850:PLUS:10,2080:Y:10,2280:DOWN:10,2380:DOWN:10,2680:A:10,3010:A:10'   # W4_streamed_world.BOOT
TAPS = ('9200:STICK_LEFT:6,9224:A:8,9260:A:8,9320:STICK_UP:6,9344:A:8,9380:A:8,9440:STICK_RIGHT:6,9464:A:8,'
        '9500:A:8,9560:STICK_DOWN:6,9584:A:8,9620:A:8,9720:A:10,9780:A:10,9840:A:10,9900:A:10,9960:A:10')
LEGS, LEG0, LEG = 8, 10100, 480
STOP = 15800


def inputs():
    out = [BOOT, TAPS]
    for i in range(LEGS):
        t = LEG0 + i * LEG
        out += [f'{t}:ZL:60', f'{t + 90}:STICK_UP:150', f'{t + 300}:RSTICK_LEFT:40']
    out.append('14500:X:10,14800:R:10,15100:A:10')      # native save: the clock witness
    return ','.join(out)


def captures():
    frames = [9150]
    for i in range(LEGS):
        t = LEG0 + i * LEG
        frames += [t + 45, t + 440]
    return frames + [15750]


def control(phase, stamp):
    label, key, seed, pinned, _ = PHASES[phase]
    main_sha = digest((seed_dir(phase) / 'main').read_bytes())
    require(pinned in (None, main_sha), 'The supplied seed changed')
    return {'label': label, 'stop_frame': STOP, 'capture_frames': captures(), 'input': inputs(),
            'trace_reads': True, key: seed,
            LAYER: {'phase': phase, 'manifest_sha256': stamp, 'travel_position': list(ARRIVAL),
                    'seed_main_sha256': main_sha},
            'function_profile': {'frames': [4200, 5600],
                                 'entries': ['7000731f38', '70008ab490', '700036b3d8', '70006ad118', '7000dc621c',
                                             '70002de390', '70005e5a38', '70005e8644']}}


def names(phase):
    label = PHASES[phase][0]
    return HERE / f'GL2_{label}.json', HERE / f'GL2_{label}-spec.json'


def write_specs():
    _, _, stamp, _ = preflight()
    specs = []
    for phase, (label, _, _, _, hour) in PHASES.items():
        require(not (QA / label).exists() and not (PRIVATE / 'runs' / f'paldea-unified-za-{label}').exists(),
                f'{label} already used')
        plan, spec = names(phase)
        plan.write_bytes(jbytes(control(phase, stamp)))
        expect = 'Espeon, no Umbreon' if phase == 'noon' else 'Umbreon, no Espeon'
        spec.write_bytes(jbytes({
            'label': f'paldea-unified-za-{label}',
            'purpose': (f'GL2 {phase}: GL carrier on p1_wrlv (W4T st02, BC5) with the private save clock set to '
                        f'{hour:.0f}:00. Arrive by the Poco carrier, page tutorials, walk a short loop with ZL '
                        f'lock-ons, save. Pass: wild Pokemon visible; fixture points show {expect}; the water rows '
                        'are all-day in Violet and may appear in both; GL2_summary.json clock stays in the phase '
                        'band. Hidden, muted, private save.'),
            'cwd': HERE.as_posix(), 'timeout_seconds': 2400,
            'command': [PY, '-B', (HERE / 'GL2_poco.py').as_posix(), 'run', plan.as_posix()],
            'env': {'PYTHONIOENCODING': 'utf-8', 'FT_BC': 'on', 'W4T_IDX': 'keep', 'LARECOMP_QA_WALL_S': '1500'}}))
        specs.append(spec.as_posix())
    READY.write_text('\n'.join(specs) + '\n', encoding='ascii')
    return specs


# ------------------------------------------------------------------ run
def in_band(phase, hour):
    return 8 <= hour < 16 if phase == 'noon' else hour >= 20 or hour < 4


def summarize(run, phase):
    def read(name):
        path = run / name
        return path.read_text(encoding='utf-8', errors='replace') if path.is_file() else ''

    log, reads = read('game.log'), read('romfs-reads.log')
    draw = re.search(rf'^\[w5r-lottery\] draw (\d+) {AREA} 1 ', log, re.M)
    calls = {}
    for frame, address in re.findall(r'^\[x0\] f(\d+) ([0-9a-f]+) ', log, re.M):
        calls.setdefault(address, []).append(int(frame))
    leaf = f'{ZONE}/{ZONE}_pokemon_spawner_/{ZONE}_pokemon_spawner'
    save = run / 'save' / 'save_0' / 'main'
    clock = clock_of(save) if save.is_file() else None
    frames = run / 'data' / 'build' / 'frames'
    report = {'phase': phase, 'lottery_frame': int(draw[1]) if draw else None, 'spawner_leaf_read': leaf in reads,
              'x0_first_frames': {a: min(f) for a, f in sorted(calls.items())},
              'save_clock': clock, 'clock_in_band': bool(clock) and in_band(phase, clock['hour']),
              'saved_in_area': bool(clock) and clock['area'] == AREA,
              'captures': sum((frames / f'frame_{f:05}.png').is_file() for f in captures()),
              'species': 'review captures'}
    (run / 'GL2_summary.json').write_bytes(jbytes(report))
    print(json.dumps(report), flush=True)
    return report


def host():
    import MH_module_run as mh
    mh.HOST_JOB, mh.HOST_DIR = HOST, f'za-{HOST}'
    return mh


def run(path):
    plan = json.loads(path.read_bytes())
    phase = plan[LAYER]['phase']
    require(plan == control(phase, sealed()[2]) and not (QA / plan['label']).exists(), 'Unexpected or used GL2 control')
    scope = host().runner(ENV)
    scope['LAYERS'][LAYER] = 'KM_GL2_poco'
    out = QA / plan['label']
    report = {}
    try:
        status = scope['main'](path)
    finally:
        if out.is_dir():
            report = summarize(out, phase)
    if status:
        return status
    return int(not (report.get('lottery_frame') and report.get('spawner_leaf_read') and report.get('clock_in_band')))


def check(paths):
    receipt, members, stamp, _ = preflight()
    fresh = build()
    require(fresh.pop('overlay-manifest.json') == (STAGE / 'overlay-manifest.json').read_bytes() and fresh == members,
            'Rebuilt GL2 stage differs from the sealed stage')
    require(host().host_pin() is not None, f'{HOST} receipt missing')
    clocks = {}
    for phase, (_, _, seed, _, hour) in PHASES.items():
        for name in ('main', 'backup'):
            source = seed_dir(phase) / name
            if source.is_file():
                raw = retime(source.read_bytes(), hour)       # in memory only
                require(len(raw) == source.stat().st_size, 'Retimed save changed size')
        clocks[phase] = [seed, clock_of(seed_dir(phase) / 'main')['hour'], hour]
    plans = []
    for path in paths:
        plan = json.loads(Path(path).read_bytes())
        require(plan == control(plan[LAYER]['phase'], stamp), f'{Path(path).name} is stale')
        plans.append(plan['label'])
    print(json.dumps({'ok': True, 'files': len(members), 'stamp': stamp, 'host': HOST, 'clocks': clocks,
                      'plans': plans, 'stop': STOP, 'captures': len(captures())}))


def main():
    cli = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    cli.add_argument('command', choices=('build', 'check', 'spec', 'run', 'summary'))
    cli.add_argument('paths', nargs='*', type=Path)
    args = cli.parse_args()
    if args.command == 'build':
        require(not STAGE.exists(), f'{STAGE} exists; GL2 never overwrites a stage')
        files = build()
        for name, body in files.items():
            target = STAGE / name
            target.parent.mkdir(parents=True, exist_ok=True)
            with target.open('xb') as stream:
                stream.write(body)
        print(STAGE, digest(files['overlay-manifest.json']), len(files))
    elif args.command == 'check':
        check(args.paths)
    elif args.command == 'spec':
        print('\n'.join(write_specs()))
    elif args.command == 'run':
        require(len(args.paths) == 1, 'one plan per slot job')
        return run(args.paths[0])
    else:
        folder = args.paths[0]
        summarize(folder, 'noon' if 'noon' in folder.name else 'night')
    return 0


if __name__ == '__main__':
    sys.exit(main())
