"""JY: Blender previews of the body-set fix. For each fixed character: old pack (chars3, 1-clip / 5-clip personality)
vs new pack (chars3h-jy-01, real SV set), on the idle and on the first two re-baked clips that differ.
    W24_C3_OUT=chars3h-jy-01 python -B JY_body_set_preview.py [key ...]      -> private/w24/previews-jy/<key>_*.png
Static, one Blender at a time; no game."""
import json
import os
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import W24_convert3 as C3  # noqa: E402

X = C3.X
OUT = X.W24 / 'previews-jy'
OLD = X.W24 / 'chars3'
BLENDER = Path(r'D:\Games\Paldea\pc-agent-20261114\private\tools\blender-4.5.16-windows-x64\blender.exe')
KEYS = ['tr0600_tribem-tr0600_00', 'tr0610_tribef-tr0610_00', 'tr0800_middlem-tr0800_00_00',
        'tr0810_middlef-tr0810_00_00', 'tr0850_oldf-tr0850_00_00', 'tr0860_hunkm-tr0860_00_00',
        'tr0870_hunkf-tr0870_00_00', 'tr1600_byouthm-tr1600_00_00', 'tr1610_badultm-tr1610_00_00',
        'tr1630_badultf-tr1630_00_00']


def run(key):
    m = json.loads((C3.ROOT / key / 'pack-manifest.json').read_text(encoding='utf-8'))
    om = json.loads((OLD / key / 'pack-manifest.json').read_text(encoding='utf-8'))
    new = m['template']['path'].split('/')[-2][:-1]
    stem = new[:9]
    mdir = C3.ROOT / key / 'romfs' / 'ik_chara' / 'model_uq' / new
    mot = f'ik_chara/motion_uq/{new}/'
    pre = f'{mot}{stem}_'
    diff = sorted(f for f in m['files'] if f.startswith(mot) and f.endswith('.tranm')
                  and om['files'].get(f, {}).get('sha256') != m['files'][f]['sha256'])
    idle = pre + '00001_defaultwait01_loop.tranm'
    slots = ([idle] if idle in diff else []) + [f for f in diff if f != idle and 'face' not in f][:2]
    specs = []
    for f in slots[:3]:
        for root in (OLD, C3.ROOT):
            specs.append(f'{mdir / (stem + ".trmdl")}|{root / key / "romfs" / f}|15')
    OUT.mkdir(parents=True, exist_ok=True)
    r = subprocess.run([str(BLENDER), '-b', '--factory-startup', '--python', str(HERE / 'W24_preview.py'), '--',
                        str(OUT / key.split('-')[0]), *specs], capture_output=True, text=True,
                       env={**os.environ, 'W24_GAP': '0.8', 'W10C_VIEWS': 'front,q'})
    print(key, len(diff), 'differing tranm', [s.split('|')[1].split('_', 3)[-1] for s in specs[::2]],
          'ok' if r.returncode == 0 else r.stderr[-800:], flush=True)


if __name__ == '__main__':
    for k in sys.argv[1:] or KEYS:
        run(k)
