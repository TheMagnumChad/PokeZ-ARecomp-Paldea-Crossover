"""WJ r18: the ten blank form entries (WJ_forms_text_options.md) as two ready-to-mount text layers, so the user's
answer is one step from done. Both sit on the 03-c dex text layer (private/w12-03c-dex-01, bank common/zukan_comment_A)
and only touch the ten labels ZKN_COMMENT_A_<slot>_001 (placed the W17 way: existing label, else Z-A's stripped hole
msg_<md5(label)>, else appended).
  wj-forms-text-A-01  option A, all 11 languages: each form gets its base form's own line (ZKN_COMMENT_A_<slot>_000)
                      in the same language. No translation needed.
  wj-forms-text-B-01  option B, English only: the new original lines from WJ_forms_text_options.md, wrapped the way
                      Z-A's English entries wrap (<= 54 characters a line). The other 10 languages keep the 03-c file
                      (blank pages there) until translations exist.
A per-form mix (A for some, B for others) = one command: WJ_forms_text.py mix <slot:A|B,...>  -> wj-forms-text-mix-01.
Usage: WJ_forms_text.py build | check | mix 58:A,59:B,...
"""
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
import textwrap

sys.path.insert(0, str(Path(__file__).resolve().parent))
import W17_dex as w  # noqa: E402
from W17_msg import Msg, write_dat, write_tbl  # noqa: E402

PRIVATE = Path('D:/Games/Paldea/pc-agent-20261114/private')
SRC = PRIVATE / 'w12-03c-dex-01/mods/w17-sv-pokedex/romfs/ik_message/dat'
OPTIONS = Path(__file__).resolve().parent / 'WJ_forms_text_options.md'
FORMS = {'Hisuian Growlithe': 58, 'Hisuian Arcanine': 59, 'Hisuian Voltorb': 100, 'Hisuian Electrode': 101,
         'Hisuian Sneasel': 215, 'Hisuian Lilligant': 549, 'Hisuian Zorua': 570, 'Hisuian Zoroark': 571,
         'Hisuian Braviary': 628, 'Own Tempo Rockruff': 744}
BANK = 'common/zukan_comment_A'
WIDTH = 54


def option_b():
    rows = {}
    for line in OPTIONS.read_text(encoding='utf-8').splitlines():
        cells = [c.strip() for c in line.strip().strip('|').split('|')]
        if len(cells) == 3 and cells[0] in FORMS:
            rows[FORMS[cells[0]]] = cells[2].replace("'", '’')     # Z-A English uses the typographic apostrophe
    assert len(rows) == 10, rows
    return rows


def units(s):
    b = s.encode('utf-16-le')
    return tuple(int.from_bytes(b[i:i + 2], 'little') for i in range(0, len(b), 2)) + (0,)


def bank(lang):
    p = SRC / lang / BANK
    return Msg(p.with_suffix('.dat').read_bytes(), p.with_suffix('.tbl').read_bytes())


def layer(choice):
    """choice: {slot: 'A'|'B'} -> files {romfs rel: bytes}, report."""
    b_text, files, report = option_b(), {}, {}
    for lang in w.ZA_LANGS:
        if lang != 'English' and 'A' not in choice.values():
            continue
        m = bank(lang)
        labels, lines = list(m.labels), list(m.lines)
        index = {l: i for i, l in enumerate(labels)}
        holes = w.stripped_identity(m)
        done = []
        for slot, opt in sorted(choice.items()):
            target = f'ZKN_COMMENT_A_{slot:03}_001'
            if opt == 'A':
                base = m.get(f'ZKN_COMMENT_A_{slot:03}_000')
                assert base and not w.placeholder(base[0]), (lang, slot)
                line = base
            elif lang == 'English':
                line = (units('\n'.join(textwrap.wrap(b_text[slot], WIDTH))), 0)
            else:
                continue
            w.place(lines, labels, index, holes, target, line)
            done.append(target)
        rel = f'romfs/ik_message/dat/{lang}/{BANK}'
        files[rel + '.dat'], files[rel + '.tbl'] = write_dat(lines), write_tbl(labels + [m.max_label])
        back = Msg(files[rel + '.dat'], files[rel + '.tbl'])
        assert back.labels == labels and back.lines == lines and all(back.get(t) for t in done), lang
        report[lang] = len(done)
    return files, report


def out(name):
    return PRIVATE / name


def write(name, files, report, choice):
    for rel, body in files.items():
        (out(name) / rel).parent.mkdir(parents=True, exist_ok=True)
        (out(name) / rel).write_bytes(body)
    (out(name) / 'manifest.json').write_text(json.dumps({
        'layer': name, 'mounted': False, 'on_top_of': 'w12-03c-dex-01', 'choice': {str(k): v for k, v in choice.items()},
        'labels_set_per_language': report, 'files': {r: sha256(b).hexdigest() for r, b in files.items()}}, indent=1),
        encoding='utf-8')


VARIANTS = {'wj-forms-text-A-01': {s: 'A' for s in FORMS.values()},
            'wj-forms-text-B-01': {s: 'B' for s in FORMS.values()}}


def check(name, choice):
    m = json.loads((out(name) / 'manifest.json').read_text(encoding='utf-8'))
    files, report = layer(choice)
    assert m['files'] == {r: sha256(b).hexdigest() for r, b in files.items()}, name
    assert all(sha256((out(name) / r).read_bytes()).hexdigest() == h for r, h in m['files'].items()), name
    return {name: report}


if __name__ == '__main__':
    cmd = sys.argv[1] if len(sys.argv) > 1 else 'check'
    if cmd == 'mix':
        choice = {int(a): b for a, b in (x.split(':') for x in sys.argv[2].split(','))}
        assert set(choice) <= set(FORMS.values()) and set(choice.values()) <= {'A', 'B'}
        f, r = layer(choice)
        write('wj-forms-text-mix-01', f, r, choice)
        print(json.dumps(check('wj-forms-text-mix-01', choice)))
        sys.exit(0)
    for name, choice in VARIANTS.items():
        if cmd == 'build':
            write(name, *layer(choice), choice)
        print(json.dumps(check(name, choice)))
