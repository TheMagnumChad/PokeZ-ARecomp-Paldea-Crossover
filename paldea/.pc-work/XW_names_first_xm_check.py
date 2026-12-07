"""XW: XW_names_first_xm.patch applies (unique anchors, exact strip back) to the composed fs.c texts that carry the
FS_REPORT scan line: the composed static tree (FS_REPORT line, pre-XM) and, when present, the mh-82 dump D:/Games/Paldea/temp/xw/fs-mh82.c.
Also applies after XW_long_paths.patch (the two patches stack in either order). No compile.
  XW_names_first_xm_check.py [fs.c ...]"""
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
CANDIDATES = [Path('D:/Games/Paldea/temp/xm-static/runtime/services/fs.c'), Path('D:/Games/Paldea/temp/xw/fs-mh82.c')]


def apply(patch, root):
    r = subprocess.run([sys.executable, str(HERE / 'XW_apply_patch.py'), str(HERE / patch), str(root)],
                       capture_output=True, text=True)
    return r.returncode == 0, (r.stdout + r.stderr).strip()[-200:]


def main(paths):
    ok = True
    for src in paths or [p for p in CANDIDATES if p.is_file()]:
        res = []
        for order in (('XW_names_first_xm.patch',), ('XW_long_paths.patch', 'XW_names_first_xm.patch'),
                      ('XW_names_first_xm.patch', 'XW_long_paths.patch')):
            with tempfile.TemporaryDirectory() as tmp:
                dest = Path(tmp) / 'runtime/services/fs.c'
                dest.parent.mkdir(parents=True)
                shutil.copy2(src, dest)
                for p in order:
                    good, msg = apply(p, tmp)
                    if not good:
                        res.append(f'{"+".join(order)}: {msg}')
                        break
                else:
                    text = dest.read_text(encoding='utf-8', errors='replace')
                    if 'n = qa_pending_add(known, rom_nfiles, &nf, n, &cap);' not in text:
                        res.append('pending call missing')
        ok &= not res
        print(f'{src}: {"OK (alone and stacked with long paths)" if not res else "FAIL " + "; ".join(res)}')
    sys.exit(0 if ok else 1)


if __name__ == '__main__':
    main([Path(a) for a in sys.argv[1:]])
