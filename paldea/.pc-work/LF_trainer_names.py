"""Apply trainer display names to a newly generated NPC overlay."""
from copy import deepcopy
from hashlib import sha256

from W17_msg import Msg, write_dat, write_tbl


def name_placements(assets, placements, names, *, unnamed=()):
    """Clone per NPC so shared visual assets and unrelated placements retain their names."""
    source = {row['assetId']: row for row in assets['root']}
    aliases = {}
    for group in placements['values']:
        for placement in group['root']:
            npc = placement['id']
            if npc not in names and npc not in unnamed:
                continue
            label = trainer_label(npc)
            original = placement['assetId']
            alias = f'{label}_{sha256(original.encode()).hexdigest()[:12]}'
            if alias not in aliases:
                if alias in source:
                    raise ValueError(f'Trainer asset alias collision for {npc}')
                row = deepcopy(source[original])
                row['assetId'] = alias
                for variant in row['npcInfoList']:
                    variant['name'] = '' if npc in unnamed else label
                aliases[alias] = row
            placement['assetId'] = alias
    missing = set(names) - {row['id'] for group in placements['values']
                            for row in group['root'] if row['assetId'] in aliases}
    if missing:
        raise ValueError(f'Missing trainer placements: {sorted(missing)}')
    assets['root'].extend(aliases.values())


def trainer_label(npc):
    return 'pld_tr_' + sha256(npc.encode()).hexdigest()[:20]


def extend_bank(dat, tbl, names):
    """Append localized personal names. TrainerData supplies the class to the intro."""
    bank = Msg(dat, tbl)
    labels = list(bank.labels)
    lines = list(bank.lines)
    used = set(labels)
    for npc, units in names.items():
        key = trainer_label(npc)
        if not units or key in used:
            raise ValueError(f'Invalid trainer name entry for {npc}')
        labels.append(key)
        used.add(key)
        lines.append((tuple(units) + (0,), 0))
    return write_dat(lines), write_tbl([*labels, bank.max_label])


def patch_overlay(files, localized_names, stock, lower=None, *, unnamed=()):
    """Return the replacement files for one generator's final in-memory overlay.

    `lower(path)` returns the bytes a lower layer already ships for the name banks (or None), so each layer extends the
    bank below it instead of restarting from stock."""
    from W6C_build import L, Schema, encode, _za

    if not localized_names:
        raise ValueError('No localized trainer names supplied')
    names = set(next(iter(localized_names.values())))
    if not (names or unnamed) or names.intersection(unnamed) or any(
            set(rows) != names for rows in localized_names.values()):
        raise ValueError('Trainer names must cover the same NPCs in every language')
    asset_path = L['asset'] + '.bin'
    place_path = L['placement'] + '.bin'
    asset_schema = Schema(_za(L['asset'] + '.bfbs'))
    place_schema = Schema(_za(L['placement'] + '.bfbs'))
    assets = asset_schema.decode(files[asset_path])
    placements = place_schema.decode(files[place_path])
    name_placements(assets, placements, names, unnamed=unnamed)
    patched = {asset_path: encode(asset_schema, assets), place_path: encode(place_schema, placements)}
    if asset_schema.decode(patched[asset_path]) != assets or place_schema.decode(patched[place_path]) != placements:
        raise ValueError('Trainer assets or placements failed binary readback')
    for lang, rows in localized_names.items():
        if not rows:
            continue
        stem = f'ik_message/dat/{lang}/common/trname'
        dat_path, tbl_path = stem + '.dat', stem + '.tbl'
        dat = files.get(dat_path) or (lower and lower(dat_path)) or stock(dat_path)
        tbl = files.get(tbl_path) or (lower and lower(tbl_path)) or stock(tbl_path)
        patched[dat_path], patched[tbl_path] = extend_bank(dat, tbl, rows)
    return patched


def imported_names(labels, source):
    """Resolve SV TrainerData name labels from the matching private source."""
    from W9_archive import Game
    from W17_dex import SV_LANG, ZA_LANGS

    result = {}
    with Game('sv', source=source) as game:
        for lang in ZA_LANGS:
            stem = f'message/dat/{SV_LANG[lang]}/common/trname'
            bank = Msg(game.read_required(stem + '.dat'), game.read_required(stem + '.tbl'))
            rows = {}
            for npc, label in labels.items():
                line = (bank.get(label) or bank.get(label.upper())) if label else None
                units = line[0] if line else ()
                if units[-1:] == (0,):
                    units = units[:-1]
                if not units:
                    raise ValueError(f'Missing SV name {lang}/{label} for {npc}')
                rows[npc] = units
            result[lang] = rows
    return result


def patch_imported(files, labels, source, lower=None):
    from W9_archive import Game

    skipped = sorted(npc for npc, label in labels.items() if not label)
    labels = {npc: label for npc, label in labels.items() if label}
    if not labels:
        return skipped
    names = imported_names(labels, source)
    with Game('za') as game:
        files.update(patch_overlay(files, names, game.read_required, lower))
    return skipped        # stub SV rows (no trNameLabel) keep their stock asset; nothing to name


def self_test():
    model = {'assetId': 'stock', 'npcInfoList': [{'name': None, 'objectTemplateId': 124}]}
    assets = {'root': [model]}
    rows = [{'id': npc, 'assetId': 'stock'} for npc in ('a', 'b', 'a', 'unrelated')]
    name_placements(assets, {'values': [{'root': rows}]}, {'a': 'A', 'b': 'B'})
    assert len(assets['root']) == 3 and model['npcInfoList'][0]['name'] is None
    assert rows[0]['assetId'] == rows[2]['assetId'] != rows[1]['assetId']
    assert rows[3]['assetId'] == 'stock'
    dat, tbl = extend_bank(write_dat([((88, 0), 0)]), write_tbl(['stock', 'msg_trname_max']), {'a': [65], 'b': [66]})
    bank = Msg(dat, tbl)
    assert bank.labels == ['stock', trainer_label('a'), trainer_label('b')]
    assert [line[0][0] for line in bank.lines] == [88, 65, 66]


if __name__ == '__main__':
    self_test()
    print('Trainer names self-test passed')
