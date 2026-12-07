"""WJ r26: private QA seed wj-dex-seen-05 = wj-dex-seen-04 + Voltorb (slot 100) forms 0-1 seen + caught (normal and
Hisuian), for the form-text proof wj-forms-01. Same signed-record edit as WJ_seed.py (imported unchanged; -01..-04 untouched).
Usage: WJ_seed05.py [make|verify]
"""
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import WJ_seed04  # noqa: E402,F401  (registers wj-dex-seen-04)
import WJ_seed as s  # noqa: E402

NAME = 'wj-dex-seen-05'
s.SEEDS[NAME] = {**s.SEEDS['wj-dex-seen-04'], 100: 0b11}

if __name__ == '__main__':
    if sys.argv[1:2] == ['make']:
        s.make(NAME)
    print(json.dumps({'seed': NAME, 'main_sha256': s.verify(NAME)}))
