"""JA ride carriers: the two named actors JA_ride_host.c binds and drives (ja_ride_a = Koraidon, ja_ride_b = Miraidon).

Each is a Z-A stock companion placement (HJ1_carriers_stage's party route: encounter-data row, standing AI, home range
0) for the RIDE form, pm0998|pm0999 form 1 (GK's staged pm1102_12_00|pm1103_12_00 ride builds, not the battle form
_11_00). Both are parked PARK_DEPTH m under the heightfield beside the Poco anchor in their own always-loaded p1_wrlv
sub scene, with the wide OuterPlayerTrigger, so the actor exists wherever the player is [live: unproven, as HJ1].
The ride-form data itself (GE/W12 port, GK's form tables and W16 records) comes from mount_forms, which is GK_run's
mount WITHOUT the Wild Zone 1 form-1 encounter swap.

  JA_carrier_stage.py stage   build private/JA/ride-carriers-01 (refuses to overwrite)
  JA_carrier_stage.py check   rebuild == stage; names == JA_ride_host.c; table readback; FO_refcheck 0 missing
Layers (JA_run.py): "ja_ride_forms": 1 -> mount_forms(1, data); "ja_ride_carriers": 1 -> mount(1, data), after it.
No game, lock or compiler here.
"""
from contextlib import contextmanager
import json
import os
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True

import HJ1_carriers_stage as C  # noqa: E402  (spawner/scene/table writers; constants patched per call)

scene = C.scene
OUT = scene.PRIVATE / 'JA/ride-carriers-01'
ROMFS = OUT / 'romfs'
MOD = 'ja-ride'
AREA = C.AREA
GROUP = f'{AREA}_ja_ride'
LEAF = f'{AREA}_placement_npc_spawner_ja'
LINK = f'../{AREA}/sub_scene/{GROUP}_/{GROUP}.trscn'
ROWS = (('ja_ride_a', 998), ('ja_ride_b', 999))
PARK_OFFSET = (-18.0, 18.0)      # opposite side of the anchor from HJ1's grid (+18, +18)
PARK_SPACING = 6.0


def require(ok, message):
    if not ok:
        raise ValueError(message)


@contextmanager
def as_ja():
    """HJ1's writers with JA's group, leaf and no object templates (party-style rows only)."""
    keep = {k: getattr(C, k) for k in ('GROUP', 'LEAF', 'TEMPLATES')}
    C.GROUP, C.LEAF, C.TEMPLATES = GROUP, LEAF, {}
    try:
        yield
    finally:
        for k, v in keep.items():
            setattr(C, k, v)


def host_names():
    text = (HERE / 'JA_ride_host.c').read_text(encoding='utf-8')
    found = re.search(r'ja_names\[2\] = \{"(\w+)", "(\w+)"\};', text)
    require(found, 'JA_ride_host.c carrier names not found')
    return list(found.groups())


def carriers():
    from W4_area_import import height_at
    rows = []
    ax, az = scene.ANCHOR_XZ
    for i, (name, dev) in enumerate(ROWS):
        x, z = ax + PARK_OFFSET[0] + (i - 0.5) * PARK_SPACING, az + PARK_OFFSET[1]
        h = height_at(x, z)
        require(h is not None, f'no heightfield under park spot {i}')
        rows.append(dict(name=name, kind='party', form=f'pm{dev:04}_01_00', devNo=dev, formNo=1,
                         species=f'ride_{"ab"[i]}', xyz=[x, h['height'] - C.PARK_DEPTH, z],
                         spawner=f'spawner_ja_ride_car_{i:04}'))   # 24 = the donor's width
    require([r['name'] for r in rows] == host_names(), 'carrier names differ from JA_ride_host.c')
    return rows


def build():
    from W9_archive import Game
    rows = carriers()
    with as_ja(), Game('za') as za:
        files = C.scene_files(rows)
        table_files = C.tables(rows, {}, C.stock_reader(za))
    manifest = {'task': 'JA', 'layer': MOD, 'private': True, 'packaged': False, 'area': AREA, 'link': LINK,
                'trigger_radius': C.TRIGGER_RADIUS, 'native_verified': False, 'carriers': rows,
                'files': {k: {'bytes': len(v), 'sha256': C.sha(v)} for k, v in sorted(files.items())},
                'tables_on_stock': {k: C.sha(v) for k, v in sorted(table_files.items())}}
    return files, table_files, manifest


def stage():
    files, table_files, manifest = build()
    require(not OUT.exists(), f'{OUT} exists; stages are never overwritten')
    for k, v in (files | table_files).items():
        p = ROMFS / k
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(v)
    (OUT / 'manifest.json').write_bytes(C.jbytes(manifest))
    print(json.dumps({'stage': str(OUT), 'files': len(files), 'tables': len(table_files)}))
    return 0


def sealed():
    raw = (OUT / 'manifest.json').read_bytes()
    m = json.loads(raw)
    for k, e in m['files'].items():
        require(C.sha((ROMFS / k).read_bytes()) == e['sha256'], f'carrier stage changed: {k}')
    for k, digest in m['tables_on_stock'].items():
        require(C.sha((ROMFS / k).read_bytes()) == digest, f'carrier table changed: {k}')
    return m, C.sha(raw)


