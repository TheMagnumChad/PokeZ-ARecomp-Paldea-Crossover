"""VT14: static self-check of temp/vt/patches/MH16_cv_build-union65.patch WITHOUT applying it (for VX review).

Applies the patch to an in-memory copy of MH16_cv_build.py, executes it as a module whose __file__ is the real
.pc-work path (so its HOOK/MH_build/W17 inputs are the real ones), and runs MH16's own self_test() (schema pin,
FNV uniqueness, native-key collisions, cvx model, defines, source patch with CVS_ALIAS_COUNT 65u, hook census vs all
MH manifests, 18 refusal fixtures). Then checks the union is exactly stock FG (62) + the 3 Compass extras, and that
the unpatched module still passes with 62 (so the patch is the only change). No compiler, no game, no writes.

  python -B VT14_mh16u_check.py
"""
import json
import subprocess
import sys
import types
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
PATCH = Path('D:/Games/Paldea/temp/vt/patches/MH16_cv_build-union65.patch')
UNION = Path('D:/Games/Paldea/temp/vt/vt13/cv-union-aliases.json')


def patched_source():
    import os
    import tempfile
    with tempfile.TemporaryDirectory(dir='D:/Games/Paldea/temp/vt/vt14') as d:
        (Path(d) / '.pc-work').mkdir()
        (Path(d) / '.pc-work/MH16_cv_build.py').write_bytes((HERE / 'MH16_cv_build.py').read_bytes())
        subprocess.run(['git', '-c', 'protocol.allow=never', 'apply', str(PATCH)], cwd=d, check=True,
                       env={**os.environ, 'GIT_NO_LAZY_FETCH': '1'})
        return (Path(d) / '.pc-work/MH16_cv_build.py').read_text(encoding='utf-8')


def load(src, name):
    m = types.ModuleType(name)
    m.__file__ = str(HERE / 'MH16_cv_build.py')
    sys.modules[name] = m
    exec(compile(src, m.__file__, 'exec'), m.__dict__)
    return m


def main():
    import MH16_cv_build as old
    new = load(patched_source(), 'MH16_cv_build_union65')
    res = new.self_test()
    _, body = new.schema()
    _, fg = old.schema()
    u = json.loads(UNION.read_text(encoding='utf-8'))
    extra = sorted(set(body['aliases']) - set(fg['aliases']))
    assert set(fg['aliases']) <= set(body['aliases']) and extra == sorted(u['compass_extra']) and len(body['aliases']) == 65
    defs = new.defines_text()
    assert '#define CVS_ALIAS_COUNT 65u' in defs and defs.count('UINT64_C(') == 2 * 65
    base = old.check()                                   # the unpatched builder is unchanged and still passes (62)
    print(json.dumps({'patched': {'aliases': res['schema']['aliases'], 'schema_sha256': res['schema']['sha256'],
                                  'refused': f"{res['refused']}/{res['refusal_fixtures']}", 'collisions': res['collisions'],
                                  'manifests_checked': res['manifests_checked'], 'defines_sha256': res['defines_sha256'],
                                  'install_line': res['install'], 'added_bytes': res['added_bytes']},
                      'compass_extra': extra, 'unpatched_aliases': base['schema']['aliases']}, indent=1))
    print('VT14 mh16 union65 self-check: OK')


if __name__ == '__main__':
    main()
