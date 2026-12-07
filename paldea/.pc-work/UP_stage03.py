"""Prepare the Route 1 camera and localized defeat text for UP03."""

from hashlib import file_digest
import json
import os
from pathlib import Path

import IT_wrlv
import JL_ie01


COURT_WEST = 8


def snapshot_world(world, manifest_path, registry):
    """Inventory the immutable world mount that rendered in jl01."""
    if manifest_path.is_file():
        saved = json.loads(manifest_path.read_bytes())
        if saved['source'] != world.as_posix() or saved['registry_file'] != registry:
            raise ValueError('The retained jl01 world inventory has a different source')
        return
    from za_w4_area_layer import route

    skip = set(route('p1_wrlv', (0, 0, 0)))
    rows = []
    for mod in ('academy-area-registry', 'violet-station-assets'):
        root = world / 'mods' / mod / 'romfs'
        long_root = IT_wrlv.long_path(root)
        for directory, _, names in os.walk(long_root):
            for name in names:
                source = Path(directory) / name
                logical = Path(os.path.relpath(source, long_root)).as_posix()
                relative = f'mods/{mod}/romfs/{logical}'
                if relative == registry or logical in skip:
                    continue
                with source.open('rb') as stream:
                    digest = file_digest(stream, 'sha256').hexdigest()
                    rows.append({'relative_file': relative, 'size': stream.tell(), 'sha256': digest})
    if not rows:
        raise ValueError('No retained jl01 world members')
    result = {'source': world.as_posix(), 'area_id': 'p1_wrlv', 'registry_file': registry,
              'registry_sha256': IT_wrlv.digest((world / registry).read_bytes()),
              'files': sorted(rows, key=lambda row: row['relative_file'])}
    temporary = manifest_path.with_suffix('.tmp')
    temporary.write_text(json.dumps(result, separators=(',', ':')) + '\n', encoding='utf-8')
    temporary.replace(manifest_path)


def lose_label(entry):
    return f'TRID_{entry["trid"].upper()}_LOSE'


def violet_defeat(game, language, entry):
    from W17_dex import SV_LANG
    from W17_msg import Msg

    stem = f'message/dat/{SV_LANG[language]}/common/trmsg'
    key = f'TRID_{entry["sv_id"].upper()}_TRMSG_FIGHT_LOSE'
    bank = Msg(game.read_required(stem + '.dat'), game.read_required(stem + '.tbl'))
    incoming = bank.get(key)
    if not incoming or not any(incoming[0]):
        raise ValueError(f'Missing Violet defeat line for {language}')
    units = tuple(incoming[0])
    return (units if units[-1] == 0 else units + (0,), 0)


def court_position(entry):
    from W4_area_import import height_at
    from W4C_ground_models import model_y

    x, _, z = entry['za_xyz']
    x -= COURT_WEST
    floor = round(height_at(x, z)['height'], 3)
    heights = [model_y(x + dx, z + dz, height_at(x + dx, z + dz))
               for dx in range(-16, 17, 2) for dz in range(-16, 17, 2) if dx*dx + dz*dz <= 16**2]
    if any(y is None or not floor - 2 <= y < floor + 1.25 for y in heights):
        raise ValueError('The west court no longer has a clear sampled camera envelope')
    return (x, floor, z)


def trainer_files(base, digest, source, entry):
    import W6C_build as B
    import W6C_flat as flat
    from W6F_check import _btl_rows
    from W9_archive import Game
    from W17_dex import ZA_LANGS
    from W17_msg import Msg, write_dat, write_tbl
    from sv_source import Source

    manifest = json.loads(JL_ie01.checked(base / 'overlay-manifest.json', digest))
    rows = {row['relative_file']: row for row in manifest['files']}
    files = {relative: base / relative for relative in rows}
    prefix = f'mods/{source["mod"]}/romfs/'

    def member(relative):
        return JL_ie01.checked(base / relative, rows[relative]['sha256'])

    def put(relative, body):
        files[relative] = body
        rows[relative] = {'relative_file': relative, 'size': len(body), 'sha256': IT_wrlv.digest(body)}

    centre = court_position(entry)
    court = entry['court']
    before = B.W.write(B.court(court, entry['za_xyz'])[0])
    after = B.W.write(B.court(court, centre)[0])
    aliases = [relative for relative in rows
               if relative.endswith((f'/{court}.trscn', f'/{court}_0.trscn'))]
    if len(aliases) != 2 or any(member(relative) != before for relative in aliases):
        raise ValueError('The up02 court differs from the expected stock-derived scene')
    for relative in aliases:
        put(relative, after)

    path = prefix + B.L['btl']
    battles = member(path)
    index, = (i for i, row in enumerate(_btl_rows(battles)) if row[0] == entry['btl'])
    row = flat.row_tree(battles, index)
    previous = row['s14']
    key = lose_label(entry)
    put(path, flat.append(battles, [], replace_rows={index: dict(row, s14=key)}))

    sv_path = Path(source['sv_source']['romfs'])
    with Game('za') as za, Game('sv', source=Source('violet', sv_path)) as sv:
        for lang in ZA_LANGS:
            stem = f'ik_message/dat/{lang}/common/trmsg'
            dat, tbl = (member(prefix + stem + suffix) if prefix + stem + suffix in rows else
                        za.read_required(stem + suffix) for suffix in ('.dat', '.tbl'))
            bank = Msg(dat, tbl)
            if lang == 'English' and bank.get(previous) != ((78, 47, 65, 0), 0):
                raise ValueError('The previous English defeat label no longer resolves to N/A')
            if key in bank.labels:
                raise ValueError(f'Duplicate defeat label for {lang}')
            incoming = violet_defeat(sv, lang, entry)
            patched_dat = write_dat([*bank.lines, incoming])
            patched_tbl = write_tbl([*bank.labels, key, bank.max_label])
            if Msg(patched_dat, patched_tbl).get(key) != incoming:
                raise ValueError(f'Defeat message readback failed for {lang}')
            put(prefix + stem + '.dat', patched_dat)
            put(prefix + stem + '.tbl', patched_tbl)

    manifest.update(files=list(rows.values()), court_centre=centre, defeat_label=key)
    files['overlay-manifest.json'] = (json.dumps(manifest, indent=1) + '\n').encode()
    return files
