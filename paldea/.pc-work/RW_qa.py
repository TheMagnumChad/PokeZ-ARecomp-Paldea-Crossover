"""Lead-only hidden RW weather replay and static plan generator."""

import argparse
import json
from hashlib import sha256
from pathlib import Path
import re
from struct import unpack_from
import sys

import MH_module_run as mh
from HU_shop_price_build import fnv64
from RW_build import HERE, LABEL, STAGE
import RW_release_weather as rw


CASES = {
    'mainland': ('p1_wrlv', 0, (2554.7, 67.511, -1023.4)),
    'snow': ('p1_wrlv', 2, (2864.956298828125, 606.459, -3763.5830078125)),
    'kitakami': ('p1_dlc1', 3, (1016.15, 100.226, -340.82)),
    'blueberry': ('p1_dlc2', 4, (1577.3, 151.557, -439.75)),
}
PICK = re.compile(r'^\[rw\] pick (\d+) (\d+) (\S+) (\d+) (\d+) (\d+) ([\d.]+) ([01])$', re.M)
BLEND = re.compile(r'^\[rw\] blend (\d+) (\d+) (\S+) (\d+) (\d+) (\d+) ([\d.]+)$', re.M)


def read_inputs():
    receipt = json.loads((STAGE / 'receipt.json').read_bytes())
    registry, weather = ((STAGE / name).read_bytes() for name in ('registry.bin', rw.DATA))
    mh.require(sha256(registry).hexdigest() == receipt['registry_sha256'] and
               sha256(weather).hexdigest() == receipt['data_sha256'], 'RW fixture digest changed')
    return receipt, registry, weather


def assert_position(area, climate, xyz, weather):
    nareas, tables, triangles = unpack_from('<III', weather, 4)
    offset = 16 + 20 * nareas + 52 * tables
    region = rw.REGION[area]
    inside = set()
    for i in range(triangles):
        r, k, ax, az, bx, bz, cx, cz = unpack_from('<II6f', weather, offset + 32 * i)
        if r == region and rw.contains(((ax, az), (bx, bz), (cx, cz)), xyz[0], xyz[2]):
            inside.add(k)
    if not inside and region != 2:
        inside.add(3 if region == 1 else 0)
    mh.require(inside == {climate}, f'{area} destination is not in the expected donor climate {climate}: {inside}')


def generate():
    _, _, weather = read_inputs()
    paths = []
    for case, (area, climate, xyz) in CASES.items():
        assert_position(area, climate, xyz, weather)
        label = f'rw-{case}-a01'
        slot = 'paldea-unified-za-' + label
        mh.require(not (mh.QA / label).exists() and not (mh.PRIVATE / 'runs' / slot).exists(), f'Used label {slot}')
        control = HERE / f'RW_{label}.json'
        spec = HERE / f'RW_{label}-spec.json'
        plan = {
            'label': label, 'stop_frame': 17000, 'supplied_save_seed': 'lumiose-open-01', 'trace_reads': True,
            'input': '900:A:10,1850:PLUS:10,2080:Y:10,2280:DOWN:10,2380:DOWN:10,2680:A:10,3010:A:10',
            'capture_frames': [3300, 4700, 5900, 7100, 8300, 9500, 10700, 11900, 13000, 14400, 15800, 16800],
            'function_profile': {'frames': [13000, 14400], 'entries': ['7000362438', '700031867c', '7000319068']},
            'w4_area_ingredient': {'area': area, 'travel_position': xyz, 'link_readonly_w4_assets': True},
            'rw_weather': {'host_label': 'za-' + LABEL, 'climate': climate},
        }
        config = {'label': slot,
                  'purpose': f'Hidden muted native weather turnover in {case}. Require a natural pick and its '
                             'previous/current/transition notification under one committed area epoch.',
                  'cwd': HERE.as_posix(), 'timeout_seconds': 1200,
                  'command': [Path(sys.executable).as_posix(), '-B', (HERE / 'RW_qa.py').as_posix(), control.as_posix()]}
        for path, value in ((control, plan), (spec, config)):
            mh.require(len(str(path)) < 260, f'QA path too long: {path}')
            raw = json.dumps(value, indent=2) + '\n'
            if path.is_file():
                mh.require(path.read_text(encoding='utf-8') == raw, f'Existing RW plan differs: {path}')
            else:
                with path.open('x', encoding='utf-8') as stream:
                    stream.write(raw)
        paths.append(spec.as_posix())
    (STAGE.parent / 'rw-new-specs.txt').write_text('\n'.join(paths) + '\n', encoding='utf-8')
    return paths


