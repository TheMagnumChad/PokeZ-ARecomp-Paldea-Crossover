"""XR: SV item balls -> Z-A pickups (IJ_tms pattern, proven in game for TMs). Recipe: XR_item_balls.md.
  build NAME   private/NAME: pickups.json (rows to merge), flags (CV sidecar aliases), NEW-PATH files only (ball
               object template chain = IJ's ob9302 copy of Z-A's ob0204 Poke Ball; pickup + press-A scenes), VH
               manifest. The shared tables (trigger_map_t2, npc asset / object template / spawner placement /
               transform tables, p1_wrlv root scenes) are NOT in the layer: VH_EXTRA is whole-file last-wins and the
               teaser stages trainer/opening rows into those tables at run time, so a static copy would erase them.
  merge(read, out)   appends this layer's rows to the EFFECTIVE tables (read(path) -> bytes or None: the mounted
               tree; None = stock) and returns {path: bytes} to write over them; idempotent (rows already present
               are skipped). For the runner after staging (as IJ_tms.mount).
  check NAME   unique flags / no alias or FNV collision with FG + IJ / item ids active in Z-A / snapped on a walkable
               collider, not under one; plus merge() against stock with decode readback.
Static only. Usage: XR_item_balls.py build|check NAME"""
import hashlib, json, math, struct, sys
from copy import deepcopy
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import IJ_tms as IJ  # noqa: E402

PRIVATE = Path('D:/Games/Paldea/pc-agent-20261114/private')
XK_BALLS = Path('D:/Games/Paldea/temp/xk/item-balls.tsv')      # helper XK's inventory (2823 / 297 route)
XK_MAP = Path('D:/Games/Paldea/temp/xk/item-map.tsv')          # helper XK's SV -> Z-A map (agrees with XR's)
AREA = 'p1_wrlv'
SUB = f'{IJ.SCN}/{AREA}/sub_scene'
PTS = f'{SUB}/xr_ib_gimmick/xr_ib_pts/xr_ib_pts_/xr_ib_pts.trscn'
ROUTE = ('04_01', '05_01', '04_02', '05_02', '04_03', '05_03')
FLAG = 'XR_IB_{:04d}_GOT'
# SV items with no Z-A counterpart -> substitute (user approved 2026-12-04; Rare Bone -> Nugget is the lead's call).
# Dropped (left out): PP items, X items, Poke Doll, Honey.
SUBST = {35: (25, 'substitute (user): Energy Root -> Hyper Potion'),
         34: (26, 'substitute (user): Energy Powder -> Super Potion'),
         36: (27, 'substitute (user): Heal Powder -> Full Heal'),
         106: (92, "substitute (lead's call): Rare Bone -> Nugget")}
# SV spots unreachable in the port (XU index incl. xu-template-col-all-02; vy76 ruins have no colliders), moved:
MOVES = {'itemball_area01_64': ([2999.69, 58.35, -889.35], 'moved 14 m: no collider within 6 m of the SV spot'),
         'itemball_area07_92': ([2814.275, 83.41, -1140.984], 'moved 0.77 m up: SV spot is under a flat walkable slab')}


def pickups():
    """Route balls whose item maps to Z-A (not TM / material / no counterpart / item 0), snapped with XU_ground."""
    import csv
    import XU_ground
    imap = {r['sv_item']: r for r in csv.DictReader(open(XK_MAP, encoding='utf-8'), delimiter='\t')}
    for sv_item, (za, why) in SUBST.items():
        if imap[str(sv_item)]['za_item'] in ('', 'None', None):
            imap[str(sv_item)] = dict(imap[str(sv_item)], za_item=str(za), rule=why)
    rows = [r for r in csv.DictReader(open(XK_BALLS, encoding='utf-8'), delimiter='\t')
            if r['tile'] in ROUTE and imap.get(r['sv_item'], {}).get('za_item') not in ('', 'None', None)
            and not imap[r['sv_item']]['symbol'].startswith('ITEMID_WAZAMASIN')]
    rows.sort(key=lambda r: int(r['scene_index']))
    out = []
    for i, r in enumerate(rows, 1):
        x, y0, z = float(r['x']), float(r['y']), float(r['z'])
        y, status = XU_ground.snap(x, z, y0)
        if r['object_name'] in MOVES:
            (x, y, z), status = MOVES[r['object_name']]
        m = imap[r['sv_item']]
        out.append(dict(i=i, sv=r['object_name'], scene_index=int(r['scene_index']), tile=r['tile'],
                        sv_item=int(r['sv_item']), za_item=int(m['za_item']), num=int(r['quantity']), rule=m['rule'],
                        authored_y=y0, xyz=[x, round(y, 3), z], snap=status,
                        area=AREA, flag=FLAG.format(i), point=f'xr_ib{i:03d}', npc=f'npc_pld_xr_ib_{i:03d}',
                        spawner=f'spawner_pld_xr_ib_000{i:03d}'))
    return out


