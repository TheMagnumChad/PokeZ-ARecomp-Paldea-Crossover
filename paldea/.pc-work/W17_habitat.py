"""Stage SV habitat labels for imported species using the native Z-A distribution table.

Edition-aware (W17_edition.py): the banks are bunpu_comment{,_dlc1,_dlc2}_B for Violet and _A for Scarlet, and
the edition must match the W17 overlay's comment_source. Violet writes habitat-01/ (as before), Scarlet
habitat-01-scarlet/ against overlay-scarlet/.
usage: W17_habitat.py [--scarlet | --violet | --edition <e> | --config <cfg> --launcher-root <dir>]
"""

from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import struct
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import W17_edition  # noqa: E402

# Resolve before importing W17_dex so its OVERLAY / PLAN follow the same edition.
EDITION = W17_edition.resolve(sys.argv[1:]) if __name__ == '__main__' else W17_edition.from_env()
from W17_dex import EDITION as DEX_EDITION, MOD, MOD_ROOT, OVERLAY, SV_FILES, SV_LANG, SV_SOURCE, W17, ZA_FILES, ZA_LANGS, msg  # noqa: E402
from W17_flat import root  # noqa: E402
from W17_mount import verify  # noqa: E402
from W17_msg import Msg, write_dat, write_tbl  # noqa: E402

OUT = W17 / ('habitat-01' + W17_edition.suffix(EDITION))
TABLE = 'world/exl/pokedex_sp_distribution_data/pokedex_sp_distribution_data/pokedex_sp_distribution_data.bin'
BANKS = {region: f'{bank}_{W17_edition.letter(EDITION)}' for region, bank in
         (('paldea', 'bunpu_comment'), ('kitakami', 'bunpu_comment_dlc1'), ('blueberry', 'bunpu_comment_dlc2'))}
STOCK_TABLE_SHA256 = '8d973821b79547f7976456fbb8328eb0d59f5a0c0717fe813fe593bf9451e2fa'


def digest(body):
    return sha256(body).hexdigest()


def table_key(row):
    return row.scalar(1, 'i'), row.scalar(2, 'i')


def hint(line):
    return bool(line and any(line[0]) and 0x10 not in line[0])


def extend_distribution(stock, rows, selected):
    # The new vector points into the original buffer for stock rows. Keep their vtables,
    # strings and relative offsets intact, including fields unused by the hint getter.
    out = bytearray(struct.pack('<IHHHHIII', 12, 6, 8, 4, 0, 8, 4, len(rows) + len(selected)))
    vector_entries = len(out)
    out += bytes(4 * (len(rows) + len(selected)))
    stock_base = len(out)
    out += stock
    while len(out) % 4:
        out.append(0)
    for i, row in enumerate(rows):
        entry = vector_entries + i * 4
        struct.pack_into('<I', out, entry, stock_base + row.pos - entry)

    # ID, species, form, show unique-text pane, weather, no-find, message label.
    vtable = len(out)
    out += struct.pack('<10H', 18, 24, 8, 12, 16, 7, 0, 0, 20, 0)
    for i, ((species, form), candidate) in enumerate(selected.items(), start=len(rows)):
        entry = vector_entries + i * 4
        at = len(out)
        struct.pack_into('<I', out, entry, at - entry)
        out += struct.pack('<i3xBiiii', at - vtable, 1, i + 1, species, form, 4)
        label = candidate['target'].encode('ascii')
        out += struct.pack('<I', len(label)) + label + b'\0'
        while len(out) % 4:
            out.append(0)

    result = bytes(out)
    back = root(result).vector_tables(0)
    if (len(back) != len(rows) + len(selected)
            or [r.pos for r in back[:len(rows)]] != [stock_base + r.pos for r in rows]
            or result[stock_base:stock_base + len(stock)] != stock):
        raise ValueError('Stock distribution rows changed')
    for i, (r, (key, candidate)) in enumerate(zip(back[len(rows):], selected.items()), start=len(rows) + 1):
        if (table_key(r), r.scalar(0, 'i'), r.scalar(3, 'B'), r.scalar(4, 'B'), r.scalar(5, 'B'),
                r.string(6), r.scalar(7, 'i')) != (key, i, 1, 0, 0, candidate['target'], 0):
            raise ValueError(f'New distribution row did not round-trip: {key}')
    return result


