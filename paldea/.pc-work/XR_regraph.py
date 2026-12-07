"""XR: re-port one W12 species' animation graph onto another host (toolkit za_portmon.port_model, unchanged) in a
scratch mod, and keep only the graph files (host support files) and the clips placed in the new host's slots as a
layer with a VH manifest. Model, materials and textures are left to the mounted W12 mod.
Run with W12_env.PYTHON. Usage: XR_regraph.py <guest folder> <species> <host folder> <layer name>"""
import hashlib, json, re, shutil, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import W12_env  # noqa: E402
zm, pm = W12_env.toolkit()
zm.Mod.snapshot = lambda self, note='': []

ROOT = r'D:\Games\Paldea\pc-agent-20261114\private\w12\za-root'
SV = r'D:\Games\Paldea\pc-agent-20261114\private\w12\sv-root\pokemon'
guest, species, host, name = sys.argv[1], int(sys.argv[2]), sys.argv[3], sys.argv[4]
out = Path('D:/Games/Paldea/pc-agent-20261114/private') / name
assert not out.exists(), out
tmp = Path('D:/Games/Paldea/temp/xr') / ('regraph-' + name)
if tmp.exists():
    shutil.rmtree(tmp)
mod = zm.Mod(str(tmp))
mod.save()
rep = pm.port_model(ROOT, SV, mod, species, host, sv_folder=guest, log=lambda *a: None)
src = tmp / 'romfs' / rep['folder']
keep = [p for p in src.iterdir() if p.is_file() and (pm.ANIM.match(p.name) or any(p.name == guest + s for s in pm.SUPPORT))]
man = {}
for p in keep:
    mem = rep['folder'] + '/' + p.name
    (out / 'romfs' / mem).parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(p, out / 'romfs' / mem)
    b = p.read_bytes()
    man[mem] = {'bytes': len(b), 'sha256': hashlib.sha256(b).hexdigest()}
(out / (name + '.json')).write_text(json.dumps({'source': 'za_portmon.port_model host=%s' % host, 'files': man}, indent=1))
print(name, len(man), 'files; stand-ins', len(rep['stand_ins']), 'turns', rep.get('turns'))
