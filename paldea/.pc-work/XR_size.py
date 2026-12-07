"""XR: in-game size rule for W12 ports. Stock: k = (mean of .trpokecfg scale range slots 1/2) x (bind-pose mesh top
height) / (Z-A personal height, cm/100). Reports the stock distribution and, per ported species, the k it gets from
its host's range on its own SV model, and the range that would give k = 1 (official height, +-10% kept).
Run with W12_env.PYTHON. Read-only. Writes D:/Games/Paldea/temp/XR-size.json"""
import json, statistics, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import W12_env  # noqa: E402
zm, pm = W12_env.toolkit()
import XR_fbdump as F  # noqa: E402
from za_trinity import Skeleton  # noqa: E402

ROOT = 'D:/Games/Paldea/pc-agent-20261114/private/w12/za-root'
Z = ROOT + '/ik_pokemon/data/'
S = 'D:/Games/Paldea/shared-build/store/w12-sv-pokemon@e83ebd8ddf/romfs/ik_pokemon/data/'


def top(path):
    """Bind-pose mesh top (max vertex Y of the full-detail .trmsh); joint top as fallback."""
    from za_trinity import read_meshes
    try:
        return max(float(sm.attrs['POSITION'][:, 1].max()) for sm in read_meshes(path.replace('.trskl', '.trmsh')))
    except Exception:  # noqa: BLE001
        return max(float(m[1, 3]) for m in Skeleton(path).world_matrices())


def rng(path):
    d = {k[2:]: v[1] for k, v in F.dump(open(path, 'rb').read()) if k.count('.') == 1 and isinstance(v, tuple)}
    return d.get('1'), d.get('2')


H = {(r['species']['species_index'], r['species'].get('species_form', 0)): r['species'].get('height')
     for r in pm.personal_rows(ROOT)}
stock = []
cat = json.load(open('D:/Games/Paldea/pc-agent-20261114/private/w12/za-catalog-walk.json'))
for e in cat.get('f1', []):
    try:
        n, mdl = e['f0']['f0'], e['f1']
    except Exception:  # noqa: BLE001
        continue
    if not mdl.endswith('_00_00.trmdl') or not H.get((n, 0)):
        continue
    try:
        t, (a, b) = top(Z + mdl.replace('.trmdl', '.trskl')), rng(Z + mdl.replace('.trmdl', '.trpokecfg'))
    except Exception:  # noqa: BLE001
        continue
    if a and b and t > 0.05:
        stock.append((a + b) / 2 * t / (H[(n, 0)] / 100.0))
rep = json.load(open('D:/Games/Paldea/pc-agent-20261114/private/w12/port-report-01.json', encoding='utf-8'))
ports = {}
for key, v in rep.items():
    if not isinstance(v, dict) or 'folder' not in v:
        continue
    g = v['folder']
    sp = v.get('species') or (int(key) if str(key).isdigit() else None)
    try:
        t, (a, b) = top(S + g[:6] + '/' + g + '/' + g + '.trskl'), rng(S + g[:6] + '/' + g + '/' + g + '.trpokecfg')
    except Exception:  # noqa: BLE001
        continue
    h = H.get((sp, 0)) if sp else None
    if not (a and b and h and t > 0.02):
        continue
    k = (a + b) / 2 * t / (h / 100.0)
    mean = (h / 100.0) / t
    ports[g] = {'name': v.get('name'), 'species': sp, 'height_cm': h, 'rest_top_m': round(t, 3),
                'host_range': [a, b], 'k_now': round(k, 2), 'range_for_k1': [round(mean * 0.9, 4), round(mean * 1.1, 4)]}
Path('D:/Games/Paldea/temp/XR-size.json').write_text(json.dumps({'stock_k': sorted(stock), 'ports': ports}, indent=1))
q = sorted(stock)
print('stock n', len(q), 'k median %.2f p25 %.2f p75 %.2f p10 %.2f p90 %.2f' % (statistics.median(q), q[len(q) // 4], q[3 * len(q) // 4], q[len(q) // 10], q[9 * len(q) // 10]))
print('ports', len(ports), {g: (p['name'], p['k_now'], p['range_for_k1']) for g, p in ports.items() if g in ('pm1016_00_00', 'pm1010_00_00')})
worst = sorted(ports.items(), key=lambda x: -max(x[1]['k_now'], 1 / x[1]['k_now']))[:10]
for g, p in worst:
    print('  %s %s k_now %.2f host range %s -> %s' % (g[2:6], p['name'], p['k_now'], p['host_range'], p['range_for_k1']))
