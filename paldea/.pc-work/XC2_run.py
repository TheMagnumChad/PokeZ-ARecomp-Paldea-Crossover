"""XC2 runner: mounts the xc2-centers-01 layer on the W4 p1_wrlv world and reads back the saved party / bag.

usage: XC2_run.py <plan.json>        lead slot (hidden, muted, private save copy, internal scripted input)
       XC2_run.py <plan.json> check  static: plan == regenerated control, layer digests, W4 roots, fresh label. No game.

Same mount shape as CH_services.mount (run_unified_za_qa LAYERS key `xc2_ingredient`): W4 world, the two p1_wrlv area
roots get CH's services link (CH_services.patch_root), then the layer's groups are written as data/mods/xc2-centers-<g>.
Heal plans start the lead party member at half HP in the private save copy (CH_save.prepare); buy plans do not.
`overlay(value, romfs)` is the shared-build entry (main group only by default; the root link still needs patch_root).
"""
import json
import math
import os
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True
os.environ.setdefault('BX_SV_FIXTURE', '1')

import XC2_centers as xc  # noqa: E402

QA = xc.PRIVATE / 'unified-za-qa'
AREA = xc.AREA
# town -> (readable name, SV map pin, CH npc suffixes of its nurse and clerk, TS_centers.md rows)
TOWNS = {'lp': ('Los Platos (East)', 'PC_02', '0037', '0036'),
         'co': ('Cortondo (East)', 'PC_07', '0043', '0042')}
KINDS = {'heal': 'nurse', 'buy': 'clerk'}
CAPTURES = {
    'heal': [8900, 9216, 9260, 9400, 9800, 10300, 10900, 11300, 11900],
    'buy': [8900, 9216, 9300, 9500, 9740, 9850, 10300, 10900, 11300, 11900],
}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def label_of(town, kind):
    return f'xc2-{town}-{kind}-a01'


def contact(town, kind):
    """The TS counter contact on the player's side of the counter and its W4-ground arrival (0.4 inside the box)."""
    from CH_census import ground

    _, _, nurse, clerk = TOWNS[town]
    suffix = nurse if kind == 'heal' else clerk
    placement = json.loads(xc.chs.read_stage(xc.CH)[1]['placement.json'])
    actor, = [r for r in placement if r['npc'].endswith('_' + suffix) and r['area'] == xc.OLD]
    require(actor['role'] == KINDS[kind], 'CH actor role changed')
    points = [p for p in json.loads((xc.TS / 'manifest.json').read_bytes())['points']
              if p['kind'] == 'counter' and p['area'] == xc.OLD and p['role'] == KINDS[kind]]
    ax, _, az = actor['talk'][0]
    point = min(points, key=lambda p: math.hypot(p['xyz'][0] - ax, p['xyz'][2] - az))
    require(math.hypot(point['xyz'][0] - ax, point['xyz'][2] - az) < .1, f'No TS contact at the {kind} anchor')
    x, y, z = point['xyz']
    x, z = x + math.sin(point['yaw']) * .4, z + math.cos(point['yaw']) * .4
    return point['name'], [round(v, 3) for v in ground(xc.OLD, x, y, z, lift=1.5)]


def control(town, kind):
    from W6C_run import BOOT
    import CH_save

    name, arrival = contact(town, kind)
    manifest = json.loads((xc.OUT / 'manifest.json').read_bytes())
    # TS_qa's proven shape: turn + A at 9200, answer the dialogue, then the menu save (X, R, A) so the save can be read back
    opening = '9200:STICK_LEFT:10,9220:A:8'
    response = ('9780:A:10,10240:A:10' if kind == 'heal' else '9320:A:8,9420:A:8,9520:A:8,9730:B:8,9840:B:8')
    saving = '10600:X:10,10690:R:10,10810:A:10'
    after = '11400:STICK_UP:40'        # the game continues: the player walks away from the counter
    return {'label': label_of(town, kind), 'stop_frame': 11960, 'capture_frames': CAPTURES[kind],
            'input': ','.join((BOOT, opening, response, saving, after)), 'trace_reads': True,
            'supplied_save_seed': CH_save.SEED_NAME,
            'xc2_ingredient': {'layer': xc.OUT.name, 'manifest_sha256': xc.digest((xc.OUT / 'manifest.json').read_bytes()),
                               'area': AREA, 'groups': ['main', 'w7', 'w19'], 'contact': name, 'kind': kind,
                               'travel_position': arrival, 'link_readonly_w4_assets': True}}


def patched_root(raw, area):
    """The one p1_wrlv area root gets CH's services link and, when it lacks it, CE's transition leaf link (the leaf
    holds the Center contact points; W21 appends both as root_links)."""
    body = xc.chs.patch_root(raw, area)
    if f'../{area}/sub_scene/ce_gimmick/ce_map_change/ce_doors_/ce_doors.trscn' not in xc.ce.scene.parse(body)['deps']:
        body = xc.ce.add_leaf(body, area)
    return body


