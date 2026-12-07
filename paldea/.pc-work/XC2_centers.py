"""XC2: in-place Pokemon Center healing and Mart menus at all 34 Paldea Centers (31 field + 3 Mesagoza).

Composes the layer with the SAME code the W21 release install uses (CH stage + QY services + TS counter contacts ->
QY_seamless.mount_contacts / mount_events on a scratch packaged tree), then publishes only the result.
Nothing is authored here and no game data is copied by hand: the stage inputs are generated from the user's own SV copy
(CH_services.py / QY_seamless.py / TS_centers.py stage) and everything stays under D:.

  XC2_centers.py stage    write private/xc2-centers-01 (refuses to overwrite)
  XC2_centers.py check    re-compose in memory, compare to the sealed layer, run the invariants
  XC2_centers.py specs    write the six town specs + D:/Games/Paldea/temp/xc2-specs.txt   (static, no game)

Layer shape: manifest.json {files: {<mod>/<romfs path>: sha256}, groups}; groups: main (the service tables, scenes,
trigger rows, event, shop and lineup tables), w7 (system_flag with the badge flags), w19 (item_data with the ported SV
items). A shared build that already carries W7/W19 mounts `main` only. The world root link is NOT in the layer (it must
be appended to the one mounted p1_wrlv root: CH_services.patch_root, done by XC2_run at mount).
"""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True
os.environ.setdefault('BX_SV_FIXTURE', '1')     # the retained Violet 4.0.0 copy on D: (same as CH/TS/QY)

import CE_transitions as ce  # noqa: E402
import CH_services as chs  # noqa: E402
import QY_seamless as qy  # noqa: E402
import TS_centers as ts  # noqa: E402

PRIVATE = ce.PRIVATE
CH = PRIVATE / 'chatgpt/CH/compass-04-gated'
TS = PRIVATE / 'ts/center-fixture-compass-03'
OUT = PRIVATE / 'xc2-centers-01'
WORK = Path('D:/Games/Paldea/temp/xc2-work')
OLD, AREA = 'p1_wrld', 'p1_wrlv'
KIND = 'xc2-centers-01'
MOD = 'xc2-centers'
GROUPS = {'ch-w7-flags': 'w7', 'w19-sv-items': 'w19'}      # stage mod -> group; everything else is `main`
GEOMETRY = ('.bntx', '.trmbf', '.trmsh')
EXPECTED = {'centers': 34, 'field': 31, 'city': 3, 'nurses': 34, 'clerks': 34, 'counter_points': 140}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(raw):
    return sha256(raw).hexdigest()


def long(path):
    return '\\\\?\\' + os.path.abspath(path)


def rename(raw):
    return raw.replace(OLD.encode(), AREA.encode())


def leaf_sources():
    """The two transition leaves QY filters: world (CE stub doors) and Mesagoza (DY storefront + stub doors)."""
    out = {}
    for area, stage in ((ce.WORLD, PRIVATE / 'chatgpt/CE/doors-02'), (ce.CITY, PRIVATE / 'chatgpt/DY/city-02')):
        path = ce.leaf_path(area)
        found = [p for p in stage.glob('mods/*/romfs/' + path) if p.is_file()]
        require(len(found) == 1, f'Expected one {area} leaf in {stage.name}, found {len(found)}')
        out[area] = found[0].read_bytes()
    return out


def compose(work):
    """Run the release composition on `work` (a scratch dir). Returns ({'<mod>/<logical>': bytes}, metadata)."""
    ch_receipt, ch_files, ch_stamp = chs.read_stage(CH)
    require(ch_receipt['variant'] == 'compass' and ch_receipt['gate'] == 'gated', 'XC2 needs the Compass gated CH stage')
    qy_receipt = qy.read_stage()
    receipt, leaves = ts.apply(TS, qy.ROOT, qy_receipt, CH)
    mods = work / 'mods'
    for rel, raw in ch_files.items():
        if rel.startswith('mods/'):
            target = Path(long(mods.parent / rename(rel.encode()).decode()))
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(raw if rel.endswith(GEOMETRY) or rel.endswith('.mod.json') else rename(raw))
    for area, raw in leaf_sources().items():
        area_new = AREA if area == ce.WORLD else area
        for logical in ce.aliases(ce.leaf_path(area_new)):
            target = Path(long(mods / 'xc2-leaves/romfs' / logical))
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(rename(raw) if area == ce.WORLD else raw)
    rooms = qy.mount_contacts(work, qy.ROOT, receipt, leaves=leaves)
    qy.mount_events(work, qy.ROOT, receipt, None)
    source_mart = json.loads(chs.read_stage(CH)[1]['mart.json'])
    ts.verify_stock((work / qy.BASE / qy.ch.LINEUP).read_bytes(), source_mart['items'])
    files, seen = {}, {}
    for folder, _, names in os.walk(long(mods)):
        for name in names:
            full = Path(folder, name)
            rel = full.relative_to(long(mods)).as_posix()
            mod, _, logical = rel.partition('/romfs/')
            group = GROUPS.get(mod, 'main')
            require(logical not in seen, f'Two mods hold {logical}: {seen.get(logical)} and {mod}')
            seen[logical] = mod
            if mod == 'xc2-leaves' and not (logical in {p for a in (AREA, ce.CITY) for p in ce.aliases(ce.leaf_path(a))}):
                raise ValueError(f'Unexpected leaf member {logical}')
            if rel.endswith('/mod.json'):
                continue
            files[f'{group}/{logical}'] = full.read_bytes()
    meta = dict(kind=KIND, ch=ch_stamp, ch_stage=ch_receipt['stage'], qy=ce.digest((qy.ROOT / 'manifest.json').read_bytes()),
                ts=ce.digest((TS / 'manifest.json').read_bytes()), stub_rooms_removed=len(rooms), world=AREA,
                points=len(receipt['points']), triggers=len(receipt['triggers']))
    return files, meta, receipt