def operands(items):
    """Z-A give operand per za item: the ItemID symbol, or the dev name BI staged it under."""
    import BI_items as bi
    from W9_archive import IMAGES
    from W9_flat import Schema
    za = bi.read_members(IMAGES['za'], [bi.ZA_ENUM])
    sym = bi.enum(Schema(za[bi.ZA_ENUM]), 'ItemID')
    staged = {v['za_item']: v.get('dev_name') for v in json.loads(
        (PRIVATE / 'w19/items-01/BI_item_map.json').read_text()).values() if v.get('za_item')}
    return {i: sym.get(i) or staged.get(i) for i in items}


def scenes(picks):
    """New-path scene files: ball spawners (placement holder + balls) and the press-A points, from IJ's donors."""
    import CE_transitions as ce
    import CL_raids  # noqa: F401  (IJ's import chain)
    import CV_raid_native as cv
    import HM_shops2 as hm
    import W4_scene_write as scene
    import W6C_build as w6
    files, objs = {}, []
    leaf_donor, spawner = w6.spawner_donor()
    for p in picks:
        x, y, z = p['xyz']
        obj = w6.spawner_clone(spawner, p['spawner'], [x, round(y + IJ.BALL_LIFT, 3), z], p['npc'], (0., 0., 0.))
        offsets = w6.S.srt_offsets(obj)
        if offsets and offsets[0] is not None:
            body = bytearray(obj['payload'])
            struct.pack_into('<3f', body, offsets[0], *([IJ.BALL_SCALE] * 3))
            obj['payload'] = bytes(body)
        objs.append(obj)
    links = [f'../xr_ib/{n}_/{n}.trscn' for n in (w6.HOLDER, 'xr_ib_balls')]
    cv.write_scene(files, f'{SUB}/xr_ib_/xr_ib', 'xr_ib', [scene.subscene(v) for v in links], links, 1)
    cv.write_scene(files, f'{SUB}/xr_ib/{w6.HOLDER}_/{w6.HOLDER}', w6.HOLDER, [], [], 1)
    cv.write_scene(files, f'{SUB}/xr_ib/xr_ib_balls_/xr_ib_balls', 'xr_ib_balls', objs, [], leaf_donor['flag'])
    donor, display = hm.pos_donors()
    body = ce.leaf([hm.pos_object(donor, display, p['point'], p['xyz'], 0.0, IJ.PICK_BOX) for p in picks])
    for path in ce.aliases(PTS):
        files[path] = body
    return files, objs


