"""Mount the closed W12 encounter fixture after W12 species and W16 behavior."""

from hashlib import sha256
import json
from pathlib import Path
import sys

import run_unified_za_qa as qa
import za_w12_for_w17 as species
import za_w16_layer as behavior


SOURCE = species.SOURCE.parent / 'w12-spawn-probe'
FILES = {
    'mod.json': '9e41782a5d28495a0c7ee1b2ce84bc72861030270ca84f369b3c9070de2450c5',
    'romfs/world/ik_data/field/pokemon/encount_data/encount_data/encount_data_array.bin':
        '5ac5715227bc8e41bcdcf40ebca588293e95e4f3aebeb4862074cd6767aeee52',
}
REPORT_SHA = '8435b8dc9b76b85299040d55b374240c7da0863a34ae8e540c20cd4cbcda031d'


def pinned(path, digest):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != digest:
        raise ValueError(f'W12 probe changed: {path.name}')
    return raw


def fixture():
    report = json.loads(pinned(SOURCE / 'probe-report.json', REPORT_SHA))
    if len(report) != 18 or {row['to'] for row in report} != {832, 915, 926, 954}:
        raise ValueError('W12 probe species or row count changed')
    return {name: pinned(SOURCE / name, digest) for name, digest in FILES.items()}


def mount(value, data):
    if value != 'stock-fletchling-ports':
        raise ValueError('Expected the closed stock Fletchling replacement fixture')
    files = fixture()
    species_report = species.mount(data)
    behavior_report = behavior.mount('full', data)
    target = Path(data) / 'mods' / SOURCE.name
    target.mkdir(exist_ok=False)
    for name, body in files.items():
        output = target / name
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_bytes(body)
    return {'species': species_report['files'], 'behavior': behavior_report['files'], 'probe': len(files)}


if __name__ == '__main__':
    if sys.argv[1:] == ['--check']:
        print(json.dumps({'manifest_files': len(fixture()), 'encounter_rows': 18}))
    else:
        qa.LAYERS['w12_spawn_ingredient'] = '__main__'
        raise SystemExit(qa.main(sys.argv[1]))
