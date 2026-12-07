"""W12: stand-in menu icons for ported species (test builds only).

Real icons are rendered by the Lumiose Toolkit's 3D icon editor (needs Pillow and its three.js viewer, not
available headless here). Until those are rendered, each ported species gets its Z-A host's two icons
(normal _00_0, shiny _00_1) with the texture name inside the .bntx renamed to the species (same length),
so menus have a valid texture instead of a missing file. The picture shows the host Pokemon: replace before
any player-facing build. Run with W12_env.PYTHON after W12_port.py. Usage: W12_icons.py
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import W12_env  # noqa: E402

zm, pm = W12_env.toolkit()
from sv_source import fixture_or_selected

BASE = Path(r'D:\Games\Paldea\pc-agent-20261114\private\w12')
SOURCE = fixture_or_selected()
PRIVATE = SOURCE.workspace(BASE)
ROOT = BASE / 'za-root'
import W12_port as P  # noqa: E402
MOD_DIR = P.MOD_DIR


def main():
    report = json.loads(P.REPORT.read_text(encoding='utf-8'))
    remap = PRIVATE / 'species-remap-01.json'
    names = {}
    for line in (W12_env.TOOLKIT / 'names' / 'monsname_english.txt').read_text(encoding='utf-8-sig').splitlines():
        cols = line.split('\t')
        if cols and cols[0].strip().isdigit():
            names[int(cols[0])] = cols[-1].strip()
    hosts = json.loads((PRIVATE / 'port_hosts-02.json').read_text(encoding='utf-8'))['hosts']
    host_folder = {names.get(h['species']): h['folder'] for h in hosts}
    if remap.exists():                   # species past #1010, ported into slots (folder keeps the Violet number)
        for dev, e in json.loads(remap.read_text(encoding='utf-8'))['mapping'].items():
            if e.get('ok'):
                report['slot%d' % e['slot']] = {'ok': True, 'folder': 'pm%04d_00_00' % int(dev) if int(dev) != 1021 else 'pm1021_11_00',
                                                'host': {'folder': host_folder[e['host']], 'name': e['host']}}
    mod = zm.Mod(str(MOD_DIR))
    done = []
    for sp, e in report.items():
        if not e.get('ok'):
            continue
        stem, host = e['folder'], e['host']['folder']
        folder = 'ik_pokemon/data/%s/%s' % (stem[:6], stem)
        for k in '01':
            dst = '%s/icon/%s_00_%s.bntx' % (folder, stem, k)
            if Path(mod.path_for(dst)).exists():
                continue
            src = ROOT / 'ik_pokemon/data' / host[:6] / host / 'icon' / ('%s_00_%s.bntx' % (host, k))
            data = src.read_bytes().replace(('%s_00_%s' % (host, k)).encode(), ('%s_00_%s' % (stem, k)).encode())
            mod.add_bytes(dst, data)
        done.append(sp)
    print(json.dumps({'stand_in_icons_for': len(done)}))


if __name__ == '__main__':
    main()
