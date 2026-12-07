"""Bind the Route 1 trainers, Los Platos staff and Team Star to retained W24 packs."""

from copy import deepcopy
from hashlib import sha256
import json

PACKS = {
    'nurse': 'tr0510_pc-tr0510_00',
    'mart': 'tr0520_fs-tr0520_00',
    'star_a': 'tr0610_tribef-tr0610_00',
    'star_b': 'tr0600_tribem-tr0600_00',
    'route0': 'tr0360_tanpan-tr0360_00',
    'route1': 'tr0670_schildf-tr0670_00_00',
    'route2': 'tr0680_syouthf-tr0680_00_00',
    'route3': 'tr0360_tanpan-tr0360_00',
    'route4': 'tr0890_deliverer-tr0890_00',
}


def inputs():
    from TZ_open import PRIVATE, TV
    from TZ_story import actor

    root = PRIVATE / 'w24/chars3g-full-02'
    overrides, templates, files = {}, {}, {}
    for key, pack in PACKS.items():
        folder = root / pack
        doc = json.loads((folder / 'pack-manifest.json').read_bytes())
        template = doc['template']
        tid = template['id']
        TV.require(doc['version'] == 'w24-convert3-04' and doc['graph_fix']['mode'] == 'own' and not doc.get('base'),
                   f'TZ cast needs a complete W24 REV 04 pack: {pack}')
        overrides[actor(key)] = tid
        TV.require(templates.setdefault(tid, template) == template, f'TZ cast template collision: {tid}')
        for rel, stamp in doc['files'].items():
            src = folder / 'romfs' / rel
            existing = files.setdefault(rel, (src, stamp))
            TV.require(existing[1]['sha256'] == stamp['sha256'], f'TZ cast file collision: {rel}')
    return overrides, templates, files


def tables(read):
    from TZ_open import ASSET, B, OBJTEMP, PLACEMENT, TV
    from W9_flat import Schema
    from W9_flat_write import encode

    wanted, templates, _ = inputs()
    objtemp = OBJTEMP + '.bin'
    paths = (ASSET, PLACEMENT, objtemp)
    schemas = {path: Schema(B._za(path.removesuffix('.bin') + '.bfbs')) for path in paths}
    data = {path: schemas[path].decode(read(path)) for path in paths}
    assets, placement, objects = (data[path] for path in paths)
    old_assets = {row['assetId']: row for row in assets['root']}
    old_objects = {row['id']: row for row in objects['root']}
    added = {}
    for group in placement['values']:
        for row in group['root']:
            npc = row['id']
            if npc not in wanted:
                continue
            alias = 'w24_' + npc
            if alias not in added:
                TV.require(alias not in old_assets, f'TZ cast alias already mounted: {alias}')
                asset = deepcopy(old_assets[row['assetId']])
                asset['assetId'] = alias
                for info in asset['npcInfoList']:
                    info['objectTemplateId'] = wanted[npc]
                assets['root'].append(asset)
                added[alias] = asset
            row['assetId'] = alias
    TV.require(len(added) == len(wanted), 'TZ cast did not bind every actor')
    for tid, row in templates.items():
        if tid in old_objects:
            TV.require(old_objects[tid] == row, f'TZ cast object-template collision: {tid}')
        else:
            objects['root'].append(row)
    result = {path: encode(schemas[path], data[path]) for path in paths}
    TV.require(all(schemas[path].decode(result[path]) == data[path] for path in paths), 'TZ cast failed readback')
    return result


def verified_files():
    from TZ_open import QF

    _, _, files = inputs()
    for path, (src, stamp) in files.items():
        raw = QF.long(src).read_bytes()
        if sha256(raw).hexdigest() != stamp['sha256']:
            raise ValueError(f'TZ cast source changed: {path}')
        yield path, raw
