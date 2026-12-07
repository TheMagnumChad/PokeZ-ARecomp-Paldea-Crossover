"""XA: navmesh + imap for an imported ROOM area, built from the room's own converted colliders (static).

SV ships navmeshes for terrain only (ter_navmesh*); rooms have none (JR_navmesh.md), so a room's mesh comes from its
walkable collider triangles (normal_y >= 0.707) in field_graphic/paldea_scene/<area>_terrain/*.trcol (W4/DU/KN room
importer convention): welded, small islands (< 3 faces) dropped, written with the stock-layout writer (UI_navmesh).
Stock link shape (t1_i001): the room's area root links '<area>/sub_scene/<n>_resident_' (NavmeshComponent ->
field/navmesh/navmesh/<n>_navmesh.trnm) and '<n>_imap_' (GluePlugin -> ai_influence1/<n>_00_00.imap, the t4 pair); here the two
sub-scenes live under the room's own area and the root links are added by XA_root_compose3 --area <area>.
Shortcut: no agent-radius erosion (stock is pre-eroded by 0.1 m; SV terrain by 0.5 m); upgrade = inset boundary edges.

  XA_room_nav.py build --area p1_ekhm --pin <run>/vp-shared.json [--extra ROMFS ...] [--out DIR]
  XA_room_nav.py --check DIR
"""
import argparse
import hashlib
import json
import struct
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True
import UI_navmesh as U  # noqa: E402

PRIV = Path('D:/Games/Paldea/pc-agent-20261114/private')


def collider_files(area, pin_json, extra):
    roots = [Path(r) for r in extra]
    if pin_json:
        pin = json.loads(Path(pin_json).read_text(encoding='utf-8'))['pin']
        roots += [Path(v) / 'romfs' for _, v in sorted(pin['mods'].items())]
    seen = {}
    for r in roots:                                     # first wins (extra layers before the store)
        d = r / 'field_graphic/paldea_scene' / f'{area}_terrain'
        for f in sorted(d.glob('*.trcol')) if d.is_dir() else ():
            seen.setdefault(f.name, f)
    return list(seen.values())


def walk_tris(b):
    import XA_col_attr as A
    import XA_col_attr2 as X
    tg = U.H.Tagfile(b)
    v = A.block_verts(b)
    pi, = X._items_of(tg, 'hknpMeshShape::GeometrySection::Primitive')
    out = []
    for p in tg.decode_item(pi, depth=1):
        a, b_, c, d = p['aId'], p['bId'], p['cId'], p['dId']
        for t in ((a, b_, c),) + (((a, c, d),) if c != d else ()):
            pa, pb, pc = (v[i] for i in t)
            n = [(pb[1] - pa[1]) * (pc[2] - pa[2]) - (pb[2] - pa[2]) * (pc[1] - pa[1]),
                 (pb[2] - pa[2]) * (pc[0] - pa[0]) - (pb[0] - pa[0]) * (pc[2] - pa[2]),
                 (pb[0] - pa[0]) * (pc[1] - pa[1]) - (pb[1] - pa[1]) * (pc[0] - pa[0])]
            ln = sum(x * x for x in n) ** .5
            if ln > 1e-6 and abs(n[1]) / ln >= 0.707:
                out.append((pa, pb, pc))
    return out


def mesh_from(tris):
    m = U.Mesh()
    at = {}
    for tri in tris:
        ids = []
        for p in tri:
            k = tuple(round(c * 512) for c in p)            # collider vertices are on the 1/512 grid
            if k not in at:
                at[k] = len(m.verts)
                m.verts.append(tuple(c / 512 for c in k))
            ids.append(at[k])
        if len(set(ids)) < 3:
            continue
        if U._newell_y([m.verts[i] for i in ids]) >= 0:     # stock winding
            ids.reverse()
        m.faces.append((len(m.edges), 3))
        m.edges += [[ids[k], ids[(k + 1) % 3], U.NONE, U.NONE, U.EDGE_ORIGINAL, 0] for k in range(3)]
        m.tags.append(0)
    U.relink(m)
    return U.drop_small_islands(m)