def readback(plan, directory):
    body = (directory / 'game.log').read_text(encoding='utf-8', errors='replace')
    root = plan['w4_area_ingredient']['area']
    climate = plan['rw_weather']['climate']
    mh.require('[rw] installed trace' in body and not re.search(r'^\[qa-bc\] weather ', body, re.M),
               'RW requires its session trace adapter with the BC replay weather path disabled')
    mh.require(f'[rw] register {rw.TAG[rw.REGION[root]]}\n' in body, 'RW native area selector was not registered')
    epochs = {e for area, e in re.findall(r'^\[qa-bc\] area (\S+) (\d+)$', body, re.M) if area == root}
    picks = [(int(f), e, int(main), int(current), float(left), int(reroll))
             for f, e, a, c, main, current, left, reroll in PICK.findall(body) if a == root and int(c) == climate]
    for f, epoch, area, c, previous, current, span in BLEND.findall(body):
        frame = int(f)
        if area != root or int(c) != climate or epoch not in epochs or not 0 < float(span) <= 120:
            continue
        history = [p for p in picks if p[1] == epoch and p[0] <= frame]
        if (len(history) >= 2 and 0 <= frame - history[-1][0] <= 2 and history[-1][3] == int(current)
                and history[-2][3] == int(previous) and history[-2][0] < history[-1][0]):
            return {'root': root, 'epoch': int(epoch), 'climate': climate, 'frame': frame,
                    'previous': int(previous), 'current': int(current), 'transition_seconds': float(span),
                    'main_weather': history[-1][2], 'remaining_game_seconds': history[-1][4]}
    raise ValueError('No coherent natural turnover in the requested RW epoch and climate')


def replay(path):
    from za_w4_area_layer import mount as mount_world

    plan = json.loads(path.read_bytes())
    label = plan['label']
    out = mh.QA / label
    mh.require(plan['rw_weather']['host_label'] == 'za-' + LABEL and not out.exists() and
               not (mh.PRIVATE / 'runs' / ('paldea-unified-za-' + label)).exists(), 'RW host or fresh label mismatch')
    _, registry, weather = read_inputs()
    area = plan['w4_area_ingredient']['area']
    assert_position(area, plan['rw_weather']['climate'], plan['w4_area_ingredient']['travel_position'], weather)
    mh.HOST_JOB, mh.HOST_DIR = LABEL, 'za-' + LABEL
    blob_path = STAGE / rw.DATA
    env = {rw.SWITCH: 'trace', rw.TABLE: str(blob_path), rw.HASH: f'{fnv64(weather):016x}',
           'LARECOMP_QA_BC_WRLD': '1', 'LARECOMP_QA_BC_ROYALE': '1', 'LARECOMP_CLOCK_START': '1796040000'}
    scope = mh.runner(env)
    original = scope['import_module']

    def mount(value, data):
        state = mount_world(value, data)
        found = list((data / 'mods').rglob('field_scene_area_array.bin'))
        target, = found
        mh.require(len(str(target)) < 260 and target.stat().st_nlink == 1, 'RW registry mount must be a private copy')
        target.write_bytes(registry)
        return state

    from types import SimpleNamespace

    scope['LAYERS']['w4_area_ingredient'] = 'RW_private_mount'
    scope['import_module'] = lambda name: SimpleNamespace(mount=mount) if name == 'RW_private_mount' else original(name)
    status = scope['main'](path)
    mh.require(status == 0, 'RW hidden field replay failed')
    evidence = readback(plan, out)
    (out / 'rw-weather.json').write_text(json.dumps(evidence, indent=2) + '\n', encoding='utf-8')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('plan', nargs='?', type=Path)
    parser.add_argument('--specs', action='store_true')
    args = parser.parse_args()
    if args.specs and args.plan is None:
        print('\n'.join(generate()))
    elif args.plan is not None and not args.specs:
        replay(args.plan)
    else:
        parser.error('select --specs or a lead-owned replay plan')
