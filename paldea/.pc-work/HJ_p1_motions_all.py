"""Static, resumable HJ picnic motion staging for the stock, W12 and W18 rosters."""
from collections import Counter, defaultdict
from hashlib import sha256
import json
import os
from pathlib import Path
import re

import CS_census as census
import HJ_p1_motions as p1
from violet_scene_dependencies import fnv
from W9_archive import Game

STAGE = p1.PRIVATE / 'HJ/motions-all-01'
LOG = p1.PRIVATE.parents[1] / 'temp/progress-LQ.txt'
REPORT = STAGE / 'reports'
DATA = Path('ik_pokemon/data')
BUILD03 = census.BASE.with_name('w12-sv-pokemon-03')
GUEST = p1.PRIVATE / 'w18-paradox-fakemon/guest/pokemon/data'
STEM = re.compile(r'pm\d{4}_\d{2}_\d{2}')


def read(path):
    return json.loads(path.read_bytes())


def save(path, value):
    pending = path.with_suffix('.tmp')
    pending.write_text(json.dumps(value, indent=2) + '\n', encoding='utf-8')
    pending.replace(path)


def model(root, stem):
    return root / stem[:6] / stem


def roster():
    entries = {}

    def add(stem, group, target=None, guest=None, source=None):
        if not STEM.fullmatch(stem):
            raise ValueError(stem)
        row = entries.setdefault(stem, dict(groups=[], target=None, guest=None, source=stem))
        if group not in row['groups']:
            row['groups'].append(group)
        if target and target.is_dir():
            row['target'] = str(target)
        if guest:
            row['guest'] = str(guest)
        if source:
            row['source'] = source

    def catalog(root, group):
        personal = census.personal_keys((root / census.PERSONAL).read_bytes())
        resources = census.resource_keys((root / census.CATALOG['za']).read_bytes())
        for key in sorted(personal & resources.keys()):
            for row in resources[key]:
                stem = Path(row['f1']).stem
                dest = model(root / DATA, stem)
                if group == 'stock' or (dest / (stem + '.trmdl')).is_file():
                    add(stem, group, dest)

    catalog(census.ZA_ROOT, 'stock')
    catalog(census.BASE / 'romfs', 'W12-02')
    if BUILD03.is_dir():
        catalog(BUILD03 / 'romfs', 'W12-03')
    else:
        for entry in read(census.WORK / 'census.json')['forms'].values():
            for item in entry['models']:
                add(item['stem'], 'W12-03 planned')

    custom = read(Path(__file__).resolve().parent.parent / 'W18-CUSTOM-POKEMON.json')
    for item in custom['species']:
        stem = item.get('stem') or f"pm{item['slot']:04d}_00_00"
        roots = (census.BASE.with_name('w12-sv-pokemon') / 'romfs' / DATA,
                 census.BASE / 'romfs' / DATA)
        target = next((model(root, stem) for root in roots
                       if (model(root, stem) / (stem + '.trmdl')).is_file()), None)
        add(stem, 'W18', target, model(GUEST, stem), item['base_stem'])

    return dict(sorted(entries.items()))


def loose(folder):
    found = {}
    if folder:
        for path in sorted(Path(folder).rglob('*')):
            name = p1.NAME.fullmatch(path.name.encode())
            if name and int(name[2]) % 10000 in p1.PICNIC_IDS:
                found[clip_key(name[2], name[3], name[4])] = path
    return found


def clip_key(number, name, extension):
    return int(number), name.decode().replace('_', ''), extension.decode()


def index(game):
    result = defaultdict(list)
    prefix = 'arc/pokemondata' if game == 'violet' else 'arc/ik_pokemondata'
    pattern = re.compile(re.escape(prefix) + r'pm\d{4}(pm\d{4}_\d{2}_\d{2})')
    for pack in p1.pack_names(game):
        match = pattern.match(pack)
        if match:
            result[match[1]].append(pack)
    return result


