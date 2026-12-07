"""HA: the forms GO found with no model and in no queued W12 build, plus the 9 missing form icons.

CS (-03) lists only forms that an SV/Compass encounter, trainer or raid table references, so these never
entered it. This reuses CS's model, icon and table code on a separate list and seals `w12-sv-pokemon-03-c`
on top of -03-b. Nothing of CS's or 03b's is edited. Notes: .pc-work/HA_dex_forms.md.

  plan              freeze the list in HA/dex-forms-01/census.json (static; never overwrites)
  models [--only a,b]  convert the model folders (W12 toolkit port + GE texture recovery); resumable
  icons9            the 9 icons GO found missing
  icons             icons9 plus the icons of the listed forms; resumable
  tables [--on 03]  lead slot: the five form tables on the sealed -03-b (or -03)
  seal   [--on 03]  lead slot: link the predecessor + HA files into -03-c; rerun on `repeat`
  check             FO_refcheck of the staged model and icon files
"""
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import sys
from time import monotonic

sys.path.insert(0, str(Path(__file__).resolve().parent))
import CS_census as CS  # noqa: E402
import W12_build_03 as B  # noqa: E402
from AR_apply_icons import paths as icon_paths  # noqa: E402
from sv_source import fixture_or_selected  # noqa: E402

PRIVATE = Path('D:/Games/Paldea/pc-agent-20261114/private')
HA = PRIVATE / 'HA/dex-forms-01'
LIST = HA / 'census.json'
WORK = HA / 'work'
AUDIT = PRIVATE / 'GO/audit-02.json'
NAME = 'w12-sv-pokemon-03-c'
DEST = CS.BASE.with_name(NAME)
PREDECESSORS = {'03-b': ('w12-sv-pokemon-03-b', 'build-03b-receipt.json'),
                '03': ('w12-sv-pokemon-03', 'build-03-receipt.json')}
# The project's own Mega Delibird (not an SV form): its authored portraits already exist in the live revision.
DELIBIRD = (PRIVATE / 'mega-delibird-integration-01/MegaDelibird_PrivateMod_Live_05/romfs/ik_pokemon/data/'
            'pm0225/pm0225_51_00/icon')

# CS's helpers read these module names at call time.
B.WORKER = Path(__file__).with_name('HA_worker.py')
B.WORK = WORK


def make_plan():
    if LIST.exists():
        raise SystemExit(f'{LIST} is frozen. Use a new dex-forms-NN folder for another list.')
    audit_raw = AUDIT.read_bytes()
    audit = json.loads(audit_raw)
    cs = json.loads(B.PLAN.read_bytes())
    source = fixture_or_selected()
    _, baseline_sha = B.checked_manifest()
    personal_raw = (CS.W12 / 'sv-root' / CS.PERSONAL).read_bytes()
    if sha256(personal_raw).hexdigest() != cs['sv_personal_sha256'] or cs['sv_identity'] != source.identity():
        raise ValueError('W12 sv-root differs from the CS census source')
    heights = CS.personal_heights(personal_raw)
    sv = CS.resource_keys((CS.W12 / 'sv-root' / CS.CATALOG['violet']).read_bytes())
    base = CS.resource_keys((CS.BASE / 'romfs' / CS.CATALOG['za']).read_bytes())
    files = {r['relative_file'] for r in B.checked_manifest()[0]['files']}
    remap = {int(k): v for k, v in cs['remap'].items()}
    to_sv = {v: k for k, v in remap.items()}

    def models(entries):
        return [{'stem': r['f1'].split('/')[1], 'gender': r['f0'].get('f2', 0), 'icon': r['f6'],
                 'baseline_model': 'romfs/ik_pokemon/data/' + r['f1'] in files,
                 'stock_za_model': (CS.ZA_ROOT / 'ik_pokemon/data' / r['f1']).is_file()} for r in entries]

    forms, aliases = {}, {}
    for slot, form in audit['no_catalogue_not_in_cs03']:
        dev = to_sv.get(slot, slot)
        key = f'{dev}-{form}'
        if key in cs['forms'] or (slot, form) in base:
            raise ValueError(f'{key} is already covered')
        entries = sv.get((dev, form))
        if entries and (dev, form) in heights:
            forms[key] = {'target': [slot, form], 'references': {}, 'height': heights[(dev, form)],
                          'resource_key': [dev, form], 'models': models(entries)}
        else:
            rows = base[(slot, 0)]
            aliases[key] = {'target': [slot, form], 'alias_form': 0, 'models': [r['f1'] for r in rows],
                            'reason': 'Violet has neither a personal row nor a resource row for this form'}
    # Icons GO found missing on forms that already have a catalogue row.
    extra = {}
    for (slot, form), _ in audit['missing_icons']:
        if slot == 225:
            continue
        for row in base[(slot, form)]:
            extra[row['f6']] = icon_paths(row['f1'], row['f6'])
    delibird = base[(225, 1)][0]
    listing = {'sv_identity': source.identity(), 'edition': source.edition, 'baseline_sha256': baseline_sha,
               'sv_personal_sha256': cs['sv_personal_sha256'], 'audit_sha256': sha256(audit_raw).hexdigest(),
               'unread_tables': [], 'remap': cs['remap'], 'forms': forms, 'aliases': aliases,
               'extra_icons': extra, 'delibird_icons': icon_paths(delibird['f1'], delibird['f6'])}
    HA.mkdir(parents=True, exist_ok=True)
    B.write_json(LIST, listing)


