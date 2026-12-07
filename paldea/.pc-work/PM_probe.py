"""PM probe: list battle-npc / event nodes of the Academy entrance room scenes (read-only SV)."""
import json, sys, re
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import CE_transitions as ce
import W4_scene_write as scene
import W6C_scene as objects
from W4_area_import import resolve
BZ = Path('D:/Games/Paldea/pc-agent-20261114/private/chatgpt/BZ/BZ_sv.json')
inv = json.loads(BZ.read_text(encoding='utf-8'))
pat = re.compile(sys.argv[1]) if len(sys.argv) > 1 else re.compile('a_sch_2?_entrance01.*(battle_npc|event|scenario)')
paths = [v['stored'] for p, v in inv['scenes'].items() if pat.search(p)]
print(len(paths), file=sys.stderr)
for path, (_, body, why) in resolve(paths).items():
    print('##', path, why, None if body is None else len(body))
    if body is None: continue
    for n in ce.walk(scene.parse(body)['objects']):
        nm = objects.name(n)
        try: _, rot, xyz = objects.pose(n)
        except Exception: rot = xyz = None
        print('  ', nm, [round(v, 2) for v in xyz] if xyz else None, [round(v, 2) for v in rot] if rot else None)
