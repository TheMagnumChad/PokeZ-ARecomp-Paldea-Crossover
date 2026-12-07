"""XT round 11 post-step for private/xt-wild-paldea-02: honour Violet's noSpawnSection towns. Static.

Violet field_sub_area rows with noSpawnSection = True: subarea_c01 (Mesagoza), c01school, c02 (Cascarrafa), c03
(Levincia), t02..t09 (Los Platos .. Montenevera, Alfornada). Cabo Poco (t01) and Poco Path (r01) are not set, so SV
spawns there. Spawn objects whose Violet point lies in one of those footprints (BB place.json subarea triangles) get
their transform moved 1000 m below (Y - 1000): the 50 m trigger never reaches them, scenes stay untouched.
The transform file is a hard link into the merge source, so it is unlinked before writing. Usage: XT_wild_town.py
"""
import json, os, re, struct, sys
from collections import Counter
from hashlib import sha256
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import W5R_build as w5r  # noqa: E402
from W9_flat_write import encode  # noqa: E402

PRIV = Path('D:/Games/Paldea/pc-agent-20261114/private')
LAYER = PRIV / 'xt-wild-paldea-02'
NO_SPAWN = {'subarea_c01', 'subarea_c01school', 'subarea_c02', 'subarea_c03'} | {f'subarea_t0{i}' for i in range(2, 10)}


def footprints():
    d = json.loads((PRIV / 'chatgpt/BB/map-travel-01/host/place.json').read_text())
    out = {}
    def walk(o):
        if isinstance(o, dict):
            if o.get('id') in NO_SPAWN | {'subarea_t01'} and o.get('triangles_xyz'):
                out[o['id']] = o['triangles_xyz']
            for v in o.values():
                walk(v)
        elif isinstance(o, list):
            for v in o:
                walk(v)
    walk(d)
    return out


def inside(tris, x, z):
    for a, b, c in tris:
        d = (b[2] - c[2]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[2] - c[2])
        if d:
            l1 = ((b[2] - c[2]) * (x - c[0]) + (c[0] - b[0]) * (z - c[2])) / d
            l2 = ((c[2] - a[2]) * (x - c[0]) + (a[0] - c[0]) * (z - c[2])) / d
            if l1 >= 0 and l2 >= 0 and l1 + l2 <= 1:
                return True
    return False


def main():
    fp = footprints()
    # orientation check: the Cabo Poco court must fall inside subarea_t01
    sign = next(s for s in (1, -1) if inside(fp['subarea_t01'], 2521.1, s * -729.3))
    j = LAYER / 'xt-wild-paldea-02.json'
    meta = json.loads(j.read_text())
    rel, = [p for p in meta['files'] if p.endswith('/pokemon_spawner_transform_array.bin')]
    path = LAYER / 'romfs' / rel
    schema, _, _ = w5r.table('transform')
    tree = schema.decode(path.read_bytes(), enum_names=False)
    moved = Counter()
    for r in w5r.rows_of(tree):
        if not re.fullmatch(r'spn_b[a-z]_\d{14}', r['Name']):
            continue
        x, z = r['Position']['X'], r['Position']['Z']
        for town, tris in fp.items():
            if town != 'subarea_t01' and inside(tris, x, sign * z):
                r['Position']['Y'] = struct.unpack('<f', struct.pack('<f', r['Position']['Y'] - 1000.0))[0]   # f32 exact
                moved[town] += 1
                break
    body = encode(schema, tree)
    assert schema.decode(body, enum_names=False) == tree, 'transform round trip'
    os.unlink(path)                      # hard link into wrlv-03: never write through it
    path.write_bytes(body)
    meta['files'][rel] = {'sha256': sha256(body).hexdigest(), 'bytes': len(body)}
    meta['no_spawn_towns'] = dict(moved)
    meta['note'] += ' Violet noSpawnSection towns honoured (XT_wild_town.py).'
    j.write_text(json.dumps(meta, indent=0))
    print('z sign', sign, 'moved objects per town:', dict(moved), 'total', sum(moved.values()))


if __name__ == '__main__':
    main()
