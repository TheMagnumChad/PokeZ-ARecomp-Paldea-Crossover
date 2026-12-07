"""XR: host vs ported body size per W12 species (rest-pose height = highest joint above the root, from each .trskl).
Read-only. Prints count with ratio > 1.5x either way + first 10. Usage: XR_host_size.py"""
import json, sys
sys.path.insert(0, r'D:\Games\Paldea\Lumiose-Toolkit-2.1.0-windows\Lumiose Toolkit\source')
from za_trinity import Skeleton  # noqa: E402
S = 'D:/Games/Paldea/shared-build/store/w12-sv-pokemon@e83ebd8ddf/romfs/ik_pokemon/data/'
Z = 'D:/Games/Paldea/pc-agent-20261114/private/w12/za-root/ik_pokemon/data/'
rep = json.load(open('D:/Games/Paldea/pc-agent-20261114/private/w12/port-report-01.json', encoding='utf-8'))


def height(path):
    return max(float(m[1, 3]) for m in Skeleton(path).world_matrices())


rows = []
for v in rep.values():
    if not isinstance(v, dict) or not isinstance(v.get('host'), dict):
        continue
    g, h = v['folder'], v['host']['folder']
    try:
        gh, hh = height(S + g[:6] + '/' + g + '/' + g + '.trskl'), height(Z + h[:6] + '/' + h + '/' + h + '.trskl')
    except Exception:  # noqa: BLE001
        continue
    if gh > 0 and hh > 0:
        rows.append((max(gh / hh, hh / gh), v['name'], v['host']['name'], round(gh, 2), round(hh, 2)))
big = sorted((r for r in rows if r[0] > 1.5), reverse=True)
print('species compared', len(rows), '| host/guest height ratio > 1.5x:', len(big))
print('Quaxly:', [r for r in rows if r[1] == 'Quaxly'])
for r in big[:10]:
    print('  %.1fx %s on %s (%.2f vs %.2f)' % r)
