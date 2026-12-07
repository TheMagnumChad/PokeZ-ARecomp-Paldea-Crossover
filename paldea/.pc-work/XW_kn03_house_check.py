"""XW: check of XW_kn03_house.patch (not applied: the patched JY_stage/KA_bedroom are loaded from memory). Builds the
house chain with the kn-03 importer (XW_house_owned.py, XW_HOUSE_DU=kn03, EK5_LEGACY_HOLDER=1 as the sealed
references) into D:/Games/Paldea/temp/xw/house-owned (deleted after) and lists every difference from the references,
classed as: sub-scene objects in a root, sub-scene asset files (eventwall/curtain), or other (must be none)."""
import json
import os
import sys
import types
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
os.environ.update(XW_HOUSE_DU='kn03', EK5_LEGACY_HOLDER='1', W6_TALK='tf21')
import XW_hfr_check as H  # noqa: E402

UNITS = ('JY_stage.py', 'KA_bedroom.py')
H.COMPOSED = (*H.COMPOSED, *UNITS)
edits = H.read_edits((HERE / 'XW_kn03_house.patch').read_bytes())
for unit in UNITS:
    raw = H.M.lf((HERE / unit).read_bytes())
    body = H.apply(raw, edits[unit])
    assert H.apply(body, edits[unit], reverse=True) == raw
    name = unit[:-3]
    mod = types.ModuleType(name)
    mod.__file__ = str(HERE / unit)
    sys.modules[name] = mod
    exec(compile(body, str(HERE / unit), 'exec'), mod.__dict__)

import XW_house_owned as X  # noqa: E402

SUB = ('a_t01_i01_eventwall', 'a_t01_i01_curtain_')
ROOTS = ('world/ik_scene/field/area/p1_ekhm_/p1_ekhm.trscn', 'world/ik_scene/field/area/p1_ekhm_/p1_ekhm_0.trscn')
X.SCRATCH = Path('D:/Games/Paldea/temp/xw/house-owned')
out = X.compare(keep=True)
classes = {}
load = lambda rel: json.loads((X.SCRATCH / rel).read_bytes())
ek5 = load('ek5-tf21/overlay/overlay-manifest.json')['files']
for name, man in (('ek5-tf21', 'ek5-tf21/overlay/overlay-manifest.json'),
                  ('jy/ek6-tf21', 'jy/ek6-tf21/overlay/overlay-manifest.json')):
    mine, ref = load(man)['files'], json.loads((X.PRIVATE / man).read_bytes())['files']
    changed = sorted(k for k in mine.keys() & ref.keys() if mine[k] != ref[k])
    classes[name] = {'new_files_from_importer': len(mine.keys() - ref.keys()), 'removed': sorted(ref.keys() - mine.keys()),
                     'changed': changed}
ka_m = {f'{v}/{m}': e['sha256'] for v, f in load('ka-01/manifest.json')['variants'].items() for m, e in f.items()}
ka_r = {f'{v}/{m}': e['sha256'] for v, f in json.loads((X.PRIVATE / 'ka-01/manifest.json').read_bytes())['variants'].items()
        for m, e in f.items()}
gone = sorted(ka_r.keys() - ka_m.keys())
classes['ka-01'] = {'changed_wb_wc': sorted(k for k in ka_m.keys() & ka_r.keys() if ka_m[k] != ka_r[k]),
                    'now_carried_by_ek5_same_bytes': sum(ek5.get(k.split('/', 1)[1], {}).get('sha256') == ka_r[k] for k in gone),
                    'gone_other': [k for k in gone if ek5.get(k.split('/', 1)[1], {}).get('sha256') != ka_r[k]],
                    'new_wd_we_only': sorted({k.split('/')[0] for k in ka_m.keys() - ka_r.keys()})}
import shutil  # noqa: E402
shutil.rmtree(X.SCRATCH, ignore_errors=True)
print(json.dumps({'compare': {k: v for k, v in out.items() if k != 'wall_s'}, 'ek5_jy_classes': classes}, indent=1))
