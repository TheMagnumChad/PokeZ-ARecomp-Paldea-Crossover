"""Compose DN as a versioned, independently mountable W4D2 release on private D:."""
from argparse import ArgumentParser
from hashlib import file_digest
import json
import os
from pathlib import Path
from unittest.mock import patch

import DN_assets as assets
import W4_scene_write as scenes
from W4_area_import import STAGING, SV_SOURCE, za_overlap
from sv_source import PRIVATE
from violet_scene_bedroom_additive_collision import metadata


RELEASE = SV_SOURCE.workspace(PRIVATE / 'chatgpt/DN') / 'dlc-01'
MANIFEST = 'overlay-manifest.json'


def long_path(path):
    name = str(path.absolute())
    return Path('\\\\?\\' + name) if os.name == 'nt' and not name.startswith('\\\\?\\') else path


def file_hash(path):
    with long_path(path).open('rb') as stream:
        return file_digest(stream, 'sha256').hexdigest()


def atomic_file(path, body):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + '.partial')
    tmp.write_bytes(body)
    tmp.replace(path)


def layer(area):
    profile, light, report = assets.lighting(area)
    files = {profile: light}
    proof = {'light': report, 'profile': profile}
    if area == 'p1_db2v':
        dome, proof['dome'] = assets.centrepiece()
        files.update(dome)
    overlap = za_overlap(files)
    if overlap:
        raise ValueError(f'DN files overlap stock Z-A: {overlap}')
    return files, proof


def stage_layer(area):
    files, proof = layer(area)
    from FY_render import changes
    files.update(changes(files))
    root = long_path(RELEASE / 'layers' / area)
    rows = [metadata(path, files[path]) for path in sorted(files)]
    seal = json.dumps(dict(area=area, sv_identity=SV_SOURCE.identity(), files=rows, plan=proof),
                      sort_keys=True, indent=1).encode()
    if root.exists():
        if (root / 'layer.json').read_bytes() != seal:
            raise ValueError(f'DN layer inputs changed: {area} needs a new release')
        for row in rows:
            if file_hash(root / row['relative_file']) != row['sha256']:
                raise ValueError(f'Staged layer changed: {row["logical_path"]}')
    else:
        work = root.with_name(area + '-' + assets.digest(seal)[:20] + '.partial')
        for row in rows:
            atomic_file(work / row['relative_file'], files[row['logical_path']])
        atomic_file(work / 'layer.json', seal)
        work.rename(root)
    return files, proof


def compose(area, base_dir, dest, files, proof):
    base_dir, dest = long_path(base_dir), long_path(dest)
    base_bytes = (base_dir / MANIFEST).read_bytes()
    base = json.loads(base_bytes)
    stack = base['w4v']
    if (base['area_id'] != area or base.get('sv_identity') != SV_SOURCE.identity() or base.get('failed_parts')
            or stack['base_area'] != area[:-1] + 'b'
            or not {'lod', 'clod', 'w4c', 'grass', 'wmat'} <= set(stack['layers'])):
        raise ValueError(f'{area} needs the completed W4D2 stack from the same SV copy')
    proof = dict(proof, base_manifest_sha256=assets.digest(base_bytes))
    rows = {r['logical_path']: r for r in base['files']}
    changes = dict(files)
    for path, body in files.items():
        if path in rows and rows[path]['sha256'] != assets.digest(body):
            raise ValueError(f'DN dependency conflicts with the sealed world: {path}')
    window = dict(stack['window'])
    if 'dome' in proof:
        path = base['scene']
        alias = path.removesuffix('.trscn') + '_0.trscn'
        root_bytes = (base_dir / rows[path]['relative_file']).read_bytes()
        if assets.digest(root_bytes) != base['scene_sha256'] or any(
                rows[p]['sha256'] != base['scene_sha256'] for p in (path, alias)):
            raise ValueError('DLC world root aliases do not match the seal')
        root = scenes.parse(root_bytes)
        link = proof['dome']['root_link']
        if link in root['deps']:
            raise ValueError('Dome already present in W4D2 root')
        root['objects'].append(scenes.subscene(link))
        root['deps'].append(link)
        changes[path] = changes[alias] = scenes.write(root)
        if scenes.parse(changes[path]) != root:
            raise ValueError('Composed dome link failed readback')
        blocks = proof['dome']['collision']['blocks']
        window['max_colliders_loaded'] += blocks
        window['dn_resident_colliders'] = blocks
        for entry in window.get('worst_windows', []):
            entry['colliders'] += blocks
    if window['max_colliders_loaded'] > window['limit']:
        raise ValueError(f'{area} exceeds the collider window with DN: {window}')
    registry = (base_dir / base['registry_file']).read_bytes()
    if assets.digest(registry) != base['registry_sha256']:
        raise ValueError('W4D2 registry hash mismatch')
    selector = proof['light']['selector']
    registry = assets.bind_light(registry, area, selector)
    rows.update({p: metadata(p, body) for p, body in changes.items()})
    root = rows[base['scene']]
    manifest = base | dict(files=[rows[p] for p in sorted(rows)], scene_sha256=root['sha256'], scene_bytes=root['size'],
                           registry_sha256=assets.digest(registry), native_load_verified=False, dn=proof,
                           w4v=stack | dict(light=selector, layers=[*stack['layers'], 'dn'], window=window))
    seal = json.dumps(manifest, sort_keys=True, indent=1).encode()
    if (dest / MANIFEST).exists():
        if (dest / MANIFEST).read_bytes() != seal:
            raise ValueError(f'{dest} is already sealed with different inputs; use a fresh DN release')
        return manifest
    # A work directory belongs to this base/layer combination. A retry reuses existing hard links
    # and rewrites only incomplete authored payloads. The mount sees the result after the rename.
    work = dest.parent / ('build-' + assets.digest(seal)[:20])
    for logical, row in rows.items():
        target = work / row['relative_file']
        if logical in changes:
            atomic_file(target, changes[logical])
        else:
            source = base_dir / row['relative_file']
            if target.exists():
                if not target.samefile(source):
                    raise ValueError(f'Resume found a foreign file: {target}')
                continue
            if source.stat().st_size != row['size'] or file_hash(source) != row['sha256']:
                raise ValueError(f'W4D2 asset hash mismatch: {logical}')
            target.parent.mkdir(parents=True, exist_ok=True)
            os.link(source, target)
    atomic_file(work / base['registry_file'], registry)
    atomic_file(work / MANIFEST, seal)
    work.rename(dest)
    return manifest


