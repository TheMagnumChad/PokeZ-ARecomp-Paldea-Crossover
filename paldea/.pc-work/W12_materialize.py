"""W12 (SV-only Pokemon into Z-A): unpack the loose game files the batch porter reads, onto private D:.

The Lumiose Toolkit port routine (W12_port.py) works on loose files. This writes, by exact path:
  za-root/   every Z-A Pokemon model folder named in Z-A's resource catalogue (hosts, material templates),
             the resource catalogue and the species/move/size/movement/alpha/dex/wild-behaviour tables;
  sv-root/pokemon/  Violet's resource catalogue and the model folders of every Violet species/form whose
             model folder Z-A does not have.
Member names come from the files' own references (W12_closure.py) plus the toolkit's support-file names.
Unnamed members (their hash matched no referenced name) are counted, not written.
Writes only under D:/Games/Paldea/pc-agent-20261114/private/w12. No game launch, no lock, no saves.
Run with the Tera Python (needs cryptography). Usage: W12_materialize.py [za|sv|both|voice|messages] [--limit N]
"""
import json
import re
import sys
from pathlib import Path, PurePosixPath

sys.path.insert(0, str(Path(__file__).resolve().parent))
from W9_archive import Game, _safe  # noqa: E402
from W12_closure import candidates  # noqa: E402
from W16_flatwalk import Walk  # noqa: E402

from sv_source import PRIVATE as STAGING_ROOT, fixture_or_selected

BASE = (STAGING_ROOT / 'w12')
SOURCE = fixture_or_selected()
PRIVATE = SOURCE.workspace(BASE)
ZA_ROOT = BASE / 'za-root'
SV_ROOT = PRIVATE / 'sv-root'
CATALOG = {'za': 'ik_pokemon/catalog/catalog/poke_resource_table.trpmcatalog',
           'violet': 'pokemon/catalog/catalog/poke_resource_table.trpmcatalog'}
DATA = {'za': 'ik_pokemon/data/', 'violet': 'pokemon/data/'}
# Toolkit support files (za_portmon.SUPPORT) and icon names, which nothing inside the folder references.
SUFFIXES = ('_base.tracl', '_base.tracn', '_base.tracp', '_base.tracr', '_base.tracs', '_base.tralk',
            '_base.trmdt', '_base.trslp', '_base.trssp', '_base_motion_detector.trmdd', '.trpokecfg',
            '_oybn.trpokecfg', '_defence.hkx', '.trmdl', '.trmmt', '.trskl', '.trmtr', '.trmsh', '.trmbf')
ICONS = ('icon/{s}_00_0.bntx', 'icon/{s}_00_1.bntx', 'icon/{s}_00_00_0.bntx', 'icon/{s}_00_00_1.bntx',
         'icon/{s}_00.bntx', 'icon/{s}_00_00.bntx', 'icon/{s}_00_00_00_0.bntx', 'icon/{s}_00_00_00_1.bntx')
ZA_TABLES = [
    'avalon/data/personal_array.bin', 'avalon/data/waza_array.bin',
    'param_chr/data/pokemon/poke_model_param/poke_model_param_array.bin',
    'param_chr/data/pokemon/poke_model_param/poke_model_param_array.bfbs',
    'param_chr/data/character/pokemon/poke_movement_param/poke_movement_param_array.bin',
    'param_chr/data/character/pokemon/poke_movement_param/poke_movement_param_array.bfbs',
    'world/ik_data/field/oyabun/oyabun_waza/oyabun_waza.bin',
    'world/ik_data/field/oyabun/oyabun_waza/oyabun_waza.bfbs',
    'world/exl/pokedex_contents_data/pokedex_contents_data/pokedex_contents_data.bin',
    'param_chr/catalog/bin/sources/flatbuffers/character/pokemon/wild_single.data.bin',
]


def folders_of(catalogue_bytes):
    rows = Walk(catalogue_bytes).root()['f1']
    out = {}
    for row in rows:
        model = row.get('f1')
        if isinstance(model, str) and '/' in model:
            stem = model.split('/')[1]
            out.setdefault(stem, set()).update(
                v for v in row.values() if isinstance(v, str))
            for v in row.values():
                if isinstance(v, list):
                    out[stem].update(x for item in v if isinstance(item, dict) for x in item.values()
                                     if isinstance(x, str))
    return out


def write(root, path, data):
    dest = root / _safe(path)
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_bytes(data)


