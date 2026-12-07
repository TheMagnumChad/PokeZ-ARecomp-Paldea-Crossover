"""Lead-only W4T2 Poco cliff replay (BW4 pattern: mh-08, env_bc_wrld4, BC observer, fixed clock).

Mounts a W4T2 fixture (W4T2_cliffs.py --stage) instead of the sealed BT fixture. The area id, registry and travel
route are the base fixture's (p1_vga1 / p1_vgb1); only the staging folder differs. BW4_run.py is not modified.
--check validates the plan and the staged fixture without mounting or launching.
"""

from argparse import ArgumentParser
from hashlib import sha256
import json
import os
from pathlib import Path, PurePosixPath
import re
import shutil
from types import SimpleNamespace

from PIL import Image, ImageStat

from FT_light import enabled, profile
import BW3_run as bw
from BW3_run import mh, require, w4
import W4T2_cliffs as T2

HOST = 'mh-08'
OLD = (bw.bc2.LIGHT_PATH, bw.light3.LIGHT_PATH, profile.bc4.LIGHT_PATH)
LABEL = re.compile(r'w4t2-poco-(cliff|ground)-a\d\d')


def prepare(path):
    plan = json.loads(path.read_bytes())
    require(LABEL.fullmatch(plan['label']), 'Expected a fresh W4T2 Poco label')
    require(not (mh.QA / plan['label']).exists(), 'W4T2 run label already used')
    ing = plan['w4_area_ingredient']
    albedo = next(k for k, v in T2.BASES.items() if v == ing['area'])
    variant = ing['w4t2_fixture'].rsplit('w4t2', 1)[1]
    require(ing['w4t2_fixture'] == T2.fixture_id(albedo, variant) and ing.get('bw_light') is True, 'W4T2 ingredient changed')
    require(plan == T2.plan(albedo, variant, plan['label']), 'W4T2 plan differs from W4T2_cliffs.plan()')
    root = T2.OUT / ing['w4t2_fixture'] / 'overlay'
    require((root / 'overlay-manifest.json').exists(), f'stage {ing["w4t2_fixture"]} first (W4T2_cliffs.py --stage)')
    manifest = json.loads((root / 'overlay-manifest.json').read_bytes())
    _, base, base_sha = T2.base(albedo)
    require(manifest['area_id'] == ing['area'] and manifest['w4t2']['base_manifest_sha256'] == base_sha,
            'W4T2 fixture was built from a different base fixture')
    require(not any(r['logical_path'] in (*OLD, profile.LIGHT_PATH) for r in manifest['files']), 'Expected an unlit fixture')
    reg = (root / manifest['registry_file']).read_bytes()
    require(sha256(reg).hexdigest() == manifest['registry_sha256'], 'Base W4 registry changed')
    if not enabled(ing['area']):
        return plan, root, manifest, reg, None
    return plan, root, manifest, profile.registry_with_light(reg, ing['area']), profile.inputs()


def mount_fixture(root, manifest, value, data):
    """za_w4_area_layer.mount for a fixture outside STAGING/<area> (copies; long-path safe)."""
    data = Path(data)
    require(data.is_dir() and not (data / 'mods').exists(), 'Expected a fresh private QA data directory')
    require(manifest.get('sv_identity') == w4.W4_area_mount.SV_SOURCE.identity(), 'W4 overlay belongs to a different SV source')
    for row in manifest['files']:
        source = root / row['relative_file']
        body = source.read_bytes()
        require(len(body) == row['size'] and sha256(body).hexdigest() == row['sha256'], f'staged file changed: {row["logical_path"]}')
        target = '\\\\?\\' + str((data / row['relative_file']).resolve())
        os.makedirs(os.path.dirname(target), exist_ok=True)
        shutil.copyfile(source, target)
    target = data / manifest['registry_file']
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(root / manifest['registry_file'], target)
    romfs = PurePosixPath(manifest['registry_file']).parent
    while romfs.name != 'romfs':
        require(romfs != romfs.parent, 'The W4 registry is outside its mod')
        romfs = romfs.parent
    for logical, payload in w4.route(value['area'], value['travel_position']).items():
        out = data / romfs / logical
        out.parent.mkdir(parents=True, exist_ok=True)
        with out.open('xb') as stream:
            stream.write(payload)
    return {'area': value['area'], 'fixture': value['w4t2_fixture'], 'files': len(manifest['files'])}


