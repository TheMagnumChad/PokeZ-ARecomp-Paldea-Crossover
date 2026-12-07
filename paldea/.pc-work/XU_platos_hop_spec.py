"""XU: proof-spec twin of xu-platos-walk-a01 for the spot-hopper fallback layer xu-npc-paths-01c (static; not queued).

Same runner (XU_platos_run.py, unchanged: a01 is queued), same landing, input, captures and navmesh; only the walker
layer differs (XU_WALKERS=xu-npc-paths-01c). Writes D:/Games/Paldea/temp/xu/proof/LABEL.json + LABEL-spec.json.
    XU_platos_hop_spec.py [LABEL]      (default xu-platos-hop-a01; refuses an existing label)
"""
import json, sys
from pathlib import Path

OUT = Path('D:/Games/Paldea/temp/xu/proof')
SRC = 'xu-platos-walk-a01'


def main(label):
    cp, sp = OUT / f'{label}.json', OUT / f'{label}-spec.json'
    for p in (cp, sp):
        if p.exists():
            raise SystemExit(f'{p} exists: choose a new label')
    control = json.loads((OUT / f'{SRC}.json').read_text(encoding='utf-8'))
    spec = json.loads((OUT / f'{SRC}-spec.json').read_text(encoding='utf-8'))
    control['label'] = label
    spec['label'] = label
    spec['command'] = [c.replace(f'{SRC}.json', f'{label}.json') for c in spec['command']]
    assert spec['command'][-1] == cp.as_posix(), spec['command']
    spec['env'] = dict(spec['env'], XU_WALKERS='xu-npc-paths-01c')
    spec['purpose'] = (
        'XU Los Platos walker proof, FALLBACK twin of xu-platos-walk-a01 (hidden, muted, private save copy, scripted '
        'input): same DT town route, landing, camera pans, captures and navmesh (xa-nav-route-02); walker layer '
        'xu-npc-paths-01c = stock Lumiose spot hoppers (templates 13540-13548, tags 通行人NPCチーム + '
        'にぎやかしNPC_移動用１, aiInfo 13540) with 10 typed NPC_SPOT..NPC_SPOT10 spots per walker on SV paths '
        'T02path02/03/04. READ: f9600 then every 400 f to 15900: tr0810 (path02) and tr0790 (path04) must move '
        'spot to spot (walk clip, feet on ground, short pauses at spots are normal), out and back. FAIL = frozen at '
        'the spawn (tags not auto-arranged onto a placement NPC, or no navmesh) or missing (placement).')
    cp.write_text(json.dumps(control, indent=1, ensure_ascii=False) + '\n', encoding='utf-8')
    sp.write_text(json.dumps(spec, indent=1, ensure_ascii=False) + '\n', encoding='utf-8')
    print(sp.as_posix())


if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else 'xu-platos-hop-a01')
