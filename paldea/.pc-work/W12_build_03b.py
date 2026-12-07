"""W12 -03b: the W22 form rows and the -02 personal fixes, sealed as a separate mod after CS seals -03.

CS's -03 specs, scripts and outputs are not edited. This builds `w12-sv-pokemon-03-b` from the sealed
`w12-sv-pokemon-03` (hard links for every unchanged file, plus five replacement tables written in a private
directory) and its own Wild Zone probes. Notes: .pc-work/W12_03b_forms.md.

  plan [--dry]  pure Python, no toolkit or flatc. Prints the plan. --dry reads W12 -02 plus CS's census in
                place of the sealed -03 (static preview before CS seals).
  tables        lead slot: writes the plan, then the five tables (Blender Python worker, toolkit flatc) and
                three a0102 probes. Each finished directory is a resume checkpoint.
  seal          lead slot: verifies -03, links the assembly and publishes build-03b-receipt.json. Rerun to
                resume (`repeat`).
"""
from hashlib import sha256
import json
import os
from pathlib import Path
import struct
import subprocess
import sys
from time import monotonic

from CS_census import CATALOG, PERSONAL, W12
from W12_build_03 import DEST as DEST_03, NAME as NAME_03, PLAN as CS_PLAN, RECEIPT as RECEIPT_03
from W12_build_03 import TABLE_OUTPUTS, sha, stage, write_json
from W12_env import PYTHON
from W16_flatwalk import Walk
import W12_schemas as S
from sv_source import fixture_or_selected


NAME = 'w12-sv-pokemon-03-b'
DEST = DEST_03.with_name(NAME)
RECEIPT = W12 / 'build-03b-receipt.json'
WORK = W12 / 'work-03b'
HERE = Path(__file__).resolve().parent
W22_FORMS = HERE / 'W22_forms.json'
WORKER = HERE / 'W12_forms_03b_worker.py'
CS_WORKER = HERE / 'W12_forms_03_worker.py'
PROBES = ((934, 1), (980, 0), (987, 0))
PLACEHOLDER = (25, 0)          # Z-A's unused species rows are Pikachu clones (stats, abilities, types)


def personal_rows(body):
    """(slot, form) -> species struct, presence, types (f3, f4), abilities (f5-f7), stats (f20). `shift` 0 = Z-A."""
    return _rows(body, 0)


def sv_personal_rows(body):
    return _rows(body, 2)       # Violet keeps the same fields two slots later (W12_svpersonal)


def _rows(body, shift):
    w = Walk(body)
    out = {}
    for r in S.rows_of(w):
        _, offs = w.vtable(r)

        def field(slot, fmt):
            o = offs[slot] if slot < len(offs) else 0
            return struct.unpack_from(fmt, w.d, r + o) if o else None

        species = struct.unpack_from('<4H', w.d, r + offs[0])
        out[tuple(species[:2])] = {
            'national': species[2], 'present': bool((field(1, '<B') or (0,))[0]),
            'types': [(field(s + shift, '<B') or (None,))[0] for s in (3, 4)],
            'abilities': [(field(s + shift, '<H') or (0,))[0] for s in (5, 6, 7)],
            'stats': list(field(20 + shift, '<6B') or ())}
    return out


def catalog_rows(body):
    out = {}
    for row in Walk(body).root()['f1']:
        key = row.get('f0', {})
        if key.get('f0') and row.get('f1'):
            out.setdefault((key['f0'], key.get('f1', 0)), []).append(
                {'gender': key.get('f2', 0), 'model': row['f1'], 'icon': row.get('f6')})
    return out