def archive_clips(game, packs, stem, root):
    found = {}
    for (number, name, extension, pack), path in p1.motions(game, packs, stem, root).items():
        if path and number % 10000 in p1.PICNIC_IDS:
            found[number, name.replace('_', ''), extension] = (pack, path)
    return found


def place(dest, body, original=None):
    dest.parent.mkdir(parents=True, exist_ok=True)
    digest = sha256(body).hexdigest()
    blob = STAGE / 'clips' / digest
    blob.parent.mkdir(exist_ok=True)
    if not blob.exists():
        if original:
            os.link(original, blob)
        else:
            pending = blob.with_suffix('.tmp')
            pending.write_bytes(body)
            pending.replace(blob)
    if not dest.exists():
        os.link(blob, dest)
    elif not os.path.samefile(blob, dest):
        raise ValueError(f'Conflicting staged clip at {dest}')
    return digest


def process(stem, row, sv, za, indexes):
    sv_packs, za_packs = indexes
    installed = loose(row['target'])
    native = archive_clips(za, za_packs[stem], stem, 'ik_pokemon/data') if 'stock' in row['groups'] else {}
    guest = loose(row['guest'])
    source = row['source']
    donor = archive_clips(sv, sv_packs[source], source, 'pokemon/data')
    # Custom guests are already renamed and preserve the matching donor skeleton.
    # A differently named archive donor cannot be used as a raw custom-model fallback.
    if source != stem:
        donor = {}
    shared_custom = 'stock' in row['groups'] and 'W18' in row['groups']
    available = set(installed) if shared_custom else set(installed) | set(native)
    copied = {}
    overlay = 'w18/romfs' if shared_custom else 'romfs'
    target = model(STAGE / overlay / DATA, stem) / 'anm'
    for key in sorted((guest.keys() | donor.keys()) - available):
        original = guest.get(key)
        if original:
            body, name = original.read_bytes(), original.name
        else:
            pack, path = donor[key]
            _, body = sv._member(pack, fnv(path))
            name = Path(path).name
        if body is None:
            continue
        copied[name] = place(target / name, body, original)
        available.add(key)
    za.archive.opened.clear()
    sv.archive.opened.clear()
    result = {**row, **coverage(available), 'staged': copied, 'overlay': overlay}
    if shared_custom:
        result['stock_only'] = coverage(native)
    return result


def coverage(clips):
    ids = {number % 10000 for number, _, ext in clips if ext == 'tranm'}
    return {'status': 'full' if ids == p1.PICNIC_IDS else 'partial' if ids else 'none',
            'ids': sorted(ids), 'missing': sorted(p1.PICNIC_IDS - ids)}


def main():
    REPORT.mkdir(parents=True, exist_ok=True)
    plan = roster()
    plan_file = REPORT / 'roster.json'
    if plan_file.exists() and read(plan_file) != plan:
        raise ValueError('Roster changed after staging began')
    save(plan_file, plan)
    indexes = index('violet'), index('za')
    items = list(plan.items())
    for start in range(0, len(items), 30):
        path = REPORT / f'chunk-{start // 30:03}.json'
        if path.exists():
            continue
        batch = items[start:start + 30]
        with Game('violet', output=STAGE / 'ext') as sv, Game('za', output=STAGE / 'ext') as za:
            result = {stem: process(stem, row, sv, za, indexes) for stem, row in batch}
        save(path, result)
        message = f'{path.name} {batch[0][0]}..{batch[-1][0]} {dict(Counter(r["status"] for r in result.values()))}'
        with LOG.open('a', encoding='utf-8') as log:
            print(message, file=log)
    rows = {}
    for path in sorted(REPORT.glob('chunk-*.json')):
        rows.update(read(path))
    if rows.keys() != plan.keys():
        raise ValueError('Incomplete batch')
    save(REPORT / 'motions.json', rows)
    print(len(rows), dict(Counter(r['status'] for r in rows.values())))


if __name__ == '__main__':
    main()


