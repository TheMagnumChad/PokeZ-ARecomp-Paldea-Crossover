"""XR: full Pokedex-height layer xr-height-all-01 (PROPOSAL; not mounted; static).

Input: XR_height.py table height-accuracy-02.json (801 rows: 463 W12 ports + 338 stock base forms via Z-A's catalogue).
Rules (lead rulings 2026-12-04): reference = the dex height of the game the species ships in (SV rows for ports,
Z-A rows for stock: the mounted mod's personal_array holds both); stock Lumiose species included; size/alpha stay
multipliers: per species f = (dex / measured) / source base, applied to .trpokecfg slots 1/2 AND _oybn slots 1/2.
Kept at f = 1: changes under 3 % (noise); by-eye rows (64: coiled snakes, ear/crest/accessory cases), stock species with dex height > 6 m
(street fighters: Onix, Steelix, Dondozo...). Alpha cap: new alpha height <= max(8 m, current alpha height).
Titan (_bousou) configs: left to XD, who builds on this layer (manifest sha256 printed).
Sources (= what would be mounted under it, first found): xr-first-areas-01 > xr-w12-cfg-all-02 > store pin (ports);
za-root (stock). Mount AFTER those. Output: private/NAME/romfs, NAME.json {files, species}, D:/Games/Paldea/temp/xr/
NAME.tsv (old/new/factor per species). Usage: XR_height_all.py NAME"""
import hashlib, json, struct, sys
from pathlib import Path
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from XR_w12_cfg import field, root  # noqa: E402

PRIV = Path('D:/Games/Paldea/pc-agent-20261114/private')
PORT_SRC = [PRIV / 'xr-first-areas-01/romfs', PRIV / 'xr-w12-cfg-all-02/romfs',
            Path('D:/Games/Paldea/shared-build/store/w12-sv-pokemon@e83ebd8ddf/romfs')]
STOCK_SRC = [PRIV / 'w12/za-root']
TABLE = Path('D:/Games/Paldea/temp/xr/height-accuracy-02.json')
BIG_M, ALPHA_CAP_M = 6.0, 8.0


def rd(raw, k):
    return struct.unpack_from('<f', raw, field(raw, root(raw), k))[0]


def scaled(raw, f):
    d = bytearray(raw)
    for k in (1, 2):
        a = field(d, root(d), k)
        if a is None:          # absent slot = schema default; left (alpha files can carry slot 1 only)
            continue
        struct.pack_into('<f', d, a, struct.unpack_from('<f', d, a)[0] * f)
    return bytes(d)


def main(name):
    out = PRIV / name
    assert not out.exists(), f'{out} exists'
    rows = [r for r in json.loads(TABLE.read_text()) if r.get('dex_m') and r.get('measured')]
    files, report = {}, []
    for r in rows:
        stem = r['folder']
        rel = f'ik_pokemon/data/{stem[:6]}/{stem}/{stem}'
        srcs = PORT_SRC if r['src'] == 'port' else STOCK_SRC
        src = next((s for s in srcs if (s / (rel + '.trpokecfg')).is_file()), None)
        if src is None:
            continue
        raw = (src / (rel + '.trpokecfg')).read_bytes()
        if field(raw, root(raw), 1) is None or field(raw, root(raw), 2) is None:
            report.append(dict(src=r['src'], name=r['name'], folder=stem, dex_m=r['dex_m'], axis=r['cls'], old_m=None,
                               new_m=None, factor=1.0, alpha_old_m=None, alpha_new_m=None, from_=src.name,
                               why='SKIPPED: scale slots absent (schema default; field would have to be added)'))
            continue
        base = (rd(raw, 1) + rd(raw, 2)) / 2
        target = r['dex_m'] / r['measured']
        why = 'rule (' + r['cls'] + ')'
        if r['check']:
            target, why = base, 'KEPT: by eye (' + r['cls'] + f", ratio {r['ratio_model_dex']:.2f})"
        elif r['src'] == 'stock' and r['dex_m'] > BIG_M:
            target, why = base, f'KEPT: stock > {BIG_M:g} m (street-fighting rule)'
        f = target / base
        if abs(f - 1) < 0.03 and not why.startswith('KEPT'):   # under 3 %: measurement noise, left alone
            f, target, why = 1.0, base, 'within 3 % (unchanged)'
        araw_p = src / (rel + '_oybn.trpokecfg')
        a_old = a_new = None
        if araw_p.is_file():
            araw = araw_p.read_bytes()
            if field(araw, root(araw), 1) is None:
                araw_p = None
        if araw_p is not None and araw_p.is_file():
            a_old = rd(araw, 1) * r['measured']
            fa = f
            if a_old * f > max(ALPHA_CAP_M, a_old):
                fa = max(ALPHA_CAP_M, a_old) / a_old
                why += f'; alpha capped {ALPHA_CAP_M:g} m'
            a_new = a_old * fa
            if abs(fa - 1) > 1e-6:
                body = scaled(araw, fa)
                files[rel + '_oybn.trpokecfg'] = body
        if abs(f - 1) > 1e-6:
            files[rel + '.trpokecfg'] = scaled(raw, f)
        report.append(dict(src=r['src'], name=r['name'], folder=stem, dex_m=r['dex_m'], axis=r['cls'],
                           old_m=round(base * r['measured'], 3), new_m=round(target * r['measured'], 3),
                           factor=round(f, 4), alpha_old_m=round(a_old, 3) if a_old else None,
                           alpha_new_m=round(a_new, 3) if a_new else None, from_=src.name if src.name != 'romfs' else src.parent.name,
                           why=why))
    man = {}
    for rel, body in sorted(files.items()):
        t = out / 'romfs' / rel
        t.parent.mkdir(parents=True, exist_ok=True)
        t.write_bytes(body)
        man[rel] = {'bytes': len(body), 'sha256': hashlib.sha256(body).hexdigest()}
    mj = json.dumps({'source': 'XR_height_all.py', 'proposal': True, 'table': str(TABLE),
                     'mount_after': ['xr-first-areas-01', 'xr-w12-cfg-all-02', 'w12-sv-pokemon pin'],
                     'files': man, 'species': report}, indent=0)
    (out / f'{name}.json').write_text(mj)
    cols = ['src', 'name', 'folder', 'dex_m', 'axis', 'old_m', 'new_m', 'factor', 'alpha_old_m', 'alpha_new_m', 'from_', 'why']
    lines = ['\t'.join(cols)] + ['\t'.join('' if x[c] is None else str(x[c]) for c in cols) for x in report]
    Path(f'D:/Games/Paldea/temp/xr/{name}.tsv').write_text('\n'.join(lines) + '\n', encoding='utf-8')
    ch = [x for x in report if abs(x['factor'] - 1) > 1e-6]
    print(out, len(man), 'files;', len(report), 'species,', len(ch), 'changed,',
          sum(x['why'].startswith('KEPT') for x in report), 'kept;',
          'manifest sha256', hashlib.sha256(mj.encode()).hexdigest())


if __name__ == '__main__':
    main(sys.argv[1])
