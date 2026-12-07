"""Lead-only Wild Zone 1 check of three exact forms from the sealed W12 -03."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

from CS_census import CATALOG, PERSONAL
from W12_build_03 import DEST, NAME, PROBES, RECEIPT, WORK, sha
from W17_w12_02 import MOUNT_AS, checked_manifest
from W5D_build_spawns import W16_V3, W16_V3_MANIFEST_SHA
from sv_source import fixture_or_selected


HERE = Path(__file__).resolve().parent
CASES = {f'{dev}-{form}': f'cs-wz-{dev:04d}-{form}' for dev, form in PROBES}
LAYER = 'cs_w12_form_ingredient'


def fixture(case):
    receipt = json.loads(RECEIPT.read_bytes())
    source = fixture_or_selected()
    _, base_sha = checked_manifest()
    manifest_path = DEST / 'overlay-manifest.json'
    if (receipt['mod'] != NAME or receipt['sv_identity'] != source.identity()
            or receipt['baseline_sha256'] != base_sha or receipt['manifest_sha256'] != sha(manifest_path)):
        raise ValueError('Expected a sealed W12 -03 for the selected SV copy')
    manifest = json.loads(manifest_path.read_bytes())
    probe = WORK / receipt['census_sha256'] / 'checks' / CASES[case]
    for rel, digest in receipt['probes'][case].items():
        if sha(probe / rel) != digest:
            raise ValueError(f'CS probe file changed: {rel}')
    report = json.loads((probe / 'probe-report.json').read_bytes())
    if (report['dev'], report['form']) != tuple(receipt['forms'][case]['target']) or not (
            report['encounters'] and report['spawners']):
        raise ValueError(f'Invalid exact-form check for {case}')
    if sha(W16_V3 / 'overlay-manifest.json') != W16_V3_MANIFEST_SHA:
        raise ValueError('W16 v3 behavior seal changed')
    return receipt, manifest, probe, report


def mount(case, data):
    receipt, manifest, probe, report = fixture(case)
    data = Path(data)
    mods = data / 'mods'
    if mods.is_dir() and any(p.name.startswith('w12-sv-pokemon') for p in mods.iterdir()):
        raise ValueError('Expected a clean QA directory before mounting W12')
    files = {r['relative_file']: r for r in manifest['files']}
    model_paths = {f'romfs/ik_pokemon/data/{m["stem"][:6]}/{m["stem"]}/{m["stem"]}.trmdl'
                   for m in receipt['forms'][case]['models']}
    for rel in model_paths | {'romfs/' + PERSONAL, 'romfs/' + CATALOG['za']}:
        if sha(DEST / rel) != files[rel]['sha256']:
            raise ValueError(f'W12 -03 form payload changed: {rel}')
    target = mods / MOUNT_AS
    for rel, row in files.items():
        src = DEST / rel
        if src.stat().st_size != row['size']:
            raise ValueError(f'W12 -03 file changed size: {rel}')
        dst = target / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        if rel == 'romfs/' + PERSONAL:
            shutil.copyfile(src, dst)
        else:
            os.link(src, dst)
    for rel in receipt['probes'][case]:
        if rel == 'probe-report.json':
            continue
        dst = mods / CASES[case] / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(probe / rel, dst)
    os.environ['W16_OVERLAY'] = str(W16_V3)
    from za_w16_layer import mount as mount_behavior
    behavior = mount_behavior('full', data)
    return {'mod': NAME, 'forms_manifest': receipt['manifest_sha256'], 'files': len(files),
            'species_slot': report['dev'], 'form': report['form'], 'encounters': report['encounters'],
            'spawners': report['spawners'], 'behavior_files': behavior['files']}


def check_controls(paths):
    from BF_spec_lint import check_qa

    controls = [json.loads(path.read_bytes()) for path in paths]
    if {c[LAYER] for c in controls} != CASES.keys() or len(controls) != len(CASES):
        raise ValueError('Expected exactly one fresh Wild Zone control per CS form')
    problems, warnings = [], []
    for control in controls:
        if control['label'] != CASES[control[LAYER]]:
            raise ValueError('Unexpected or stale Wild Zone control label')
        check_qa(control, 'run_w12_spawn_zone_qa.py', [], HERE, os.environ, problems, warnings)
    if problems:
        raise ValueError('; '.join(problems))


if __name__ == '__main__':
    args = sys.argv[1:]
    if args[0] == '--one':
        import run_unified_za_qa as qa

        qa.LAYERS[LAYER] = '__main__'
        raise SystemExit(qa.main(args[1]))
    check_only = args[0] == '--check'
    paths = [Path(p) for p in (args[1:] if check_only else args)]
    check_controls(paths)
    if not check_only:
        for case in CASES:
            fixture(case)
        failures = []
        for path in paths:
            result = subprocess.run([sys.executable, '-B', str(Path(__file__)), '--one', str(path)], check=False)
            if result.returncode:
                failures.append(path.name)
        if failures:
            raise SystemExit('Wild Zone checks failed: ' + ', '.join(failures))
    print(json.dumps({'controls': len(paths), 'native': not check_only}))
