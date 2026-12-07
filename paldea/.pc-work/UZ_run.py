"""Run a town smoke on the UE/MH17 hidden replay path, or preflight it statically."""
import json
import re
import sys
from hashlib import sha256
from pathlib import Path, PurePosixPath

import UE_ct_run
import W4_area_mount
import W4Town_towns
from za_w4_area_layer import route


PRIVATE = W4_area_mount.STAGING.parents[1]
UL = PRIVATE / 'ul04/w21-anim'
UE = UE_ct_run.STAGE
QA = PRIVATE / 'unified-za-qa'
LAYER = {'w4_area_ingredient': 'UZ_run'}


def read(path):
    return json.loads(path.read_bytes())


def companions(world, present):
    """UL's retained W21 closure, plus UE fallbacks for the standalone W4 town world."""
    stages = (UL, UE) if world == 'p1_wrlv' else (UL,)
    for stage in stages:
        for row in read(stage / 'manifest.json')['files']:
            logical = row.get('path', row.get('logical_path'))
            path = PurePosixPath(logical)
            if path.is_absolute() or '..' in path.parts or ':' in logical or '\\' in logical:
                raise ValueError(f'Invalid companion path: {logical}')
            if logical not in present:
                source = stage / 'romfs' / path
                body = Path(UE_ct_run.long_path(source)).read_bytes()
                if sha256(body).hexdigest() != row['sha256']:
                    raise ValueError(f'Changed animation companion: {logical}')
                present.add(logical)
                yield path, body


def long_file(path):
    return Path(UE_ct_run.long_path(path))


def mount(value, data):
    area = value['area']
    data = Path(data)
    if area == 'p1_msc1':
        import DY_mesagoza as dy

        report = dy.mount({'release': dy.STAGE.name}, data)
        # CE already installed the private travel row. Replace only its fresh QA copy.
        for logical, body in route(area, value['travel_position']).items():
            target = long_file(data / dy.ce.MOD / logical)
            pending = target.with_name(target.name + '.uz')
            with pending.open('xb') as stream:
                stream.write(body)
            pending.replace(target)
    else:
        report = W4Town_towns.mount(value, data)
    mods = [long_file(path) for path in (data / 'mods').glob('*/romfs')]
    target = long_file(data / 'mods/uz/romfs')
    present = {
        row.get('path', row.get('logical_path'))
        for stage in (UL, UE) for row in read(stage / 'manifest.json')['files']
        if any((mod / row.get('path', row.get('logical_path'))).is_file() for mod in mods)
    }
    added = 0
    for logical, body in companions(area, present):
        path = target / logical
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open('xb') as stream:
            stream.write(body)
        added += 1
    return dict(report, destination=area, uz_companions=added)


def dry_check(plan):
    value = plan['w4_area_ingredient']
    area = value['area']
    label = plan['label']
    stage = W4_area_mount.STAGING / area / 'overlay'
    w4 = read(stage / 'overlay-manifest.json')
    logical = {row['logical_path'] for row in w4['files']}
    if area == 'p1_msc1':
        import DY_mesagoza as dy

        for relative in dy.check()['files']:
            if relative.startswith(dy.ce.MOD):
                logical.add(relative.removeprefix(dy.ce.MOD))
    scene = re.compile(value['scene'])
    if not any(scene.search(path) for path in logical):
        raise ValueError(f'{label}: no matching local scene')
    route(area, value['travel_position'])
    added = list(companions(area, logical))
    longest = max((len(str(QA / label / 'data/mods/uz/romfs' / p)) for p, _ in added), default=0)
    if longest >= 260:
        raise ValueError(f'{label}: companion path reaches {longest} characters')
    print(f'{label}: signed travel retargeted to {area}, {len(added)} companion additions, max path {longest}')


def check_load(plan):
    out = QA / plan['label']
    value = plan['w4_area_ingredient']
    receipt = read(out / 'receipt.json')
    if (receipt.get('game_render_series_complete') is not True
            or receipt.get('screenshots') != len(plan['capture_frames'])):
        raise ValueError(f"{plan['label']}: the eight requested game frames were not captured")
    marker = f"PLACENAME_{value['area']}"
    with (out / 'game.log').open(encoding='utf-8', errors='replace') as lines:
        field = any('[prepo]' in line and '[position' in line and marker in line for line in lines)
    scene = re.compile(value['scene'])
    with (out / 'romfs-reads.log').open(encoding='ascii', errors='replace') as lines:
        scene_reads = any(len(fields) == 5 and scene.search(fields[0]) and int(fields[2], 16) > 0
                          for fields in (line.rsplit(maxsplit=4) for line in lines))
    if not (field and scene_reads):
        raise ValueError(f"{plan['label']}: expected field position telemetry ({field}) and town scene reads ({scene_reads})")
    print(f"{plan['label']}: reached {marker} and read the target scene")


def main(path, dry=False):
    plan = read(path)
    label = plan['label']
    if not re.fullmatch(r'uz-[a-z0-9]{2,8}', label) or any(
        (base / label).exists() for base in (PRIVATE / 'runs', QA)
    ):
        raise ValueError(f'Expected a fresh UZ label: {label}')
    if plan.get('fo_host', {}).get('layers') != LAYER:
        raise ValueError('Expected the UZ town layer')
    runner = UE_ct_run.mh17()
    key = 'w4_area_ingredient'
    runner.LAYERS[key] = runner.LAYERS[key] | {LAYER[key]}
    if dry:
        dry_check(plan)
        return runner.main(['--check', str(path)])
    status = runner.main([str(path)])
    if status == 0:
        check_load(plan)
    return status


if __name__ == '__main__':
    if len(sys.argv) not in (2, 3) or sys.argv[2:] not in ([], ['--dry-check']):
        raise SystemExit('Usage: UZ_run.py <plan.json> [--dry-check]')
    raise SystemExit(main(Path(sys.argv[1]), dry=len(sys.argv) == 3))
