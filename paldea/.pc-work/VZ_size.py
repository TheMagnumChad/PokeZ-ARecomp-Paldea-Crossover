"""VZ round 5: fitted model size pairs for W12 species (layer private/w12-size-01; the lead promotes).

Each Z-A model's `.trpokecfg` carries a size pair (root fields 1/2 = floats at +60 or +64, hi/lo ~1.22, about +/-10% around a centre) that
multiplies the mesh. The toolkit port copies the HOST's pair, so a W12 species renders at host scale x its own mesh.
Fitted centre c = R(dex) x dex height / mesh height, R = median rendered/dex ratio of stock Z-A models of similar dex
height (+/-30%; 337 stock models, rendered = centre x trmdl MaxBound.Y). New pair keeps the host's hi/lo ratio
around c; factor clamped to LIMIT (0.67-1.5x). `_oybn.trpokecfg` (alpha) gets the same factor new/old centre. Only those 8 bytes per file change.
Untested premise: the pair is the size control (vhn-13s / vz-exp-d decides).
Usage (W12_env.PYTHON = Blender Python, needs the toolkit): VZ_size.py [--dry] | --check
"""
import hashlib
import json
import math
import statistics
import struct
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import W12_env  # noqa: E402
from W16_flatwalk import Walk  # noqa: E402

zm, pm = W12_env.toolkit()
W12 = Path('D:/Games/Paldea/shared-build/store/w12-sv-pokemon@e83ebd8ddf/romfs')   # read only
ZA = Path('D:/Games/Paldea/pc-agent-20261114/private/w12/za-root')
ZA_WALK = Path('D:/Games/Paldea/pc-agent-20261114/private/w12/za-catalog-walk.json')
OUT = Path('D:/Games/Paldea/pc-agent-20261114/private/w12-size-01')
MANIFEST = OUT / 'w12-size-01.json'
W18_STEMS = {'pm0881_00_00', 'pm0882_00_00', 'pm0883_00_00', 'pm0143_00_31', 'pm0235_00_31', 'pm0330_51_00'}
LIMIT = (0.67, 1.5)          # factor clamp vs the host pair
FLATC = str(W12_env.TOOLKIT / 'tools/flatc/flatc.exe')
TRMDL = str(W12_env.TOOLKIT / 'tools/schemas/trinity/trmdl.fbs')


def mesh_h(p):
    with tempfile.TemporaryDirectory() as t:
        subprocess.run([FLATC, '--json', '--raw-binary', '--strict-json', '-o', t, TRMDL, '--', str(p)],
                       check=True, capture_output=True)
        d = json.loads(next(Path(t).glob('*.json')).read_text())
    return ((d.get('Bounds') or d.get('bounds') or {}).get('MaxBound') or {}).get('Y')


def pair_at(b):
    """Byte offset of root-table fields 1 and 2 (the size pair; offset 60 or 64 depending on the vtable)."""
    table = struct.unpack_from('<I', b, 0)[0]
    vt = table - struct.unpack_from('<i', b, table)[0]
    vlen = struct.unpack_from('<H', b, vt)[0]
    offs = [struct.unpack_from('<H', b, vt + 4 + 2 * i)[0] if 4 + 2 * i < vlen else 0 for i in (1, 2)]
    return table + offs[0] if all(offs) and offs[1] == offs[0] + 4 else None


def pair(b):
    at = pair_at(b)
    if at is None:
        return None
    lo, hi = struct.unpack_from('<2f', b, at)
    return (lo, hi) if 0.05 < lo <= hi < 20 and hi / lo < 1.4 else None   # alpha (_oybn) pairs have lo == hi


def heights():
    sch = zm.schema_for(str(ZA / pm.PERSONAL))
    d = json.loads(zm.to_json(str(W12 / pm.PERSONAL), sch))
    return {(r['species']['species_index'], r['species']['species_form']): r['species']['height'] / 100
            for r in d[list(d)[0]] if r['species'].get('height')}


def entries(catalog_rows):
    """stem -> (species, form) from catalogue rows (f0 = {f0 species, f1 form, f2 gender}; f1 = model path)."""
    out = {}
    for e in catalog_rows:
        m = e.get('f1')
        if isinstance(m, str) and m.endswith('.trmdl'):
            out.setdefault(m.split('/')[1], (e['f0'].get('f0', 0), e['f0'].get('f1', 0)))
    return out


