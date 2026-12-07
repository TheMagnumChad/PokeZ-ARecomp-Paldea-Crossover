"""WA item icon builder v5 = v4 (W19 icon names padded) with the converter swapped to WA_za_item_style3 (smooth outline
cut fitted on the 197 same-id pairs, gaps/crumbs in the cut band filled from adjacent paint; no light or dark fringe).
WA_item_build3/4 and WA_za_item_style2 are unchanged.
  <project python> -B WA_item_build5.py --out <dir> --w19 <W19_item_slots.json> [--picnic <map>] [--families tm,...]
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import WA_item_build3 as B3
import WA_item_build4 as B4          # patches B3.rows (4-digit icon names)
import WA_za_item_style3 as Z3

B3.Z = Z3

if __name__ == '__main__':
    try:
        import WA_stage_icons as S
        S._low_priority()
    except Exception:
        pass
    exec(compile(Path(B3.__file__).read_text(encoding='utf-8').split("if __name__ == '__main__':")[1].replace('\n    ', '\n'),
                 B3.__file__, 'exec'), {**vars(B3), '__name__': 'main'})
