"""XR: restore SV material values the W12 port drops where the Z-A material has the same-named parameter.
za_portmon.convert_material copies layer colours only for eyes and never the glow strengths, so every SV glow
(eye iris/catchlight, Chi-Yu flames, Paradox/Iron lights, ...) renders at the Pikachu template's 0.
Restored (float/vec values only; shader switches, textures, layer count untouched -> no new shader combination):
  EmissionIntensityLayer1..5           SV value, every material that has the slot
  EmissionColorLayer1..5               SV value, only where SV's paired intensity is non-zero
  DisplacementHeight                   SV value, Unlit (flame/effect) materials
Not restored (no direct equivalent or risky, see XR-mat-audit.json): global EmissionIntensity/EmissionColor
(SV pairs them with an emission map Z-A's template has no switch for: would light the whole material),
eye MetallicLayerN (Z-A metallic kills diffuse -> darker iris), roughness, SSS, fresnel, transparency.
Superset of XR_w12_eyes.py (same eye values): mount this layer, not both.

Run with W12_env.PYTHON. Read-only unless --build / --in-place.
  XR_w12_mats.py [--only pm1016_00_00,...]            scan (store copy) -> D:/Games/Paldea/temp/XR-mats-scan.json
  XR_w12_mats.py --build NAME [--only ...]            overlay layer private/NAME (new folder only)
  XR_w12_mats.py --in-place MODDIR                    rebuild post-step: patch MODDIR/romfs trmtr files
                                                      (temp file + replace, so hard-linked store copies are untouched)
"""
import hashlib, json, os, sys, tempfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import W12_env  # noqa: E402
zm, pm = W12_env.toolkit()

STORE = Path('D:/Games/Paldea/shared-build/store/w12-sv-pokemon@e83ebd8ddf')
SV = Path('D:/Games/Paldea/pc-agent-20261114/private/w12/sv-root/pokemon/data')
PRIVATE = Path('D:/Games/Paldea/pc-agent-20261114/private')
SCAN = Path('D:/Games/Paldea/temp/XR-mats-scan.json')


def _f(m):
    return {p['Name']: p for p in m.get('FloatParams', [])}


def _v(m):
    return {p['Name']: p for p in m.get('Vec4fParams', [])}


def fix_material(z, s):
    """Patch Z-A material z in place from SV material s. Returns {param: (old, new)}."""
    zf, zv, sf, sv = _f(z), _v(z), _f(s), _v(s)
    ch = {}
    for k in range(1, 6):
        ik, ck = 'EmissionIntensityLayer%d' % k, 'EmissionColorLayer%d' % k
        if ik not in sf:
            continue                                       # SV leaves this layer unset: keep the template's
        new = sf[ik].get('Value', 0.0)
        if ik in zf and abs(zf[ik].get('Value', 0.0) - new) > 1e-6:
            ch[ik] = (zf[ik].get('Value', 0.0), new)
            zf[ik]['Value'] = new
        if new and ck in zv and ck in sv and zv[ck]['Value'] != sv[ck]['Value']:
            ch[ck] = (zv[ck]['Value'], sv[ck]['Value'])
            zv[ck]['Value'] = dict(sv[ck]['Value'])
    if s['Shader'][0]['Name'] == 'Unlit' and 'DisplacementHeight' in zf and 'DisplacementHeight' in sf:
        new = sf['DisplacementHeight'].get('Value', 0.0)
        if abs(zf['DisplacementHeight'].get('Value', 0.0) - new) > 1e-6:
            ch['DisplacementHeight'] = (zf['DisplacementHeight'].get('Value', 0.0), new)
            zf['DisplacementHeight']['Value'] = new
    return ch


def patch_file(p, svp):
    d = json.loads(zm.to_json(str(p), pm.TRMTR))
    sv = {m['Name']: m for m in json.loads(zm.to_json(str(svp), pm.TRMTR))['Materials']}
    rows = {}
    for m in d['Materials']:
        if m['Name'] in sv:
            ch = fix_material(m, sv[m['Name']])
            if ch:
                rows[m['Name']] = ch
    return (d if rows else None), rows


