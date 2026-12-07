"""Lead-only exact-form Wild Zone 1 replay on W16 v7; --check reads only."""

from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import sys

import run_unified_za_qa as qa

PRIVATE = Path('D:/Games/Paldea/pc-agent-20261114/private')
FIXTURES = PRIVATE / 'chatgpt/NC/wz1-exact-01'
OVERLAY = PRIVATE / 'w16/overlay-v7-mn'
OVERLAY_SHA = '322c8386eecf4afa1aee9a880f384360630dd4ed9203739554fae3c09871d49a'
ENCOUNTER = 'romfs/world/ik_data/field/pokemon/encount_data/encount_data/encount_data_array.bin'
SPAWNER = 'romfs/world/ik_data/field/pokemon_spawner/pokemon_spawner_data/pokemon_spawner_data_array.bin'
SPAWNER_SHA = '2b842a3342ac02f20ca947ace6786a41f8a044b3eb73a99977de7385e75ab554'
ENCOUNTER_SHA = {
    '225-1': 'acdfb6686d2c444e290a5092b51870d77e9e49b88ae427b40e6b9ab865576cae',
    '881-0': '34412155f0c6c015c3485969d12c2992564aed51ce0ceeb18c0729e29ef95571',
    '330-1': 'de7f0c6fe8f64a974198b69d5fa68533c8ad9da6fbbdd8527d0ca02e066aca63',
}


def check(key):
    if Path(os.environ['W16_OVERLAY']).resolve() != OVERLAY.resolve():
        raise ValueError('Expected W16 overlay-v7-mn')
    dev, form = map(int, key.split('-'))
    fixture = FIXTURES / f'nc-wz-{key}'
    files = {
        OVERLAY / 'overlay-manifest.json': OVERLAY_SHA,
        fixture / ENCOUNTER: ENCOUNTER_SHA[key],
        fixture / SPAWNER: SPAWNER_SHA,
    }
    for path, expected in files.items():
        if sha256(path.read_bytes()).hexdigest() != expected:
            raise ValueError(f'Fixture hash changed: {path}')
    report = json.loads((fixture / 'probe-report.json').read_bytes())
    if report != dict(dev=dev, form=form, encounters=130, spawners=126):
        raise ValueError(f'Exact-form probe receipt changed: {key}')
    return fixture, report


def mount(key, data):
    fixture, report = check(key)
    from AS_run_w18_mega import apply_pins, w18
    from za_w16_layer import mount as mount_behavior

    apply_pins()
    w18.pinned_manifest('w12-sv-pokemon')
    models = w18.species.mount(data)
    delibird = w18.mount_delibird_parts(data) if key == '225-1' else 0
    textures = w18.W12_mount.mount(data, (w18.TEXTURE_MOD,))
    behavior = mount_behavior('full', data)
    target = data / 'mods' / fixture.name
    target.mkdir(parents=True, exist_ok=False)
    for relative in ('mod.json', ENCOUNTER, SPAWNER):
        output = target / relative
        output.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(fixture / relative, output)
    return {'exact_spawn': report, 'w12': models, 'delibird_parts': delibird,
            'textures': textures, 'w16': behavior}


if __name__ == '__main__':
    plan_path = Path(sys.argv[1])
    plan = json.loads(plan_path.read_bytes())
    key = plan['nc_spawn_ingredient']
    if plan['w16_behavior_ingredient'] != 'full' or plan['overworld_encounter']['species_form'] != key:
        raise ValueError('Expected full W16 and matching exact-form encounter')
    _, receipt = check(key)
    if sys.argv[2:] == ['--check']:
        print(json.dumps(receipt))
    elif not sys.argv[2:]:
        sys.modules['NC_w16_run'] = sys.modules[__name__]
        qa.LAYERS['nc_spawn_ingredient'] = 'NC_w16_run'
        raise SystemExit(qa.main(plan_path))
    else:
        raise ValueError('Expected a plan path with optional --check')
