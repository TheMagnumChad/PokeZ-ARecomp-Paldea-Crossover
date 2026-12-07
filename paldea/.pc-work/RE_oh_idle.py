"""Stage fresh OH speech variants from local placement and TrainerData records."""

import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory

import W24_sv_overlay as O
import W6C_build as W
from QQ_idle import CAST_LINES
from W24_sv_layer import _long


PRIVATE = O.OUT.parents[1]
TEMP = PRIVATE.parents[1] / 'temp'
SPECS = TEMP / 're'
BASES = {
    'ne': ('w6t-03-t1-tf6-svg', 'w6t-03-t1-tf6'),
    'io': ('w6t-league-02-tf6-stock-svg', 'w6t-03-t1-f3-tf6'),
    'ka': ('w6t-league-02-tf6-stock-svg', 'w6t-03-t1-f3-tf6'),
    'ri': ('w6t-league-02-tf6-stock-svg', 'w6t-03-t1-f3-tf6'),
    'jm': ('jm-ch-compass-qa-tf6-w6-g01', None),
}


def read(path):
    return json.loads(path.read_bytes())


def encoded(value):
    return json.dumps(value, indent=2, ensure_ascii=False) + '\n'


def trainer(source_id, label):
    if not label:
        raise ValueError(f'Missing SV TrainerData name: {source_id}')
    return ['common/trmsg', f'TRID_{source_id.upper()}_TRMSG_FIGHT_POPUP', label, 'common/trname']


def bindings(manifest, trainer_stage):
    npcs = manifest['npcs']
    _, placement = W.placements()
    rows = {}
    for source, _, npc, *_ in W.TRAINERS:
        if npc in npcs:
            row = placement[source]
            rows[npc] = trainer(row['source_id'], row['source_name_label'])
    if trainer_stage:
        overlay = PRIVATE / trainer_stage / 'overlay' / 'overlay-manifest.json'
        for row in read(overlay)['trainers']:
            if row['npc'] in npcs:
                rows[row['npc']] = trainer(row['sv_id'], row['name_label'])
    else:
        placement = read(Path(manifest['base_stage_dir']) / 'placement.json')
        folders = {r['npc']: {'shop_man': 'tr0520_fs', 'pokecen_woman': 'tr0510_pc'}[r['object']]
                   for r in placement if r['role'] in ('nurse', 'clerk') and r['npc'] in npcs}
        for npc, folder in folders.items():
            if npcs[npc].split('-', 1)[0] != folder:
                raise ValueError(f'CH service role differs from the converted actor: {npc}')
            rows[npc] = [*CAST_LINES[folder], None]
    return rows


def variant(base, trainer_stage):
    old = O.OUT / base
    name = base + '-re01'
    target = O.OUT / name
    manifest = read(old / 'sv-manifest.json')
    manifest.update(stage=name, sv_idle_sources=bindings(manifest, trainer_stage))
    if target.exists():
        if read(target / 'sv-manifest.json') != manifest:
            raise ValueError(f'Existing variant differs: {name}')
        return name
    with TemporaryDirectory(prefix='re-', dir=O.OUT) as folder:
        pending = Path(folder) / name
        for rel in manifest['files']:
            dst = pending / 'romfs' / rel
            os.makedirs(_long(dst.parent), exist_ok=True)
            os.link(_long(old / 'romfs' / rel), _long(dst))
        (pending / 'sv-manifest.json').write_text(encoded(manifest), encoding='utf-8')
        pending.rename(target)
    return name


def main():
    seeds = TEMP / 'qq'
    SPECS.mkdir(exist_ok=True)
    paths = []
    variants = {}
    for view, (base, trainer_stage) in BASES.items():
        old = f'qq-oh-{view}01'
        label = f're-oh-{view}01'
        for area in ('runs', 'unified-za-qa'):
            if any((PRIVATE / area / slot).exists() for slot in (label, f'paldea-unified-za-{label}')):
                raise ValueError(f'Occupied run label: {label}')
        if base not in variants:
            variants[base] = variant(base, trainer_stage)
        control = SPECS / f'{label}.json'
        plan = json.loads((seeds / f'{old}.json').read_text(encoding='utf-8-sig').replace(old, label))
        plan['w24_sv_ingredient']['sv'] = variants[base]
        control.write_text(encoded(plan), encoding='utf-8')
        spec = read(seeds / f'{old}-spec.json')
        spec['label'] = label
        spec['purpose'] += ' Check nearby converted actors for their SV idle line and name, including nameless service staff.'
        spec['command'][3] = control.as_posix()
        path = SPECS / f'{label}-spec.json'
        path.write_text(encoded(spec), encoding='utf-8')
        paths.append(path.as_posix())
    (TEMP / 're-new-specs.txt').write_text('\n'.join(paths) + '\n', encoding='utf-8')


if __name__ == '__main__':
    main()