def read_list():
    listing = json.loads(LIST.read_bytes())
    if listing['sv_identity'] != fixture_or_selected().identity():
        raise ValueError('HA list was made for another SV copy')
    return listing


def build_models(listing, only):
    models, _ = B.jobs(listing)
    if only:
        if only - models.keys():
            raise ValueError(f'Not in the list: {sorted(only - models.keys())}')
        models = {k: v for k, v in models.items() if k in only}
    B.build_models(WORK, models)    # CS's conversion, including GE texture recovery


def icons9(listing):
    B.build_icons(WORK, listing['extra_icons'])
    target = WORK / 'icons/delibird-51'

    def copy(out):
        for rel in listing['delibird_icons']:
            variant = rel[-6]
            body = (DELIBIRD / f'pm0225_00_00_00_{variant}.bntx').read_bytes()
            dest = out / rel
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(body)

    B.stage(target, copy)


def predecessor(on):
    name, receipt_name = PREDECESSORS[on]
    root, receipt = CS.BASE.with_name(name), CS.W12 / receipt_name
    if not receipt.is_file():
        raise SystemExit(f'{name} is not sealed yet (no {receipt_name}).')
    record = json.loads(receipt.read_bytes())
    manifest = root / 'overlay-manifest.json'
    if record['manifest_sha256'] != B.sha(manifest):
        raise ValueError(f'{name} differs from its receipt')
    return root, json.loads(manifest.read_bytes()), record['manifest_sha256']


def tables(listing, on):
    root, _, digest = predecessor(on)
    plan = dict(listing, predecessor={'path': str(root), 'manifest_sha256': digest})
    path = WORK / f'tables-plan-{on}.json'
    WORK.mkdir(parents=True, exist_ok=True)
    B.write_json(path, plan)
    B.stage(WORK / f'tables-{on}', lambda out: B.run_worker('tables', out, path, timeout=900))


def staged_files(listing):
    """{relative file: source path} of every converted model and icon; all must be complete."""
    models, icons = B.jobs(listing)
    out = {}
    folders = []
    for stem in models:
        folder = WORK / 'models' / stem
        if not (folder / 'textures.done').is_file():
            raise ValueError(f'Model {stem} is not finished. Run models.')
        folders.append(folder)
    icons = {**icons, **listing['extra_icons']}
    folders += [WORK / 'icons' / Path(icon).stem for icon in icons] + [WORK / 'icons/delibird-51']
    for folder in folders:
        if not folder.is_dir():
            raise ValueError(f'Missing {folder.name}. Run icons.')
        for p in (folder / 'romfs').rglob('*'):
            if p.is_file():
                out[p.relative_to(folder).as_posix()] = p
    wanted = {rel for locations in icons.values() for rel in locations} | set(listing['delibird_icons'])
    if wanted - out.keys():
        raise ValueError(f'Missing icon files: {sorted(wanted - out.keys())[:4]}')
    return out