def baseline(dry):
    """The sealed -03 (or, with dry, -02 + CS census) as (root, manifest rows, identity record, CS form keys)."""
    source = fixture_or_selected()
    if dry:
        from W17_w12_02 import SOURCE as BASE_02, checked_manifest
        manifest, digest = checked_manifest()
        census = json.loads(CS_PLAN.read_bytes())
        return BASE_02, manifest, {'mod': 'w12-sv-pokemon-02 (dry)', 'manifest_sha256': digest}, census['forms']
    if not RECEIPT_03.is_file():
        raise SystemExit('W12 -03 is not sealed yet (no build-03-receipt.json). Run the CS specs through seal first.')
    receipt = json.loads(RECEIPT_03.read_bytes())
    manifest_path = DEST_03 / 'overlay-manifest.json'
    if (receipt['mod'] != NAME_03 or receipt['sv_identity'] != source.identity()
            or receipt['manifest_sha256'] != sha(manifest_path)):
        raise ValueError('Expected the sealed W12 -03 for the selected SV copy. Run the CS seal first.')
    if not (DEST_03 / 'romfs' / CATALOG['za']).is_file() or not (DEST_03 / 'romfs' / PERSONAL).is_file():
        raise ValueError('Sealed W12 -03 lacks its personal or catalog table')
    return (DEST_03, json.loads(manifest_path.read_bytes()),
            {'mod': NAME_03, 'path': str(DEST_03), 'manifest_sha256': receipt['manifest_sha256'],
             'receipt_sha256': sha(RECEIPT_03)},
            receipt['forms'])


def model_file(root, model):
    from W12_materialize import ZA_ROOT
    return (root / 'romfs/ik_pokemon/data' / model).is_file() or (ZA_ROOT / 'ik_pokemon/data' / model).is_file()


def make_plan(dry=False):
    root, manifest, base_id, cs_forms = baseline(dry)
    source = fixture_or_selected()
    sv_personal_raw = (W12 / 'sv-root' / PERSONAL).read_bytes()
    za = personal_rows((root / 'romfs' / PERSONAL).read_bytes())
    sv = sv_personal_rows(sv_personal_raw)
    cat = catalog_rows((root / 'romfs' / CATALOG['za']).read_bytes())
    sv_cat = catalog_rows((W12 / 'sv-root' / CATALOG['violet']).read_bytes())
    remap = {int(k): v for k, v in json.loads((W12 / 'species-remap-01.json').read_bytes())['map'].items()}
    to_sv = {v: k for k, v in remap.items()}

    # 1. Rows W12 switched on (absent in stock Z-A) that kept the stock placeholder data instead of SV's:
    #    Pikachu clones, and older stand-ins such as Hisuian Zoroark on regular Zoroark stats. Rows stock Z-A
    #    itself uses keep Z-A's balance (Meditite, Medicham).
    from W12_materialize import ZA_ROOT
    stock = personal_rows((ZA_ROOT / PERSONAL).read_bytes())
    battle = ('types', 'abilities', 'stats')
    dummy = [za[PLACEHOLDER][k] for k in battle]
    regenerate = []
    for (slot, form), row in sorted(za.items()):
        if not row['present'] or stock.get((slot, form), {}).get('present'):
            continue
        key = (to_sv.get(slot, slot), form)
        real = sv.get(key)
        have = [row[k] for k in battle]
        if have == dummy and (not real or not real['present'] or real['stats'] == row['stats']):
            raise ValueError(f'Placeholder row {slot}-{form} has no distinct SV personal row {key}')
        if not real or not real['present'] or have == [real[k] for k in battle]:
            continue
        regenerate.append({'target': [slot, form], 'sv': list(key),
                           'reason': 'Pikachu placeholder' if have == dummy else 'stale stock row',
                           'have': dict(zip(battle, have)), 'want': {k: real[k] for k in battle}})

    # 2. W22 forms the CS census cannot see (battle-only form changes) and the baseline still lacks.
    add, covered = [], []
    for item in json.loads(W22_FORMS.read_bytes())['rows']:
        slot, form = item['za'], item['form']
        sv_key = tuple(int(x) for x in item['sv'].split('-'))
        rows = cat.get((slot, form), [])
        if rows and all(model_file(root, r['model']) for r in rows):
            covered.append({'target': [slot, form], 'models': [r['model'] for r in rows],
                            'by': 'CS -03' if f'{slot}-{form}' in cs_forms else 'W12 -02'})
            continue
        if f'{slot}-{form}' in cs_forms:
            # dry preview: the CS models/tables phases add this one.
            covered.append({'target': [slot, form], 'models': [m['stem'] for m in cs_forms[f'{slot}-{form}']['models']],
                            'by': 'CS -03 (pending seal)'})
            continue
        if sv_cat.get(sv_key):
            raise ValueError(f'{slot}-{form}: SV has its own model; it belongs in a model conversion, not an alias')
        if not sv.get(sv_key, {}).get('present'):
            raise ValueError(f'{slot}-{form}: no SV personal row {sv_key}')
        if za.get((slot, form), {}).get('present'):
            raise ValueError(f'{slot}-{form}: personal row exists without a catalog row')
        stem = item['stem']
        alias = [(f, r) for (s, f), rs in cat.items() if s == slot for r in rs if r['model'].split('/')[1] == stem]
        if len(alias) != 1 or not model_file(root, alias[0][1]['model']):
            raise ValueError(f'{slot}-{form}: no unique baseline catalog row on {stem}')
        alias_form, alias_row = alias[0]
        add.append({'target': [slot, form], 'sv': list(sv_key), 'alias_form': alias_form,
                    'model': alias_row['model'], 'icon': alias_row['icon'],
                    'national': za[(slot, 0)]['national'],
                    'want': {k: sv[sv_key][k] for k in ('types', 'abilities', 'stats')}})

    # 3. CS form rows whose national number (species struct word 2) differs from their base form.
    national = []
    for key, entry in sorted(cs_forms.items()):
        slot, form = entry['target']
        want = za[(slot, 0)]['national']
        have = za.get((slot, form), {}).get('national', slot) if not dry else slot   # CS writes f2=slot
        if have != want:
            national.append({'target': [slot, form], 'have': have, 'want': want})
    for item in regenerate:
        slot, form = item['target']
        if form and za[(slot, 0)]['national'] != sv[tuple(item['sv'])]['national']:
            raise ValueError(f'{slot}-{form}: national number differs from its base')

    if not regenerate and not add and not national:
        raise ValueError('Nothing for -03b to do')
    return {'mod': NAME, 'baseline': base_id, 'sv_identity': source.identity(), 'dry': dry,
            'sv_personal_sha256': sha256(sv_personal_raw).hexdigest(),
            'w22_forms_sha256': sha(W22_FORMS), 'remap': {str(k): v for k, v in sorted(remap.items())},
            'regenerate': regenerate, 'add': add, 'national': national, 'covered': covered,
            'probes': [list(p) for p in PROBES]}