def write_checked(d, rows, dst):
    zm.from_json(json.dumps(d), pm.TRMTR, str(dst))
    back = {m['Name']: m for m in json.loads(zm.to_json(str(dst), pm.TRMTR))['Materials']}
    for mat, ch in rows.items():
        allp = {**{k: v.get('Value', 0.0) for k, v in _f(back[mat]).items()},
                **{k: v['Value'] for k, v in _v(back[mat]).items()}}
        for k, (_, new) in ch.items():
            got = allp[k]
            ok = abs(got - new) < 1e-5 if isinstance(new, float) else all(abs(got[c] - new[c]) < 1e-5 for c in new)
            assert ok, (str(dst), mat, k, got, new)


def scan(root, only=None):
    out = {}
    for fd in sorted((root / 'romfs' / 'ik_pokemon' / 'data').glob('pm*/pm*_??_??')):
        if only and fd.name not in only:
            continue
        for p in sorted(fd.glob('*.trmtr')):
            svp = SV / fd.name[:6] / fd.name / p.name
            if not svp.is_file():
                continue
            try:
                d, rows = patch_file(p, svp)
            except Exception as e:  # noqa: BLE001 - one bad file must not stop the scan
                out[str(p)] = {'error': str(e)[:200]}
                continue
            if rows:
                out[str(p)] = {'rows': rows, 'json': d}
    return out


def build(name, root, res):
    out = PRIVATE / name
    if out.exists():
        sys.exit('refusing: %s exists (new layer names only)' % out)
    tmp = Path(tempfile.mkdtemp(prefix=name + '-', dir=str(PRIVATE)))
    mod_json = json.dumps({'name': name, 'author': 'XR (private)', 'version': '0.1',
                           'description': 'W12: SV emission layer values restored (eyes + bodies)'}, indent=1).encode()
    (tmp / 'mod.json').write_bytes(mod_json)
    files = [{'relative_file': 'mod.json', 'size': len(mod_json), 'sha256': hashlib.sha256(mod_json).hexdigest()}]
    for p, r in sorted(res.items()):
        if 'json' not in r:
            continue
        rel = Path(p).relative_to(root).as_posix()
        dst = tmp / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        write_checked(r['json'], r['rows'], dst)
        b = dst.read_bytes()
        files.append({'relative_file': rel, 'size': len(b), 'sha256': hashlib.sha256(b).hexdigest()})
    (tmp / 'overlay-manifest.json').write_text(json.dumps({'mod': name, 'files': files}, indent=1))
    tmp.rename(out)
    return out, len(files) - 1


def in_place(res):
    for p, r in res.items():
        if 'json' not in r:
            continue
        tmp = Path(p + '.xr-tmp')
        write_checked(r['json'], r['rows'], tmp)
        os.replace(tmp, p)                                 # new inode: hard-linked copies keep the old bytes
    return sum('json' in r for r in res.values())


if __name__ == '__main__':
    a = sys.argv[1:]
    only = set(a[a.index('--only') + 1].split(',')) if '--only' in a else None
    root = Path(a[a.index('--in-place') + 1]) if '--in-place' in a else STORE
    res = scan(root, only)
    SCAN.write_text(json.dumps({k: {x: y for x, y in v.items() if x != 'json'} for k, v in res.items()},
                               indent=1, default=str))
    cnt = {}
    for r in res.values():
        for ch in r.get('rows', {}).values():
            for k in ch:
                cnt[k] = cnt.get(k, 0) + 1
    print('trmtr files changed:', sum('json' in r for r in res.values()), '| errors:',
          sum('error' in r for r in res.values()), '| per param:', json.dumps(dict(sorted(cnt.items()))))
    if '--build' in a:
        print('layer', *build(a[a.index('--build') + 1], root, res))
    elif '--in-place' in a:
        print('patched in place:', in_place(res))
