"""Prepare and replay private SM phase probes using the established GL2/LL route."""
import argparse
from collections import defaultdict
from copy import deepcopy
import json
import os
from pathlib import Path
import re

import GL2_poco as gl
import LL_spawns as ll
from SM_spawn_phase import ENCOUNTER, apply, project
from W5R_build import TABLE_PATHS, append_rows, rows_of, table
from W9_flat_write import encode


TEMP = Path('D:/Games/Paldea/temp')
STAGE = gl.PRIVATE / 'SM/poco-02'
RELEASE = gl.PRIVATE / 'w5/wrlv-02-violet-compass'
ROSTERS = TEMP / 'rm/fixture/compass/spawn-eligibility.json'
SPAWNER = TABLE_PATHS['spawner'] + '.bin'
ENCOUNTS = TABLE_PATHS['encount'] + '.bin'
BOUNDARIES = {'sm-m-01': (4, 1), 'sm-n-01': (8, 2), 'sm-e-01': (16, 4), 'sm-d-01': (20, 8)}
DATA_LABEL = 'sm-w21-01'
TRACE_HOST = 'mh-50'
TRACE = 'LARECOMP_SM_PICK_TRACE'


def receipt(root):
    return json.loads((root / 'overlay-manifest.json').read_bytes())


def masks():
    return {region: {row['ordinal']: row['phase_mask'] for row in value['rows']}
            for region, value in json.loads(ROSTERS.read_bytes())['regions'].items()}


def member(doc, logical):
    row, = (row for row in doc['files'] if row['logical_path'] == logical)
    return row


def checked(root, row):
    raw = (root / row['relative_file']).read_bytes()
    gl.require(gl.digest(raw) == row['sha256'], f'Changed source {row["logical_path"]}')
    return raw


def fixture():
    """The GL2 Poco carriers get a mixed pool of real Violet masks at different weights."""
    source = gl.STAGE
    doc, bodies, _ = gl.sealed()
    release = receipt(RELEASE)
    timetable = masks()
    enc_schema, _, _ = table('encount')
    sp_schema, _, _ = table('spawner')
    enc_path = member(doc, ENCOUNTS)['relative_file']
    sp_path = member(doc, SPAWNER)['relative_file']
    encounters = enc_schema.decode(bodies[enc_path])
    spawners = sp_schema.decode(bodies[sp_path])
    echo = rows_of(enc_schema.decode(checked(RELEASE, member(release, ENCOUNTS))))
    existing = {row['id'] for row in rows_of(encounters)}
    additions, forms = [], set()
    for mask in (7, 8, 15, 12):
        candidate = next(row for row in echo if (match := ENCOUNTER.fullmatch(row['id'] or ''))
                         and match[1] == 'bd' and timetable['paldea'][int(match[2])] == mask
                         and row['id'] not in existing and (row['devNo'], row['formNo']) not in forms)
        additions.append(candidate)
        forms.add((candidate['devNo'], candidate['formNo']))
    append_rows(encounters, additions, 'id', gl.TEMPLATE)
    weights = (17, 29, 41, 67)
    pool = {row['id']: {'ordinal': int(ENCOUNTER.fullmatch(row['id'])[2]), 'weight': weight}
            for row, weight in zip(additions, weights)}
    targets = [row for row in rows_of(spawners)
               if any(obj['objectName'] in gl.GATE_OBJECTS for obj in row['appearanceSpawnerObjectInfoList'] or ())]
    gl.require(len(targets) == len(gl.GATE_OBJECTS), 'Missing Poco mixed-pool carriers')
    for target in targets:
        base = target['encountDataInfoList'][0]
        target['encountDataInfoList'] = [dict(deepcopy(base), encountDataId=name, weight=data['weight'])
                                         for name, data in pool.items()]
    apply(targets, timetable)
    bodies[sp_path], bodies[enc_path] = encode(sp_schema, spawners), encode(enc_schema, encounters)
    for name, schema in ((sp_path, sp_schema), (enc_path, enc_schema)):
        gl.require(encode(schema, schema.decode(bodies[name])) == bodies[name], 'Fixture table readback changed')
    doc.update(stage=STAGE.name, sm_pool=pool, sm_source_sha256=gl.digest(ROSTERS.read_bytes()))
    for row in doc['files']:
        raw = bodies[row['relative_file']]
        row.update(size=len(raw), sha256=gl.digest(raw))
    if STAGE.exists():
        gl.require((STAGE / 'overlay-manifest.json').read_bytes() == gl.jbytes(doc), 'SM fixture stage already differs')
        return
    STAGE.mkdir(parents=True)
    for name, data in bodies.items():
        dest = STAGE / name
        dest.parent.mkdir(parents=True, exist_ok=True)
        if name in (sp_path, enc_path):
            dest.write_bytes(data)
        else:
            os.link(source / name, dest)
    (STAGE / 'overlay-manifest.json').write_bytes(gl.jbytes(doc))


