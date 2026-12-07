"""TR-W12-2 (W12 thread, for the lead): mount W12 species + W16 behavior + the whole-area a0102 probe, then run.

Same pattern as run_w12_spawn_lead_qa.py, but the probe is `w12-spawn-probe-zone`: EVERY encounter row of area
a0102 (Wild Zone 1 and the rest of the area) rewritten to Lechonk 915 / Pawmi 954 / Flittle 926 / Ogerpon (slot 832,
the >1010 remap), half of them guaranteed Alphas, plus every a0102 spawner's coolTimeInfo.time = 20 s so a repop
after the save-resident spawn is caught comes quickly. The probe's overlay-manifest.json is pinned by SHA-256 and
every file is checked against it. Copies only into the fresh private QA data dir that run_unified_za_qa makes.
`--check` verifies the fixture without running anything.
"""

from hashlib import sha256
import json
from pathlib import Path
import sys

import run_unified_za_qa as qa
import za_w12_for_w17 as species
import za_w16_layer as behavior


SOURCE = species.SOURCE.parent / 'w12-spawn-probe-zone'
# Pinned after rebuild-03's `end` line (see CLAUDE-W16-HANDOFF.md); None means "not sealed yet" -> refuse.
MANIFEST_SHA = '475bdfbf0000e141d0a3701bb0727db52da06d925215d1c3627f68eab580a31b'
SPECIES = {'832', '915', '926', '954'}


def fixture():
    if MANIFEST_SHA is None:
        raise ValueError('w12-spawn-probe-zone manifest not pinned yet (wait for rebuild-03 end)')
    raw = (SOURCE / 'overlay-manifest.json').read_bytes()
    if sha256(raw).hexdigest() != MANIFEST_SHA:
        raise ValueError('w12-spawn-probe-zone manifest changed')
    files = {}
    for row in json.loads(raw)['files']:
        body = (SOURCE / row['relative_file']).read_bytes()
        if len(body) != row['size'] or sha256(body).hexdigest() != row['sha256']:
            raise ValueError('w12-spawn-probe-zone file changed: ' + row['relative_file'])
        files[row['relative_file']] = body
    report = json.loads(files['probe-report.json'])
    if {str(r['to']) for r in report} != SPECIES or not all('a0102' in r['id'] for r in report):
        raise ValueError('zone probe species or area changed')
    if not any(k.endswith('pokemon_spawner_data_array.bin') for k in files):
        raise ValueError('zone probe lacks the spawner cool-time file')
    return files, len(report)


def mount(value, data):
    if value != 'a0102-zone-ports':
        raise ValueError('Expected the closed a0102 whole-area replacement fixture')
    files, rows = fixture()
    species_report = species.mount(data)
    behavior_report = behavior.mount('full', data)
    target = Path(data) / 'mods' / SOURCE.name
    target.mkdir(exist_ok=False)
    for name, body in files.items():
        output = target / name
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_bytes(body)
    return {'species': species_report['files'], 'behavior': behavior_report['files'], 'probe': len(files),
            'encounter_rows': rows}


if __name__ == '__main__':
    if sys.argv[1:] == ['--check']:
        files, rows = fixture()
        print(json.dumps({'manifest_files': len(files), 'encounter_rows': rows}))
    else:
        qa.LAYERS['w12_spawn_zone_ingredient'] = '__main__'
        raise SystemExit(qa.main(sys.argv[1]))
