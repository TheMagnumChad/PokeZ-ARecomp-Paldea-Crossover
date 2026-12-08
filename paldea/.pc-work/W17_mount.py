"""W17 (Pokédex): verify the staged text overlay and mount the SV Pokédex into a private QA data dir.

mount(data, section='hyperspace'):
  1. verify(): every staged file matches overlay-manifest.json, every message file decodes, and every
     SV regional species has an entry in every language;
  2. copies the text files to data/mods/w17-sv-pokedex;
  3. finds the effective personal_array (another mod's copy in data/mods, else stock). Only species whose
     row is present there (playable, e.g. ported by W12) are listed, so the Pokédex never offers a
     species the game cannot load;
  4. appends those species to pokedex_contents_data in SV order (Paldea, then Kitakami, then Blueberry,
     skipping Z-A's own 364 members), numbered from 365, in `section` (hyperspace = 1, the toolkit's own
     append precedent; lumiose = 0). Default: the SECTION constant below;
  5. writes each listed species' number into slot 2 of every form row of the effective personal. In
     place when the row stores slot 2; otherwise through W17_personal.py (toolkit flatc). The patched
     file replaces the effective copy inside `data` only (the owning mod's copy in the QA dir, or
     mods/w17-sv-pokedex when stock).
Copies and patches only inside `data`; no game launch, no lock, no saves.
  6. writes data/w17-dex-views.txt for the native region views (W17_dex_views.c): "view number species form" per
     playable species of Paldea (2), Kitakami (3) and Blueberry (4), in regional order with original numbers.
Usage: W17_mount.py                  verify only
       W17_mount.py --dry-mount [lumiose|hyperspace]   mount into a temporary dir on D: and report
"""
from hashlib import sha256
import json
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
from W17_dex import MOD, OVERLAY, PLAN, SV_SOURCE, W17, ZA_FILES, ZA_LANGS, check_entries  # noqa: E402
from W17_flat import root  # noqa: E402
from W17_msg import Msg  # noqa: E402
from W12_mount import private  # noqa: E402

PERSONAL = 'avalon/data/personal_array.bin'
CONTENTS = 'world/exl/pokedex_contents_data/pokedex_contents_data/pokedex_contents_data.bin'
# The single section constant (flip after TR-W17-2): where playable SV species are appended, and the real
# section the native region views (W17_dex_views.c) ride on. Only 0 or 1 is safe: Z-A's builder at main+0xd23a24
# pushes each row into sections[dex] with no bound check and has exactly two section slots, so dex >= 2 would
# overwrite the next members of the Pokédex data object.
SECTION = 0   # TR-W17-2/3 (2026-11-29): the lead's passing region-view runs rode on section 0
SECTIONS = {'lumiose': 0, 'hyperspace': 1}
VIEWS_FILE = 'w17-dex-views.txt'
VIEW_OF = {'paldea': 2, 'kitakami': 3, 'blueberry': 4}
BLENDER_PY = Path(r'D:\Games\Paldea\pc-agent-20261114\private\tools\blender-4.5.16-windows-x64\4.5\python\bin\python.exe')


def verify():
    manifest = json.loads((OVERLAY / 'overlay-manifest.json').read_text(encoding='utf-8'))
    if manifest.get('sv_identity') != SV_SOURCE.identity():
        raise ValueError('W17 overlay belongs to a different SV source')
    plan_raw = PLAN.read_bytes()
    if sha256(plan_raw).hexdigest() != manifest['plan_sha256']:
        raise ValueError('dex plan changed since the overlay was built')
    for row in manifest['files']:
        body = (OVERLAY / row['relative_file']).read_bytes()
        if len(body) != row['size'] or sha256(body).hexdigest() != row['sha256']:
            raise ValueError(f'staged file changed: {row["logical_path"]}')
    for row in manifest['files']:
        if row['logical_path'].endswith('.dat'):
            tbl = OVERLAY / row['relative_file'].replace('.dat', '.tbl')
            Msg((OVERLAY / row['relative_file']).read_bytes(), tbl.read_bytes())
    plan = json.loads(plan_raw)
    check_entries(plan)
    langs = {r['logical_path'].split('/')[2] for r in manifest['files']}
    if langs != set(ZA_LANGS):
        raise ValueError('language set changed')
    return manifest, plan


def contents_bytes(rows):
    """FlatBuffer PokedexContents {entries: [{order:int, species:int, dex:int}]}, forward layout."""
    out = bytearray(struct.pack('<I', 0))
    root_vt = len(out)
    out += struct.pack('<HHH', 6, 8, 4) + b'\0\0'
    root_tab = len(out)
    out += struct.pack('<i', root_tab - root_vt) + b'\0\0\0\0'
    vec = len(out)
    out += struct.pack('<I', len(rows)) + b'\0' * (4 * len(rows))
    elem_vt = len(out)
    out += struct.pack('<HHHHH', 10, 16, 4, 8, 12) + b'\0\0'
    for i, (order, species, dex) in enumerate(rows):
        at = len(out)
        out += struct.pack('<iiii', at - elem_vt, order, species, dex)
        slot = vec + 4 + 4 * i
        struct.pack_into('<I', out, slot, at - slot)
    struct.pack_into('<I', out, 0, root_tab)
    struct.pack_into('<I', out, root_tab + 4, vec - (root_tab + 4))
    back = [tuple(e.scalar(j, 'i') for j in range(3)) for e in root(bytes(out)).vector_tables(0)]
    if back != [tuple(r) for r in rows]:
        raise ValueError('contents writer self-check failed')
    return bytes(out)


