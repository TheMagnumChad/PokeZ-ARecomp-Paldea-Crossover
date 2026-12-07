"""XW: static check of XW_long_paths.patch (no compile). For each fs.c found (host HEAD, the xm-static composed static
tree, the composed mh-82 dump when D:/Games/Paldea/temp/xw/fs-mh82.c exists): the patch applies to a scratch copy with a
unique anchor and strips back exactly, and the re-check list holds:
  - fs.c has no #define of fopen/stat/fstat/opendir/readdir/closedir/DIR of its own;
  - stat structs are read only through st_mode / st_size / st_mtime (qa_stat carries those);
  - no `struct stat *` parameter (a stat struct handed across units);
  - a dirent is read only through d_name (d_type sits under #ifdef, not _WIN32).
  XW_long_paths_check.py [fs.c ...]"""
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
CANDIDATES = [Path('D:/Games/Paldea/PokeZ-ARecomp-Paldea-Crossover/runtime/services/fs.c'),
              Path('D:/Games/Paldea/temp/xm-static/runtime/services/fs.c'),
              Path('D:/Games/Paldea/temp/xw/fs-mh82.c')]


def gates(text):
    bad = []
    if re.search(r'(?m)^\s*#\s*define\s+(fopen|stat|fstat|opendir|readdir|closedir|DIR)\b', text):
        bad.append('own #define of a shimmed name')
    stat_vars = set(re.findall(r'struct\s+stat\s+(\w+)', text))
    fields = {f for v in stat_vars for f in re.findall(rf'\b{v}(?:\.|->)(st_\w+)', text)}
    if fields - {'st_mode', 'st_size', 'st_mtime'}:
        bad.append(f'stat fields beyond qa_stat: {sorted(fields)}')
    if re.search(r'struct\s+stat\s*\*', text):
        bad.append('struct stat * parameter')
    dfields = set(re.findall(r'\be->(d_\w+)', text))
    if dfields - {'d_name', 'd_type'}:
        bad.append(f'dirent fields: {sorted(dfields)}')
    return bad


def main(paths):
    ok = True
    for src in paths or [p for p in CANDIDATES if p.is_file()]:
        text = src.read_text(encoding='utf-8', errors='replace')
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp) / 'runtime/services/fs.c'
            dest.parent.mkdir(parents=True)
            shutil.copy2(src, dest)
            r = subprocess.run([sys.executable, str(HERE / 'XW_apply_patch.py'), str(HERE / 'XW_long_paths.patch'), tmp],
                               capture_output=True, text=True)
            patched = dest.read_text(encoding='utf-8', errors='replace')
        bad = gates(text)
        if r.returncode:
            bad.append('apply: ' + (r.stdout + r.stderr).strip()[-200:])
        elif '#define opendir qa_opendir' not in patched:
            bad.append('shim missing after apply')
        ok &= not bad
        print(f'{src}: {"OK" if not bad else "FAIL " + "; ".join(bad)}')
    sys.exit(0 if ok else 1)


if __name__ == '__main__':
    main([Path(a) for a in sys.argv[1:]])