def configure(label):
    data_only = label == DATA_LABEL
    hour, bit = (20, 8) if data_only else BOUNDARIES[label]
    phase = 'night' if hour == 20 else 'noon'
    gl.PHASES[phase] = (label, *gl.PHASES[phase][1:4], float(hour))
    if data_only:
        ll.MERGED = RELEASE
        gl.LAYER = ll.LAYER
        gl.ARRIVAL = (2375.8325, 200.0549, -3277.4958)  # retained inland LL route
        gl.ZONE = 'p1_wrlv_wild_bd01'
        return phase, bit, ll.manifest()[1]
    gl.STAGE = STAGE
    return phase, bit, gl.sealed()[2]


def specs():
    from W21_host import select_host

    fixture()
    project(checked(RELEASE, member(receipt(RELEASE), SPAWNER)), masks())
    selected = select_host()
    gl.require(selected, 'No qualified W21 playback host')
    paths = []
    for label in (*BOUNDARIES, DATA_LABEL):
        gl.require(not (gl.QA / label).exists() and not (gl.PRIVATE / 'runs' / f'paldea-unified-za-{label}').exists(),
                   f'Use a fresh label for {label}')
        phase, bit, stamp = configure(label)
        plan = gl.control(phase, stamp)
        data_only = label == DATA_LABEL
        plan['sm'] = {'host': selected['job'] if data_only else TRACE_HOST, 'phase_bit': bit,
                      'roster_sha256': gl.digest(ROSTERS.read_bytes())}
        control, spec = TEMP / f'{label}.json', TEMP / f'{label}-spec.json'
        control.write_bytes(gl.jbytes(plan))
        purpose = ('Mount the production W21 phase projection on the retained Paldea release W5 table. '
                   'Review inland post-20:00 captures for normal wild actor turnover and night-eligible species.'
                   if data_only else
                   f'Exercise the mixed Poco pool at {BOUNDARIES[label][0]:02}:00. Capture native selected ordinals, '
                   'candidate weights, clock, region/epoch and committed weather.')
        spec.write_bytes(gl.jbytes({
            'label': f'paldea-unified-za-{label}', 'purpose': purpose + ' Hidden, muted, private save.',
            'cwd': gl.HERE.as_posix(), 'timeout_seconds': 2400,
            'command': [gl.PY, '-B', (gl.HERE / 'SM_qa.py').as_posix(), 'run', control.as_posix()],
            'env': {'PYTHONIOENCODING': 'utf-8', 'FT_BC': 'on', 'W4T_IDX': 'keep', 'LARECOMP_QA_WALL_S': '1500'}}))
        paths.append(spec.as_posix())
    (TEMP / 'sm-new-specs.txt').write_text('\n'.join(paths) + '\n', encoding='ascii')


