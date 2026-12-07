"""XR18: the fresh full W12 post pass (XR_w12_postall, all species, all forms) read from the store pin through a
junction view made by XR_w12_postset2 (its self-test runs first; nothing is written under shared-build), then:
  1. byte-compare of Set 1's first-area pass (private/<name>-set1t, built 23:02 from the verified pin) against it;
  2. the full pass against today's staged layers (private/<name>), to settle the 3 look-at (.tralk) differences;
  3. the 9 output layers (real folders, junction-checked) are moved to D:/Games/Paldea/temp/xr/xr18/full/.
Proof JSON: D:/Games/Paldea/temp/xr/xr18/postfull-proof.json. Exit 0 = Set 1 equals the full pass.
Run with W12_env.PYTHON (Blender python), as a slot spec (heavy pass; never beside the queue)."""
import contextlib, io, json, os, sys
from pathlib import Path
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import XR_w12_postset2 as PS  # noqa: E402

PIN = 'D:/Games/Paldea/shared-build/store/w12-sv-pokemon@e83ebd8ddf'
R = Path('D:/Games/Paldea/pc-agent-20261114/private')
OUT = Path('D:/Games/Paldea/temp/xr/xr18')
TAG = 'xf18'


def cmp(tag, suffix, pre):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        ok = PS.compare_full(tag, suffix, pre)
    print(buf.getvalue())
    return ok, buf.getvalue()


def main():
    for n in PS.NAMES:
        assert (R / f'{n}-set1t').is_dir(), f'set pass layer missing: {n}-set1t'
        assert not (OUT / 'full' / f'{n}-{TAG}').exists(), f'already moved: {n}-{TAG}'
    if not all((R / f'{n}-{TAG}').is_dir() for n in PS.NAMES):      # resumable: a finished pass is not rerun
        for n in PS.NAMES:
            if is_real(R / f'{n}-{TAG}'):
                PS.unview(R / f'{n}-{TAG}')                           # partial pass from a killed run (own folders)
        PS.main(['--mod', PIN, '--tag', TAG, '--species', 'all', '--forms'])
    set_ok, set_txt = cmp('set1t', f'-{TAG}', PS.species('first'))
    stg_ok, stg_txt = cmp(TAG, '', PS.species('all', PIN))
    (OUT / 'full').mkdir(parents=True, exist_ok=True)
    for n in PS.NAMES:
        src = R / f'{n}-{TAG}'
        assert is_real(src), f'not a real folder, not moved: {src}'
        os.rename(src, OUT / 'full' / src.name)
    (OUT / 'postfull-proof.json').write_text(json.dumps({
        'pin': PIN, 'tag': TAG, 'moved_to': str(OUT / 'full'),
        'set1_vs_full': {'pass': set_ok, 'detail': set_txt}, 'full_vs_staged': {'pass': stg_ok, 'detail': stg_txt}}, indent=1))
    print('SET1 vs FULL', 'PASS' if set_ok else 'FAIL', '| FULL vs STAGED', 'PASS' if stg_ok else 'FAIL')
    return 0 if set_ok else 1


def is_real(p):
    return p.is_dir() and not PS.is_junction(p)


if __name__ == '__main__':
    raise SystemExit(main())