def stock_ratios(h):
    out = []
    for stem, key in entries(json.loads(ZA_WALK.read_text(encoding='utf-8'))['f1']).items():
        d = ZA / 'ik_pokemon/data' / stem[:6] / stem
        cfg, mdl = d / f'{stem}.trpokecfg', d / f'{stem}.trmdl'
        if key in h and cfg.is_file() and mdl.is_file() and (p := pair(cfg.read_bytes())) and (mh := mesh_h(mdl)):
            out.append((h[key], sum(p) / 2 * mh / h[key]))
    return out


def ratio_for(dex, stock):
    near = [r for d, r in stock if abs(math.log(d / dex)) < math.log(1.3)]
    return statistics.median(near if len(near) >= 5 else [r for _, r in stock])


def build(dry):
    h = heights()
    stock = stock_ratios(h)
    za_stems = set(entries(json.loads(ZA_WALK.read_text(encoding='utf-8'))['f1']))
    cat = Walk((W12 / 'ik_pokemon/catalog/catalog/poke_resource_table.trpmcatalog').read_bytes()).root()['f1']
    files, skipped, rows = {}, [], []
    for stem, key in sorted(entries(cat).items()):
        if stem in za_stems or stem in W18_STEMS:
            continue                                   # stock model, stock pair; W18 trmdl bounds are the base model's
        d = W12 / 'ik_pokemon/data' / stem[:6] / stem
        cfg = d / f'{stem}.trpokecfg'
        mh = mesh_h(d / f'{stem}.trmdl') if (d / f'{stem}.trmdl').is_file() else None
        dex = h.get(key) or h.get((key[0], 0))
        old = pair(cfg.read_bytes()) if cfg.is_file() else None
        if not (mh and dex and old):
            skipped.append({'stem': stem, 'species': key, 'mesh_h': mh, 'dex_h': dex, 'pair': old})
            continue
        c = ratio_for(dex, stock) * dex / mh
        factor = c / (sum(old) / 2)
        clamped = not LIMIT[0] <= factor <= LIMIT[1]
        factor = min(max(factor, LIMIT[0]), LIMIT[1])   # shortcut: Y-height fit is noisy (stock IQR 1.56x), long/odd shapes
        rows.append({'stem': stem, 'species': key, 'dex_h': dex, 'mesh_h': round(mh, 3), 'old_centre': round(sum(old) / 2, 3),
                     'new_centre': round(c, 3), 'factor': round(factor, 3), 'clamped': clamped})
        for f in (cfg, d / f'{stem}_oybn.trpokecfg'):
            if not f.is_file() or not (p := pair(src := f.read_bytes())):
                continue
            new = bytearray(src)
            struct.pack_into('<2f', new, pair_at(src), p[0] * factor, p[1] * factor)
            rel = f.relative_to(W12).as_posix()
            files[rel] = {'src_sha256': hashlib.sha256(src).hexdigest(), 'sha256': hashlib.sha256(new).hexdigest(),
                          'bytes': len(new), 'old_pair': [round(x, 4) for x in p],
                          'new_pair': [round(x * factor, 4) for x in p], 'factor': round(factor, 4)}
            if not dry:
                (OUT / 'romfs' / rel).parent.mkdir(parents=True, exist_ok=True)
                (OUT / 'romfs' / rel).write_bytes(bytes(new))
    rows.sort(key=lambda r: -abs(math.log(r['factor'])))
    report = {'src': str(W12), 'stock_samples': len(stock), 'files': files, 'skipped': skipped, 'species': rows,
              'how': 'VZ_size.py: size pair @64/@68 x (fitted centre / host centre); nothing else changed'}
    if not dry:
        MANIFEST.write_text(json.dumps(report, indent=1))
    print(len(rows), 'stems,', len(files), 'files,', len(skipped), 'skipped; stock samples', len(stock))
    for r in rows[:20]:
        print(r['stem'], r['species'], 'dex', r['dex_h'], 'mesh', r['mesh_h'], 'centre', r['old_centre'], '->', r['new_centre'], 'factor', r['factor'], 'CLAMPED' if r['clamped'] else '')


def check():
    m = json.loads(MANIFEST.read_text())
    for rel, row in m['files'].items():
        new, src = (OUT / 'romfs' / rel).read_bytes(), (W12 / rel).read_bytes()
        assert hashlib.sha256(new).hexdigest() == row['sha256'] and hashlib.sha256(src).hexdigest() == row['src_sha256'], rel
        at = pair_at(src)
        assert len(new) == len(src) and new[:at] == src[:at] and new[at + 8:] == src[at + 8:], rel   # only the pair differs
        assert all(abs(a - b) < 1e-4 for a, b in zip(struct.unpack_from('<2f', new, at), row['new_pair'])), rel
    print('check OK', len(m['files']), 'files')


if __name__ == '__main__':
    check() if '--check' in sys.argv else build('--dry' in sys.argv)
