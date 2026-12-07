"""WJ r24: option B of the ten blank form entries in all 11 languages -> private/wj-forms-text-B-02 (new label;
wj-forms-text-A-01 and -B-01 are unchanged). English from WJ_forms_text_options.md (exactly as B-01), the other 10
from WJ_forms_text_B_i18n.json (LATAM = Spanish, JPN = JPN_KANJI). Same placement as WJ_forms_text.layer (imported unchanged).
Wrapping follows Z-A's own entries in that language (measured from the 03-c bank, see WIDTH/LINES):
  Western: words, <= WIDTH characters;  Korean: words, <= 20;  Chinese: characters, <= 14, never a punctuation mark
  first on a line;  Japanese: phrases separated by U+3000, <= 18 visible characters.
A line count above Z-A's maximum for the language fails the build.
Usage: WJ_forms_text_b2.py build | check
"""
from hashlib import sha256
import json
from pathlib import Path
import sys
import textwrap

sys.path.insert(0, str(Path(__file__).resolve().parent))
import W17_dex as w                 # noqa: E402
from W17_msg import Msg, write_dat, write_tbl  # noqa: E402
import WJ_forms_text as F           # noqa: E402

NAME = 'wj-forms-text-B-02'
I18N = Path(__file__).resolve().parent / 'WJ_forms_text_B_i18n.json'
WIDTH = {'English': 54, 'French': 51, 'German': 50, 'Italian': 51, 'Spanish': 50, 'LATAM': 50, 'Korean': 20,
         'Simp_Chinese': 14, 'Trad_Chinese': 14, 'JPN': 18, 'JPN_KANJI': 18}
LINES = {'English': 3, 'French': 4, 'German': 4, 'Italian': 4, 'Spanish': 4, 'LATAM': 4, 'Korean': 3,
         'Simp_Chinese': 3, 'Trad_Chinese': 3, 'JPN': 3, 'JPN_KANJI': 3}
PUNCT = '，。、；：！？）」』'


def wrap(lang, text):
    n = WIDTH[lang]
    if lang in ('Simp_Chinese', 'Trad_Chinese'):
        out, cur = [], ''
        for ch in text:
            if len(cur) >= n and ch not in PUNCT:
                out.append(cur)
                cur = ''
            cur += ch
        return out + [cur]
    if lang in ('JPN', 'JPN_KANJI'):
        out, cur = [], ''
        for tok in text.split('　'):
            if cur and len(cur) + 1 + len(tok) > n:
                out.append(cur)
                cur = tok
            else:
                cur = f'{cur}　{tok}' if cur else tok
        return out + [cur]
    return textwrap.wrap(text, n)


def texts():
    t = json.loads(I18N.read_text(encoding='utf-8'))
    out = {'English': F.option_b()}
    for lang in w.ZA_LANGS:
        if lang != 'English':
            src = {'LATAM': 'Spanish', 'JPN': 'JPN_KANJI'}.get(lang, lang)     # as Z-A's own banks pair them
            out[lang] = {int(k): v for k, v in t[src].items()}
    return out


def layer():
    files, report, b = {}, {}, texts()
    for lang in w.ZA_LANGS:
        m = F.bank(lang)
        labels, lines = list(m.labels), list(m.lines)
        index = {l: i for i, l in enumerate(labels)}
        holes = w.stripped_identity(m)
        sizes = {}
        for slot in sorted(F.FORMS.values()):
            parts = wrap(lang, b[lang][slot])
            assert len(parts) <= LINES[lang], (lang, slot, parts)
            sizes[slot] = len(parts)
            w.place(lines, labels, index, holes, f'ZKN_COMMENT_A_{slot:03}_001', (F.units('\n'.join(parts)), 0))
        rel = f'romfs/ik_message/dat/{lang}/{F.BANK}'
        files[rel + '.dat'], files[rel + '.tbl'] = write_dat(lines), write_tbl(labels + [m.max_label])
        back = Msg(files[rel + '.dat'], files[rel + '.tbl'])
        assert back.labels == labels and back.lines == lines, lang
        report[lang] = sizes
    return files, report


def build():
    out = F.out(NAME)
    assert not out.exists(), 'new label only'
    files, report = layer()
    choice = {s: 'B' for s in F.FORMS.values()}
    F.write(NAME, files, {k: len(v) for k, v in report.items()}, choice)
    return report


def check():
    m = json.loads((F.out(NAME) / 'manifest.json').read_text(encoding='utf-8'))
    files, _ = layer()
    ok = m['files'] == {r: sha256(b).hexdigest() for r, b in files.items()} and all(
        sha256((F.out(NAME) / r).read_bytes()).hexdigest() == h for r, h in m['files'].items())
    return {'ok': ok, 'files': len(m['files'])}


if __name__ == '__main__':
    print(json.dumps(build() if (sys.argv[1:2] or ['check'])[0] == 'build' else check()))