def cmd_build(a):
    area = a.area
    name = f'{area}_xarn01'
    name = name + '_' * (len(U.STOCK_NAME) - len(name)) if len(name) < len(U.STOCK_NAME) else name
    if len(name) != len(U.STOCK_NAME):
        raise SystemExit(f'name {name} must be {len(U.STOCK_NAME)} chars')
    out = Path(a.out or PRIV / f'xa-roomnav-{area}-01')
    if out.exists():
        raise SystemExit(f'{out} exists')
    files = collider_files(area, a.pin, a.extra or [])
    if not files:
        raise SystemExit(f'{area}: no colliders under field_graphic/paldea_scene/{area}_terrain')
    tris = [t for f in files for t in walk_tris(f.read_bytes())]
    m = mesh_from(tris)
    if not m.faces:
        raise SystemExit(f'{area}: no walkable faces')
    trnm = U.Writer(U.za_member(U.ZA_TEMPLATE)).encode_sections([U.parts_from_mesh(m)])
    stats, errors = U.section_stats(trnm)
    if errors:
        raise SystemExit(json.dumps({'errors': errors[:10]}))
    (t, origin), = U.imap_tiles(m)[:1]
    imap = U.encode_imap_levels(U.raster_levels(m), origin, (0, 0))
    res, imap_scene = U.scenes_for(name, [(0, 0)])    # stock t4_01_dim_wild_01 pair renamed: unique imap path per room
    sub = f'world/ik_scene/field/area/{area}/sub_scene'
    rows = {}

    def put(rel, body):
        p = out / 'romfs' / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(body)
        rows[rel] = {'sha256': hashlib.sha256(body).hexdigest(), 'bytes': len(body)}
    put(f'field/navmesh/navmesh/{name}_navmesh.trnm', trnm)
    put(f'ai_influence1/{name}_00_00.imap', imap)
    for n in ('', '_0'):
        put(f'{sub}/{name}_resident_/{name}_resident{n}.trscn', res)
        put(f'{sub}/{name}_imap_/{name}_imap{n}.trscn', imap_scene)
    links = [f'../{area}/sub_scene/{name}_resident_/{name}_resident.trscn',
             f'../{area}/sub_scene/{name}_imap_/{name}_imap.trscn']
    (out / 'xa-overlay.json').write_text(json.dumps({'src': 'XA_room_nav', 'area': area, 'root_links': links,
                                                     'files': rows}, indent=1), encoding='utf-8')
    rep = U.summarise(stats)
    print(json.dumps({'area': area, 'colliders': len(files), 'walk_tris': len(tris), 'faces': rep['faces'],
                      'components': rep['components'], 'trnm_bytes': len(trnm), 'stage': str(out)}))
    return cmd_check(argparse.Namespace(dir=str(out)))


def cmd_check(a):
    out = Path(a.dir)
    ov = json.loads((out / 'xa-overlay.json').read_text(encoding='utf-8'))
    err = []
    for rel, r in ov['files'].items():
        b = (out / 'romfs' / rel).read_bytes()
        if hashlib.sha256(b).hexdigest() != r['sha256']:
            err.append(f'sha {rel}')
        if rel.endswith('.trnm'):
            rep, e = U.check_mesh_blob(b)
            err += e[:5]
        if rel.endswith('.imap') and not U.decode_imap(b)['cells']:
            err.append(f'empty imap {rel}')
    print(json.dumps({'stage': str(out), 'errors': err[:5], 'error_count': len(err)}))
    return 1 if err else 0


def main(argv):
    if argv[:1] == ['--check']:
        return cmd_check(argparse.Namespace(dir=argv[1]))
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest='cmd', required=True)
    b = sub.add_parser('build')
    b.add_argument('--area', required=True)
    b.add_argument('--pin')
    b.add_argument('--extra', nargs='*')
    b.add_argument('--out')
    return cmd_build(ap.parse_args(argv))


if __name__ == '__main__':
    raise SystemExit(main(sys.argv[1:]))
