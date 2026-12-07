"""WJ r26: wj-forms-text-B-04 = B-03 (ten form entries, option B) + Mosslax (Snorlax form 1, ZKN_COMMENT_A_143_001) in
11 languages. English is the owner's text verbatim (WJ_forms_text_mosslax_i18n.json); the other ten are WJ translations
pending native review. Before: every language showed W18's English line "It has slept in one spot for so long that moss
and grass have rooted all over its body. It draws nutrients from the soil while it naps." with no line breaks.
Same placement/wrapping as WJ_forms_text_b2 (imported; B-02/B-03 unchanged). The owner text wraps to 4 English lines
(stock English never exceeds 3; stock French/German use 4), so Mosslax may use 4 lines in every language (the ten B entries keep their old limits, asserted).
Usage: WJ_forms_text_b4.py build | check
"""
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import WJ_forms_text_b3  # noqa: E402,F401  (B-03 text json)
import WJ_forms_text_b2 as B  # noqa: E402
import WJ_forms_text as F  # noqa: E402

MOSSLAX = 143
B.NAME = 'wj-forms-text-B-04'
MI = json.loads((Path(__file__).resolve().parent / 'WJ_forms_text_mosslax_i18n.json').read_text(encoding='utf-8'))
_texts, _wrap = B.texts, B.wrap
F.FORMS = {**F.FORMS, 'Mosslax': MOSSLAX}


def texts():
    t = _texts()
    for lang in t:
        t[lang][MOSSLAX] = MI[{'LATAM': 'Spanish', 'JPN': 'JPN_KANJI'}.get(lang, lang)]
    return t


B.texts = texts
B.LINES = {k: max(v, 4) for k, v in B.LINES.items()}   # 4 for Mosslax; the ten stay <= their old limit (asserted)
B.EN_TEN_MAX = 3      # the ten B entries stay within 3 English lines (checked below)


def check_lines():
    t = texts()
    return {lang: {s: len(B.wrap(lang, v)) for s, v in t[lang].items()} for lang in t}


if __name__ == '__main__':
    c = check_lines()
    old = {'English': 3, 'Korean': 3, 'Simp_Chinese': 3, 'Trad_Chinese': 3, 'JPN': 3, 'JPN_KANJI': 3}
    assert all(n <= old.get(l, 4) for l in c for s, n in c[l].items() if s != MOSSLAX), c
    print(json.dumps(B.build() if (sys.argv[1:2] or ['check'])[0] == 'build' else B.check()))
