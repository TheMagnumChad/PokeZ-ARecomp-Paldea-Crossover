"""VY round 5: streaming-structure fixes for the Cabo Poco court (static; lead runs them, travel path).

Our tile group p1_lXXYY streams ground (p1_g) + water/detail/clod (wwr/vwr/cwr) in ONE group with a
+-600 box on 500-unit tiles, so at the court (2519.6, -729.3) six tiles' ground AND layers start at once;
0401 (earlier in block order) eats the loader and 0501 (the court's own tile) never completes. Stock
Lumiose: 200-unit blocks with a 200/205 box; small things on short-range grids.

Variants (all over vy-overlay; l/bk scenes round-trip byte-exact through W4_scene_write):
  split   : 3x3 l-scenes: ground keeps the 600 box; water/detail/clod move to a 2nd group with a 300/340 box
            (only the 1-2 tiles the player stands in load layers).
  box300  : 3x3 l-scenes: the whole main group 600/640 -> 300/340 (in-place float patch).
  res     : p1_g0401 + p1_g0501 become resident (bk scene SubScene, Default group, loaded with the area) and
            leave their l-scene group: colliders + ground exist before the player is released at arrival.
  split-res : split + res.
Usage: VY_stream_variants.py OUT | --check
"""
import hashlib
import json
import struct
import sys
from pathlib import Path

import W4_scene_write as W
from VY_surface_first import BLOCKS, SRC

SUB = 'world/ik_scene/field/area/p1_wrld/sub_scene/'
L = SUB + 'p1_l{b}_/p1_l{b}{s}.trscn'
BK = SUB + 'p1_bk{b}_/p1_bk{b}{s}.trscn'
GDEP = '../../../../unity_output/p1_g{b}_/p1_g{b}.trscn'
RES = ('0401', '0501')
LAYER_BOX = 300.0


def _read(rel):
    raw = (Path(SRC) / rel.format(s='_0')).read_bytes()
    if raw != (Path(SRC) / rel.format(s='')).read_bytes():
        raise ValueError(f'{rel}: name and _0 alias differ')
    s = W.parse(raw)
    assert W.write(s) == raw, f'{rel}: no byte-exact round trip'
    return s


def _box(area, half):
    pl = area['payload']
    (cx, cy, cz), (ex, ey, ez), (ux, uy, uz) = (struct.unpack_from('<3f', pl, W._root_field(pl, k)) for k in (1, 2, 3))
    assert ex == ez and ux - ex == 40.0, (ex, ux)
    return dict(area, payload=W.area_payload(pl, (cx, cy, cz), (half, ey, half), (half + 40.0, uy, half + 40.0)))


def _main(s, b):
    g = s['objects'][0]
    kinds = [c['type'] for c in g['children']]
    assert g['type'] == 'trinity_ConditionalStreamingGroup' and kinds[0] == 'trinity_ConditionalStreamingArea'
    assert bytes(f'p1_g{b}', 'ascii') in g['children'][1]['payload'], f'{b}: ground is not the first SubScene'
    return g


def split(s, b):
    g = _main(s, b)
    area, ground, layers = g['children'][0], g['children'][1], g['children'][2:]
    assert layers, f'{b}: no layer subscenes'
    lay = {'type': g['type'], 'payload': g['payload'], 'id': W.object_id('vy5', b, 'layers'),
           'children': [dict(_box(area, LAYER_BOX), id=W.object_id('vy5', b, 'area')), *layers]}
    s['objects'] = [dict(g, children=[area, ground]), lay, *s['objects'][1:]]
    return s


def box300(s, b):
    g = _main(s, b)
    g['children'][0] = _box(g['children'][0], LAYER_BOX)
    return s


def res_l(s, b):
    g = _main(s, b)
    g['children'] = [g['children'][0], *g['children'][2:]]
    dep = GDEP.format(b=b)
    s['deps'] = [d for d in s['deps'] if d != dep]
    return s


def res_bk(s, b):
    dep = GDEP.format(b=b)
    assert dep not in s['deps']
    s['objects'] = [W.subscene(dep), *s['objects']]
    s['deps'] = [dep, *s['deps']]
    return s


VDEP = '../../../../unity_output/p1_vwr{b}_/p1_vwr{b}.trscn'


def resv_l(s, b):
    """Round 6: the detail layer (SV cliffs/rocks) also starves after the load phase -> resident too."""
    s = res_l(s, b)
    g = _main_any(s)
    key = bytes(f'p1_vwr{b}', 'ascii')
    assert sum(key in c['payload'] for c in g['children']) == 1
    g['children'] = [c for c in g['children'] if key not in c['payload']]
    s['deps'] = [d for d in s['deps'] if d != VDEP.format(b=b)]
    return s


def _main_any(s):
    g = s['objects'][0]
    assert g['type'] == 'trinity_ConditionalStreamingGroup'
    return g


