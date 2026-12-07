"""Stage W20 moves-03b: moves-03 plus the CO override rule, the W20H-hooked moves, the trainer move list past 900
and the move sort index.

Changes against moves-03 (same donor rules, visuals, text and learnsets; W20_moves03.build is reused unchanged):
  1. CO override rule (W20_moves03_check.CO_ALLOWED). moves-03 put 39 timelines over stock archive members. The
     runtime excludes a replaced archive member, the game's lookup then misses and its fallback hands nn::fs a bare
     path (2002-6065). moves-03b keeps the stock timeline for those move IDs and stages no member the rule forbids.
     The policy for those 39 IDs is --replaced-timelines keep-stock (default; the move stays enabled with the stock
     timeline Z-A ships for its ID) or hold (the move is held until the W20B bisect clears timelines).
  2. W20H. Sleep Talk, Copycat and Sketch are enabled on their factory alias donors (W20H_build.ALIASES); Pain Split
     is enabled on its own native factory case with Mimic's status timing. The signature moves carry their W20H
     type/class rule in the ledger. Held moves whose moves-03 alias is not a 0x5ddd48 case get that note.
  3. Trainer moves past 900: trainer-waza-03b.json (stage root, not mounted) gives W6T the SV WazaID symbols 901..919
     and the effective enabled set. Z-A's trdata schema enum stops at 900; the binary field holds any u16.
  4. Sort index: ik_message/sort/<lang>/waza_initial_index.dat and waza_initial_to_sort.dat are patched only where a
     newly enabled move's initial group differs from SV's, and only for languages whose stock group ranges
     reconstruct exactly from the stock index (waza_sort_table.dat is empty in Z-A 2.0.2).

  python -B W20_moves03b.py --reference --check     build in memory, print counts and the CO census
  python -B W20_moves03b.py --reference             stage private/w20/moves-03b (refuses a different manifest)
Static only: no game, no compiler, no lock.
"""
import argparse
from collections import Counter
import json
from pathlib import Path
import struct
import sys
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.dont_write_bytecode = True
import W20_moves03 as W  # noqa: E402
import W20_moves03_rules as R  # noqa: E402
import W20_moves03_check as C  # noqa: E402
import W20H_build as H  # noqa: E402

STAGE = W.PRIVATE / 'w20/moves-03b'
MOD = 'w20m3b'
KIND = 'w20-moves-03b'
SORT_LANGS = ('English', 'French', 'German', 'Italian', 'Korean', 'Simp_Chinese', 'Spanish', 'Trad_Chinese', 'JPN',
              'JPN_KANJI', 'LATAM')
NO_GROUP = 0xffff
SIGNATURE_NOTES = {
    851: 'W20H: type = the active W9T Tera type, physical when effective Attack > Sp. Atk (row bytes +0xc/+0xd at '
         'the resolver prelude 0x859f00); move-button type at 0x2d2fc0.',
    904: 'W20H: type by Ogerpon mask (Teal Grass, Wellspring Water, Hearthflame Fire, Cornerstone Rock) at 0x859f00 '
         'and 0x2d2fc0.',
    873: 'W20H: type by Paldean Tauros breed (Combat Fighting, Blaze Fire, Aqua Water) at 0x859f00 and 0x2d2fc0.',
    686: 'W20H: type = the user\'s live primary type (Tera type while Terastallized) at 0x859f00.',
    906: 'W20H: physical when effective Attack > Sp. Atk for Terapagos Stellar Form while Terastallized; Stellar '
         'typing has no Z-A type and stays Normal.',
}


def special_entries():
    """R.SPECIAL rows that let the rules stage the W20H-hooked moves on their factory donors."""
    out = {}
    for move, alias in H.ALIASES.items():
        out[move] = dict(donor=alias, note=f'W20H factory alias {move}->{alias} at 0x5ddd48 (the handler of '
                                           f'{alias} carries the behaviour); data and timing from donor {alias}.')
    for move, donor in H.NATIVE_HANDLER.items():
        out[move] = dict(donor=donor, note=f'W20H: Z-A 0x5ddd48 already has a handler case for {move}; data and '
                                           f'status timing from donor {donor}.')
    return out


def initial_ranges(index, groups):
    """Stock waza_initial_to_sort layout: per group (first, last) sorted position, or (0xffff, 0xffff) when empty."""
    counts = Counter(v for v in index if v != NO_GROUP)
    out, at = [], 0
    for g in range(groups):
        n = counts.get(g, 0)
        out += [at, at + n - 1] if n else [NO_GROUP, NO_GROUP]
        at += n
    return out


