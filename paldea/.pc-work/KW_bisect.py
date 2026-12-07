"""KW: write the four house-hang bisect plans + slot specs (kw-ek5-bs1..bs4) on JN_house_run (JN_house_hang.md, "KW bisect").

Each is jn-ek5-pr (shell + props + animations, stock light, no sub-scenes, ek5 tables/t1 dropped) plus ONE group.
Output: D:/Games/Paldea/temp/kw/<label>.json (plan) and <label>-spec.json. Static; run the specs in the lead slot."""
import json
from pathlib import Path
import sys

TEMP = Path('D:/Games/Paldea/temp')
OUT = TEMP / 'kw'
SOURCE = TEMP / 'jn' / 'jn-ek5-pr'
GROUPS = {
    'bs1': 'NPC placement + spawner-transform + npc_asset tables and the house NPC container sub-scene (spawner leaf + holder); '
           'no talk/trigger/event tables, no doors',
    'bs2': 'talk + event tables only (npc_talk_data, event_ik.blua, trainer_btl_data_global); no sub-scenes, no NPC tables',
    'bs3': 'trigger tables (trigger_map_t2, trigger_trainer_battle_global) and the ce_doors sub-scene only; no NPC container',
    'bs4': 'bs1 with the 5 NPC placement rows (4 NPCs; Nemona has a battle copy) pointing at the stock t1blue01_pclady asset row (known-good stock Z-A NPC model)',
}


def main(bs5=False):
    OUT.mkdir(parents=True, exist_ok=True)
    plan0 = json.loads(Path(f'{SOURCE}.json').read_bytes())
    spec0 = json.loads(Path(f'{SOURCE}-spec.json').read_bytes())
    groups = {'bs5': 'bs1 with Clavell, Nemona (both records) and the beach legend removed from the placement table'} if bs5 else GROUPS
    for key, what in groups.items():
        label = f'lc-ek5-{key}' if bs5 else f'kw-ek5-{key}'
        if bs5 and (TEMP.parent / 'pc-agent-20261114' / 'private' / 'runs' / label).exists():
            raise FileExistsError(label)
        plan = dict(plan0, label=label)
        plan_path = (OUT / f'{label}.json').as_posix()
        spec = dict(spec0, label=label)
        spec['purpose'] = (f'KW ({key}) p1_ekhm load-hang bisect: jn-ek5-pr (shell + props + animations; loads) PLUS ONE group: {what}. '
                           'Same boot/input/save as jh-ek5-a up to the house jump (A f3010), stop 9000, za-mh-17 with only '
                           'LARECOMP_FO_OPEN_TRACE=1. Bedroom renders at f8900 = this group is safe; loading tip = this group hangs '
                           '(JN_house_hang.md KW readout guide). Summary in <qa run>/mh-module-run.json; [fo-open] lines in game.log.')
        spec['command'] = spec0['command'][:-1] + [plan_path]
        spec['env'] = dict(spec0['env'], JN_HOUSE=key)
        (OUT / f'{label}.json').write_text(json.dumps(plan, indent=2), encoding='utf-8')
        (OUT / f'{label}-spec.json').write_text(json.dumps(spec, indent=2), encoding='utf-8')
        print(label)


if __name__ == '__main__':
    main(sys.argv[1:] == ['--bs5'])