def run(worker, command, dest, *args, timeout):
    env = dict(os.environ, TMP=str(WORK), TEMP=str(WORK), PYTHONDONTWRITEBYTECODE='1')
    with (WORK / f'{command}.log').open('ab') as stream:
        subprocess.run([str(PYTHON), '-B', str(worker), command, str(dest), *map(str, args)],
                       check=True, env=env, stdin=subprocess.DEVNULL, stdout=stream, stderr=subprocess.STDOUT,
                       creationflags=subprocess.CREATE_NO_WINDOW, timeout=timeout)


def frozen_plan():
    plan = make_plan()
    raw = json.dumps(plan, indent=1, sort_keys=True).encode()
    digest = sha256(raw).hexdigest()
    work = WORK / digest[:24]
    work.mkdir(parents=True, exist_ok=True)
    path = work / 'plan.json'
    if not path.is_file():
        path.write_bytes(raw)
    elif path.read_bytes() != raw:
        raise ValueError('Frozen -03b plan differs from its digest directory')
    return plan, digest, work, path


def tables(work, path, plan):
    stage(work / 'tables', lambda out: run(WORKER, 'tables', out, path, timeout=900))
    for dev, form in plan['probes']:
        stage(work / 'checks' / f'w12b-wz-{dev:04d}-{form}',
              lambda out: run(CS_WORKER, 'probe', out, dev, form, timeout=90))
    report = json.loads((work / 'tables' / 'tables-report.json').read_bytes())
    print(json.dumps({'tables': 'done', 'regenerated': len(plan['regenerate']), 'added': len(plan['add']),
                      'national': len(plan['national']), 'probes': len(plan['probes']),
                      'unchanged_rows_checked': report['unchanged_rows']}))


