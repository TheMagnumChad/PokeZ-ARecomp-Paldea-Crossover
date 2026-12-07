"""XT round 29: move city-spawn spots onto SV's navmesh (XA's request) as a NEW layer revision.

Moves (D:/Games/Paldea/temp/xt/r29-spot-moves.json, written by `plan`):
  - XA's six Cascarrafa sv-lacks rows: to XA's nearest navmesh face centre (request-xt-spawn-misses.md).
  - the eleven 'height' rows: each y sits on a walkable collider, but the navmesh face under it is at another height.
    Nine have a navmesh face at the spot's own height within 4.6 m (r29-nav-height-check.json): moved there.
    t01:22 (Cabo Poco, 30.7 over 25.9/27.0) and t09:9 (Alfornada, 310.6 over 300.4) have none at their height: dropped
    to the navmesh height in place (27.0 / 300.4, both walkable there).
Apply: for each move, the spawner transform row (Position within 0.15 m in xz of the table's rounded x/z) and the leaf
scene object holding the same packed float3 are rewritten; the city2-<code>.tsv rows are copied to city3-<code>.tsv
with the new positions (maps and XA's checker read those).
Usage: XT_move_spots.py plan | apply SRC DST
"""
import csv, json, os, struct, sys
from hashlib import sha256
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
PRIV = Path('D:/Games/Paldea/pc-agent-20261114/private')
T = Path('D:/Games/Paldea/temp/xt')
MOVES = T / 'r29-spot-moves.json'
XA_C02 = {3: (1505.0, 155.7, -2897.5), 5: (1558.1, 155.7, -2922.4), 29: (1516.0, 175.8, -2816.5),
          30: (1477.6, 154.0, -2885.9), 32: (1593.0, 181.0, -2860.4), 33: (1560.7, 155.7, -2929.7)}
IN_PLACE = {'city2-t01.tsv:22': 27.0, 'city2-t09.tsv:9': 300.4}


def plan():
    chk = json.loads((T / 'r29-nav-height-check.json').read_text())
    out = []
    for r in chk:
        f, line = r['id'].split(':')
        line = int(line)
        x, y, z = r['xyz']
        if f == 'city2-c02.tsv' and line in XA_C02:
            to = XA_C02[line]
        elif r['id'] in IN_PLACE:
            to = (x, IN_PLACE[r['id']], z)
        elif r['nearest_same_height_face']:
            _, cx, cy, cz = r['nearest_same_height_face']
            to = (cx, cy, cz)
        else:
            raise ValueError(r)
        out.append({'id': r['id'], 'code': f[6:-4], 'line': line, 'from': [x, y, z], 'to': list(to), 'class': r['cls']})
    MOVES.write_text(json.dumps(out, indent=1))
    print(len(out), 'moves ->', MOVES)


def apply(src, dst):
    import W5R_build as w5r
    from W9_flat_write import encode
    moves = json.loads(MOVES.read_text())
    out = PRIV / dst
    assert not out.exists(), out
    man = json.loads((PRIV / src / f'{src}.json').read_text())
    tpath, = [p for p in man['files'] if p.endswith('/pokemon_spawner_transform_array.bin')]
    sch, _, _ = w5r.table('transform')
    tree = sch.decode((PRIV / src / 'romfs' / tpath).read_bytes(), enum_names=False)
    rows = [r for g in tree['values'] for r in g['root'] if r['Name'].startswith(('spn_cu_', 'spn_cv_', 'spn_cw_'))]
    swaps, done = {}, []
    for m in moves:
        fx, fy, fz = m['from']
        hit = [r for r in rows if abs(r['Position']['X'] - fx) <= 0.15 and abs(r['Position']['Z'] - fz) <= 0.15
               and abs(r['Position']['Y'] - fy) <= 0.15]
        assert len(hit) == 1, (m['id'], len(hit))
        r = hit[0]
        old = struct.pack('<3f', r['Position']['X'], r['Position']['Y'], r['Position']['Z'])
        new = struct.pack('<3f', *m['to'])
        r['Position'] = dict(zip('XYZ', struct.unpack('<3f', new)))
        swaps[r['Name'].encode()] = (old, new)
        done.append((m['id'], r['Name']))
    bodies = {tpath: encode(sch, tree)}
    assert sch.decode(bodies[tpath], enum_names=False) == tree
    found = set()
    for rel in man['files']:
        if not rel.endswith('.trscn') or '_ps_z' not in rel and '_pokemon_spawner_z' not in rel:
            continue
        b = (PRIV / src / 'romfs' / rel).read_bytes()
        nb = b
        for name, (old, new) in swaps.items():
            if name in nb:
                assert nb.count(old) == 1, (rel, name)
                nb = nb.replace(old, new)
                found.add(name)
        if nb != b:
            bodies[rel] = nb
    assert found == set(swaps), set(swaps) - found
    rows_out = {}
    for rel, row in man['files'].items():
        t = out / 'romfs' / rel
        t.parent.mkdir(parents=True, exist_ok=True)
        if rel in bodies:
            t.write_bytes(bodies[rel])
            rows_out[rel] = {'sha256': sha256(bodies[rel]).hexdigest(), 'bytes': len(bodies[rel])}
        else:
            os.link(PRIV / src / 'romfs' / rel, t)
            rows_out[rel] = row
    (out / f'{dst}.json').write_text(json.dumps({**{k: v for k, v in man.items() if k != 'files'}, 'src': 'XT_move_spots.py',
        'from_layer': src, 'moves': done, 'note': f'{src} with {len(done)} town spots moved onto the navmesh',
        'files': rows_out}, indent=0))
    for code in sorted({m['code'] for m in moves}):          # city3 tables
        src_t = T / f'city2-{code}.tsv'
        lines = src_t.read_text(encoding='utf-8').splitlines()
        hdr = lines[0].split('\t')
        for m in moves:
            if m['code'] == code:
                cells = lines[m['line'] - 1].split('\t')
                cells[hdr.index('x')], cells[hdr.index('y')], cells[hdr.index('z')] = (f'{v:.1f}' for v in m['to'])
                lines[m['line'] - 1] = '\t'.join(cells)
        (T / f'city3-{code}.tsv').write_text('\n'.join(lines) + '\n', encoding='utf-8')
    print(dst, len(done), 'moved; scene files', len(bodies) - 1)


if __name__ == '__main__':
    {'plan': lambda: plan(), 'apply': lambda: apply(sys.argv[2], sys.argv[3])}[sys.argv[1]]()