def invariants(files, receipt):
    """Counts the lead can compare with TS_centers.md (34 Centers = 31 field + 3 Mesagoza; 140 counter points)."""
    counter = [p for p in receipt['points'] if p['kind'] == 'counter']
    by_area = {}
    for p in counter:
        by_area.setdefault(p['area'], set()).add(p['role'])
    mart = json.loads(chs.read_stage(CH)[1]['mart.json'])
    tiers = {b: sum(1 for r in mart['items'] if r['badges'] <= b and not r['flag']) for b in range(9)}
    placement = json.loads(chs.read_stage(CH)[1]['placement.json'])
    pairs = {}
    for r in placement:
        if r['area'] in (OLD, 'p1_msc1'):
            pairs.setdefault((r['area'], r['parent']), set()).add(r['role'])
    require(all(roles == {'nurse', 'clerk'} for roles in pairs.values()), 'A Center lacks its nurse/clerk pair')
    field = sum(1 for (a, _) in pairs if a == OLD)
    city = sum(1 for (a, _) in pairs if a == 'p1_msc1')
    require((field, city) == (31, 3), f'Expected 31 field + 3 Mesagoza Centers, got {field}+{city}')
    require(len(counter) == EXPECTED['counter_points'] + 4 or len(counter) == EXPECTED['counter_points'],
            f'Counter contact count {len(counter)}')   # 140 TS Center contacts, 4 of them the field-side Mesagoza South aliases
    require(any(k.startswith('main/world/ik_scene/field/area/p1_wrlv/sub_scene/ce_gimmick') for k in files),
            'Missing p1_wrlv transition leaf')
    return dict(field_centers=field, city_centers=city, counter_contacts=len(counter), nurse_clerk_pairs=len(pairs),
                free_lineup_by_badges=tiers, lineup_stock=mart['gate_map'] and len(mart['items']))


def seal(files, meta, report):
    manifest = dict(meta, groups=sorted({k.split('/', 1)[0] for k in files}), report=report,
                    files={k: digest(v) for k, v in sorted(files.items())}, native_verified=False)
    return manifest


def stage():
    require(not OUT.exists(), f'{OUT} is sealed; choose a new layer name for a new revision')
    WORK.mkdir(parents=True, exist_ok=True)
    work = Path(tempfile.mkdtemp(dir=WORK))
    try:
        files, meta, receipt = compose(work)
        manifest = seal(files, meta, invariants(files, receipt))
        pending = OUT.with_name(OUT.name + '-partial')
        require(not pending.exists(), f'Remove the interrupted {pending} first')
        for rel, raw in files.items():
            group, _, logical = rel.partition('/')
            target = Path(long(pending / 'mods' / f'{MOD}-{group}' / 'romfs' / logical))
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(raw)
        (pending / 'manifest.json').write_bytes(ce.json_bytes(manifest))
        pending.rename(OUT)
    finally:
        shutil.rmtree(long(work), ignore_errors=True)
    return manifest


def read_layer(root=OUT):
    """{'<group>/<logical>': bytes}, verified against the manifest."""
    manifest = json.loads((root / 'manifest.json').read_bytes())
    require(manifest['kind'] == KIND, 'Not an XC2 layer')
    files = {}
    for rel, sha in manifest['files'].items():
        group, _, logical = rel.partition('/')
        raw = Path(long(root / 'mods' / f'{MOD}-{group}' / 'romfs' / logical)).read_bytes()
        require(digest(raw) == sha, f'XC2 member changed: {rel}')
        files[rel] = raw
    return manifest, files


def check():
    manifest, files = read_layer()
    WORK.mkdir(parents=True, exist_ok=True)
    work = Path(tempfile.mkdtemp(dir=WORK))
    try:
        fresh, meta, receipt = compose(work)
    finally:
        shutil.rmtree(long(work), ignore_errors=True)
    require(fresh == files, 'The sealed layer differs from a fresh composition of its inputs')
    require(json.loads(json.dumps(invariants(fresh, receipt))) == manifest['report'], 'Invariant report changed')
    return manifest['report']


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    cli.add_argument('command', choices=('stage', 'check', 'specs'))
    command = cli.parse_args().command
    if command == 'stage':
        print(json.dumps(stage()['report']))
    elif command == 'check':
        print(json.dumps(check()))
    else:
        import XC2_specs
        XC2_specs.write()
