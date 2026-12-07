"""XR: audit SV material parameters the W12 port loses. For every ported .trmtr (base + _rare) and each material,
compare the SV material of the same name: every SV float/vec4 param that is non-zero/non-default in SV and either
(a) present in the Z-A material with another value ("dropped") or (b) absent from it ("no slot").
Also SV shader switches that are True with no same-named Z-A switch. Read-only; run with W12_env.PYTHON.
Output D:/Games/Paldea/temp/XR-mat-audit.json + a summary sorted by species count."""
import json, sys
from collections import defaultdict
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import W12_env  # noqa: E402
zm, pm = W12_env.toolkit()

STORE = Path('D:/Games/Paldea/shared-build/store/w12-sv-pokemon@e83ebd8ddf/romfs/ik_pokemon/data')
SV = Path('D:/Games/Paldea/pc-agent-20261114/private/w12/sv-root/pokemon/data')
OUT = Path('D:/Games/Paldea/temp/XR-mat-audit.json')


def params(m):
    f = {p['Name']: p.get('Value', 0.0) for p in m.get('FloatParams', [])}
    v = {p['Name']: tuple(round(p['Value'].get(c, 0.0), 4) for c in 'XYZW') for p in m.get('Vec4fParams', [])}
    s = {p['Name']: p.get('Value') for p in m['Shader'][0].get('Values', [])}
    return f, v, s


def neutral(name, val):
    if isinstance(val, tuple):
        return val in ((0, 0, 0, 0), (1, 1, 1, 1), (1, 1, 0, 0)) or 'UV' in name
    return abs(val) < 1e-6


def main():
    agg = defaultdict(lambda: {'species': set(), 'ex': []})
    for fd in sorted(STORE.glob('pm*/pm*_??_??')):
        for p in sorted(fd.glob('*.trmtr')):
            svp = SV / fd.name[:6] / fd.name / p.name
            if not svp.is_file():
                continue
            try:
                port = {m['Name']: m for m in json.loads(zm.to_json(str(p), pm.TRMTR))['Materials']}
                sv = json.loads(zm.to_json(str(svp), pm.TRMTR))['Materials']
            except Exception:  # noqa: BLE001
                continue
            for sm in sv:
                zmat = port.get(sm['Name'])
                if not zmat:
                    continue
                sh = sm['Shader'][0]['Name']
                sf, sv4, ss = params(sm)
                zf, zv4, zs = params(zmat)
                for kind, a, b in (('f', sf, zf), ('v', sv4, zv4)):
                    for k, val in a.items():
                        if neutral(k, val):
                            continue
                        if k not in b:
                            key = (sh, k, 'no slot')
                        elif (abs(b[k] - val) > 1e-4 if kind == 'f' else b[k] != val):
                            key = (sh, k, 'dropped')
                        else:
                            continue
                        e = agg[key]
                        e['species'].add(fd.name)
                        if len(e['ex']) < 5 and fd.name not in [x[0] for x in e['ex']]:
                            e['ex'].append((fd.name, sm['Name'], val, b.get(k)))
                for k, val in ss.items():
                    if val == 'True' and k not in zs:
                        e = agg[(sh, 'switch:' + k, 'no slot')]
                        e['species'].add(fd.name)
                        if len(e['ex']) < 5 and fd.name not in [x[0] for x in e['ex']]:
                            e['ex'].append((fd.name, sm['Name'], val, None))
    rows = sorted(({'sv_shader': k[0], 'param': k[1], 'kind': k[2], 'species': len(v['species']),
                    'examples': v['ex']} for k, v in agg.items()), key=lambda r: -r['species'])
    OUT.write_text(json.dumps(rows, indent=1, default=str))
    print('rows', len(rows))


if __name__ == '__main__':
    main()