def sort_patch(inp, enabled_new):
    files, report = {}, {}
    for lang in SORT_LANGS:
        za_i, za_t = f'ik_message/sort/{lang}/waza_initial_index.dat', f'ik_message/sort/{lang}/waza_initial_to_sort.dat'
        sv_i = f'message/sort/{lang}/waza_initial_index.dat'
        za = inp.za([za_i, za_t], optional=True)
        sv = inp.sv([sv_i], optional=True)
        if za_i not in za or za_t not in za or sv_i not in sv:
            report[lang] = 'absent'
            continue
        index = list(struct.unpack(f'<{len(za[za_i]) // 2}H', za[za_i]))
        ranges = list(struct.unpack(f'<{len(za[za_t]) // 2}H', za[za_t]))
        sv_index = struct.unpack(f'<{len(sv[sv_i]) // 2}H', sv[sv_i])
        if initial_ranges(index, len(ranges) // 2) != ranges:
            report[lang] = 'stock ranges do not reconstruct; left stock'
            continue
        changed = {m: (index[m], sv_index[m]) for m in enabled_new
                   if m < min(len(index), len(sv_index)) and sv_index[m] != NO_GROUP and index[m] != sv_index[m]
                   and sv_index[m] < len(ranges) // 2}
        if not changed:
            report[lang] = 'stock index already matches SV for every newly enabled move'
            continue
        for m, (_, new) in changed.items():
            index[m] = new
        files[za_i] = struct.pack(f'<{len(index)}H', *index)
        files[za_t] = struct.pack(f'<{len(ranges)}H', *initial_ranges(index, len(ranges) // 2))
        report[lang] = {str(m): list(v) for m, v in sorted(changed.items())}
    return files, report


def trainer_moves(inp, enabled):
    from W9_flat import Schema
    import W6T_trainers as T
    sv_enum = T.enum_maps(Schema(inp.sv([W.TRDATA + '.bfbs'])[W.TRDATA + '.bfbs']))['WazaID']
    za_enum = T.enum_maps(Schema((T.ZA / f'{T.ZA_TRDATA}.bfbs').read_bytes()))['WazaID']
    ext = {name: value for name, value in sv_enum.items() if value > max(za_enum.values())}
    assert all(name not in za_enum for name in ext)
    return dict(kind='w20-trainer-waza-03b', za_enum_max=max(za_enum.values()),
                enum_ext=dict(sorted(ext.items(), key=lambda kv: kv[1])),
                supported=sorted(enabled),
                note='W6T: add enum_ext to the Z-A WazaID symbols before encoding and use supported in place of the '
                     'stock waza_param set. The trdata field stores the u16 value; native acceptance of 901+ in a '
                     'trainer battle is unverified.')


def build(config=None, *, visuals_on=True, timelines='keep-stock'):
    assert timelines in ('keep-stock', 'hold')
    R.SPECIAL.update({k: v for k, v in special_entries().items() if k not in R.SPECIAL})
    W.KIND, W.MOD = KIND, MOD
    held_ids = set()
    if timelines == 'hold':
        # Hold every move whose timeline would replace a stock archive member (first pass finds them).
        files, report, ledger, data = W.build(config, visuals_on=False, log=lambda *a: None)
        held_ids = replaced_timeline_moves(W.Inputs(config), [f['logical_path'] for f in report['files']])
        for i in held_ids:
            R.SPECIAL[i] = dict(alias=None, note='Held by the CO override rule: its timeline replaces a stock '
                                                 'archive member (W20B bisect pending).')
    files, report, ledger, data = W.build(config, visuals_on=visuals_on)
    inp = W.Inputs(config)
    logical = {f['relative_file']: f['logical_path'] for f in report['files']}
    by_path = {logical[k]: v for k, v in files.items()}
    replaced = set(inp.za(sorted(by_path), optional=True))
    dropped = sorted(p for p in C.co_violations(replaced) if p.endswith('.trtml'))
    other = sorted(set(C.co_violations(replaced)) - set(dropped))
    assert not other, f'CO rule: non-timeline members replace stock: {other[:5]}'
    for p in dropped:
        del by_path[p]
    decisions = ledger['decisions']
    enabled_new = sorted(int(k) for k, d in decisions.items() if d['status'] in ('enabled', 'donor', 'adapted'))
    sort_files, sort_report = sort_patch(inp, enabled_new)
    by_path.update(sort_files)
    assert not C.co_violations(set(inp.za(sorted(by_path), optional=True))), 'CO rule still violated'
    za_enabled = {i for i in data.z if data.za_enabled(i)}
    trainer = trainer_moves(inp, za_enabled | set(enabled_new))
    # Ledger: W20H statuses and notes.
    dead = {}
    for key, d in decisions.items():
        i = int(key)
        if i in H.ALIASES:
            d['w20h'] = dict(factory_alias=H.ALIASES[i], entry='0x5ddd48')
        elif i in H.NATIVE_HANDLER:
            d['w20h'] = dict(factory_native=True, entry='0x5ddd48')
        elif i in SIGNATURE_NOTES:
            d['w20h'] = dict(note=SIGNATURE_NOTES[i], entries=['0x2d2fc0', '0x859f00'])
        elif d['status'] == 'held' and d.get('alias') and d['alias'] not in H.FACTORY_CASES:
            d['w20h'] = dict(note=f'moves-03 alias {d["alias"]} has no 0x5ddd48 case; its behaviour is keyed by '
                                  f'move-ID checks elsewhere (e.g. the protect-family lists at 0x854e80), so a factory '
                                  f'remap cannot carry it.')
            dead[i] = d['alias']
        if i in held_ids:
            d['w20h'] = dict(note='held by the CO override rule')
        timeline = W.bo.timeline(i)
        if timeline in dropped:
            d['co_rule'] = 'stock timeline kept: the staged SV timeline would replace a stock archive member'
    rel = {p: f'mods/{MOD}/romfs/{p}' for p in by_path}
    report.update(kind=KIND, counts=dict(Counter(d['status'] for d in decisions.values())),
                  files=[dict(logical_path=p, relative_file=rel[p], size=len(v), sha256=W.digest(v))
                         for p, v in sorted(by_path.items())],
                  co_rule=dict(policy=timelines, replaced_allowed=sorted(replaced - set(dropped)),
                               dropped_timelines=dropped, held_for_rule=sorted(held_ids)),
                  w20h=dict(aliases={str(k): v for k, v in H.ALIASES.items()},
                            native_handler={str(k): v for k, v in H.NATIVE_HANDLER.items()},
                            signature={str(k): v for k, v in SIGNATURE_NOTES.items()},
                            moves03_aliases_without_factory_case={str(k): v for k, v in sorted(dead.items())}),
                  sort=sort_report, trainer_enum_ext=len(trainer['enum_ext']))
    out = {rel[p]: v for p, v in by_path.items()}
    return out, report, ledger, trainer


def replaced_timeline_moves(inp, paths):
    stock = set(inp.za([p for p in paths if p.endswith('.trtml')], optional=True))
    return {int(Path(p).stem[2:]) for p in stock}


def stage(config=None, check_only=False, visuals_on=True, timelines='keep-stock', output=None):
    files, report, ledger, trainer = build(config, visuals_on=visuals_on, timelines=timelines)
    manifest = (json.dumps(report, indent=1) + '\n').encode()
    files['overlay-manifest.json'] = manifest
    files['W20_ledger.json'] = (json.dumps(ledger, indent=1) + '\n').encode()
    files['trainer-waza-03b.json'] = (json.dumps(trainer, indent=1) + '\n').encode()
    print(json.dumps(dict(counts=report['counts'], files=len(report['files']),
                          dropped_timelines=len(report['co_rule']['dropped_timelines']),
                          replaced_allowed=len(report['co_rule']['replaced_allowed']),
                          sort={k: (v if isinstance(v, str) else f'{len(v)} moves') for k, v in report['sort'].items()},
                          trainer_enum_ext=report['trainer_enum_ext'], manifest=W.digest(manifest))))
    if check_only:
        return report
    dest = STAGE if not config else STAGE.with_name(f"moves-03b-{report['source_edition']}-{W.digest(manifest)[:12]}")
    if output is not None:
        dest = output.resolve()
        if not dest.is_relative_to(STAGE.parent.resolve()) or dest == STAGE.parent.resolve():
            raise ValueError("Expected a private W20 stage directory")
    dest.parent.mkdir(exist_ok=True, parents=True)
    if dest.exists():
        if (dest / 'overlay-manifest.json').read_bytes() != manifest:
            raise ValueError(f'{dest} exists with a different manifest; move it aside before restaging')
    else:
        with TemporaryDirectory(dir=dest.parent, prefix='W20M3B_') as tmp:
            pending = Path(tmp) / 'stage'
            for key, data in files.items():
                path = pending / key
                path.parent.mkdir(exist_ok=True, parents=True)
                path.write_bytes(data)
            pending.rename(dest)
    assert {p.relative_to(dest).as_posix() for p in dest.rglob('*') if p.is_file()} == set(files)
    assert all((dest / k).read_bytes() == v for k, v in files.items())
    result = C.co_rule(dest)
    assert not result['violations'], result['violations'][:5]
    return report


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    src = p.add_mutually_exclusive_group(required=True)
    src.add_argument('--reference', action='store_true')
    src.add_argument('--config', type=Path)
    p.add_argument('--check', action='store_true', help='build in memory and print counts only')
    p.add_argument('--no-visuals', action='store_true', help='Z-A donor visuals only (fallback layer)')
    p.add_argument('--replaced-timelines', choices=('keep-stock', 'hold'), default='keep-stock')
    p.add_argument('--output', type=Path)
    a = p.parse_args()
    stage(a.config, a.check, not a.no_visuals, a.replaced_timelines, a.output)
