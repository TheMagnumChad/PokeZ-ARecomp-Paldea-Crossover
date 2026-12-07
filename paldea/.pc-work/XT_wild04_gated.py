"""XT round 30: the xt-wild-paldea-04 slot job with the no-version-spawns gate.
Runs XT_ao_rules.py rebuild (unchanged), then XT_version_check.py xt-wild-paldea-04: exit 1 (job FAILS) if any of the
14 Paldea exclusive lines has zero spawn points. The layer stays on disk for inspection but must not be mounted.
`slotspec` writes the twin spec D:/Games/Paldea/temp/xt/slot/XT_wild-04g-spec.json (swap for XT_wild-04-spec.json).
Usage: XT_wild04_gated.py run | slotspec
"""
import json, subprocess, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
PY = sys.executable


def run():
    subprocess.run([PY, '-B', 'XT_ao_rules.py', 'rebuild'], cwd=HERE, check=True)
    r = subprocess.run([PY, '-B', 'XT_version_check.py', 'xt-wild-paldea-04'], cwd=HERE)
    sys.exit(r.returncode)


def slotspec():
    src = Path('D:/Games/Paldea/temp/xt/slot/XT_wild-04-spec.json')
    p = src.with_name('XT_wild-04g-spec.json')
    assert not p.exists(), p
    s = json.loads(src.read_text())
    s.update(label='xt-wild-paldea-04g', command=[s['command'][0], '-B', 'XT_wild04_gated.py', 'run'],
             purpose=s['purpose'] + ' GATE (round 30): then XT_version_check.py xt-wild-paldea-04; the job fails if any '
                     'Scarlet/Violet exclusive line (14 Paldea lines) has zero spawn points (user rule: no version-specific spawns).')
    p.write_text(json.dumps(s, indent=1))
    print(p)


if __name__ == '__main__':
    {'run': run, 'slotspec': slotspec}[sys.argv[1]]()
