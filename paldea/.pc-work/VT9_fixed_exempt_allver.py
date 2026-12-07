"""VT9: twin of the XT_wild-05 job (XT_fixed_exempt job) for a -04 built from the ALL-VERSIONS BJ gifts (04h).

XT_fixed_exempt.py:18 and XT_fixed_check.py:16 both read w13/fixed-gifts-01. On a -04 merged from fixed-gifts-02-allver
the spn_bj_/ect_bj_ ids follow the new merge-row order. With the old file, the exemption would move the wrong rows,
and the 393-row gate would compare against the old set. This runs both with BJ -> w13/fixed-gifts-02-allver
(in memory; neither file is edited).

  python -B VT9_fixed_exempt_allver.py job [SRC DST]     default xt-wild-paldea-04 -> xt-wild-paldea-05 (as XT_wild-05)
  python -B VT9_fixed_exempt_allver.py check             the replacements apply (no build)
"""
import subprocess
import sys
import types
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
OLD, NEW = "'w13/fixed-gifts-01", "'w13/fixed-gifts-02-allver"


def load(name):
    src = (HERE / name).read_text(encoding='utf-8')
    assert src.count(OLD) == 1, f'{name} changed'
    m = types.ModuleType(name[:-3] + '_vt9')
    m.__file__ = str(HERE / name)
    exec(compile(src.replace(OLD, NEW).replace("if __name__ == '__main__':", 'if False:'), m.__name__, 'exec'), m.__dict__)
    return m


def fixcheck(dst, out):
    c = load('XT_fixed_check.py')
    rep = c.main(dst, out)
    if rep['result'].get('ok', 0) != rep['merge_rows']:
        print('FAIL: fixed rows not at SV species/level/position:', [b['id'] for b in rep['bad']][:10])
        return 1
    return 0


def job(src='xt-wild-paldea-04', dst='xt-wild-paldea-05'):
    allver = Path('D:/Games/Paldea/pc-agent-20261114/private/w13/fixed-gifts-02-allver/compass-merge-rows.json')
    assert allver.is_file(), 'vt7-bj-allver-01 output missing'
    load('XT_fixed_exempt.py').apply(src, dst)
    a = subprocess.run([sys.executable, '-B', 'XT_version_check.py', dst], cwd=HERE).returncode
    b = fixcheck(dst, f'D:/Games/Paldea/temp/xt/fixed-check-{dst}.json')
    print('version check', 'PASS' if not a else 'FAIL', '; fixed check', 'PASS' if not b else 'FAIL')
    sys.exit(1 if a or b else 0)


if __name__ == '__main__':
    a = sys.argv[1:]
    if a == ['check']:
        load('XT_fixed_exempt.py'), load('XT_fixed_check.py')
        print('VT9 fixed-exempt twin replacements apply')
    elif a[:1] == ['job']:
        job(*a[1:3])
    else:
        raise SystemExit(__doc__)