def mount(value, data):
    import CH_save
    from za_w4_area_layer import mount as world_mount

    manifest, files = xc.read_layer()
    require(value['manifest_sha256'] == xc.digest((xc.OUT / 'manifest.json').read_bytes()) and value['link_readonly_w4_assets'],
            'Expected the pinned XC2 layer and read-only W4 asset policy')
    label = Path(data).parent.name
    require(Path(data).resolve(strict=True) == QA / label / 'data', 'Expected the runner data directory')
    area = value['area']
    _, roots = xc.chs.world_roots(area)
    world = world_mount({'area': area, 'travel_position': value['travel_position']}, data, link_readonly_assets=True)
    for rel in roots:
        target = Path(data) / rel
        require(target.stat().st_nlink == 1, f'W4 root must be a private copy: {rel}')
        target.write_bytes(patched_root(target.read_bytes(), area))
    written = 0
    for rel, raw in files.items():
        group, _, logical = rel.partition('/')
        if group not in value['groups']:
            continue
        destination = Path(xc.long(Path(data) / 'mods' / f'{xc.MOD}-{group}' / 'romfs' / logical))
        require(not destination.exists(), f'XC2 mount conflicts at {rel}')
        destination.parent.mkdir(parents=True, exist_ok=True)
        with destination.open('xb') as stream:
            stream.write(raw)
        written += 1
    fixture = None
    if value['kind'] == 'heal':
        fixture = CH_save.prepare(Path(data).parent)
        with (Path(data).parent / 'XC2_fixture.json').open('xb') as stream:
            stream.write(xc.ce.json_bytes(fixture))
    return {'mode': 'xc2', 'w4': world, 'roots_patched': len(roots), 'files': written, 'fixture': fixture}


def overlay(value, romfs):
    """Shared-build entry: the layer's groups into the test overlay romfs (root link: patch_root, separately)."""
    _, files = xc.read_layer()
    n = 0
    for rel, raw in sorted(files.items()):
        group, _, logical = rel.partition('/')
        if group in value.get('groups', ['main']):
            target = Path(xc.long(Path(romfs) / logical))
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(raw)
            n += 1
    return {'xc2_layer': xc.OUT.name, 'overlay_files': n}


def verify(out, plan):
    """Post-run readback, lead only: layer files were read, save authenticated, then HP restored / one item bought."""
    import CH_save
    from AS_run_w18_mega import inventory
    from QO_tm_run import quantity
    from za_academy_area_registry import save_context

    value = plan['xc2_ingredient']
    reads = {line.split()[0] for line in (out / 'romfs-reads.log').read_text(encoding='utf-8').splitlines() if line.strip()}
    needed = {xc.qy.ch.EVENT, xc.qy.TRIG, xc.qy.ch.PLACEMENT + '.bin', xc.qy.ch.TRANSFORM}
    if value['kind'] == 'buy':
        needed |= {xc.qy.ch.LINEUP, xc.qy.ch.SHOP}
    missing = sorted(p for p in needed if p not in reads)
    require(not missing and any('normal_pos_interact' in r for r in reads), f'Layer members never read: {missing}')
    _, _, layout, authenticate = save_context()
    before, after = CH_save.SEED.read_bytes(), (out / 'save/save_0/main').read_bytes()
    require(before != after and authenticate(after[:-32]) == after[-32:], 'Expected an authenticated new save')
    if value['kind'] == 'heal':
        report = CH_save.verify(out, json.loads((out / 'XC2_fixture.json').read_bytes()))
        require(report['hp_recovered'], 'Party HP was not restored in the saved party')
    else:
        catalog = json.loads(xc.chs.read_stage(xc.CH)[1]['mart.json'])['items']
        report = {}
        for item in catalog:
            change = quantity(after, layout, item['za_item']) - quantity(before, layout, item['za_item'])
            if change:
                report[item['za_item']] = change
        require(len(report) == 1 and list(report.values()) == [1] and inventory(after, layout)[2] < inventory(before, layout)[2],
                'Expected one Mart item bought and a money debit in the saved bag')
    (out / 'XC2_result.json').write_bytes(xc.ce.json_bytes(report))
    return report


def static(path):
    plan = json.loads(Path(path).read_bytes())
    town, kind = plan['label'].split('-')[1:3]
    require(plan == control(town, kind), 'Plan differs from the regenerated XC2 control')
    manifest, _ = xc.read_layer()
    overlay_dir, roots = xc.chs.world_roots(AREA)
    for rel, row in roots.items():      # the W4 roots take both links without conflict
        patched_root((overlay_dir / rel).read_bytes(), AREA)
    return plan, manifest


def run(path):
    plan, _ = static(path)
    label = plan['label']
    require(all(not (root / label).exists() for root in (QA, xc.PRIVATE / 'runs')), 'XC2 label already used')
    import run_unified_za_qa as qa

    qa.LAYERS['xc2_ingredient'] = 'XC2_run'
    sys.modules['XC2_run'] = sys.modules[__name__]
    status = qa.main(Path(path))
    if status:
        return status
    print(json.dumps(verify(QA / label, plan)))
    return 0


if __name__ == '__main__':
    if sys.argv[2:] == ['check']:
        p, m = static(sys.argv[1])
        print(json.dumps({'static_check': 'passed', 'label': p['label'], 'layer_files': len(m['files']),
                          'contact': p['xc2_ingredient']['contact'], 'arrival': p['xc2_ingredient']['travel_position']}))
    else:
        raise SystemExit(run(sys.argv[1]))
