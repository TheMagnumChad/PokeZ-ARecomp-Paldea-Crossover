"""WJ r26: wj-forms-text-B-03 = B-02 with one fix: the Korean Own Tempo Rockruff line named the species "암편"; the
game's Korean name is "암멍이" (SV monsname). Text from WJ_forms_text_B_i18n_03.json (B-02's json is unchanged, so B-02
still checks). Same code as WJ_forms_text_b2 (imported, constants swapped).
Usage: WJ_forms_text_b3.py build | check
"""
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import WJ_forms_text_b2 as B   # noqa: E402

B.NAME = 'wj-forms-text-B-03'
B.I18N = Path(__file__).resolve().parent / 'WJ_forms_text_B_i18n_03.json'

if __name__ == '__main__':
    print(json.dumps(B.build() if (sys.argv[1:2] or ['check'])[0] == 'build' else B.check()))
