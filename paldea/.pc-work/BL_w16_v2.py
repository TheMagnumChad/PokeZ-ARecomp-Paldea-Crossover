"""Build Violet BA behavior edits with the W16 generator, in private D: staging."""
from collections import Counter
from hashlib import sha256
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch as set_temporarily

import W16_behavior as w

HERE = Path(__file__).resolve().parent
W12 = w.PRIVATE.parent / 'w12'
BASE = w.PRIVATE / 'overlay'
DEST = w.PRIVATE / 'overlay-v2'
BASE_SHA = '1b16441ed520c7fc457336c4def454979706360dc678b23413f4217f96078526'
W12_SHA = '90fd765b72f1f8592b75f01d5f7b385feb32339d9d4441b54286bcc6d9cbc6dd'


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def read(path, expected=None):
    raw = path.read_bytes()
    if expected and sha256(raw).hexdigest() != expected:
        raise ValueError(f'Input changed: {path}')
    return json.loads(raw)


def write(path, data):
    path.write_text(json.dumps(data, indent=1, ensure_ascii=False) + '\n', encoding='utf8')


def movement_checks(choices, audit, table):
    ports = read(W12 / 'port-report-01.json')
    remaps = read(W12 / 'species-remap-01.json')['mapping']
    forms = read(W12 / 'species-remap-forms-w12-forms-dry-02.json')['forms']
    if len(forms) != 15 or not all(r['ok'] and all(r['form_check'].values()) for r in forms.values()):
        raise ValueError('Incomplete W12 -02 form evidence')
    if digest(W12 / 'mods/w12-sv-pokemon/overlay-manifest.json') != W12_SHA:
        raise ValueError('W12 -02 base seal changed')
    catalogue = {h['folder']: h['species'] for h in read(W12 / 'port_hosts-03.json')['hosts']}
    _, anime = w.za_anime()
    def media(record):
        return sorted(k for k in ('ground', 'water', 'sky') if any((record or {}).get(k) or []))
    pending = audit['pending_movement']
    if choices.keys() & pending.keys() or len(pending) != 56:
        raise ValueError('BA movement review sets changed')
    accepted = {}
    checks = {}
    for key, proposed in (choices | pending).items():
        dev, form = key.split('-')
        host = None
        if key in forms:
            host = forms[key]['host']
        elif form == '0' and dev in ports and ports[dev]['ok']:
            h = ports[dev]['host']
            host = h['name']
            # pmNNNN is a model folder ID. Its digits can differ from the species ID.
            if catalogue[h['folder']] != w.DEV[host]:
                raise ValueError(f'{key}: contradictory host identity')
        elif form == '0' and dev in remaps and remaps[dev]['ok']:
            host = remaps[dev]['host']
        if table[key]['locomotion'] != audit['rows'][key]['old_class']:
            raise ValueError(f'{key}: BA movement baseline changed')
        required = media(w.LOCOMOTION_ANIME[proposed]) if proposed else []
        available = media(anime.get(f'{w.DEV[host]}-0')) if host else []
        if not required:
            result = 'no W16 pattern'
        elif not host:
            result = 'no exact W12 host'
        elif not set(required) <= set(available):
            result = 'host lacks medium'
        elif not table[key]['anime_source'].startswith('locomotion:'):
            result = 'stock anime precedence'
        else:
            result = 'accepted'
            accepted[key] = proposed
        if key in choices and result != 'accepted':
            raise ValueError(f'{key}: approved BA movement failed validation: {result}')
        checks[key] = dict(review='held' if key in pending else 'approved', proposed=proposed,
                           required=required, host=host, available=available, result=result)
    return accepted, checks


