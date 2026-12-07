"""XW: write the composed mh-82 runtime/services/fs.c (mh-79 -> 79b -> 80 -> 81 -> 84 -> 82, each label's own prepared())
to D:/Games/Paldea/temp/xw/fs-mh82.c, read-only otherwise (no compile, no build). Slow: M.prepared('mh-79') recomposes."""
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True

if __name__ == '__main__':
    import MH_build as M
    import MH_mh79b_gamebuild as A0, MH_mh80_present as A, MH_mh81_trace as B, MH_mh84_trace as C, MH_mh82_fs as F
    for n in ('mh-79', 'mh-79b', 'mh-80', 'mh-81', 'mh-84', 'mh-82'):
        if n not in M.LINK_RENAME_LABELS:
            M.LINK_RENAME_LABELS = M.LINK_RENAME_LABELS + (n,)
    t0 = time.monotonic()
    with M.quiet():
        x = M.prepared('mh-79')
    print('mh-79', round(time.monotonic() - t0), flush=True)
    for name, f in (('79b', A0.P.prepared), ('80', A.prepared), ('81', B.prepared), ('84', C.prepared), ('82', F.P.prepared)):
        try:
            with M.quiet():
                x = f(M, x)
        except Exception as e:   # (a module's own compose check) keep the last good fs.c
            print(name, 'FAILED', type(e).__name__, str(e)[:200], flush=True)
            break
        unit = next(u for u in x[1] if u.endswith('services/fs.c'))
        Path(f'D:/Games/Paldea/temp/xw/fs-mh{name.replace("mh-", "")}.c').write_bytes(x[1][unit])
        print(name, round(time.monotonic() - t0), flush=True)
    print('done')