def stage():
    for area in assets.REGIONS:
        src = STAGING / area / 'overlay'
        if not (src / MANIFEST).is_file():
            raise ValueError(f'First finish the W4D2 stack for {area}: {src / MANIFEST}')
        files, proof = stage_layer(area)
        manifest = compose(area, src, RELEASE / area / 'overlay', files, proof)
        print(f'{area}: {len(manifest["files"])} files, {manifest["w4v"]["light"]}', flush=True)


def mount(value, data):
    import za_w4_area_layer as w4
    area = value['area']
    if area not in assets.REGIONS or value.get('link_readonly_w4_assets') is not True or value.get('areas'):
        raise ValueError('DN pan requires a single DLC area and read-only asset links')
    with patch.object(w4.W4_area_mount, 'STAGING', long_path(RELEASE)):
        return w4.mount(value, data, link_readonly_assets=True)


def verify_pan(plan):
    from BW3_run import complete_read
    area = plan['dn_dlc_ingredient']['area']
    root = long_path(RELEASE / area / 'overlay')
    manifest = json.loads((root / MANIFEST).read_bytes())
    run_dir = PRIVATE / 'unified-za-qa' / plan['label']
    receipt = json.loads((run_dir / 'receipt.json').read_bytes())
    if not all(receipt.get(k) is True for k in ('fresh_private_save', 'supplied_seed_verified',
               'explicit_private_desktop_requested', 'source_romfs_unchanged', 'game_render_series_complete')):
        raise ValueError('Incomplete private pan receipt')
    sizes = {r['logical_path']: r['size'] for r in manifest['files']}
    dome = manifest['dn']['dome']
    resident = next(p for p in sizes if p.endswith('/p1_pdnd_0.trscn'))
    required = [manifest['scene'].removesuffix('.trscn') + '_0.trscn', resident, manifest['dn']['profile'],
                *dome['models']]
    required.extend(p for p in sizes if p.endswith('.trmtr') and assets.DOME in p)
    tracked = {p: [] for p in [*required, *dome['meshes']]}
    with (run_dir / 'romfs-reads.log').open(encoding='ascii', errors='replace') as stream:
        for line in stream:
            path, offset, size, *_ = line.split()
            if path in tracked:
                tracked[path].append((int(offset, 16), int(size, 16)))
    full = {p for p, ranges in tracked.items() if complete_read(ranges, sizes[p])}
    if set(required) - full or not full.intersection(dome['meshes']):
        raise ValueError(f'Incomplete dome delivery. Missing {sorted(set(required) - full)}; '
                         f'completed mesh LODs {sorted(full.intersection(dome["meshes"]))}')
    print(f'{plan["label"]}: full area, DLC profile, dome scene, model, material and mesh reads; inspect captures')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument('--stage', action='store_true')
    action.add_argument('--check', action='store_true')
    action.add_argument('--layers', action='store_true', help='Stage just the two small standalone DN layers')
    action.add_argument('--run', type=Path)
    from world_source_args import world_args
    args = parser.parse_args(world_args())
    if args.run:
        import run_unified_za_qa as qa
        qa.LAYERS['dn_dlc_ingredient'] = 'DN_terarium'
        status = qa.main(args.run)
        if not status:
            verify_pan(json.loads(args.run.read_bytes()))
        raise SystemExit(status)
    assets.az.no_children()
    if args.stage:
        stage()
    else:
        for region in assets.REGIONS:
            bodies, receipt = stage_layer(region) if args.layers else layer(region)
            print(region, len(bodies), receipt['light']['sha256'], receipt.get('dome', {}).get('collision', {}))
