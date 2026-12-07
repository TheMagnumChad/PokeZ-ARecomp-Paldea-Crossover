"""W24 v3 previews (one Blender at a time, private D: output private/w24/previews3):
  nemona_hair_{back,q}.png    turn01_r180 f15 / f30 and run01 f10: v2 rigid hair | v3 chains (W24_springsim approx.)
  student_races_{front,q}.png  SV Student tr0680_10_02 composed: race00 | race01 | race02 | race03 (v3 templates)
  youngster_races_{front,q}.png SV Youngster tr0360_00: race00 | race01 | race02 | race03
  nemona_throw_{front,q}.png   ballthrow01 at the Z-A release frame (host f19) and f40: v2 (SV timing) | v3 (retimed)
                               | Lida host
    W24_preview3.py [sheet ...]
"""
import os
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import W24_convert3 as C3  # noqa: E402

X = C3.X
OUT = X.W24 / 'previews3'
BLENDER = Path(r'D:\Games\Paldea\pc-agent-20261114\private\tools\blender-4.5.16-windows-x64\blender.exe')
NEM = 'tr0040_friend-tr0040_00'


def _pack(key):
    import json
    m = json.loads((C3.ROOT / key / 'pack-manifest.json').read_text(encoding='utf-8'))
    base = m.get('base') or key
    bm = json.loads((C3.ROOT / base / 'pack-manifest.json').read_text(encoding='utf-8')) if m.get('base') else m
    new = bm['template']['path'].split('/')[-2][:-1]
    return m, base, new, new[:9]


def model_path(key):
    """Model file of a v3 key; a race template is assembled (hard links) with its base folder for the previewer."""
    m, base, new, stem = _pack(key)
    bdir = C3.ROOT / base / 'romfs' / 'ik_chara' / 'model_uq' / new
    if not m.get('base'):
        return bdir / f'{stem}.trmdl'
    rstem = f"tr{m['template']['id']:04d}_00"
    work = OUT / 'models' / key
    work.mkdir(parents=True, exist_ok=True)
    rdir = C3.ROOT / key / 'romfs' / 'ik_chara' / 'model_uq' / new
    for src in list(bdir.iterdir()) + list(rdir.iterdir()):
        t = work / src.name
        if t.exists():
            t.unlink()
        os.link(src, t)
    return work / f'{rstem}.trmdl'


def clip(key, slot, v2=False):
    _, base, new, stem = _pack(key)
    root = (C3.C2.ROOT if v2 else C3.ROOT) / base / 'romfs' / 'ik_chara' / 'motion_uq' / new
    return root / f'{stem}_{slot}.tranm'


def sheets():
    sim = OUT / 'clips'
    nem = model_path(NEM)
    out = {
        'nemona_hair': (['back', 'q'], [
            f'{nem}|{clip(NEM, "00022_turn01_r180")}|15', f'{nem}|{sim / "nemona_00022_turn01_r180_sim.tranm"}|15',
            f'{nem}|{clip(NEM, "00022_turn01_r180")}|30', f'{nem}|{sim / "nemona_00022_turn01_r180_sim.tranm"}|30',
            f'{nem}|{clip(NEM, "00071_run01_000_loop")}|10',
            f'{nem}|{sim / "nemona_00071_run01_000_loop_sim.tranm"}|10']),
        'student_races': (['front', 'q'], [f'{model_path(k)}|{clip(k, "00001_defaultwait01_loop")}|0' for k in (
            'tr0680_syouthf-tr0680_10_02', 'tr0680_syouthf-tr0680_10_02-race01', 'tr0680_syouthf-tr0680_10_02-race02',
            'tr0680_syouthf-tr0680_10_02-race03')]),
        'youngster_races': (['front', 'q'], [f'{model_path(k)}|{clip(k, "00001_defaultwait01_loop")}|0' for k in (
            'tr0360_tanpan-tr0360_00', 'tr0360_tanpan-tr0360_00-race01', 'tr0360_tanpan-tr0360_00-race02',
            'tr0360_tanpan-tr0360_00-race03')]),
    }
    lida = X.ZA_ROOT / 'ik_chara/model_uq/tr0007_00_friend_f/tr0007_00.trmdl'
    lclip = X.ZA_ROOT / 'ik_chara/motion_uq/tr0007_00_friend_f/tr0007_00_01020_ballthrow01.tranm'
    t2, t3 = clip(NEM, '01020_ballthrow01', v2=True), clip(NEM, '01020_ballthrow01')
    out['nemona_throw'] = (['front', 'q'], [f'{nem}|{t2}|19', f'{nem}|{t3}|19', f'{lida}|{lclip}|19',
                                            f'{nem}|{t2}|40', f'{nem}|{t3}|40', f'{lida}|{lclip}|40'])
    return out


if __name__ == '__main__':
    OUT.mkdir(parents=True, exist_ok=True)
    allsheets = sheets()
    for name in sys.argv[1:] or list(allsheets):
        views, specs = allsheets[name]
        r = subprocess.run([str(BLENDER), '-b', '--factory-startup', '--python', str(HERE / 'W24_preview.py'), '--',
                            str(OUT / name), *specs], capture_output=True, text=True,
                           env={**os.environ, 'W24_GAP': '0.8', 'W10C_VIEWS': ','.join(views)})
        print(name, 'ok' if r.returncode == 0 else r.stderr[-1500:],
              [ln for ln in r.stdout.splitlines() if 'Saved' in ln][:3])
