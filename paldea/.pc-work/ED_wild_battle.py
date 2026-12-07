"""Scripted Poco Path wild engagement and capture attempt."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path, PurePosixPath
import re

import BD_poco_run as bd
from BD_spawn_scenes import W4_ROOT, io_path, path_pair
from W5R_native import ENTRY, PRIVATE, WATCH_03, checked


STAGE = PRIVATE / 'w13/fixed-gifts-01'
RUNS = PRIVATE / 'unified-za-qa'
LAYER = 'bj_poco_ingredient'
GATES = ('lottery_drawn', 'records_built', 'zone_names_built', 'leaf_read',
         'spawner_setup_seen', 'spawn_attempt_seen')


def preflight(ingredient):
    inventory = json.loads(checked(STAGE / 'manifest.json', ingredient['manifest_sha256']))
    stage_path = io_path(STAGE)
    actual = {file.relative_to(stage_path).as_posix() for file in stage_path.rglob('*') if file.is_file()}
    if (inventory['kind'], inventory['edition'], inventory['runtime_verified']) != ('w13_fixed_gifts', 'violet', False):
        raise ValueError('Unexpected BJ layer identity')
    if actual != set(inventory['files']) | {'manifest.json'}:
        raise ValueError('BJ file inventory differs from its seal')
    for name, row in inventory['files'].items():
        checked(stage_path / name, row['sha256'], row['size'])
    overlay = json.loads((STAGE / 'poco/overlay-manifest.json').read_bytes())
    if (overlay['name'], overlay['area_scene_name'], overlay['zone_name'], overlay['witness']) != (
            'bj-violet-poco', bd.AREA, bd.ZONE, inventory['smoke']):
        raise ValueError('Poco witness or W5R carrier changed')
    w4 = json.loads(checked(W4_ROOT / 'overlay-manifest.json', overlay['w4_manifest_sha256']))
    w4_rows = {row['logical_path']: row for row in w4['files']}
    files, patches = {}, {}
    for row in overlay['files']:
        relative = PurePosixPath('mods', overlay['name'], 'romfs', row['logical_path'])
        if '..' in relative.parts or relative.as_posix() != row['relative_file'] or relative in files:
            raise ValueError('Unsafe or duplicate BJ mount path')
        files[relative] = checked(stage_path / 'poco' / relative, row['sha256'], row['size'])
    for row in overlay['w4_area_patch']:
        base = w4_rows[row['logical_path']]
        patch = PurePosixPath('w4-area-patch', PurePosixPath(row['logical_path']).name)
        if row['relative_file'] != patch.as_posix() or base['sha256'] != row['replaces_sha256']:
            raise ValueError('Poco root patch does not match W4')
        checked(io_path(W4_ROOT / base['relative_file']), base['sha256'], base['size'])
        patches[row['logical_path']] = (base['relative_file'], base['sha256'],
                                         checked(STAGE / 'poco' / patch, row['sha256'], row['size']))
    if set(patches) != set(path_pair(w4['scene'].removesuffix('.trscn'))):
        raise ValueError('Expected exactly the two W4 root patches')
    return inventory['smoke'], files, patches


def mount(value, data):
    from za_w4_area_layer import mount as mount_w4

    smoke, files, patches = preflight(value)
    receipt = mount_w4({'area': bd.AREA, 'travel_position': smoke['travel_position']}, data)
    for relative, digest, body in patches.values():
        target = io_path(data / relative)
        checked(target, digest)
        target.write_bytes(body)
    for relative, body in files.items():
        target = io_path(data / relative)
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open('xb') as stream:
            stream.write(body)
    return {'w4': receipt, 'layer_files': len(files), 'witness': smoke}


def prior_w5r_proof():
    for path in sorted(RUNS.glob('w5r-0501-zone-*/W5R_summary.json'), reverse=True):
        label = path.parent.name
        match = re.fullmatch(r'w5r-0501-zone-(\d+)', label)
        proof = PRIVATE / 'runs' / f'paldea-unified-za-{label}' / 'profile.json'
        if not match or int(match[1]) < 4 or not proof.is_file():
            continue
        report, lease = (json.loads(p.read_bytes()) for p in (path, proof))
        if (all(report.get(key) is True for key in GATES) and lease.get('status') == 'passed'
                and lease.get('lease_released') is True and lease.get('all_children_exited') is True):
            return label
    raise ValueError('Wait for a released W5R zone-04 or later pass through slot 53 and the encounter picker')


def summarize(run, smoke, prior):
    def read(name):
        file = run / name
        return file.read_text(encoding='utf-8', errors='replace') if file.is_file() else ''

    log, reads = read('game.log'), read('romfs-reads.log')
    draw = re.search(r'^\[w5r-lottery\] draw (\d+) p1_wrld 1 \d+$', log, re.M)
    calls = [(int(frame), address) for frame, address in re.findall(r'^\[x0\] f(\d+) ([0-9a-f]+) ', log, re.M)
             if draw and int(frame) >= int(draw[1])]
    setup = min((frame for frame, addr in calls if addr == '700036b3d8'), default=None)
    after_setup = [(frame, addr) for frame, addr in calls if setup is None or frame >= setup]
    evidence = {'draw_frame': int(draw[1]) if draw else None,
                'record': any(addr == '7000731f38' for _, addr in calls),
                'name': any(addr == '70008ab490' for _, addr in calls),
                'leaf_read': any(p in reads for p in path_pair(f'{bd.BASE}/{bd.ZONE}/{bd.LEAF}_/{bd.LEAF}')),
                'setup_frame': setup,
                'slot_53': any(addr == '70006ad118' for _, addr in after_setup),
                'picker': any(addr == '70002de390' for _, addr in after_setup)}
    # Candidate log events are hints. Capture review establishes target identity and HP loss.
    events = {}
    offset = 0
    for key, pattern in [('start', r'\b(?:wild battle started|battle start(?:ed)?)\b'),
                         ('damage', r'\b(?:took [1-9][0-9]* damage|HP decreased)\b'),
                         ('end', r'\b(?:fainted|was caught|battle ended)\b')]:
        match = re.search(pattern, log[offset:], re.I)
        events[key] = match.group() if match else None
        if match:
            offset += match.end()
    evidence['candidate_log_events'] = events
    evidence['battle_verdict'] = 'pending capture review'
    (run / 'ED_summary.json').write_text(json.dumps({'evidence': evidence, 'expected': smoke, 'w5r_proof': prior,
                                                     'species_confirmation': 'review captures'}, indent=2) + '\n',
                                         encoding='utf-8')
    return all(evidence[key] for key in ('draw_frame', 'leaf_read', 'slot_53', 'picker'))


def main():
    parser = ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--check', action='store_true')
    mode.add_argument('--run', action='store_true')
    parser.add_argument('control', type=Path)
    args = parser.parse_args()
    plan = json.loads(args.control.read_bytes())
    smoke, files, patches = preflight(plan[LAYER])
    frames, stop, profile = plan['capture_frames'], plan['stop_frame'], plan['function_profile']
    label = plan['label']
    if (not re.fullmatch(r'ed-poco-wild-a[0-9]{2}[a-z]?', label) or (RUNS / label).exists() or plan['trace_reads'] is not True
            or not (30 <= stop <= 17200 and 0 < len(frames) <= 18
                    and sorted(set(frames)) == frames and 0 < min(frames) <= max(frames) < stop - 1
                    and 0 < profile['frames'][1] - profile['frames'][0] <= 1400
                    and profile['frames'][1] < stop and 0 < len(profile['entries']) <= 8
                    and set(profile['entries']) <= WATCH_03.keys())):
        raise ValueError('Unexpected BJ control or an already used run label')
    source = bd.runner_source()
    if args.check:
        from za_w4_area_layer import route

        print(json.dumps({'label': label, 'witness': smoke, 'files': len(files), 'patches': len(patches),
                          'travel_files': len(route(bd.AREA, smoke['travel_position'])),
                          'runner_sha256': sha256(source).hexdigest()}))
        return 0

    prior = prior_w5r_proof()
    scope = {'__file__': str(ENTRY), '__name__': 'bj_private_runner', '_bd_host': bd.lottery.select}
    exec(source, scope)
    scope['LAYERS'][LAYER] = 'ED_wild_battle'
    run = RUNS / label
    observed = False
    try:
        status = scope['main'](args.control)
    finally:
        if run.is_dir():
            observed = summarize(run, smoke, prior)
    return status or int(not observed)


if __name__ == '__main__':
    raise SystemExit(main())