def stock_contents():
    raw = (ZA_FILES / CONTENTS).read_bytes()
    rows = [tuple(e.scalar(j, 'i') for j in range(3)) for e in root(raw).vector_tables(0)]
    if contents_bytes(rows) and len(rows) != 364:
        raise ValueError('stock contents changed')
    return rows


def effective_personal(data):
    hits = sorted((data / 'mods').glob('*/romfs/' + PERSONAL)) if (data / 'mods').is_dir() else []
    hits = [h for h in hits if h.parts[-len(PERSONAL.split('/')) - 2] != MOD]
    if len(hits) > 1:
        raise ValueError(f'more than one mod carries personal_array.bin: {hits}')
    return (hits[0], True) if hits else (ZA_FILES / PERSONAL, False)


def number_rows(raw, numbers):
    """Patch slot 2 in place. Returns (bytes, keys that do not store slot 2)."""
    buf = bytearray(raw)
    missing = []
    for r in root(raw).vector_tables(0):
        key = r.struct(0, 'HH')
        if key[0] in numbers:
            at = r.raw_at(2)
            if at is None:
                missing.append(key)
            else:
                struct.pack_into('<H', buf, at, numbers[key[0]])
    return bytes(buf), missing


def mount(data, section=None):
    data = Path(data)
    section = SECTION if section is None else SECTIONS[section]
    if section not in (0, 1):
        raise ValueError('only sections 0 and 1 exist natively')
    target = data / 'mods' / MOD
    if not data.is_dir() or target.exists():
        raise ValueError('Expected a private QA data directory without mods/' + MOD)
    manifest, plan = verify()
    for row in manifest['files']:
        dest = data / row['relative_file']
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(OVERLAY / row['relative_file'], dest)

    source, from_mod = effective_personal(data)
    raw = source.read_bytes()
    present = {r.struct(0, 'HH') for r in root(raw).vector_tables(0) if r.scalar(1, 'B')}
    by_dev = {s['dev']: s for s in plan['species']}
    ready = [d for d in plan['append_order_devs'] if (by_dev[d]['slot'], 0) in present]
    numbers = {by_dev[d]['slot']: 365 + i for i, d in enumerate(ready)}
    rows = stock_contents()
    rows += [(len(rows) + 1 + i, by_dev[d]['slot'], section) for i, d in enumerate(ready)]
    contents = target / 'romfs' / CONTENTS
    contents.parent.mkdir(parents=True, exist_ok=True)
    contents.write_bytes(contents_bytes(rows))

    personal_out = source if from_mod else target / 'romfs' / PERSONAL
    patched, missing = number_rows(raw, numbers)
    if numbers:
        personal_out.parent.mkdir(parents=True, exist_ok=True)
        private(personal_out).write_bytes(patched)      # may be a hard link of a sealed W12 mod
    else:
        personal_out = None
    if missing:
        with tempfile.TemporaryDirectory(dir=r'D:\Games\Paldea\temp') as tmp:
            spec = Path(tmp) / 'numbers.json'
            spec.write_text(json.dumps([[d, f, numbers[d]] for d, f in missing]), encoding='utf-8')
            tmp_out = Path(tmp) / 'personal_array.bin'
            subprocess.run([str(BLENDER_PY), str(Path(__file__).with_name('W17_personal.py')),
                            str(personal_out), str(tmp_out), str(spec)], check=True)
            shutil.copyfile(tmp_out, private(personal_out))
        check = {r.struct(0, 'HH')[0]: r.scalar(2, 'H') for r in root(personal_out.read_bytes()).vector_tables(0)
                 if r.struct(0, 'HH')[0] in numbers and r.struct(0, 'HH')[1] == 0}
        if any(check.get(d) != n for d, n in numbers.items()):
            raise ValueError('personal numbering did not take')
    views = []
    for region, view in VIEW_OF.items():
        for s in sorted((s for s in plan['species'] if region in s and (s['slot'], 0) in present and s['slot'] <= 1010),
                        key=lambda s: s[region]):
            views.append(f"{view} {s[region]} {s['slot']} {s['numbered_forms'][region][0]}")
    views += [f"9 {i + 1} {by_dev[d]['slot']} 0" for i, d in enumerate(ready) if by_dev[d]['slot'] <= 1010]
    (data / VIEWS_FILE).write_text(''.join(line + '\n' for line in views), encoding='ascii')
    return {'mod': MOD, 'section': section, 'views_file': str(data / VIEWS_FILE),
            'view_rows': {r: sum(1 for v in views if v.startswith(f'{n} ')) for r, n in VIEW_OF.items()}, 'text_files': len(manifest['files']),
            'personal_source': str(source), 'personal_written': str(personal_out),
            'listed_new_species': len(ready), 'rows_needing_flatc': len(missing),
            'contents_rows': len(rows), 'first_new': [by_dev[d]['name'] for d in ready[:5]]}


if __name__ == '__main__':
    manifest, plan = verify()
    print(json.dumps({'verified_files': len(manifest['files']), 'regional_species': len(plan['species']),
                      'append_order': len(plan['append_order_devs'])}))
    if len(sys.argv) > 1 and sys.argv[1] == '--dry-mount':
        Path(r'D:\Games\Paldea\temp').mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory(dir=r'D:\Games\Paldea\temp') as tmp:
            print(json.dumps(mount(tmp, sys.argv[2] if len(sys.argv) > 2 else None), indent=1))