def resv_bk(s, b):
    s = res_bk(s, b)
    dep = VDEP.format(b=b)
    s['objects'] = [s['objects'][0], W.subscene(dep), *s['objects'][1:]]
    s['deps'] = [s['deps'][0], dep, *s['deps'][1:]]
    return s


def files():
    out = {'split': {}, 'box300': {}, 'res': {}, 'split-res': {}, 'res-v': {}}
    for b in BLOCKS:
        for name, fs in (('split', [split]), ('box300', [box300]), ('res', [res_l] if b in RES else []),
                         ('split-res', [split] + ([res_l] if b in RES else [])),
                         ('res-v', [resv_l] if b in RES else [])):
            if not fs:
                continue
            s = _read(L.format(b=b, s='{s}'))
            for f in fs:
                s = f(s, b)
            body = W.write(s)
            assert W.parse(body) == s
            out[name].update({L.format(b=b, s=x): body for x in ('', '_0')})
    for b in RES:
        body = W.write(res_bk(_read(BK.format(b=b, s='{s}')), b))
        for name in ('res', 'split-res'):
            out[name].update({BK.format(b=b, s=x): body for x in ('', '_0')})
        body = W.write(resv_bk(_read(BK.format(b=b, s='{s}')), b))
        out['res-v'].update({BK.format(b=b, s=x): body for x in ('', '_0')})
    return out


def build(out):
    out, report = Path(out), {}
    for name, fs in files().items():
        for rel, body in fs.items():
            dst = out / name / 'romfs' / rel
            dst.parent.mkdir(parents=True, exist_ok=True)
            dst.write_bytes(body)
            report.setdefault(name, {})[rel] = {
                'src_sha256': hashlib.sha256((Path(SRC) / rel).read_bytes()).hexdigest(),
                'sha256': hashlib.sha256(body).hexdigest(), 'bytes': len(body)}
    (out / 'vy5-overlay.json').write_text(json.dumps({'src': SRC, 'variants': report}, indent=1))
    return report


if __name__ == '__main__':
    if sys.argv[1:] in ([], ['--check']):
        f = files()
        s = W.parse(f['split-res'][L.format(b='0501', s='_0')])
        assert len(s['objects'][0]['children']) == 1 and len(s['objects'][1]['children']) == 4
        assert not any('p1_g0501' in d for d in s['deps'])
        assert W.parse(f['res'][BK.format(b='0501', s='_0')])['objects'][0]['type'] == 'SubScene'
        print('VY5 self-check passed:', {k: len(v) for k, v in f.items()})
    else:
        print({k: len(v) for k, v in build(sys.argv[1]).items()})



# ---- round 8: res-v hung on the loading screen (24a: every vwr reference read, nothing missing, area load
# never completed). The vwr scenes carry top-level ModelInstancerComponent objects (.trins); stock keeps
# instancers in grid-streaming groups. res-cl makes only the plain-model objects (SV cliffs/rocks) resident
# in a new p1_vclXXYY scene; the instancer objects stay streamed in p1_vwr.
VWR = 'world/ik_scene/field/unity_output/p1_vwr{b}_/p1_vwr{b}{s}.trscn'
VCL = 'world/ik_scene/field/unity_output/p1_vcl{b}_/p1_vcl{b}{s}.trscn'
CDEP = '../../../../unity_output/p1_vcl{b}_/p1_vcl{b}.trscn'


def _split_vwr(raw):
    from VY_layer_drop import _drop, _vec

    def inst(o):
        return o['type'] == 'trinity_ModelInstancerComponent' or any(inst(c) for c in o['children'])
    objs = W.parse(raw)['objects']
    plain = [k for k, o in enumerate(objs) if not inst(o)]
    halves = []
    for keep in (plain, [k for k in range(len(objs)) if k not in plain]):
        out = bytearray(raw)
        _drop(out, _vec(raw, W._u32(raw, 0), 4), keep)
        halves.append(bytes(out))
    assert plain and len(plain) < len(objs)
    return halves                                   # (cliffs/rocks only, instancers only)


def rescl_files():
    out = {}
    for b in RES:
        s = res_l(_read(L.format(b=b, s='{s}')), b)
        out.update({L.format(b=b, s=x): W.write(s) for x in ('', '_0')})
        bk = res_bk(_read(BK.format(b=b, s='{s}')), b)
        bk['objects'].insert(1, W.subscene(CDEP.format(b=b)))
        bk['deps'].insert(1, CDEP.format(b=b))
        out.update({BK.format(b=b, s=x): W.write(bk) for x in ('', '_0')})
        cl, rest = _split_vwr((Path(SRC) / VWR.format(b=b, s='_0')).read_bytes())
        out.update({VCL.format(b=b, s=x): cl for x in ('', '_0')})
        out.update({VWR.format(b=b, s=x): rest for x in ('', '_0')})
    return out
