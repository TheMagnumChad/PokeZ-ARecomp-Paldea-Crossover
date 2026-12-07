"""W12: test-only mod that makes stock Lumiose wild-zone encounters spawn ported SV species.

Live spawns only work in stock Z-A areas today, so the first in-game check of a ported species reuses
stock spawn points: every encounter row for a stock species (default Fletchling 661/0, 18 rows over 16
zones per Task D) is rewritten to one of the given ported species, round-robin, keeping its level range.
Every second rewritten row is a guaranteed Alpha (oyabunProbability 100, +10 levels, the stock fixed-alpha
values; stock wild rows mostly use 1% / +9). Nothing else changes, so removing the mod restores the stock encounters.
Mount it together with mods w12-sv-pokemon (models, species rows) and w16-overworld-behavior.
Output: D:/Games/Paldea/pc-agent-20261114/private/w12/mods/w12-spawn-probe. Run with W12_env.PYTHON.
Usage: W12_spawn_probe.py <dev|dev-form,...> [--from 661] | [--zone a0102 --mod w12-spawn-probe-zone]
  --zone rewrites EVERY encounter row whose id contains the text (all species of that area, in and out of
  the wild zone), so a spawn that still shows a stock species cannot have come from encount_data.
"""
import json
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import W12_env  # noqa: E402

zm, pm = W12_env.toolkit()

from sv_source import fixture_or_selected

BASE = Path(r'D:\Games\Paldea\pc-agent-20261114\private\w12')
SOURCE = fixture_or_selected()
PRIVATE = SOURCE.workspace(BASE)
ROOT = BASE / 'za-root'
W9_FILES = Path(r'D:\Games\Paldea\pc-agent-20261114\private\w9\za\files')
MOD_DIR = PRIVATE / 'mods' / 'w12-spawn-probe'
import W12_port as P  # noqa: E402
PORT_REPORT = P.REPORT


def main(argv):
    # tokens: dev, or dev-form for added forms (W18: 235-1 Decorator Smeargle, 143-1 Mosslax, 330-1 Mega Flygon)
    species = [tuple(int(y) for y in x.split('-')) if '-' in x else (int(x), 0) for x in argv[1].split(',')]
    source = int(argv[argv.index('--from') + 1]) if '--from' in argv else 661
    zone = argv[argv.index('--zone') + 1] if '--zone' in argv else None
    mod_dir = PRIVATE / 'mods' / argv[argv.index('--mod') + 1] if '--mod' in argv else MOD_DIR
    report = json.loads(PORT_REPORT.read_text(encoding='utf-8'))
    remap = json.loads((PRIVATE / 'species-remap-01.json').read_text(encoding='utf-8'))
    for e in remap['mapping'].values():      # species past #1010 live in their Z-A slots
        report[str(e['slot'])] = {'ok': e.get('ok'), 'name': e['name']}
    custom = PRIVATE / 'species-custom-01.json'          # W18 custom species slots and added forms
    if custom.exists():
        c = json.loads(custom.read_text(encoding='utf-8'))
        for slot, e in c['species'].items():
            report[slot] = {'ok': c['status'].get(e['key']), 'name': e['name']}
        for key, e in c['forms'].items():
            report[key] = {'ok': c['status'].get(e['key']), 'name': e['form_name']}
    tag = lambda s: '%d-%d' % s if s[1] else str(s[0])  # noqa: E731
    bad = [tag(s) for s in species if not report.get(tag(s), {}).get('ok')]
    if bad:
        raise SystemExit(f'not ported cleanly: {bad}')
    for ext in ('.bin', '.bfbs'):          # the encounter table and its schema, extracted earlier by W9
        rel = pm.ENCOUNT[:-4] + ext
        dst = ROOT / rel
        if not dst.exists():
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(W9_FILES / rel, dst)
    if mod_dir.exists():
        shutil.rmtree(mod_dir)
    mod = zm.Mod(str(mod_dir))
    mod.info.update(name=mod_dir.name, author='W12 (private test)', version='0.1',
                    description='Stock encounters of #%d replaced by ported SV species (test only)' % source)
    mod.save()
    d, sch = pm.load(str(ROOT), None, pm.ENCOUNT)
    changed = []
    for g in d['values']:
        for r in g.get('root', []):
            hit = (zone in (r.get('id') or '')) if zone else (r.get('devNo') == source and not r.get('formNo'))
            if hit:
                source_dev = r.get('devNo')
                new = species[len(changed) % len(species)]
                changed.append({'id': r.get('id'), 'from': source_dev, 'to': tag(new),
                                'levels': [r.get('minLevel'), r.get('maxLevel')]})
                r['devNo'] = new[0]
                r.pop('formNo', None)
                if new[1]:
                    r['formNo'] = new[1]
                if (len(changed) - 1) // len(species) % 2 == 1:   # every species gets alpha and normal rows
                    r['oyabunProbability'], r['oyabunAdditionalLevel'] = 100.0, 10
                    changed[-1]['alpha'] = True
    if not changed:
        raise SystemExit('no matching encounter rows')
    pm.save(mod, pm.ENCOUNT, d, sch)
    respawn = 0
    if zone:
        # Resident wild Pokemon are stored in the save and encount_data is only read when a spawner repops
        # (after the resident is defeated/caught and its 180-300 s cool time passes, or a day-change reload).
        # Shorten the area's spawner cool time to 20 s (as W9's wild-zone boss overlay does) so a test sees
        # fresh picks quickly.
        for ext in ('.bin', '.bfbs'):
            rel = pm.SPAWNER[:-4] + ext
            dst = ROOT / rel
            if not dst.exists():
                dst.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(W9_FILES / rel, dst)
        sd, ssch = pm.load(str(ROOT), None, pm.SPAWNER)
        for g in sd['values']:
            for r in g.get('root', []):
                if zone in (r.get('id') or '') and isinstance(r.get('coolTimeInfo'), dict):
                    r['coolTimeInfo']['time'] = 20.0
                    respawn += 1
        pm.save(mod, pm.SPAWNER, sd, ssch)
    (mod_dir / 'probe-report.json').write_text(json.dumps(changed, indent=1), encoding='utf-8')
    print(json.dumps({'rows_changed': len(changed), 'species': [tag(s) for s in species],
                      'names': [report[tag(s)]['name'] for s in species], 'spawner_cool_time_20s': respawn,
                      'mod': str(mod_dir)}))


if __name__ == '__main__':
    main(sys.argv)
