"""VQ94: verify an arrival-seed run's autosave before it becomes a site save (read-only on the run's private copy).

  VQ_site_check.py [LABEL] [--site NAME] [--gate]   default vhn-9s00; --site also checks private/unified-za-qa/site-NAME
      --gate (VQ95, with --site): on OK also write temp/vq/gates/site-NAME.json, which switches
      'Play Paldea Teaser.cmd' to the daylight court start (delete the file to switch back)
Checks (all must hold, else exit 1):
  - the save signature reads back and the saved area is p1_wrlv (the court; WF_site_save / DQ_capture reader);
  - the save was written by the game during the run (main differs from the copy VH placed before launch would be hard
    to prove after the fact, so: the run's receipt is clean and the main save's mtime is after the game log started);
  - party slot 1 decodes and holds EVERY field of VH's record preset (VH_RECORD_PRESET of the run's spec, e.g.
    sprig-starter-v1: species 906 form, Lv5, Leafage/Scratch/Tail Whip with PP, stats, size bytes, Poke Ball, met Lv5),
    and slots 2-6 are empty (VH_RECORD_BLANK) - the same party VH's site_party() will demand at launch;
  - with --site: the site's main/backup equal the source save except the re-timed clock (field seconds + signature).
"""
import json
import re
import sys
from pathlib import Path
from struct import unpack_from

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
QA = Path('D:/Games/Paldea/pc-agent-20261114/private/unified-za-qa')
VH = Path('D:/Games/Paldea/temp/vh')
SIZES = {'u8': 1, 'u16': 2, 'u32': 4}


def preset_fields(text):
    """'u16:0x08=906,0x16=1,u32:0x10=135,...' -> [(offset, size, value)] (no prefix = one byte)."""
    out = []
    for item in text.split(','):
        m = re.fullmatch(r'(?:(u8|u16|u32):)?(0x[0-9a-fA-F]+)=(0x[0-9a-fA-F]+|\d+)', item.strip())
        if not m:
            raise ValueError(f'unreadable preset item {item!r}')
        out.append((int(m[2], 16), SIZES[m[1] or 'u8'], int(m[3], 0)))
    return out


def party(raw):
    import BO_check as base
    blk = bytes(base.party_block(raw, base.contract(), complete_slots=True))
    op, _ = base.pokemon_codec()
    return [op(blk[i * base.STRIDE:i * base.STRIDE + base.PREFIX]) for i in range(6)]


def _presets():
    """VH's record_presets() without importing VH (its module top runs env checks): read the dict literal."""
    import ast
    src = (HERE / 'VH_nemona.py').read_text(encoding='utf-8')
    fn = next(n for n in ast.parse(src).body if isinstance(n, ast.FunctionDef) and n.name == 'record_presets')
    ret = next(n for n in ast.walk(fn) if isinstance(n, ast.Return))
    return ast.literal_eval(ret.value)


def main(argv):
    import WF_site_save as WF
    label = next((a for a in argv if not a.startswith('--') and (argv.index(a) == 0 or argv[argv.index(a) - 1] != '--site')),
                 'vhn-9s00')
    site = argv[argv.index('--site') + 1] if '--site' in argv else None
    d = QA / label
    spec = json.loads((VH / f'{label}-spec.json').read_text(encoding='utf-8'))
    env = spec['env']
    bad = []
    receipt = json.loads((d / 'receipt.json').read_text(encoding='utf-8'))
    if not WF.run_ok(receipt):
        bad.append('receipt is not a clean run')
    main_ = d / 'save/save_0/main'
    raw = main_.read_bytes()
    at, clock, play, area = WF.save_state(raw)
    print(f'{label}: save area {area}, field clock {clock / 3600:.2f}h, play {play:.0f}s')
    if 'p1_wrlv' not in str(area):
        bad.append(f'saved area {area} is not p1_wrlv (the court)')
    log = d / 'game.log'
    if log.is_file() and main_.stat().st_mtime <= log.stat().st_ctime:
        bad.append('main save is not newer than the game log start (no autosave during the run?)')
    rows = party(raw)
    slot = int(env.get('VH_RECORD_SLOT', '0'))
    blank = [int(x) for x in env.get('VH_RECORD_BLANK', '').split(',') if x.strip()]
    one = rows[slot]
    if one is None:
        bad.append(f'party slot {slot + 1} does not decode')
    else:
        name = env.get('VH_RECORD_PRESET')
        import VQ_party_stats as PS                 # VQ96: the stat block is the game's to recompute on load
        fields = preset_fields(_presets()[name][1]) if name else []
        ident = [f for f in fields if not PS.in_stat_block(f[0], f[1])]
        miss = [(o, n, v, int.from_bytes(one[o:o + n], 'little')) for o, n, v in ident
                if int.from_bytes(one[o:o + n], 'little') != v]
        have, want = PS.stored(one), PS.computed(one)
        print(f'slot {slot + 1}: species {unpack_from("<H", one, 8)[0]} level {one[0x148]} moves '
              f'{list(unpack_from("<4H", one, 0x72))}; preset {name}: {len(ident) - len(miss)}/{len(ident)} identity '
              f'fields match; stats {have} vs computed {want} ({len(fields) - len(ident)} preset stat fields not compared)')
        for o, n, v, got in miss:
            bad.append(f'slot {slot + 1} 0x{o:x} (u{8 * n}) = {got}, preset wants {v}')
        if have != want:
            bad.append(f'slot {slot + 1} stats {have} are not the computed {want} (level/IV/EV/nature)')
    for i in blank:
        r = rows[i]
        if r is not None and unpack_from('<H', r, 8)[0] != 0:
            bad.append(f'party slot {i + 1} is not empty (species {unpack_from("<H", r, 8)[0]})')
    if site:
        s = QA / f'site-{site}'
        rec = json.loads((s / 'receipt.json').read_text(encoding='utf-8'))['site_save']
        smain = (s / 'save/save_0/main').read_bytes()
        if rec['source_label'] != label or rec['source_main_sha256'] != WF.sha(raw):
            bad.append(f'site-{site} was not captured from this save')
        if (s / 'save/save_0/backup').read_bytes() != smain:
            bad.append(f'site-{site} backup differs from its main')
        sat, sclock, splay, sarea = WF.save_state(smain)
        diff = [i for i, (x, y) in enumerate(zip(raw[:-32], smain[:-32])) if x != y]
        if len(raw) != len(smain) or any(not (sat <= i < sat + 4) for i in diff) or (splay, sarea) != (play, area):
            bad.append(f'site-{site} differs from the source beyond the clock field ({len(diff)} bytes)')
        if party(smain) != rows:
            bad.append(f'site-{site} party differs from the source')
        print(f'site-{site}: clock {sclock / 3600:.2f}h, ready frame {rec["ready_frame"]} (verified: {rec["ready_verified"]})')
    print('SITE SEED OK' if not bad else 'SITE SEED REFUSED:\n  ' + '\n  '.join(bad))
    if site and '--gate' in argv and not bad:      # VQ95: switches 'Play Paldea Teaser.cmd' to the daylight court start
        g = Path('D:/Games/Paldea/temp/vq/gates') / f'site-{site}.json'
        g.parent.mkdir(parents=True, exist_ok=True)
        g.write_text(json.dumps({'go': True, 'site': site, 'source': label, 'clock_h': round(sclock / 3600, 2),
                                 'by': 'VQ_site_check'}, indent=1), encoding='utf-8')
        print(f'gate written: {g} (delete it to switch the play route back)')
    return 0 if not bad else 1


if __name__ == '__main__':
    raise SystemExit(main(sys.argv[1:]))
