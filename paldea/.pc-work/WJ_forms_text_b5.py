"""WJ r27: wj-forms-text-B-05 = B-04 with Mosslax's entry revised (WJ_forms_text_mosslax_i18n_05.json; B-04's json is
unchanged, so B-04 still checks):
  * English: the owner's apostrophe in "It's" set to Z-A's typographic ’ (as every stock entry); wording unchanged;
  * Japanese / Korean: "a sort of" restored (一種の / 일종의) within 4 lines.
Same code as WJ_forms_text_b4 (imported, text json swapped).
Usage: WJ_forms_text_b5.py build | check
"""
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import WJ_forms_text_b4 as M   # noqa: E402
import WJ_forms_text_b2 as B   # noqa: E402

B.NAME = 'wj-forms-text-B-05'
M.MI = json.loads((Path(__file__).resolve().parent / 'WJ_forms_text_mosslax_i18n_05.json').read_text(encoding='utf-8'))

if __name__ == '__main__':
    c = M.check_lines()
    old = {'English': 3, 'Korean': 3, 'Simp_Chinese': 3, 'Trad_Chinese': 3, 'JPN': 3, 'JPN_KANJI': 3}
    assert all(n <= old.get(l, 4) for l in c for s, n in c[l].items() if s != M.MOSSLAX), c
    assert all(c[l][M.MOSSLAX] <= 4 for l in c), {l: c[l][M.MOSSLAX] for l in c}
    print(json.dumps(B.build() if (sys.argv[1:2] or ['check'])[0] == 'build' else B.check()))
