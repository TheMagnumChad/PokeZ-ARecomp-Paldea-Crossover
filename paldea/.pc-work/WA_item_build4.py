"""WA item icon builder v4 = v3 (WA_item_build3.py, unchanged) with W19 icon names normalised to SV/Z-A's 4-digit form
(W19 rows carry e.g. 'item_112'; the files are item_0112). Low priority, one worker.
  <project python> -B WA_item_build4.py --out <dir> --w19 <W19_item_slots.json> [--picnic <map>] [--families tm,...]
"""
import json, re, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import WA_item_build3 as B3

_rows = B3.rows


def pad(name):
    m = re.fullmatch(r'item_(\d+)', name)
    return f'item_{int(m.group(1)):04d}' if m else name


def rows(w19, picnic=None, families=None):
    out = _rows(w19, picnic, families)
    for r in out:
        r['sv_icon'] = pad(r['sv_icon'])
    return out


B3.rows = rows

if __name__ == '__main__':
    try:
        import WA_stage_icons as S
        S._low_priority()
    except Exception:
        pass
    sys.argv[0] = B3.__file__
    exec(compile(Path(B3.__file__).read_text(encoding='utf-8').split("if __name__ == '__main__':")[1].replace('\n    ', '\n'),
                 B3.__file__, 'exec'), {**vars(B3), '__name__': 'main'})
