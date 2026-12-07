"""VY: far-sea test layer. SV's open-sea material objects_un_sea01_water01 is the only water row with EnableHorizonFog
True (Z-A's Lumiose canal water t1_blue_water: False; same option set otherwise, so Z-A's Water shader has the switch).
Horizon fog takes its colour from the ENVIRONMENT, and the port runs Z-A's environment, not SV's Paldea one
(inference: the pale grey-white band past the near teal = Z-A horizon-fog colour). This layer sets EnableHorizonFog
False on every water01 row (the ocean plane + the tile waters), nothing else changed, on the files effective in SPEC.
Usage: VY_sea_hfog.py SPEC OUT_DIR
"""
import hashlib, json, os, sys
from pathlib import Path

import W4_ground_blend as G
from VY_refcheck_stack import roots

MAT = 'objects_un_sea01_water01'


def main(spec, out):
    out = Path(out); assert not out.exists(), out
    rs = roots(spec); n = len(json.load(open(spec))['env']['VH_EXTRA'].split(';'))
    order = rs[:n][::-1] + rs[n:]                      # later VH_EXTRA layers win, shared mods underneath
    seen, rows, hit = set(), {}, 0
    for r in order:
        for f in Path(r).rglob('*.trmtr'):
            rel = f.relative_to(r).as_posix()
            if rel in seen:
                continue
            seen.add(rel); b = f.read_bytes()
            if MAT.encode() not in b:
                continue
            m = G.fb_read(b, 'trmtr'); ch = 0
            for mat in m['Materials']:
                if mat['Name'] != MAT:
                    continue
                for o in mat['Shader'][0]['Values']:
                    if o.get('Name') == 'EnableHorizonFog' and o.get('Value') == 'True':
                        o['Value'] = 'False'; ch += 1
            if ch:
                d = out / 'romfs' / rel; d.parent.mkdir(parents=True, exist_ok=True); d.write_bytes(G.fb_write(m, 'trmtr')); hit += 1
    for p in sorted((out / 'romfs').rglob('*')):
        if p.is_file():
            bb = p.read_bytes(); rows[p.relative_to(out / 'romfs').as_posix()] = {'sha256': hashlib.sha256(bb).hexdigest(), 'bytes': len(bb)}
    rep = {'spec': spec, 'materials_files': hit}
    (out / f'{out.name}.json').write_text(json.dumps({'src': 'VY_sea_hfog.py (water01 EnableHorizonFog False)', 'report': rep, 'files': rows}, indent=1))
    print(rep)


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