def seal(listing, on):
    if DEST.exists():
        raise SystemExit(f'{NAME} already exists. Sealed stages are never overwritten.')
    root, manifest, digest = predecessor(on)
    original = {r['relative_file']: r for r in manifest['files']}
    table_dir = WORK / f'tables-{on}'
    plan = json.loads((WORK / f'tables-plan-{on}.json').read_bytes())
    if plan['predecessor']['manifest_sha256'] != digest:
        raise ValueError('HA tables were made on another predecessor')
    tables_ = {rel: table_dir / rel for rel in B.TABLE_OUTPUTS}
    if any(not p.is_file() for p in tables_.values()):
        raise ValueError('Run the tables phase first')
    changed = {}
    for rel, src in staged_files(listing).items():
        if rel in original:
            if B.sha(src) != original[rel]['sha256']:
                raise ValueError(f'HA would overwrite a predecessor file: {rel}')
            continue
        changed[rel] = src
    changed.update(tables_)
    candidate = WORK / f'assembly-{on}'
    candidate.mkdir(exist_ok=True)
    deadline = monotonic() + 3150
    rows = []
    for rel in sorted(original.keys() | changed.keys()):
        if monotonic() >= deadline:
            print(json.dumps({'files_done': len(rows), 'repeat': True}))
            return
        src = changed.get(rel, root / rel)
        target = candidate / rel
        if target.exists():
            if not os.path.samefile(src, target):
                raise ValueError(f'Unexpected file in HA assembly: {rel}')
        else:
            target.parent.mkdir(parents=True, exist_ok=True)
            os.link(src, target)
        if rel in changed:
            rows.append({'relative_file': rel, 'size': src.stat().st_size, 'sha256': B.sha(src)})
        else:
            if src.stat().st_size != original[rel]['size']:
                raise ValueError(f'Predecessor changed: {rel}')
            rows.append(original[rel])
    B.write_json(candidate / 'overlay-manifest.json',
                 {'mod': NAME, 'sv_identity': listing['sv_identity'], 'files': rows})
    receipt = {'mod': NAME, 'sv_identity': listing['sv_identity'], 'baseline_sha256': digest,
               'list_sha256': B.sha(LIST), 'manifest_sha256': B.sha(candidate / 'overlay-manifest.json'),
               'files': len(rows), 'forms': listing['forms'], 'aliases': listing['aliases']}
    candidate.rename(DEST)
    B.write_json(CS.W12 / 'build-03c-receipt.json', receipt)
    print(json.dumps({'sealed': NAME, 'files': len(rows), 'manifest_sha256': receipt['manifest_sha256']}))


def check():
    from FO_refcheck import layers_from_roots

    roots = [p / 'romfs' for kind in ('models', 'icons') for p in sorted((WORK / kind).iterdir())
             if (p / 'romfs').is_dir()]
    files, _ = layers_from_roots(roots)
    bad = B.unresolved(files, B.logical(r['relative_file'] for r in B.checked_manifest()[0]['files']))
    print(json.dumps({'folders': len(roots), 'files': len(files), 'missing': bad[:10]}))
    if bad:
        raise SystemExit(1)


def main(argv):
    phase = argv[0]
    on = argv[argv.index('--on') + 1] if '--on' in argv else '03-b'
    only = set(argv[argv.index('--only') + 1].split(',')) if '--only' in argv else None
    if phase == 'plan':
        make_plan()
    listing = read_list()
    if phase == 'plan':
        models, icons = B.jobs(listing)
        print(json.dumps({'forms': len(listing['forms']), 'aliases': sorted(listing['aliases']),
                          'models': sorted(models), 'icons': len(icons), 'extra_icons': len(listing['extra_icons'])}))
    elif phase == 'models':
        build_models(listing, only)
    elif phase == 'icons9':
        icons9(listing)
    elif phase == 'icons':
        icons9(listing)
        B.build_icons(WORK, B.jobs(listing)[1])
    elif phase == 'tables':
        tables(listing, on)
    elif phase == 'seal':
        seal(listing, on)
    elif phase == 'check':
        check()
    else:
        raise ValueError(f'Unknown phase {phase}')


if __name__ == '__main__':
    main(sys.argv[1:])
