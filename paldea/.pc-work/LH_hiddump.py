"""LH: generic flatbuffer walk of the private HidInputSetting.bin dump (read-only; prints/writes to D: only)."""
import struct, sys
d = open('D:/Games/Paldea/temp/lh/HidInputSetting.bin', 'rb').read()
u32 = lambda o: struct.unpack_from('<I', d, o)[0]
i32 = lambda o: struct.unpack_from('<i', d, o)[0]
u16 = lambda o: struct.unpack_from('<H', d, o)[0]
def fields(t):
    vt = t - i32(t); vl = u16(vt); n = (vl - 4) // 2
    return {i: t + u16(vt + 4 + 2 * i) for i in range(n) if u16(vt + 4 + 2 * i)}
def dump(t, depth=0, maxd=5):
    out = {}
    for i, p in fields(t).items():
        out[i] = p
    return out
def guess(p, depth):
    """Describe a slot: u32 at p -> offset?"""
    v = u32(p)
    return v
root = u32(0)
print('root', root, 'fields', fields(root))

def vec(p):
    a = p + u32(p); n = u32(a); return [a + 4 + 4 * k for k in range(n)]
def tbl(p): return p + u32(p)
def string(p):
    a = p + u32(p); n = u32(a); return d[a + 4:a + 4 + n].decode('latin1')
def show(t, depth=0, ind=''):
    fs = fields(t); parts = []
    for i, p in sorted(fs.items()):
        parts.append((i, p))
    return parts
top = vec(fields(root)[1])
print('top vec', len(top))
for e in top[:3]:
    t = tbl(e); print(' ent', {i: d[p:p+4].hex() for i, p in fields(t).items()})
def dumptab(t, lvl=0, maxl=4):
    f = fields(t); out = {}
    for i, p in sorted(f.items()):
        out[i] = d[p:p+4].hex()
    return out
def read_act(a):
    at = tbl(a); af = fields(at)
    r = {}
    for i, p in sorted(af.items()):
        r[i] = (u32(p), d[p:p+4].hex())
    return at, r
def act(a):
    at = tbl(a); af = fields(at)
    name = string(af[0]); out = [name]
    # f1: vector of tables (button entries)
    for e in vec(af[1]) if 1 in af else []:
        et = tbl(e); ef = fields(et)
        out.append({i: (i32(p) if i else string(p) if False else i32(p)) for i, p in sorted(ef.items())})
    return out
print('----')
import json
ctx = tbl(top[0]); acts = vec(fields(ctx)[2])
rows = [act(a) for a in acts]
json.dump(rows, open('D:/Games/Paldea/temp/lh/hid_actions.json', 'w'))
for r in rows:
    if r[0] in ('FIELD_ITTEKOI', 'AIM_KEEP_CANCEL', 'CAMERA_LOCKON_ROTATABLE', 'FIELD_ACTION', 'RIDE', 'CAMERA_RESET', 'POKEDEX', 'UI_STICK_R_DOWN'):
        print(str(r)[:300])