def readback(out, bit):
    from W25T2_build import fnv

    pool = {f'{fnv(key):016x}': value for key, value in receipt(STAGE)['sm_pool'].items()}
    timetable = masks()['paldea']
    log = (out / 'game.log').read_text(encoding='utf-8', errors='replace')
    gl.require('[sm-pick] installed 1' in log, 'SM picker observer failed to install')
    calls = {}
    for call, frame, region, epoch, seconds, phase, weather, age in re.findall(
            r'^\[sm-pick\] call (\d+) (\d+) (\d+) (\d+) (\S+) (\d+) (\d+) (\d+)$', log, re.M):
        calls[call] = dict(frame=int(frame), region=int(region), epoch=int(epoch), clock_seconds=float(seconds),
                           phase=int(phase), weather=int(weather), age_ms=int(age))
    candidates, selected = defaultdict(dict), defaultdict(list)
    for kind, call, key, weight in re.findall(
            r'^\[sm-pick\] (candidate|selected) (\d+) ([0-9a-f]{16}) (\d+)$', log, re.M):
        if kind == 'candidate':
            candidates[call][key] = int(weight)
        else:
            selected[call].append((key, int(weight)))
    rows = []
    for call, choices in candidates.items():
        if not choices.keys() & pool.keys():
            continue
        world = calls[call]
        gl.require(world['region'] == 2 and world['epoch'] and world['age_ms'] <= 400 and world['weather'] <= 10,
                   'Missing a committed Paldea snapshot')
        gl.require(all(choices[key] == pool[key]['weight'] for key in choices.keys() & pool.keys()),
                   'Fixture candidate weights changed before the picker')
        checked = []
        for key, weight in selected[call]:
            gl.require(key in pool and choices.get(key) == weight == pool[key]['weight'], 'Changed native weight/key')
            ordinal = pool[key]['ordinal']
            gl.require(timetable[ordinal] & world['phase'], f'Ineligible ordinal {ordinal} from W5 picker')
            checked.append({'ordinal': ordinal, 'weight': weight})
        rows.append({**world, 'selected': checked})
    (out / 'SM_picks.json').write_bytes(gl.jbytes(rows))
    boundary, = (hour * 3600 for hour, phase in BOUNDARIES.values() if phase == bit)
    gl.require(any(row['selected'] and row['phase'] == bit and boundary <= row['clock_seconds'] < boundary + 3600
                   for row in rows), 'No mixed-pool draw in the first hour of the target band')


def run(path):
    from W9X_titan import private_write

    plan = json.loads(path.read_bytes())
    label, sm = plan['label'], plan['sm']
    phase, bit, stamp = configure(label)
    data_only = label == DATA_LABEL
    gl.require({k: v for k, v in plan.items() if k != 'sm'} == gl.control(phase, stamp)
               and sm['phase_bit'] == bit and sm['roster_sha256'] == gl.digest(ROSTERS.read_bytes())
               and (re.fullmatch(r'mh-\d+[a-z]*', sm['host']) if data_only else sm['host'] == TRACE_HOST)
               and not (gl.QA / label).exists(), 'Stale or used SM control')
    gl.HOST = sm['host']
    env = {**gl.ENV, **({} if data_only else {TRACE: '1'})}
    scope = gl.host().runner(env)
    scope['LAYERS'][gl.LAYER] = 'SM_private_layer'

    def mount(value, data):
        if not data_only:
            return gl.mount(value, data)
        state = ll.mount(value, data)
        target = Path(data) / 'mods/ll/romfs' / SPAWNER
        private_write(target, project(target.read_bytes(), masks()))
        return state

    original = scope['import_module']
    def load_layer(name):
        return type('Layer', (), {'mount': staticmethod(mount)}) if name == 'SM_private_layer' else original(name)
    scope['import_module'] = load_layer
    result = scope['main'](path)
    if not result and not data_only:
        readback(gl.QA / label, bit)
    return result


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('mode', choices=('specs', 'run'))
    cli.add_argument('plan', type=Path, nargs='?')
    args = cli.parse_args()
    raise SystemExit(specs() if args.mode == 'specs' else run(args.plan))
