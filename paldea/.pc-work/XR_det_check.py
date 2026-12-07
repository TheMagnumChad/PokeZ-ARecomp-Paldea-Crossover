"""XR20: interpreter / numpy-version determinism check of the XR writers (D:/Games/Paldea/temp/xr/request-xw-float-determinism.md).
Each case builds a small output (3 species, or the step's fixed set) under a test name in private/, hashes every file,
then deletes that test folder (junction-checked, XR_w12_postset2.unview). Run once per interpreter:
  <python> XR_det_check.py LABEL [case,...]    -> D:/Games/Paldea/temp/xr/xr20/det-LABEL.json
  XR_det_check.py compare LABEL_A LABEL_B      -> per case: identical / differing files (+ first float diffs for trmtr)
Cases build with the current XR scripts through XR_owned.py (--sub renames the output)."""
import hashlib, json, os, subprocess, sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
PRIV = Path('D:/Games/Paldea/pc-agent-20261114/private')
OUT = Path('D:/Games/Paldea/temp/xr/xr20')
F3 = 'pm1010_00_00,pm1016_00_00,pm0909_00_00'
CASES = {   # name: (outputs, XR_owned args)
    'rim': (['xr-det-rim'], ['XR_rim_geo.py', 'build', 'xr-det-rim', F3]),
    'masks': (['xr-det-masks'], ['XR_det_masks.py', 'xr-det-masks', 'pm0027_00_00,pm0043_00_00,pm1016_00_00']),
    'gloss': (['xr-det-gloss'], ['--sub', "'b': 'xr-mat-gloss-01'='b': 'xr-det-gloss'", 'XR_mat_classes.py', 'b', 'pm0049_00_00,pm0072_00_00,pm0239_00_00']),
    'metal': (['xr-det-metal'], ['--sub', "'c': 'xr-mat-metal-01'='c': 'xr-det-metal'", 'XR_mat_classes.py', 'c', 'pm0081_00_00,pm0193_00_00,pm0243_00_00']),
    'tint': (['xr-det-tint'], ['XR_mat_tint.py', 'xr-det-tint', *F3.split(',')]),
    'rimspec': (['xr-det-rimspec'], ['XR_mat_rimspec.py', 'xr-det-rimspec', *F3.split(',')]),
    'glow': (['xr-det-glow'], ['--sub', 'xr-mat-glow-01=xr-det-glow', 'XR_mat_glow2.py']),
    'interact': (['xr-det-interact', 'xr-det-interact-03c'], ['--sub', 'xr-interact-01=xr-det-interact', 'XR_interact.py']),
    'quaxly-lookat-off': (['xr-det-qlo'], ['XR_lookat_off.py', 'pm1016_00_00', 'xr-det-qlo']),
    'quaxly-head': (['xr-det-qhead'], ['XR_head_lookat.py', 'xr-w12-cfg-02', 'pm1016_00_00', '0', 'xr-det-qhead']),
    'post-v1': (None, ['XR_w12_postset2.py', '--mod', 'D:/Games/Paldea/shared-build/store/w12-sv-pokemon@e83ebd8ddf', '--tag', 'det1', '--species', 'pm1010,pm1013,pm1016,pm0187,pm0278,pm0418,pm0909,pm1019,pm1022,pm1024,pm1058,pm0913,pm1061', '--forms']),
    'post-v2': (None, ['XR_w12_postset2.py', '--mod', 'D:/Games/Paldea/shared-build/store/w12-sv-pokemon@e83ebd8ddf', '--tag', 'det2', '--species', 'pm1010,pm1013,pm1016,pm0187,pm0278,pm0418,pm0909,pm1019,pm1022,pm1024,pm1058,pm0913,pm1061', '--forms', '--eyes2']),
}


def outputs(case):
    o, args = CASES[case]
    if o is not None:
        return o
    import XR_w12_postset2 as PS
    tag = args[args.index('--tag') + 1]
    return [f'{n}-{tag}' for n in PS.NAMES]


def run(label, cases):
    from XR_w12_postset2 import unview, is_junction
    res = {'python': sys.version.split()[0], 'numpy': __import__('numpy').__version__}
    for c in cases:
        outs = outputs(c)
        for o in outs:
            assert not (PRIV / o).exists(), f'{o} exists: remove it first'
        p = subprocess.run([sys.executable, '-B', 'XR_owned.py', *CASES[c][1]], cwd=HERE, capture_output=True, text=True, timeout=3000)
        files = {}
        for o in outs:
            r = PRIV / o
            if r.is_dir():
                assert not is_junction(r), r
                for f in sorted(r.rglob('*')):
                    if f.is_file() and not f.name.endswith('.json'):
                        files[f'{o}/{f.relative_to(r).as_posix()}'] = hashlib.sha256(f.read_bytes()).hexdigest()
                keep = OUT / 'det-out' / label / o            # kept for float diffs; real folder moved, not copied
                keep.parent.mkdir(parents=True, exist_ok=True)
                if keep.exists():
                    unview(keep)
                os.rename(r, keep)
        res[c] = {'rc': p.returncode, 'files': files, 'err': p.stderr[-400:] if p.returncode else ''}
        print(c, 'rc', p.returncode, len(files), 'files', res[c]['err'][-200:].replace('\n', ' | '))
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f'det-{label}.json').write_text(json.dumps(res, indent=1))


def compare(a, b):
    A, B = (json.loads((OUT / f'det-{x}.json').read_text()) for x in (a, b))
    print(a, A['python'], A['numpy'], '|', b, B['python'], B['numpy'])
    rep = {}
    for c in CASES:
        if c not in A or c not in B:
            continue
        fa, fb = A[c]['files'], B[c]['files']
        diff = sorted(k for k in set(fa) | set(fb) if fa.get(k) != fb.get(k))
        rep[c] = {'rc': [A[c]['rc'], B[c]['rc']], 'files': [len(fa), len(fb)], 'differ': diff}
        print(f'{c:18} rc {A[c]["rc"]}/{B[c]["rc"]} files {len(fa)}/{len(fb)} differ {len(diff)}', diff[:3])
    (OUT / f'det-compare-{a}-{b}.json').write_text(json.dumps(rep, indent=1))


if __name__ == '__main__':
    a = sys.argv[1:]
    compare(a[1], a[2]) if a[0] == 'compare' else run(a[0], a[1].split(',') if len(a) > 1 else list(CASES))
