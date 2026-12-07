"""VT8: twin of the queued XT_wild-04g job that reads the REBUILT (all-versions) BJ gifts. No XT/PW/BJ file is edited.

The 04g job (XT_wild04_gated -> XT_ao_rules.rebuild) runs PW_compass_forms, whose HX compose hard-codes
  'w13': PRIVATE / 'w13/fixed-gifts-01/compass-world'          (PW_compass_forms.py:141)
so it would merge the OLD fixed encounters. This runs the same XT_ao_rules.rebuild with one more in-memory
replacement: that path -> w13/fixed-gifts-02-allver/compass-world (written by the queued vt7-bj-allver-01). Then
XT_version_check.py xt-wild-paldea-04 as 04g does.

  python -B VT8_wild04_allver.py run      refuses if fixed-gifts-02-allver is missing or the -04 outputs exist
  python -B VT8_wild04_allver.py check    the in-memory replacement applies (no build)
"""
import subprocess
import sys
import types
from pathlib import Path

HERE = Path(__file__).resolve().parent
PRIV = Path('D:/Games/Paldea/pc-agent-20261114/private')
OLD = "PRIVATE / 'w13/fixed-gifts-01/compass-world'"
NEW = "PRIVATE / 'w13/fixed-gifts-02-allver/compass-world'"
ANCHOR = """    for a, b in (("'ao-spawn-95' if preview else 'ao-spawn-94'", "'ao-spawn-97' if preview else 'ao-spawn-96'"),"""


def module():
    src = (HERE / 'XT_ao_rules.py').read_text(encoding='utf-8')
    assert src.count(ANCHOR) == 1, 'XT_ao_rules.rebuild changed; re-check the twin'
    assert (HERE / 'PW_compass_forms.py').read_text(encoding='utf-8').count(OLD) == 1, 'PW_compass_forms changed'
    src = src.replace(ANCHOR, ANCHOR.replace('for a, b in (', f'for a, b in (({OLD!r}, {NEW!r}), '))
    m = types.ModuleType('XT_ao_rules_allver')
    m.__file__ = str(HERE / 'XT_ao_rules.py')
    exec(compile(src.replace("if __name__ == '__main__':", 'if False:'), 'XT_ao_rules_allver', 'exec'), m.__dict__)
    return m


def run():
    assert (PRIV / 'w13/fixed-gifts-02-allver/compass-world').is_dir(), 'run vt7-bj-allver-01 first'
    for p in ('w5/ao-spawn-96', 'w5/wrlv-04-violet-compass-pw', 'xt-wild-paldea-04'):
        assert not (PRIV / p).exists(), f'{p} exists: 04g already ran; ask XT for new labels'
    sys.path.insert(0, str(HERE))
    module().rebuild()
    r = subprocess.run([sys.executable, '-B', 'XT_version_check.py', 'xt-wild-paldea-04'], cwd=HERE)
    sys.exit(r.returncode)


if __name__ == '__main__':
    if sys.argv[1:] == ['check']:
        sys.path.insert(0, str(HERE))
        module()
        print('twin replacement applies')
    elif sys.argv[1:] == ['run']:
        run()
    else:
        raise SystemExit(__doc__)
