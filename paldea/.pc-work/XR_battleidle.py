"""XR: battle-idle slot fix for W12 ports. Z-A's battle graph plays idle variant 3 (00012_battleidle02) now and then
while standing in battle; SV has no such clip for most Gen 9 / SV species, so the port put the FIELD idle
(00011_defaultidle02: look-around/preen, Quaxly head roll 32 deg, body pitch 19 deg) in that slot. SV itself only
plays battle-wait in battle, so the slot gets SV's own 00001_battlewait01_loop (.tranm + .tracm; .traef too if SV has
one). New layer with VH manifest. Usage: XR_battleidle.py NAME [folder ...]   (no folders = every eligible port)"""
import hashlib, json, shutil, sys
from pathlib import Path
S = Path('D:/Games/Paldea/shared-build/store/w12-sv-pokemon@e83ebd8ddf/romfs/ik_pokemon/data')
SV = Path('D:/Games/Paldea/pc-agent-20261114/private/w12/sv-root/pokemon/data')
name, only = sys.argv[1], sys.argv[2:]
out = Path('D:/Games/Paldea/pc-agent-20261114/private') / name
assert not out.exists(), out
man, done = {}, []
for d in sorted(S.glob('pm*/pm*_00_00')):
    g = d.name
    if only and g not in only or not (d / (g + '_00012_battleidle02.tranm')).is_file():
        continue
    sv = SV / g[:6] / g
    if (sv / (g + '_00012_battleidle02.tranm')).is_file() or not (sv / (g + '_00001_battlewait01_loop.tranm')).is_file():
        continue                                   # SV has a real battle idle, or no battle-wait to use
    for ext in ('tranm', 'tracm', 'traef'):
        src = sv / ('%s_00001_battlewait01_loop.%s' % (g, ext))
        if not src.is_file() or not (d / ('%s_00012_battleidle02.%s' % (g, ext))).is_file():
            continue
        mem = 'ik_pokemon/data/%s/%s/%s_00012_battleidle02.%s' % (g[:6], g, g, ext)
        (out / 'romfs' / mem).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src, out / 'romfs' / mem)
        b = src.read_bytes()
        man[mem] = {'bytes': len(b), 'sha256': hashlib.sha256(b).hexdigest()}
    done.append(g)
(out / (name + '.json')).write_text(json.dumps({'source': 'SV 00001_battlewait01_loop in the 00012_battleidle02 slot', 'files': man}, indent=1))
print(name, len(done), 'species,', len(man), 'files')
