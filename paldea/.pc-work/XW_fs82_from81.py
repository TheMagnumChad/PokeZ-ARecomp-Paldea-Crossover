"""XW: the mh-82 runtime/services/fs.c text, made from the composed mh-81 fs.c (XW_dump_fs82.py ->
D:/Games/Paldea/temp/xw/fs-mh81.c) by applying, in MH order, the fs.c units of the patches mh-84 and mh-82 add to it:
XP_gsplit, MH_mh84_vxfs (mh-84, MH_mh84_trace.XP order), XW_content_swap, XW_fs_slow (mh-82, MH_mh82_fs.PATCHES).
Used because mh-84's own compose check stops the chained compose (boot install order claims wj-gift-trace twice).
Writes D:/Games/Paldea/temp/xw/fs-mh82.c. Static: no compile, no build."""
import re
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
XW = Path('D:/Games/Paldea/temp/xw')
ORDER = ['XP_gsplit', 'MH_mh84_vxfs', 'XW_content_swap', 'XW_fs_slow']
UNIT = 'runtime/services/fs.c'


def fs_only(text):
    parts = re.split(r'(?m)^(?=--- a/)', text)
    return ''.join(p for p in parts[1:] if p.startswith(f'--- a/{UNIT}\n'))


def main():
    with tempfile.TemporaryDirectory() as tmp:
        dest = Path(tmp) / UNIT
        dest.parent.mkdir(parents=True)
        dest.write_bytes((XW / 'fs-mh81.c').read_bytes())
        for name in ORDER:
            body = fs_only((HERE / f'{name}.patch').read_text(encoding='utf-8'))
            assert body, f'{name}: no fs.c unit'
            part = Path(tmp) / f'{name}.fs.patch'
            part.write_text(body, encoding='utf-8')
            r = subprocess.run([sys.executable, str(HERE / 'XW_apply_patch.py'), str(part), tmp],
                               capture_output=True, text=True)
            if r.returncode:
                sys.exit(f'{name}: {(r.stdout + r.stderr).strip()[-300:]}')
            print(name, 'applied')
        (XW / 'fs-mh82.c').write_bytes(dest.read_bytes())
    print('wrote', XW / 'fs-mh82.c')


if __name__ == '__main__':
    main()
