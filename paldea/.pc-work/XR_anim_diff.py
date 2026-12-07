"""XR: per W12 species, which ported animation files are the SV file of the same slot+name, which are the
host's (stand-ins), and whether the slot Z-A plays in battle (00001_battlewait01_loop) is the SV clip.
Read-only. Usage: XR_anim_diff.py [folder ...]   (default: every pmNNNN_00_00 in the store mod)"""
import hashlib, json, re, sys
from pathlib import Path
STORE = Path('D:/Games/Paldea/shared-build/store/w12-sv-pokemon@e83ebd8ddf/romfs/ik_pokemon/data')
SV = Path('D:/Games/Paldea/pc-agent-20261114/private/w12/sv-root/pokemon/data')
ANIM = re.compile(r'^pm\d{4}_\d\d_\d\d_(\d{5})_([^.]+)\.(tranm|tracm|traef|trcrv)$')
GLOB = 'pm*/pm*_00_00'          # XR_w12_postall sets 'pm*/pm*_??_??' to include form folders
h = lambda p: hashlib.md5(p.read_bytes()).hexdigest()

def one(folder):
    port, sv = STORE / folder[:6] / folder, SV / folder[:6] / folder
    if not sv.is_dir():
        return None
    svh = {}
    for f in sv.iterdir():
        m = ANIM.match(f.name)
        if m:
            svh.setdefault(h(f), []).append(f.name.replace(folder + '_', ''))
    out = {'same_slot': 0, 'other_sv_clip': [], 'not_sv': [], 'missing_kind': []}
    for f in sorted(port.iterdir()):
        m = ANIM.match(f.name)
        if not m:
            continue
        key = f.name.replace(folder + '_', '')
        src = svh.get(h(f))
        if src and key in src:
            out['same_slot'] += 1
        elif src:
            out['other_sv_clip'].append('%s<-%s' % (key, src[0]))
        else:
            out['not_sv'].append(key)
    bw = folder + '_00001_battlewait01_loop'
    out['battlewait'] = {e: (port / (bw + '.' + e)).is_file() and (sv / (bw + '.' + e)).is_file()
                         and h(port / (bw + '.' + e)) == h(sv / (bw + '.' + e)) for e in ('tranm', 'tracm')}
    return out

if __name__ == '__main__':
    folders = sys.argv[1:] or sorted(p.name for p in STORE.glob(GLOB))
    res = {f: one(f) for f in folders}
    res = {k: v for k, v in res.items() if v}
    Path('D:/Games/Paldea/temp/XR-anim-diff.json').write_text(json.dumps(res, indent=1))
    for k in folders[:3]:
        if k in res:
            r = res[k]; print(k, r['same_slot'], 'other', len(r['other_sv_clip']), 'notsv', len(r['not_sv']), r['battlewait'], r['not_sv'][:6])
    print('species', len(res), 'battlewait tranm not SV:', sum(not v['battlewait']['tranm'] for v in res.values()),
          'tracm not SV:', sum(not v['battlewait']['tracm'] for v in res.values()))
