"""WJ r18: edition-correct proper nouns in WJ text layers (user rule: no version-exclusive wording; a Violet owner never
reads Scarlet's names and the reverse).

Cause: SV keeps edition variants as label pairs <base>_A (Scarlet) / <base>_B (Violet) (e.g.
PLACENAME_subarea_c01school_02_A 'Naranja Academy' / _B 'Uva Academy'); the unsuffixed base holds a runtime
[VAR] tag. CT's habitat builder (not WJ's) keeps every printable marker, so both academy markers exist and the
nearest-marker pick wrote the _A name into Violet lines.
Fix here: per language, every (_A, _B) pair from SV's own banks (place_name, ymap_place_name, trname, plus any other
common bank given) whose texts differ: in WJ text layers the other edition's text is replaced by the player's
edition's text (W17_edition: the player's copy decides). Sweep = count every other-edition text in a layer.
  WJ_edition_text.py sweep                   counts in every WJ text layer
  WJ_edition_text.py build | check           wj-habitat-time-04 = wj-habitat-time-03 with the replacements
"""
from hashlib import sha256
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import W17_dex as w  # noqa: E402
from W17_msg import Msg, write_dat, write_tbl  # noqa: E402

PRIVATE = Path('D:/Games/Paldea/pc-agent-20261114/private')
BANKS = ('place_name', 'ymap_place_name', 'trname', 'monsname')
SRC = PRIVATE / 'wj-habitat-time-03'
OUT = PRIVATE / 'wj-habitat-time-04'
LAYERS = {'wj-habitat-time-03': (SRC / 'romfs', ['pokedex']),
          'w17-dex-order-01': (PRIVATE / 'w17-dex-order-01/mods/w17-dex-order/romfs', ['pokedex'])}
CACHE = Path('D:/Games/Paldea/temp/wj/edition-pairs.json')


def edition():
    import W17_edition
    return W17_edition.from_env()


def pairs():
    """{lang: [{'base', 'A', 'B'}]} from SV's own banks (cached; the cache records the SV paths read)."""
    if CACHE.is_file():
        return json.loads(CACHE.read_text(encoding='utf-8'))['pairs']
    from W4V_layers import violet
    paths = [f'message/dat/{sv}/common/{b}.{e}' for sv in set(w.SV_LANG.values()) for b in BANKS for e in ('dat', 'tbl')]
    got = violet(paths, limit=256 << 20)
    out = {}
    for lang, sv in w.SV_LANG.items():
        rows = []
        for b in BANKS:
            dat, tbl = got.get(f'message/dat/{sv}/common/{b}.dat'), got.get(f'message/dat/{sv}/common/{b}.tbl')
            if not dat:
                continue
            m = Msg(dat, tbl)
            for label in m.labels:
                if label.endswith('_A') and label[:-2] + '_B' in m.index:
                    a, bb = m.text(label), m.text(label[:-2] + '_B')
                    if a and bb and a != bb and a.isprintable() and bb.isprintable():
                        rows.append({'bank': b, 'base': label[:-2], 'A': a, 'B': bb})
        out[lang] = rows
    CACHE.write_text(json.dumps({'banks': BANKS, 'pairs': out}, ensure_ascii=False, indent=1), encoding='utf-8')
    return out


def swaps(lang, ed=None):
    own, other = ('B', 'A') if (ed or edition()) == 'violet' else ('A', 'B')
    seen, out = set(), []
    for p in sorted(pairs()[lang], key=lambda p: -len(p[other])):      # longest first
        if p[other] not in seen:
            seen.add(p[other])
            out.append((p[other], p[own]))
    return out


def units(s):
    b = s.encode('utf-16-le')
    return tuple(int.from_bytes(b[i:i + 2], 'little') for i in range(0, len(b), 2))


def fix_bank(m, lang, ed=None):
    lines, changed = list(m.lines), []
    for i, label in enumerate(m.labels):
        t = m.text(label)
        if not t:
            continue
        new = t
        for other, own in swaps(lang, ed):
            new = new.replace(other, own)
        if new != t:
            lines[i] = (units(new) + (0,), lines[i][1])
            changed.append([label, t, new])
    return lines, changed


def sweep(ed=None):
    report = {}
    for name, (root, banks) in LAYERS.items():
        for lang in w.ZA_LANGS:
            for b in banks:
                rel = Path('ik_message/dat') / lang / 'common' / b
                if not (root / f'{rel}.dat').is_file():
                    continue
                m = Msg((root / f'{rel}.dat').read_bytes(), (root / f'{rel}.tbl').read_bytes())
                _, changed = fix_bank(m, lang, ed)
                if changed:
                    report.setdefault(name, {})[lang] = changed
    return report


def build_files(ed=None):
    files, changed = {}, {}
    for lang in w.ZA_LANGS:
        rel = f'ik_message/dat/{lang}/common/pokedex'
        m = Msg((SRC / 'romfs' / f'{rel}.dat').read_bytes(), (SRC / 'romfs' / f'{rel}.tbl').read_bytes())
        lines, ch = fix_bank(m, lang, ed)
        files[f'romfs/{rel}.dat'], files[f'romfs/{rel}.tbl'] = write_dat(lines), write_tbl(list(m.labels) + [m.max_label])
        back = Msg(files[f'romfs/{rel}.dat'], files[f'romfs/{rel}.tbl'])
        assert back.labels == m.labels and back.lines == lines, lang
        changed[lang] = ch
    files['changed.json'] = json.dumps(changed, ensure_ascii=False, indent=1).encode('utf-8')
    return files, {'edition': ed or edition(), 'changed': {k: len(v) for k, v in changed.items()}}


def build():
    files, info = build_files()
    for rel, body in files.items():
        (OUT / rel).parent.mkdir(parents=True, exist_ok=True)
        (OUT / rel).write_bytes(body)
    (OUT / 'manifest.json').write_text(json.dumps({'layer': OUT.name, 'on_top_of': SRC.name, 'mounted': False, **info,
                                                   'files': {r: sha256(b).hexdigest() for r, b in files.items()}},
                                                  indent=1), encoding='utf-8')
    return info


def check():
    m = json.loads((OUT / 'manifest.json').read_text(encoding='utf-8'))
    files, info = build_files(m['edition'])
    assert all(sha256((OUT / r).read_bytes()).hexdigest() == h == sha256(files[r]).hexdigest() for r, h in m['files'].items())
    return {'ok': True, **info}


if __name__ == '__main__':
    cmd = sys.argv[1] if len(sys.argv) > 1 else 'check'
    if cmd == 'sweep':
        r = sweep()
        print(json.dumps({n: {l: len(v) for l, v in d.items()} for n, d in r.items()}, ensure_ascii=False))
        sys.exit(0)
    if cmd == 'build':
        build()
    print(json.dumps(check(), ensure_ascii=False))