def stage():
    manifest, plan = verify()
    if DEX_EDITION != EDITION or manifest['comment_source'] != EDITION or not plan['remap_ready']:
        raise ValueError(f'Expected the verified {EDITION} overlay with the W12 remap')
    stock = (ZA_FILES / TABLE).read_bytes()
    if digest(stock) != STOCK_TABLE_SHA256:
        raise ValueError('Unexpected Z-A habitat table')
    rows = root(stock).vector_tables(0)
    native_species = {table_key(r)[0] for r in rows}
    messages = {(lang, region): msg(SV_FILES, 'message', SV_LANG[lang], bank)[0]
                for lang in ZA_LANGS for region, bank in BANKS.items()}
    candidates, selected = [], {}
    for region, bank in BANKS.items():
        prefix = bank.upper() + '_'
        for row in plan['species']:
            for form in row['numbered_forms'].get(region, []):
                dev, slot = row['dev'], row['slot']
                key = (slot, form)
                labels = [f'{prefix}{dev:03}_{form:03}_{i:02}' for i in (1, 2, 3)]
                available = [label for label in labels
                             if all(hint(messages[lang, region].get(label)) for lang in ZA_LANGS)]
                candidate = {'region': region, 'number': row[region], 'dev': dev, 'slot': slot,
                             'form': form, 'source_labels': available}
                if not available:
                    candidate['status'] = 'no localized hint'
                elif row['za'] or slot in native_species:
                    candidate['status'] = 'stock species preserved'
                elif key in selected:
                    candidate['status'] = 'earlier region selected'
                else:
                    candidate.update(status='staged', target=f'msg_ui_pokedex_sp_w17_{slot:03}_{form:03}')
                    selected[key] = candidate
                candidates.append(candidate)
    if not selected:
        raise ValueError('No imported habitat rows matched')

    files = {TABLE: extend_distribution(stock, rows, selected)}
    base_banks = {}
    for lang in ZA_LANGS:
        path = f'ik_message/dat/{lang}/common/pokedex'
        base, dat, tbl = msg(MOD_ROOT, 'ik_message', lang, 'pokedex')
        additions = {row['target']: messages[lang, row['region']].get(row['source_labels'][0])
                     for row in selected.values()}
        if additions.keys() & base.index.keys():
            raise ValueError(f'{lang}: habitat label exists')
        staged_dat = write_dat(base.lines + list(additions.values()))
        staged_tbl = write_tbl(base.labels + list(additions) + [base.max_label])
        back = Msg(staged_dat, staged_tbl)
        if (back.labels[:len(base.labels)] != base.labels or back.lines[:len(base.lines)] != base.lines
                or back.max_label != base.max_label or any(back.get(k) != v for k, v in additions.items())):
            raise ValueError(f'{lang}: habitat bank did not round-trip')
        files.update({path + '.dat': staged_dat, path + '.tbl': staged_tbl})
        base_banks.update({path + '.dat': digest(dat), path + '.tbl': digest(tbl)})

    romfs = OUT / 'romfs'
    OUT.mkdir(parents=True, exist_ok=False)
    mapping = (json.dumps(candidates, indent=1) + '\n').encode('utf-8')
    (OUT / 'habitat-mapping.json').write_bytes(mapping)
    for path, body in files.items():
        dest = romfs / path
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(body)
    receipt = {
        'apply_into_mod': MOD,
        **({'edition': EDITION, 'text_image': SV_SOURCE.edition, 'sv_identity': SV_SOURCE.identity()}
           if SV_SOURCE.game else {} if EDITION == 'violet' else {'edition': EDITION, 'text_image': 'violet'}),
        'base_overlay_manifest_sha256': digest((OVERLAY / 'overlay-manifest.json').read_bytes()),
        'base_plan_sha256': manifest['plan_sha256'],
        'base_bank_sha256': base_banks,
        'stock_table_sha256': STOCK_TABLE_SHA256,
        'original_rows': len(rows),
        'added_rows': len(selected),
        'regional_mapping_counts': dict(Counter(c['status'] for c in candidates)),
        'mapping_sha256': digest(mapping),
        'files': {path: digest(body) for path, body in files.items()},
    }
    (OUT / 'overlay-manifest.json').write_bytes((json.dumps(receipt, indent=1) + '\n').encode('utf-8'))
    return receipt


if __name__ == '__main__':
    receipt = stage()
    print(json.dumps({k: receipt[k] for k in ('original_rows', 'added_rows', 'regional_mapping_counts', 'mapping_sha256')}))