def main():
    patch = read(HERE / 'BA_behaviour_overrides.json', 'f4e6b4a5f0cc61193b4be51dab2ea78d187347900d305457124d19cb77b2eaa7')
    audit = read(w.PRIVATE / 'BA_review.json', 'ae7f77938bfff17780f629b6bbae08473155a2c8ec44dd1835cca80b7c668dd1')
    original = read(BASE / 'overlay-manifest.json', BASE_SHA)
    baseline = read(w.PRIVATE / 'behavior/W16-behavior-table-01.json')['table']
    schema, za, table, stats = w.build()
    if json.loads(json.dumps(table)) != baseline:
        raise ValueError('W16 generator differs from the reviewed baseline')
    moves, checks = movement_checks(patch['locomotion_overrides'], audit, table)
    donors = patch['wild_single_donors']
    stock = set(w.Walk(w.ZA_CATALOGUE.read_bytes()).root()['f0'])
    edits = {}
    expected = set()

    # W16 already records the exact inheritance edge. Replay only the selected fields
    # down that edge, retaining each child's own stock anime precedence.
    for key, entry in table.items():
        src = key
        while parent := table[src].get('custom_of') or table[src].get('remap_of'):
            src = parent
        if src not in donors and src not in moves:
            continue
        stem = f"{entry['dev']:04d}_{entry['form']:02d}_00"
        change = {}
        if src in donors:
            donor = donors[src]
            if (key in za or stem in stock or entry.get('hand') or
                    baseline[src]['analog'] != audit['rows'][src]['old_donor']):
                raise ValueError(f'{key}: protected behavior or stale BA donor')
            selected = za[donor]
            if entry['record'] == selected['record']:
                raise ValueError(f'{key}: expected a different record')
            entry.update(analog=donor, record=selected['record'], temperament=selected['temperament'],
                         rule='BA_violet')
            entry.pop('confidence', None)
            entry.pop('nearest', None)
            change['donor'] = [baseline[key]['analog'], donor]
            expected.add(w.LOGICAL_DIR + stem + '.bin')
        if src in moves:
            motion = moves[src]
            change['locomotion'] = [entry['locomotion'], motion]
            entry['locomotion'] = motion
            if entry['anime_source'].startswith('locomotion:'):
                entry.update(anime=w.LOCOMOTION_ANIME[motion], anime_source='locomotion:' + motion)
                if entry['anime'] != baseline[key]['anime']:
                    expected.add(w.LOGICAL_ANIME_DIR + stem + '.bin')
        edits[key] = dict(source_key=src, **change)
    if (donors.keys() | moves.keys()) - edits.keys():
        raise ValueError('Unapplied BA keys')

    with TemporaryDirectory(dir=w.PRIVATE, prefix='BL_stage_') as tmp:
        candidate = Path(tmp) / 'overlay-v2'
        # stage() removes an existing destination. Give it only a fresh private directory.
        with set_temporarily.object(w, 'OVERLAY', candidate):
            manifest = w.stage(schema, za, table)
        before = {r['logical_path']: r for r in original['files']}
        after = {r['logical_path']: r for r in manifest['files']}
        if before.keys() != after.keys():
            raise ValueError('Overlay file set changed')
        changed = {}
        for logical, row in after.items():
            old = before[logical]
            left = (BASE / old['relative_file']).read_bytes()
            right = (candidate / row['relative_file']).read_bytes()
            if any(sha256(b).hexdigest() != r['sha256'] or len(b) != r['size']
                   for b, r in ((left, old), (right, row))):
                raise ValueError(f'Manifest mismatch: {logical}')
            if left != right:
                changed[logical] = [old['sha256'], row['sha256']]
        if changed.keys() != expected:
            raise ValueError(f'Unexpected diff: {sorted(changed.keys() ^ expected)}')
        summary = dict(files=len(after), changed=len(changed), identical=len(after)-len(changed),
                       behavior=sum(k.startswith(w.LOGICAL_DIR) for k in changed),
                       movement=sum(k.startswith(w.LOGICAL_ANIME_DIR) for k in changed),
                       held_review=dict(Counter(r['result'] for r in checks.values() if r['review'] == 'held')))
        write(candidate / 'W16-behavior-table.json', {'baseline_stats': stats, 'v2_summary': summary, 'table': table})
        write(candidate / 'BL_diff.json', dict(baseline_manifest=BASE_SHA, v2_manifest=digest(candidate / 'overlay-manifest.json'),
              w12_base_manifest=W12_SHA, w12_forms_evidence='species-remap-forms-w12-forms-dry-02.json',
              summary=summary, movement_checks=checks, edits=edits, changed_files=changed))
        if DEST.exists():
            def tree(root):
                return {p.relative_to(root): digest(p) for p in root.rglob('*') if p.is_file()}
            if tree(candidate) != tree(DEST):
                raise ValueError(f'Different output already exists at {DEST}')
        else:
            os.rename(candidate, DEST)
    print(json.dumps(summary))
    print('Manifest SHA-256', digest(DEST / 'overlay-manifest.json'))


if __name__ == '__main__':
    main()