def merge(read, picks, ops):
    """{path: bytes} for the shared tables = effective (read(path) or stock) + this layer's rows. Idempotent."""
    import BI_items as bi
    import CE_transitions as ce
    import HL_olive as hl
    import W4_scene_write as scene
    import W6C_build as w6
    from W9_archive import IMAGES
    from W9_flat import Schema
    from W9_flat_write import encode

    def cur(path):
        got = read(path)
        return got if got is not None else w6._za(path)
    out = {}
    # object template row + asset row (IJ's ball chain; shared with tm-01, skipped if present)
    path = hl.OBJTEMP + '.bin'
    sch = Schema(w6._za(hl.OBJTEMP + '.bfbs'))
    val = sch.decode(cur(path))
    if IJ.BALL_TID not in {r['id'] for r in val['root']}:
        val['root'].append({'id': IJ.BALL_TID, 'path': 'world/ik_obj_template/npc/test_ob9302_00_tmball_/test_ob9302_00_tmball.trsot', 'type': 'ob'})
        out[path] = encode(sch, val)
    path = w6.L['asset'] + '.bin'
    sch = Schema(w6._za(w6.L['asset'] + '.bfbs'))
    val = sch.decode(cur(path))
    if IJ.BALL_ASSET not in {r['assetId'] for r in val['root']}:
        donor, = (r for r in val['root'] if r['assetId'] == 'test_ob0010_00_ladder')
        row = deepcopy(donor)
        row['assetId'] = IJ.BALL_ASSET
        row['npcInfoList'][0]['objectTemplateId'] = IJ.BALL_TID
        val['root'].append(row)
        out[path] = encode(sch, val)
    # placement rows (shown while the flag is off) + transforms
    path = w6.L['placement'] + '.bin'
    sch = Schema(w6._za(w6.L['placement'] + '.bfbs'))
    val = sch.decode(cur(path))
    have = {r['id'] for g in val['values'] for r in g['root']}
    todo = [p for p in picks if p['npc'] not in have]
    if todo:
        donor_row = next(r for g in Schema(w6._za(w6.L['placement'] + '.bfbs')).decode(w6._za(path))['values']
                         for r in g['root'] if r['id'] == w6.PLACEMENT_DONOR)
        placed = []
        for p in todo:
            new = deepcopy(donor_row)
            new.update(id=p['npc'], assetId=IJ.BALL_ASSET)
            cond, = new['appearingConditionList']
            cond['element'] = [{'param': [{'condition': 'flag_condition', 'op': 2, 'param': [p['flag']]}]}]
            info, = cond['spawnerObjectInfoList']
            info.update(objectName=p['spawner'], createScenePath=w6.HOLDER)
            info['tagInfoList'] = [t for t in (info.get('tagInfoList') or []) if t['tag'] != 'StandTalkNpcLookAtOnInteractTurn']
            placed.append(new)
        val['values'].append({'root': placed})
        out[path] = encode(sch, val)
        _, objs = scenes(todo)
        tpath = w6.L['transform'] + '.bin'
        base = cur(tpath)
        rows = w6.transform_rows([{'objects': objs}])
        out[tpath], _ = w6.build_transform(rows, base=base)
        w6.check_transform(base, out[tpath], rows)
    # kind-4 trigger rows: flag off -> give (25) + set flag (8)
    trig = cur(w6.MAP_TRIGGER)
    names = {r['params'][0] for r in w6.T.rows(trig) if r['kind'] == 4 and r['params']}
    rows = [{'kind': 4, 'params': [p['point']], 'branches': [{'conds': [[{'name': 'flag_condition', 'op': 2,
             'params': [p['flag']]}]], 'cmds': [[{'code': 25, 'params': [ops[p['za_item']], str(p['num'])]},
                                                {'code': 8, 'params': [p['flag'], 'TRUE']}]]}]}
            for p in picks if p['point'] not in names]
    if rows:
        out[w6.MAP_TRIGGER] = w6.T.append(trig, rows)
    # area root scenes link the two sub-scenes
    for rel in (f'{IJ.SCN}/{AREA}_/{AREA}.trscn', f'{IJ.SCN}/{AREA}_/{AREA}_0.trscn'):
        raw = read(rel)
        if raw is None:
            continue                                      # root not mounted here: the runner patches its own
        root = scene.parse(raw)
        add = [l for l in (f'../{AREA}/sub_scene/xr_ib_gimmick/xr_ib_pts/xr_ib_pts_/xr_ib_pts.trscn',
                           f'../{AREA}/sub_scene/xr_ib_/xr_ib.trscn') if l not in root['deps']]
        for l in add:
            root['objects'].append(scene.subscene(l))
            root['deps'].append(l)
        if add:
            out[rel] = ce.encode_scene(root)
    return out


def vh_merge(manifest, overlay_romfs, data):
    """VH runner hook (XR_vh_item_balls.patch): after staging + VH_EXTRA, merge this layer's rows into the run's
    overlay. Effective file = host order: the run overlay (test-overlay, mounted first) -> pinned mods by name -> stock."""
    root = Path(manifest).parent
    d = json.loads((root / 'pickups.json').read_text())
    picks, ops = d['pickups'], {int(k): v for k, v in d['operands'].items()}
    ov = Path(overlay_romfs)
    mods = sorted(p for p in (Path(data) / 'mods').glob('*/romfs') if p.parent.name != ov.parent.name)

    def read(rel):
        for base in (ov, *mods):
            if (base / rel).is_file():
                return (base / rel).read_bytes()
        return None
    out = merge(read, picks, ops)
    for rel, body in out.items():
        t = ov / rel
        if t.exists():
            t.unlink()                                   # never write through a hard link into a store
        t.parent.mkdir(parents=True, exist_ok=True)
        t.write_bytes(body)
    return {'layer': str(root), 'pickups': len(picks),
            'merged': {rel: hashlib.sha256(b).hexdigest() for rel, b in sorted(out.items())}}


