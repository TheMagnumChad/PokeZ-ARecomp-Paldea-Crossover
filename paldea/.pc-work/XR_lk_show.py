"""XR: print decoded .tralk files (W24_secondary codec). Read-only. Usage: XR_lk_show.py path.tralk [...]"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import W24_secondary as S  # noqa: E402
S.SCHEMA['lk_root'].update({5: S.F32, 6: S.F32})
S.SCHEMA['lk_entry'].update({14: S.F32, 15: S.F32, 20: S.F32})  # Pokemon look-at slots (types inferred)
for p in sys.argv[1:]:
    d = S.decode(Path(p).read_bytes(), 'lk_root')
    print('==', Path(p).name, {k: v for k, v in d.items() if k != 4})
    for e in d.get(4, []):
        print('  ', {k: (tuple(round(x, 3) for x in v) if isinstance(v, (tuple, list)) and v and isinstance(v[0], float) else (round(v, 3) if isinstance(v, float) else v)) for k, v in sorted(e.items())})