def check():
    import W4_scene_write as W
    import W6C_build as B
    import W6C_scene as S
    from W9_flat import Schema
    from FO_refcheck import check as refcheck, default_stock
    files, table_files, manifest = build()
    m, stamp = sealed()
    require(m == json.loads(C.jbytes(manifest)), 'rebuild differs from the sealed stage')
    names = host_names()
    paths = C.table_paths()
    decode = lambda key, base: Schema(B._za(base + '.bfbs')).decode((ROMFS / paths[key]).read_bytes())  # noqa: E731
    placed = {r['id']: r for r in C.flat(decode('placement', B.L['placement'])) if r['id'].startswith('ja_')}
    require(sorted(placed) == sorted(names), 'placement ids != JA_ride_host.c names')
    leaf = W.parse((ROMFS / f'{C.SCN}/{AREA}/sub_scene/{GROUP}/{LEAF}_/{LEAF}.trscn').read_bytes())
    spawners = {S.name(o) for o in leaf['objects']}
    used = {r['appearingConditionList'][0]['spawnerObjectInfoList'][0]['objectName'] for r in placed.values()}
    require(spawners == used and len(spawners) == 2, 'spawner objects != placement objectNames')
    pets = {r['id']: r for r in C.flat(decode('pokemon', C.POKEMON))}
    require(all(r['encountId'] in pets and pets[r['encountId']]['formNo'] == 1 for r in placed.values()),
            'carrier encounter rows must be the ride form (formNo 1)')
    res = refcheck({k: ROMFS / k for k in m['files']}, default_stock())
    require(not res['rows'] and res['strict_missing'] == 0, f"FO_refcheck: {res['rows'][:4]}")
    mounted = f'{scene.QA.as_posix()}/{scene.LABELS["host"]}/data/mods/{MOD}/romfs/'
    longest = len(mounted) + max(map(len, [*m['files'], *paths.values()]))
    require(longest < 260, f'mounted path {longest} reaches MAX_PATH')
    print(json.dumps({'ok': True, 'carriers': names, 'files': len(m['files']), 'references': res['references'],
                      'missing': len(res['rows']), 'longest_mounted_path': longest, 'manifest_sha256': stamp}))
    return 0


def mount_forms(value, data):
    """GK_run.mount minus the Wild Zone 1 encounter swap: the ride forms exist, nothing spawns them in the wild."""
    import GK_run as gk
    if value != 1:
        raise ValueError(value)
    dest = Path(data) / 'mods/gk/romfs'
    dest.mkdir(parents=True, exist_ok=False)
    ge = gk.PRIVATE / 'GE/w12/romfs'
    count = 0
    for source in (ge, gk.GK / 'w12-gk-01/romfs', gk.GK / 'w16-gk-01/mods/w16-overworld-behavior/romfs'):
        require(source.is_dir(), f'missing {source}')
        for folder, dirs, names in os.walk(source):
            if source == ge and Path(folder) == ge / 'ik_pokemon':
                dirs.remove('data')
            for name in names:
                path = Path(folder) / name
                target = dest / path.relative_to(source)
                require(len(str(target)) < 260, f'{target} reaches MAX_PATH')
                target.parent.mkdir(parents=True, exist_ok=True)
                os.link(path, target)
                count += 1
    return dict(mode='ja-ride-forms', value=value, files=count)


def mount(value, data):
    """Append the two carriers to the mounted tables, add the scene files, link the group from the p1_wrlv roots."""
    import W4_scene_write as sw
    import W9X_titan as w9x
    from CH_services import world_roots
    from W9_archive import Game
    if value != 1:
        raise ValueError(value)
    m, stamp = sealed()
    data = Path(data).resolve(strict=True)
    mine = data / 'mods' / MOD / 'romfs'
    for k in m['files']:
        require(not w9x.present(data, k), f'Two layers provide {k}')
        target = mine / k
        target.parent.mkdir(parents=True, exist_ok=True)
        os.link(ROMFS / k, target)
    owners = {k: w9x.present(data, k) for k in C.table_paths().values()}
    require(all(len(v) <= 1 for v in owners.values()), f'a table has two mounted providers: {owners}')
    with as_ja(), Game('za') as za:
        fallback = C.stock_reader(za)

        def read(logical):
            if owners[logical]:
                return (data / 'mods' / owners[logical][0] / 'romfs' / logical).read_bytes()
            return fallback(logical)
        out = C.tables(m['carriers'], {}, read)
    for logical, body in out.items():
        base = data / 'mods' / (owners[logical][0] if owners[logical] else MOD) / 'romfs' / logical
        w9x.private_write(base, body)
    _, roots = world_roots(AREA)
    for name in roots:
        target = data / name
        value_ = sw.parse(target.read_bytes())
        require(m['link'] not in value_['deps'], 'p1_wrlv already links the JA carrier layer')
        value_['objects'].append(sw.subscene(m['link']))
        value_['deps'].append(m['link'])
        body = sw.write(value_)
        require(sw.parse(body) == value_, 'carrier root patch round trip failed')
        w9x.private_write(target, body)
    return {'carriers': len(m['carriers']), 'files': len(m['files']), 'manifest_sha256': stamp,
            'tables_over': {k.rsplit('/', 1)[-1]: v[0] for k, v in owners.items() if v}}


if __name__ == '__main__':
    cmd = sys.argv[1:2]
    table = {'stage': stage, 'check': check}
    sys.exit(table[cmd[0]]() if cmd and cmd[0] in table else print(__doc__) or 2)
