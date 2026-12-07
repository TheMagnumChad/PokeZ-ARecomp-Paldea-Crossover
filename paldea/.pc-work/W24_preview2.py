"""W24: render the v2 representative previews (SV original rest | converted idle | talk | ball throw | command | lose)
one Blender at a time. W24_preview2.py <key> [...] -> private/w24/previews2/<key>_{front,q}.png"""
import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import W24_convert2 as C2  # noqa: E402

BLENDER = Path(r'D:\Games\Paldea\pc-agent-20261114\private\tools\blender-4.5.16-windows-x64\blender.exe')
OUT = C2.X.W24 / 'previews2'
POSES = [('00001_defaultwait01_loop', 0), ('00551_speak01_loop', 30), ('01020_ballthrow01', 30), ('01030_order01', 25),
         ('01080_lose01_start', 40)]


def specs(key):
    m = json.loads((C2.ROOT / key / 'pack-manifest.json').read_text(encoding='utf-8'))
    new = m['template']['path'].split('/')[-2][:-1]
    stem = new[:9]
    root = C2.ROOT / key / 'romfs' / 'ik_chara'
    mdl = root / 'model_uq' / new / f'{stem}.trmdl'
    mot = root / 'motion_uq' / new
    v = C2.keys()[key]['variant']
    sv = C2.X.SV_ROOT / (f'chara/w24_composed2/{key}/{stem}.trmdl' if m.get('compose')
                         else C2.sv_parts(v)[0]['trmdl'])
    out = [f'{sv}|rest|0']
    for slot, f in POSES:
        clip = mot / f'{stem}_{slot}.tranm'
        if clip.is_file():
            out.append(f'{mdl}|{clip}|{f}')
    return out


if __name__ == '__main__':
    OUT.mkdir(parents=True, exist_ok=True)
    for k in sys.argv[1:]:
        r = subprocess.run([str(BLENDER), '-b', '--factory-startup', '--python', str(HERE / 'W24_preview.py'), '--',
                            str(OUT / k), *specs(k)], capture_output=True, text=True, env={**__import__('os').environ,
                            'W24_GAP': '0.8'})
        print(k, 'ok' if r.returncode == 0 else r.stderr[-800:], [l for l in r.stdout.splitlines() if 'Saved' in l][:2])
