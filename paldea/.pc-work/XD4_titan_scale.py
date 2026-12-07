"""XD4: Titan size as data (layer private/xd/titan-scale-01, unmounted; a candidate for VX before w9-bosses-cr02).

SV: each Titan's field actor (Violet main_scenario nushi_*_010/_020, trinity_ObjectTemplate SRT scale) is drawn at
  Klawf 5/5, Bombirdier 5/5, Orthworm 5/8, Iron Treads 8/8, Dondozo 2.5/2.5, Tatsugiri 2 (phase 1/phase 2), times the
  battle size roll (eventBattlePokemon: phase 1 scaleType M = medium, phase 2 scaleValue 255 = max).
Z-A: draw scale = lerp(cfg min, cfg max, talentScale/255) with cfg floats 0/1 = min/max. An alpha
  (oyabunProbability 1, what W9 sets today) loads <model>_oybn.trpokecfg whose min = max = 1.3-1.8 x normal max
  (pm1066 1.65 vs 1.1): far short of 5-8 x. Titan encounters already resolve their own <model>_bousou.trpokecfg
  (W9 cr02; KM_W9X), so: alpha off, bousou min = S1 * mid(min,max), max = S2 * max, talentScale 0 / 255 per phase.
Files: 5 bousou cfgs (pm1066/1063/1048/1090/1035) + cr02's encount_data_array with the 10 Titan rows edited.
Tatsugiri (pm1056_11_00) has no cfg in the tier: left out (its row keeps oyabun 0, scale 255).
usage: XD4_titan_scale.py dry | stage
"""
import json
import struct
import sys
from hashlib import sha256
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True

OUT = Path('D:/Games/Paldea/pc-agent-20261114/private/xd/titan-scale-01')
CAND = Path('D:/Games/Paldea/shared-build/store/cand')
# model folder -> (encount id stem, SV phase-1 scale, SV phase-2 scale)
TITANS = {'pm1066/pm1066_00_00': ('titan_klawf', 5.0, 5.0), 'pm1063/pm1063_00_00': ('titan_bombirdier', 5.0, 5.0),
          'pm1048/pm1048_00_00': ('titan_orthworm', 5.0, 8.0), 'pm1090/pm1090_00_00': ('titan_iron_treads', 8.0, 8.0),
          'pm1035/pm1035_00_00': ('titan_dondozo', 2.5, 2.5)}
ENCOUNT = 'world/ik_data/field/pokemon/encount_data/encount_data/encount_data_array'


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def cr02():
    roots = sorted(CAND.glob('w9-bosses-cr02@*'), key=lambda p: p.stat().st_mtime)
    require(roots, 'w9-bosses-cr02 is not in the candidate tier')
    return roots[-1] / 'romfs'


def min_max_offset(raw):
    """Offset of the first two plausible scale floats (min, max): 60 or 64 in every Titan/stock cfg seen."""
    at = 60 if struct.unpack_from('<f', raw, 60)[0] > 0.05 else 64   # 60 when the slot before is used, else 64
    lo, hi = struct.unpack_from('<2f', raw, at)
    require(0.05 < lo <= hi < 20, f'no min/max floats at {at}: {lo}, {hi}')
    return at


def cfg(raw, s1, s2):
    at = min_max_offset(raw)
    lo, hi = struct.unpack_from('<2f', raw, at)
    new = (s1 * (lo + hi) / 2, s2 * hi)
    body = bytearray(raw)
    struct.pack_into('<2f', body, at, *new)
    require(len(body) == len(raw) and sum(x != y for x, y in zip(body, raw)) <= 8, 'cfg edit touched more than 2 floats')
    return bytes(body), {'offset': at, 'old': [round(lo, 4), round(hi, 4)], 'new': [round(v, 4) for v in new]}


def rows(o):
    if isinstance(o, dict):
        if 'oyabunProbability' in o:
            yield o
        else:
            for v in o.values():
                yield from rows(v)
    elif isinstance(o, list):
        for v in o:
            yield from rows(v)


def encount(root):
    import W9_boss_build as b
    from W9_flat import Schema
    from W9_flat_write import encode
    schema = Schema((b.ZA / (b.T['encount'] + '.bfbs')).read_bytes())
    raw = (root / (ENCOUNT + '.bin')).read_bytes()
    data = schema.decode(raw, enum_names=False)
    stems = {v[0] for v in TITANS.values()}
    edited = {}
    for r in rows(data):
        stem, _, phase = r['id'].removeprefix('btl_ect_pld_').rpartition('_')
        if stem in stems:
            r['oyabunProbability'] = 0.0
            r['talentScale'] = 0 if phase == '01' else 255
            edited[r['id']] = r['talentScale']
    require(len(edited) == 2 * len(stems), f'expected two rows per Titan: {sorted(edited)}')
    body = encode(schema, data)
    back = {r['id']: (r['talentScale'], r['oyabunProbability']) for r in rows(schema.decode(body, enum_names=False))}
    require(all(back[k] == (v, 0.0) for k, v in edited.items()), 'encount edit did not read back')
    others = {r['id']: r for r in rows(schema.decode(raw, enum_names=False)) if r['id'] not in edited}
    require(all(back[k] == (r['talentScale'], r['oyabunProbability']) for k, r in others.items()), 'other rows changed')
    return body, raw, edited


def build():
    root = cr02()
    files, report = {}, {}
    for folder, (stem, s1, s2) in TITANS.items():
        rel = f'ik_pokemon/data/{folder}/{folder.split("/")[1]}_bousou.trpokecfg'
        raw = (root / rel).read_bytes()
        files[rel], report[stem] = cfg(raw, s1, s2)
        report[stem]['base_sha256'] = sha256(raw).hexdigest()
    body, raw, edited = encount(root)
    files[ENCOUNT + '.bin'] = body
    report['encount'] = {'base_sha256': sha256(raw).hexdigest(), 'rows': edited}
    return files, dict(report, base=root.parent.name)


if __name__ == '__main__':
    files, report = build()
    if sys.argv[1:] == ['stage']:
        require(not OUT.exists(), f'{OUT} exists')
        for rel, body in files.items():
            t = OUT / 'romfs' / rel
            t.parent.mkdir(parents=True, exist_ok=True)
            t.write_bytes(body)
        report['files'] = {rel: {'size': len(b), 'sha256': sha256(b).hexdigest()} for rel, b in files.items()}
        (OUT / 'manifest.json').write_text(json.dumps(report, indent=1), encoding='utf-8')
    print(json.dumps({k: v.get('new') for k, v in report.items() if isinstance(v, dict) and 'new' in v}))
    print(len(files), 'files; encount rows', len(report['encount']['rows']))
