"""Deep-check the fresh W21 town composition and the HY course link."""

import argparse
from hashlib import sha256
import json
from pathlib import Path

from W21_install import long_path, tree_size
from W4_scene_write import parse


LAYERS = 'lod,water,clod,detail,wmat,w4t,w4c,town,grass,hyc'.split(',')


def require(condition, message):
    if not condition:
        raise SystemExit(message)


def verify_stage(root, name, inventory_key, files_base, extra_files=None):
    receipt = (root / name).read_bytes()
    manifest = json.loads(receipt)
    rows = manifest[inventory_key]
    require(rows, f'{name}: empty inventory')
    require(len({row['relative_file'].casefold() for row in rows}) == len(rows), f'{name}: duplicate inventory path')
    for row in rows:
        relative = row['relative_file']
        file = long_path(root / files_base / relative)
        require(file.is_file(), f'{name}: missing {relative}')
        require(file.stat().st_size == row['size'], f'{name}: size mismatch {relative}')
        require(sha256(file.read_bytes()).hexdigest() == row['sha256'], f'{name}: hash mismatch {relative}')
    if extra_files is not None:
        require(tree_size(root)[1] == len(rows) + extra_files, f'{name}: unexpected files in stage')
    print(f'{name}: {len(rows)} files verified, manifest SHA-256 {sha256(receipt).hexdigest()}', flush=True)
    return manifest


def verify(root):
    base = root / 'p1_wrld'
    overlay = root / 'p1_wrlv' / 'overlay'
    town = verify_stage(base / 'w4v' / 'town', 'layer.json', 'rows', 'files')
    require(not town['plan']['failed'], 'Town layer has failed parts')
    manifest = verify_stage(overlay, 'overlay-manifest.json', 'files', '.', extra_files=2)
    composition = manifest['w4v']
    require(manifest['area_id'] == 'p1_wrlv' and composition['base_area'] == 'p1_wrld', 'Wrong world')
    require(composition['layers'] == LAYERS, 'Wrong layer order')
    base_digest = sha256((base / 'overlay' / 'overlay-manifest.json').read_bytes()).hexdigest()
    require(composition['base_manifest_sha256'] == town['plan']['base_sha256'] == base_digest, 'Wrong base manifest')
    registry = long_path(overlay / manifest['registry_file']).read_bytes()
    require(sha256(registry).hexdigest() == manifest['registry_sha256'], 'Registry hash mismatch')

    hyc = composition['plans']['hyc']
    require(hyc['hy_check']['check'] == 'ok', 'HY source check failed')
    by_logical_path = {row['logical_path']: row for row in manifest['files']}
    for scene in (hyc['part_scene'], hyc['block_scene']):
        require(scene in by_logical_path and scene[:-6] + '_0.trscn' in by_logical_path, f'Missing HY scene pair {scene}')
    require(by_logical_path[hyc['block_scene']]['sha256'] == hyc['block_sha256'], 'HY block hash mismatch')
    scene = long_path(overlay / by_logical_path[manifest['scene']]['relative_file']).read_bytes()
    require(sha256(scene).hexdigest() == manifest['scene_sha256'], 'Root scene hash mismatch')
    links = parse(scene)['deps']
    require(hyc['root_links'] and all(links.count(link) == 1 for link in hyc['root_links']), 'Missing or repeated HY root link')
    print('PASS: W21 town and overlay inventories, base pin, registry, and HY course link')


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('staging_root', type=Path)
    verify(cli.parse_args().staging_root)
