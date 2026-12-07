"""QM: read a QM stage's banks back and check every speaker tag + break (static). QM_verify.py [--names <romfs dir holding the namelist>] <stage dir>...
Per language: each row's 0114(n) must name a namelist row labelled pld_nm_<sv label>; no CR; every BE00/BE01 tag followed by LF."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from QM_text import PREFIX, VOICE_END  # noqa: E402
from W17_msg import Msg  # noqa: E402


def check(root, names_root=None):
    seen, bad = {}, []
    for dat in sorted(Path(root).rglob('script/*.dat')):
        lang = dat.parts[dat.parts.index('dat') + 1]
        names = dat.parents[1] / 'common' / 'namelist.dat'
        if not names.is_file() and names_root:
            names = Path(names_root) / 'ik_message' / 'dat' / lang / 'common' / 'namelist.dat'
        if not names.is_file() or dat.stem in ('t1',):
            continue
        nm = Msg(names.read_bytes(), names.with_suffix('.tbl').read_bytes())
        bank = Msg(dat.read_bytes(), dat.with_suffix('.tbl').read_bytes())
        for key, (units, _) in zip(bank.labels, bank.lines):
            i = 0
            while i < len(units):
                u = units[i]
                if u == 0x10:
                    n, cmd = units[i + 1], units[i + 2]
                    if cmd == VOICE_END:
                        lab = nm.labels[units[i + 3]]
                        if not lab.startswith(PREFIX):
                            bad.append((lang, dat.stem, key, 'speaker row ' + lab))
                        seen.setdefault((dat.stem, key), set()).add(lab)
                    if cmd in (0xBE00, 0xBE01) and units[i + 2 + n:i + 3 + n] != (10,):
                        bad.append((lang, dat.stem, key, 'break without LF'))
                    i += 2 + n
                    continue
                if u == 13:
                    bad.append((lang, dat.stem, key, 'CR'))
                i += 1
    return seen, bad


if __name__ == '__main__':
    args = sys.argv[1:]
    names_root = args.pop(args.index('--names') + 1) if '--names' in args else None
    args = [a for a in args if a != '--names']
    for root in args:
        seen, bad = check(root, names_root)
        print(root, 'rows with speaker:', len(seen), 'problems:', len(bad), bad[:3])
        names = sorted({n for v in seen.values() for n in v})
        print(' speakers:', ', '.join(x[len(PREFIX):] for x in names))