def unpack_folder(game, key, stem, refs, root):
    base = f'{DATA[key]}{stem[:6]}/{stem}'
    known = [f'{DATA[key]}{r}' for r in refs]
    known += [f'{base}/{stem}{s}' for s in SUFFIXES] + [f'{base}/' + i.format(s=stem) for i in ICONS]
    # The catalog names effect locators as <stem>_<n>.trskl; the file is locators/<stem>_<n>_eff.trskl. Without it
    # a ported Pokemon can't be locked on to or attack in Z-A battles (VZ, 2026-12-03).
    known += [f'{base}/locators/{stem}_{n}_eff.trskl' for r in refs for n in re.findall(r'_(\d{5})\.trskl$', r)]
    owners = game.owners(known)
    packs = sorted({p for v in owners.values() for p in v})
    raw = {}
    for pack in packs:
        for member in game.pack_members(pack):
            if member not in raw:
                raw[member] = game._member(pack, member)[1]
    names = candidates(base + '/', [b for b in raw.values() if b], [])
    names.update(candidates(base + '/', [], [PurePosixPath(p).relative_to(base).as_posix()
                                             for p in known if p.startswith(base + '/')]))
    written = unnamed = 0
    for member, data in raw.items():
        path = names.get(member)
        if path is None or data is None:
            unnamed += 1
            continue
        write(root, path, data)
        written += 1
    return {'packs': len(packs), 'written': written, 'unnamed': unnamed}


VOICE = 'audio/wwise/bin/Switch/PM_VOICE.bnk'     # Pokemon cries (a plain romfs file, not in the archive)


def copy_voice_bank():
    from W9_archive import IMAGES
    from extract_romfs import index_romfs
    row = next(r for r in index_romfs(IMAGES['za']) if r['path'] == VOICE)
    with IMAGES['za'].open('rb') as f:
        f.seek(row['offset'])
        data = f.read(row['size'])
    if data[:4] != b'BKHD':
        raise ValueError('PM_VOICE.bnk does not start with a Wwise bank header')
    write(ZA_ROOT, VOICE, data)
    return len(data)


LANGS = ('English', 'French', 'German', 'Italian', 'JPN', 'JPN_KANJI', 'Korean', 'LATAM', 'Simp_Chinese', 'Spanish',
         'Trad_Chinese')


def copy_messages():
    """Species-name text (monsname .dat/.tbl) of both games, every language each has."""
    found = 0
    for key, root, pre in (('za', ZA_ROOT, 'ik_message/dat/'), ('sv', SV_ROOT, 'message/dat/')):
        with Game(key, source=SOURCE) as game:
            for lang in LANGS:
                for ext in ('dat', 'tbl'):
                    path = f'{pre}{lang}/common/monsname.{ext}'
                    data = game.read(path)
                    if data is not None:
                        write(root, path, data)
                        found += 1
    return found


def run(which, limit):
    if which == 'messages':
        print(json.dumps({'message_files': copy_messages()}))
        return
    report = {}
    with Game('za') as za:
        za_cat = za.read(CATALOG['za'])
        za_folders = folders_of(za_cat)
        if which in ('za', 'both', 'voice'):
            report['voice_bank_bytes'] = copy_voice_bank()
        if which in ('za', 'both'):
            write(ZA_ROOT, CATALOG['za'], za_cat)
            for path in ZA_TABLES:
                data = za.read(path)
                if data is None:
                    report.setdefault('za_missing_tables', []).append(path)
                    continue
                write(ZA_ROOT, path, data)
            done = 0
            for stem, refs in sorted(za_folders.items()):
                if limit and done >= limit:
                    break
                report.setdefault('za', {})[stem] = unpack_folder(za, 'za', stem, refs, ZA_ROOT)
                done += 1
    if which in ('sv', 'both'):
        with Game('sv', source=SOURCE) as sv:
            sv_cat = sv.read(CATALOG['violet'])
            write(SV_ROOT, CATALOG['violet'], sv_cat)
            if SOURCE.game:
                personal = 'avalon/data/personal_array.bin'
                write(SV_ROOT, personal, sv.read_required(personal))
            done = 0
            for stem, refs in sorted(folders_of(sv_cat).items()):
                if stem in za_folders:
                    continue
                if limit and done >= limit:
                    break
                report.setdefault('sv', {})[stem] = unpack_folder(sv, 'violet', stem, refs, SV_ROOT)
                done += 1
    summary = {k: {'folders': len(v), 'written': sum(x['written'] for x in v.values()),
                   'unnamed': sum(x['unnamed'] for x in v.values())}
               for k, v in report.items() if isinstance(v, dict)}
    summary['za_missing_tables'] = report.get('za_missing_tables', [])
    summary['voice_bank_bytes'] = report.get('voice_bank_bytes')
    if SOURCE.game and which in ('sv', 'both'):
        report['sv_identity'] = SOURCE.identity()
    (PRIVATE / f'materialize-{which}-manifest.json').write_text(json.dumps(report, indent=1), encoding='utf-8')
    print(json.dumps(summary, indent=1))


if __name__ == '__main__':
    args = sys.argv[1:]
    lim = int(args[args.index('--limit') + 1]) if '--limit' in args else 0
    run(args[0] if args and not args[0].startswith('--') else 'both', lim)
