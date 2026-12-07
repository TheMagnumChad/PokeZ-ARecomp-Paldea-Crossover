"""XN round 42: check for XN_patches_r42/XN_w24_ws.patch (W24 side, NOT applied): the w24-full-cast set keyed by the
player's SV copy, so two installs on one PC do not share private/w24/chars3g-full-02. Static: the patch is applied to a
scratch copy of the three files under D:/Games/Paldea/temp/xn/w24ws-check/ and the patched converter is only imported
(module top level: no pack is read or written).
    XN_w24_ws_check.py        -> JSON: git apply --check, ROOT per case, W21 step + marker keyed
Cases: no --ws = the sealed path unchanged; Violet / Scarlet {ws} = two different folders under w24/sv-sources/;
a malformed --ws and --ws without W24_C3_OUT are refused; --ws is removed from argv before the converter's own parsing.
"""
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
PATCH = HERE / 'XN_patches_r42' / 'XN_w24_ws.patch'
FILES = ('W24_convert3.py', 'W21_install.py', 'W21_steps.json')
GIT = ['git', '-c', 'protocol.allow=never']
VIOLET, SCARLET = 'sv-sources/violet-' + 'a' * 24 + '/', 'sv-sources/scarlet-' + 'b' * 24 + '/'


def scratch():
    from XN_guard import scratch as guard
    root = guard(Path('D:/Games/Paldea/temp/xn/w24ws-check'))
    if root.exists():
        for f in FILES:                                   # only files this script created; no tree removal
            (root / '.pc-work' / f).unlink(missing_ok=True)
    (root / '.pc-work').mkdir(parents=True, exist_ok=True)
    for f in FILES:
        shutil.copyfile(HERE / f, root / '.pc-work' / f)
    return root


def root_of(code_dir, argv, out='chars3g-full-02'):
    env = dict(os.environ, GIT_NO_LAZY_FETCH='1', PYTHONIOENCODING='utf-8', PYTHONDONTWRITEBYTECODE='1',
               W24_C3_REV='04', W24_C3_EXTRA='1', W24_OS_SVFILL='1')
    env.pop('W24_C3_OUT', None)
    if out:
        env['W24_C3_OUT'] = out
    prog = ('import sys; sys.argv = %r; sys.path[:0] = [%r, %r]; import W24_convert3 as C; '
            'print(C.ROOT.as_posix()); print(sys.argv)') % (argv, str(code_dir), str(HERE))
    r = subprocess.run([sys.executable, '-B', '-c', prog], env=env, capture_output=True, text=True, cwd=str(HERE))
    if r.returncode:
        return {'error': (r.stderr.strip().splitlines() or ['?'])[-1][:160]}
    root, rest = r.stdout.strip().splitlines()[-2:]
    return {'root': root, 'argv_after': rest}


def main():
    env = dict(os.environ, GIT_NO_LAZY_FETCH='1')
    repo = HERE.parent
    ok_repo = subprocess.run(GIT + ['apply', '--check', str(PATCH)], cwd=repo, env=env).returncode == 0
    root = scratch()
    ok_copy = subprocess.run(GIT + ['apply', str(PATCH)], cwd=root, env=env).returncode == 0
    code = root / '.pc-work'
    res = {'apply_check_repo': ok_repo, 'applied_to_scratch': ok_copy,
           'plain': root_of(code, ['W24_convert3.py', 'all']),
           'violet': root_of(code, ['W24_convert3.py', 'all', '--limit', '260', '--ws', VIOLET]),
           'scarlet': root_of(code, ['W24_convert3.py', 'all', '--limit', '260', '--ws', SCARLET]),
           'bad_ws': root_of(code, ['W24_convert3.py', 'all', '--ws', '../elsewhere/']),
           'ws_without_out': root_of(code, ['W24_convert3.py', 'all', '--ws', VIOLET], out=None),
           'unpatched_plain': root_of(HERE, ['W24_convert3.py', 'all'])}
    steps = json.loads((code / 'W21_steps.json').read_bytes())
    steps = steps['steps'] if isinstance(steps, dict) else steps
    st = next(s for s in steps if s['id'] == 'w24-full-cast')
    res['w21_output'] = st['outputs'][0]['path']
    res['w21_build_ws_args'] = sum(c[-2:] == ['--ws', '{ws}'] for c in st['build'])
    res['w21_marker_keyed'] = "f'w24/{ws}chars3g-full-02/ko-verified'" in (code / 'W21_install.py').read_text(encoding='utf-8')
    res['passed'] = bool(
        ok_repo and ok_copy and res['plain'].get('root') == res['unpatched_plain'].get('root')
        and res['violet'].get('root', '').endswith('/w24/' + VIOLET + 'chars3g-full-02')
        and res['scarlet'].get('root', '').endswith('/w24/' + SCARLET + 'chars3g-full-02')
        and res['violet'].get('root') != res['scarlet'].get('root')
        and '--ws' not in res['violet'].get('argv_after', '--ws')
        and 'error' in res['bad_ws'] and 'error' in res['ws_without_out']
        and res['w21_output'] == 'w24/{ws}chars3g-full-02' and res['w21_build_ws_args'] == 5 and res['w21_marker_keyed'])
    return res


if __name__ == '__main__':
    print(json.dumps(main(), indent=1))
