"""XR: W12 eye glow repair. za_portmon.convert_material rebuilds SV eyes on Pikachu's Z-A l_eye template and
copies the layer colours (BaseColorLayerN, EmissionColorLayerN) but not the layer glow strengths
(FloatParams EmissionIntensityLayerN): they keep Pikachu's 0, so every SV iris/catchlight layer that SV lit
(Quaxly: 0.5/0.5/0.5/1.0) renders unlit. Dark irises (Quaxly navy) then read as black.
This copies SV's EmissionIntensityLayerN into the ported eye materials (float values only; shader switches,
textures and layer count untouched, so no new shader combination). Nothing else is changed.

Run with W12_env.PYTHON (toolkit flatc). Read-only unless --build.
  XR_w12_eyes.py                         scan every W12 species -> D:/Games/Paldea/temp/XR-eyes-scan.json
  XR_w12_eyes.py --build NAME [--only pm1016_00_00,...]   write overlay layer private/NAME (new folder only)
"""
import hashlib, json, shutil, sys, tempfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import W12_env  # noqa: E402
zm, pm = W12_env.toolkit()

STORE = Path('D:/Games/Paldea/shared-build/store/w12-sv-pokemon@e83ebd8ddf/romfs')
SV = Path('D:/Games/Paldea/pc-agent-20261114/private/w12/sv-root/pokemon/data')
PRIVATE = Path('D:/Games/Paldea/pc-agent-20261114/private')
SCAN = Path('D:/Games/Paldea/temp/XR-eyes-scan.json')
KEYS = ['EmissionIntensityLayer%d' % k for k in range(1, 6)]


def floats(m):
    return {p['Name']: p.get('Value', 0.0) for p in m.get('FloatParams', [])}


def is_eye(m):
    sw = {v['Name']: v.get('Value') for v in m['Shader'][0].get('Values', [])}
    return sw.get('EnableEyeOptions') == 'True'


def patch(port_p, sv_p):
    """(patched trmtr json or None, rows). A row per eye material whose glow differs from SV."""
    d = json.loads(zm.to_json(str(port_p), pm.TRMTR))
    sv = {m['Name']: m for m in json.loads(zm.to_json(str(sv_p), pm.TRMTR))['Materials']} if sv_p.is_file() else {}
    rows = []
    for m in d['Materials']:
        if not is_eye(m) or m['Name'] not in sv:
            continue
        own, have = floats(sv[m['Name']]), floats(m)
        new = {k: own[k] for k in KEYS if k in own and k in have and abs(own[k] - have[k]) > 1e-6}
        if not new:
            continue
        for p in m['FloatParams']:
            if p['Name'] in new:
                p['Value'] = new[p['Name']]
        cols = {p['Name']: p['Value'] for p in sv[m['Name']].get('Vec4fParams', [])}
        lum = [round(0.2126 * c['X'] + 0.7152 * c['Y'] + 0.0722 * c['Z'], 3)
               for c in (cols.get('BaseColorLayer%d' % k) for k in range(1, 5)) if c]
        rows.append({'material': m['Name'], 'was': {k: have[k] for k in new}, 'sv': new, 'layer_luma': lum})
    return (d if rows else None), rows


def scan(only=None):
    out = {}
    for fd in sorted((STORE / 'ik_pokemon' / 'data').glob('pm*/pm*_??_??')):
        if only and fd.name not in only:
            continue
        for p in sorted(fd.glob('*.trmtr')):
            try:
                d, rows = patch(p, SV / fd.name[:6] / fd.name / p.name)
            except Exception as e:  # noqa: BLE001 - one bad file must not stop the scan
                out[p.name] = {'error': str(e)[:200]}
                continue
            if rows:
                out[p.name] = {'path': str(p), 'rows': rows, 'json': d}
    return out


def build(name, res):
    out = PRIVATE / name
    if out.exists():
        sys.exit('refusing: %s exists (new layer names only)' % out)
    tmp = Path(tempfile.mkdtemp(prefix=name + '-', dir=str(PRIVATE)))
    mod_json = json.dumps({'name': name, 'author': 'XR (private)', 'version': '0.1',
                           'description': 'W12 eye glow: SV EmissionIntensityLayerN restored'}, indent=1).encode()
    (tmp / 'mod.json').write_bytes(mod_json)
    files = [{'relative_file': 'mod.json', 'size': len(mod_json), 'sha256': hashlib.sha256(mod_json).hexdigest()}]
    for fn, r in sorted(res.items()):
        if 'json' not in r:
            continue
        rel = Path(r['path']).relative_to(STORE.parent).as_posix()          # romfs/ik_pokemon/data/...
        dst = tmp / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        zm.from_json(json.dumps(r['json']), pm.TRMTR, str(dst))
        # self-check: round-trip and every patched value present
        back = {m['Name']: floats(m) for m in json.loads(zm.to_json(str(dst), pm.TRMTR))['Materials']}
        for row in r['rows']:
            for k, v in row['sv'].items():
                assert abs(back[row['material']][k] - v) < 1e-5, (fn, row['material'], k)
        b = dst.read_bytes()
        files.append({'relative_file': rel, 'size': len(b), 'sha256': hashlib.sha256(b).hexdigest()})
    (tmp / 'overlay-manifest.json').write_text(json.dumps({'mod': name, 'files': files}, indent=1))
    tmp.rename(out)
    return out, len(files) - 1


if __name__ == '__main__':
    a = sys.argv[1:]
    only = set(a[a.index('--only') + 1].split(',')) if '--only' in a else None
    res = scan(only)
    SCAN.write_text(json.dumps({k: {x: y for x, y in v.items() if x != 'json'} for k, v in res.items()}, indent=1))
    ok = [k for k, v in res.items() if 'rows' in v]
    dark = [k for k in ok if any(min(r['layer_luma'] or [1]) < 0.15 for r in res[k]['rows'])]
    print('trmtr files with dropped eye glow:', len(ok), '| dark iris layer (luma<0.15):', len(dark),
          '| errors:', len(res) - len(ok))
    print('first 10:', ' '.join(ok[:10]))
    print('dark first 10:', ' '.join(dark[:10]))
    if '--build' in a:
        out, n = build(a[a.index('--build') + 1], res)
        print('layer', out, 'trmtr files', n)
