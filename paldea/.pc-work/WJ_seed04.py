"""WJ r24: private QA seed wj-dex-seen-04 = wj-dex-seen-03's forms + Sneasler (slot 903, form 0) seen + caught, for the
time-05 habitat proof (wj-dex-10). Same signed-record edit as WJ_seed.py (imported unchanged; -01..-03 untouched).
Usage: WJ_seed04.py [make|verify]
"""
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import WJ_seed as s  # noqa: E402

NAME = 'wj-dex-seen-04'
s.SEEDS[NAME] = {**s.SEEDS['wj-dex-seen-03'], 903: 0b1}

if __name__ == '__main__':
    if sys.argv[1:2] == ['make']:
        s.make(NAME)
    print(json.dumps({'seed': NAME, 'main_sha256': s.verify(NAME)}))
