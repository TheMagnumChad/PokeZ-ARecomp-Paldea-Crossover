"""Compose the retained stock Violet W5 and W16 layers with SI's tutorial carrier."""

import json
from hashlib import sha256
from pathlib import Path

import HX_w5_wrlv as hx
import W5R_build as w5
from W9X_titan import present, private_write

PRIVATE = Path('D:/Games/Paldea/pc-agent-20261114/private')
AO = PRIVATE / 'w5/ao-spawn-03-violet/ao-w5-violet-world'
W16 = PRIVATE / 'w16/overlay-v6'
TABLES = {w5.TABLE_PATHS[key] + '.bin': key for key in hx.KEY_FIELD}
ZONE = 'world/ik_scene/field/area/p1_wrlv/sub_scene/p1_wrlv_zone'
MOD = 'tz-w'
INPUTS = ('a928e1a6bd3402bb62a565fe6b53996facfaeec5bf982090d73be2637ef9f2d8',
          '960941c09f168c04ee27c23aa01967e5f682713ce82c35228239427942446158')


def manifests():
    paths = [root / 'overlay-manifest.json' for root in (AO, W16)]
    raw = [path.read_bytes() for path in paths]
    if tuple(sha256(data).hexdigest() for data in raw) != INPUTS:
        raise ValueError('TZ AO or W16 fixture manifest changed')
    docs = [json.loads(data) for data in raw]
    return paths, docs


def merge(read_active=None):
    from SI_open import append_table, carrier_rows, carrier_scenes

    manifests()
    _, files, _ = hx.read_layer(AO)
    static_scenes = carrier_scenes() if read_active is None else None
    static_rows = carrier_rows() if read_active is None else None
    out = {}
    for old, raw in files.items():
        logical = hx.rename(old.encode()).decode()
        if logical not in TABLES and not logical.startswith(ZONE):
            continue
        stock_violet = hx.rename(raw)
        if logical in TABLES:
            key = TABLES[logical]
            mounted = read_active(logical) if read_active else append_table(key, w5.table(key)[2], static_rows[key])
            if mounted is None:
                raise ValueError(f'TZ active wild table missing after SI: {logical}')
            out[logical] = hx.merge_table(key, [mounted, stock_violet])[0]
        else:
            mounted = read_active(logical) if read_active else static_scenes.get(logical)
            out[logical] = hx.merge_scene(mounted, stock_violet, logical) if mounted and mounted != stock_violet else stock_violet
    if TABLES.keys() - out.keys() or f'{ZONE}_/p1_wrlv_zone.trscn' not in out:
        raise ValueError('TZ stock Violet wild inputs lost a table or the area zone root')
    return out


def mount(data):
    _, behavior, behavior_stamp = hx.read_layer(W16)

    def target(mod, logical):
        return Path(data) / 'mods' / mod / 'romfs' / logical

    def owner(logical):
        mods = present(data, logical)
        if len(mods) > 1:
            raise ValueError(f'TZ wild member has multiple owners: {logical} ({mods})')
        return target(mods[0] if mods else MOD, logical)

    def existing(logical):
        path = owner(logical)
        return path.read_bytes() if path.is_file() else None

    merged = merge(existing)
    for logical, raw in merged.items():
        private_write(owner(logical), raw)
    for logical, raw in behavior.items():
        target_path = owner(logical)
        if target_path.is_file():
            if target_path.read_bytes() != raw:
                raise ValueError(f'TZ W16 conflicts with the mounted behavior member: {logical}')
        else:
            private_write(target_path, raw)
    return {'stock_wild_members': len(merged), 'w16_members': len(behavior), 'w16_manifest': behavior_stamp}
