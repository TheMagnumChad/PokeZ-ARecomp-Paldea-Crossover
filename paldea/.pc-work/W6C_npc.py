"""W6C (Claude, T3 child): schema decode of Z-A 2.0.2 NPC / NPC-spawner / ZA-trainer tables (W9's private
extraction). Usage: W6C_npc.py schema KEY | rows KEY [NEEDLE...] [--n N]. Read-only."""
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from W9_flat import Schema
from W6C_tables import strings

F = Path(r'D:\Games\Paldea\pc-agent-20261114\private\w9\za\files\world\ik_data\field')
T = {
    'asset': 'npc/npc_asset_data/npc_asset_data/npc_asset_data',
    'group': 'npc/npc_group_data/npc_group_data/npc_group_data',
    'objtemp': 'npc/npc_object_template_data/npc_object_template_data/npc_object_template_data',
    'pokegroup': 'npc/npc_pokemon_group_data/npc_pokemon_group_data/npc_pokemon_group_data',
    'za_trainer': 'npc/za_trainer_data/za_trainer_data/za_trainer_data_array',
    'za_table': 'npc/za_trainer_table_data/za_trainer_table_data/za_trainer_table_data_array',
    'placement': 'npc_spawner/placement_npc_spawner_data/placement_npc_spawner_data/placement_npc_spawner_data_array',
    'traffic': 'npc_spawner/traffic_npc_spawner_data/traffic_npc_spawner_data/traffic_npc_spawner_data_array',
    'battle_spawner': 'npc_spawner/za_battle_trainer_spawner_data/za_battle_trainer_spawner_data/za_battle_trainer_spawner_data_array',
}


def schema(key):
    return Schema((F / (T[key] + '.bfbs')).read_bytes())


def decode(key):
    obj = schema(key).decode((F / (T[key] + '.bin')).read_bytes())
    for v in obj.values() if isinstance(obj, dict) else ():
        if isinstance(v, list):
            return v
    return obj


if __name__ == '__main__':
    mode, key, *rest = sys.argv[1:]
    n = 3
    if '--n' in rest:
        n = int(rest[rest.index('--n') + 1]); rest = rest[:rest.index('--n')]
    if mode == 'schema':
        print(json.dumps(schema(key).describe())[:4000])
    else:
        rr = decode(key)
        hit = [r for r in rr if not rest or any(x in s for x in rest for s in strings(r))]
        print(key, len(rr), 'match', len(hit))
        for r in hit[:n]:
            print(json.dumps(r, ensure_ascii=False)[:1600])