def runner(root, manifest, edited, light):
    def mount(ingredient, data):
        report = mount_fixture(root, manifest, ingredient, data)
        if light is None:
            return report
        registry = Path(data) / manifest['registry_file']
        require(sha256(registry.read_bytes()).hexdigest() == manifest['registry_sha256'], 'Mounted registry changed')
        romfs = registry.parents[len(Path(manifest['registry_path']).parts) - 1]
        light_out = romfs / profile.LIGHT_PATH
        light_out.parent.mkdir(parents=True, exist_ok=True)
        with light_out.open('xb') as stream:
            stream.write(light)
        registry.write_bytes(edited)
        return report

    scope = mh.runner(bw.COMMON_ENV)
    scope['LAYERS']['w4_area_ingredient'] = 'W4T2_composed_w4'
    original_import = scope['import_module']

    def import_layer(name):
        if name == 'W4T2_composed_w4':
            return SimpleNamespace(mount=mount)
        return original_import(name)

    scope['import_module'] = import_layer
    return scope


def patches(path, coords):
    with Image.open(path) as image:
        return {name: [round(c, 1) for c in ImageStat.Stat(image.crop((x, y, x + 80, y + 80))).mean[:3]]
                for name, x, y in coords}


def verify(plan, manifest, light):
    out = mh.QA / plan['label']
    receipt = json.loads((out / 'receipt.json').read_bytes())
    log = (out / 'game.log').read_text(encoding='utf-8', errors='replace')
    require(receipt['exit_code'] == 0 and receipt['global_input_or_desktop_switch'] is False and
            all(receipt[k] is True for k in ('explicit_private_desktop_requested', 'fresh_private_save',
                'supplied_seed_verified', 'known_host_and_game_library', 'game_render_series_complete',
                'source_romfs_unchanged')) and '[input] scripted run: keyboard, mouse and controllers ignored' in log,
            'Private hidden replay or captures failed')
    require('[qa-bc] installed' in log, 'Expected the BC observer on mh-08')
    ground = {r['logical_path'] for r in manifest['files'] if r['logical_path'].endswith('a_sch_studio01.trmbf')}
    cliff = {r['logical_path'] for r in manifest['files'] if '/terrain_model/ground_un_' in r['logical_path']}
    seen = set()
    with (out / 'romfs-reads.log').open(encoding='ascii', errors='replace') as trace:
        for line in trace:
            seen.add(line.split()[0])
    frames = out / 'data/build/frames'
    evidence = {'label': plan['label'], 'host': HOST, 'fixture': plan['w4_area_ingredient']['w4t2_fixture'],
                'profile_read': profile.LIGHT_PATH in seen and not any(k in seen for k in OLD),
                'ground_buffers_read': len(ground & seen), 'ground_buffers': len(ground),
                'cliff_files_read': len(cliff & seen), 'cliff_files': len(cliff)}
    review = plan['capture_frames'] if plan['label'].startswith(('er-poco-cliffs-', 'ft-er-')) else [10400]
    for frame in review:
        evidence[f'f{frame}'] = patches(frames / f'frame_{int(frame):05d}.png',
                                         [('Lower ground', 620, 1280), ('Wall', 2300, 900), ('Sky', 1400, 100)])
    (out / 'w4t2-evidence.json').write_text(json.dumps(evidence, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(evidence))
    if plan['label'].startswith('ft-er-'):
        expected = {profile.LIGHT_PATH} if light is not None else set()
        require(seen.intersection((*OLD, profile.LIGHT_PATH)) == expected, 'Unexpected BC profile trace')


def main():
    cli = ArgumentParser(description=__doc__)
    cli.add_argument('--check', action='store_true')
    cli.add_argument('plan', type=Path)
    args = cli.parse_args()
    mh.HOST_JOB, mh.HOST_DIR = HOST, f'za-{HOST}'
    plan, root, manifest, edited, light = prepare(args.plan)
    if args.check:
        require(mh.host_pin() is not None, 'mh-08 receipt missing')
        print(f'{plan["label"]}: {HOST}, {manifest["area_id"]} via {plan["w4_area_ingredient"]["w4t2_fixture"]}, '
              f'{len(manifest["files"])} files, {profile.LIGHT if light is not None else 'off'}')
        return 0
    status = runner(root, manifest, edited, light)['main'](args.plan)
    if status == 0:
        verify(plan, manifest, light)
    return status


if __name__ == '__main__':
    raise SystemExit(main())