def seal(work, plan, digest):
    if {p.relative_to(work / 'tables').as_posix() for p in (work / 'tables/romfs').rglob('*') if p.is_file()} \
            != TABLE_OUTPUTS:
        raise ValueError('Missing or unexpected -03b tables. Run the tables phase.')
    changed = {rel: work / 'tables' / rel for rel in TABLE_OUTPUTS}
    probe_reports = {}
    for dev, form in plan['probes']:
        target = work / 'checks' / f'w12b-wz-{dev:04d}-{form}'
        probe_reports[f'{dev}-{form}'] = {p.relative_to(target).as_posix(): sha(p) for p in target.rglob('*')
                                          if p.is_file()}
        if 'probe-report.json' not in probe_reports[f'{dev}-{form}']:
            raise ValueError(f'Missing probe {dev}-{form}. Run the tables phase.')
    manifest_03 = json.loads((DEST_03 / 'overlay-manifest.json').read_bytes())
    original = {r['relative_file']: r for r in manifest_03['files']}
    if not TABLE_OUTPUTS <= original.keys():
        raise ValueError('Sealed -03 lacks one of the five form tables')
    candidate = work / 'assembly'
    candidate.mkdir(exist_ok=True)
    if candidate.resolve() != candidate or candidate.is_junction():
        raise ValueError('Invalid -03b assembly directory')
    deadline = monotonic() + 3150
    rows = []
    for rel in sorted(original):
        if monotonic() >= deadline:
            print(json.dumps({'files_done': len(rows), 'files_total': len(original), 'repeat': True}))
            return
        src = changed.get(rel, DEST_03 / rel)
        target = candidate / rel
        size = src.stat().st_size
        if rel not in changed and size != original[rel]['size']:
            raise ValueError(f'W12 -03 changed size: {rel}')      # -03's seal hashed every file; size-check here
        if target.exists() and not os.path.samefile(src, target):
            raise ValueError(f'Unexpected file in -03b assembly: {rel}')
        if not target.exists():
            target.parent.mkdir(parents=True, exist_ok=True)
            os.link(src, target)
        rows.append({'relative_file': rel, 'size': size,
                     'sha256': sha(src) if rel in changed else original[rel]['sha256']})
    existing = {p.relative_to(candidate).as_posix() for p in candidate.rglob('*') if p.is_file()}
    if existing - original.keys() - {'overlay-manifest.json'}:
        raise ValueError('Unexpected files in -03b assembly')
    manifest = candidate / 'overlay-manifest.json'
    write_json(manifest, {'mod': NAME, 'sv_identity': plan['sv_identity'], 'baseline': NAME_03,
                          'baseline_manifest_sha256': plan['baseline']['manifest_sha256'], 'files': rows})
    receipt = {'mod': NAME, 'sv_identity': plan['sv_identity'], 'baseline': plan['baseline'], 'plan_sha256': digest,
               'manifest_sha256': sha(manifest), 'files': len(rows),
               'tables': {rel: sha(p) for rel, p in changed.items()},
               'regenerate': plan['regenerate'], 'add': plan['add'], 'national': plan['national'],
               'probes': probe_reports}
    write_json(work / 'build-receipt.json', receipt)
    candidate.rename(DEST)
    write_json(RECEIPT, receipt)
    print(json.dumps({'sealed': NAME, 'manifest_sha256': receipt['manifest_sha256'], 'files': len(rows)}))


def main(args):
    phase = args[0] if args else ''
    if phase == 'plan':
        print(json.dumps(make_plan(dry='--dry' in args), indent=1))
        return
    if phase not in ('tables', 'seal'):
        raise SystemExit(__doc__)
    plan, digest, work, path = frozen_plan()
    if DEST.exists():
        receipt = json.loads((RECEIPT if RECEIPT.is_file() else work / 'build-receipt.json').read_bytes())
        if sha(DEST / 'overlay-manifest.json') != receipt['manifest_sha256'] or receipt['plan_sha256'] != digest:
            raise ValueError('Existing -03b is sealed for another build')
        if not RECEIPT.is_file():
            write_json(RECEIPT, receipt)
        print(json.dumps({'sealed': NAME, 'manifest_sha256': receipt['manifest_sha256']}))
        return
    if phase == 'tables':
        tables(work, path, plan)
    else:
        seal(work, plan, digest)


if __name__ == '__main__':
    from world_source_args import world_args
    main(world_args())