def build(name):
    out = PRIVATE / name
    assert not out.exists(), out
    picks = pickups()
    ops = operands({p['za_item'] for p in picks})
    files, _ = scenes(picks)
    ball = {k: v for k, v in IJ.ball_files().items() if not k.startswith('world/ik_data/')}   # model chain only
    files.update(ball)
    # one sidecar = IJ tm-01's (FG CV aliases + 106 TM pickup flags) + ours: the same cv-sidecar provider answers all
    tm = json.loads((IJ.OUT / 'tm-flags' / 'sidecar.json').read_text())['aliases']
    import MH16_cv_build as cvb
    fg = set(cvb.schema()[1]['aliases'])
    flags, aliases = IJ.flag_schema(sorted((set(tm) - fg) | {p['flag'] for p in picks}))
    man = {}
    for rel, b in sorted(files.items()):
        (out / 'romfs' / rel).parent.mkdir(parents=True, exist_ok=True)
        (out / 'romfs' / rel).write_bytes(b)
        man[rel] = {'bytes': len(b), 'sha256': hashlib.sha256(b).hexdigest()}
    for rel, b in flags.items():
        (out / rel.replace('tm-flags', 'flags')).parent.mkdir(parents=True, exist_ok=True)
        (out / rel.replace('tm-flags', 'flags')).write_bytes(b)
    (out / 'pickups.json').write_text(json.dumps({'pickups': picks, 'operands': {str(k): v for k, v in ops.items()}},
                                                 indent=1))
    (out / (name + '.json')).write_text(json.dumps({'source': 'XR_item_balls.py build', 'files': man}, indent=1))
    print(name, len(picks), 'pickups,', len(man), 'new-path files; sidecar aliases', aliases)


def check(name):
    import MH16_cv_build as cv
    import BI_items as bi
    import XU_ground
    from W9_archive import IMAGES
    root = PRIVATE / name
    d = json.loads((root / 'pickups.json').read_text())
    picks, ops = d['pickups'], {int(k): v for k, v in d['operands'].items()}
    bad = []
    flags = [p['flag'] for p in picks]
    if len(set(flags)) != len(flags):
        bad.append('duplicate flag')
    _, body = cv.schema()
    existing = set(json.loads((IJ.OUT / 'tm-flags' / 'sidecar.json').read_text())['aliases']) | set(body['aliases'])
    if existing & set(flags):
        bad.append('flag collides with FG/IJ alias')
    keys = [cv.fnv(a) for a in set(flags) | existing]
    if len(set(keys)) != len(keys):
        bad.append('FNV collision')
    za = bi.read_members(IMAGES['za'], [bi.ZA_ITEMS])
    active = set(bi.indexed(bi.tables(za[bi.ZA_ITEMS]), lambda r: bi.scalar(r, 0)))
    staged_tbl = PRIVATE / 'w19/items-01/item_data.bin'                 # BI's staged items (Tera Shards 2690+)
    active |= set(bi.indexed(bi.tables(staged_tbl.read_bytes()), lambda r: bi.scalar(r, 0))) if staged_tbl.is_file() else set()
    for p in picks:
        if p['za_item'] not in active or not ops.get(p['za_item']):
            bad.append(f"{p['point']}: item {p['za_item']} not active / no operand")
        if p['snap'] != 'collider' and not p['snap'].startswith('moved'):
            bad.append(f"{p['point']}: no walkable collider under it")
        x, y, z = p['xyz']
        above = [h for h, n in XU_ground.surfaces(x, z, y + 0.05, y + 1.2) if abs(n) >= 0.707]   # flat = slab/ceiling; steep faces are slopes
        if above:
            bad.append(f"{p['point']}: collider surface {min(above) - y:.2f} m above (inside/under geometry)")
    files = merge(lambda path: None, picks, ops)          # against stock: rows apply and decode
    print(json.dumps({'pickups': len(picks), 'flags': len(set(flags)), 'aliases_total': len(existing) + len(flags),
                      'merge_files_vs_stock': sorted(k.rsplit('/', 1)[-1] for k in files), 'problems': len(bad),
                      'rows': bad[:12]}, indent=1))
    return 1 if bad else 0


if __name__ == '__main__':
    cmd, name = sys.argv[1], sys.argv[2]
    raise SystemExit(build(name) if cmd == 'build' else check(name))
