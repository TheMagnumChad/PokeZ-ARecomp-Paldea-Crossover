"""W12: add files a ported model names but the unpack did not name (e.g. pm0089_00_00_base.trspn).

Reads port-report-01.json, takes each species whose check lists missing files, reads those exact paths
from Violet's archive (pokemon/data/<folder>/<file>) and writes them into the W12 mod at the Z-A path
(ik_pokemon/data/<folder>/<file>). Run with the Tera Python (archive reader). Then rerun
`W12_port.py --only <species>` only if a check still fails. Usage: W12_fix_missing.py
"""
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from W9_archive import Game  # noqa: E402

from sv_source import fixture_or_selected

BASE = Path(r'D:\Games\Paldea\pc-agent-20261114\private\w12')
SOURCE = fixture_or_selected()
PRIVATE = SOURCE.workspace(BASE)
MOD_ROMFS = PRIVATE / 'mods' / 'w12-sv-pokemon' / 'romfs'
SV_ROOT = PRIVATE / 'sv-root'


def main():
    report = json.loads((PRIVATE / 'port-report-01.json').read_text(encoding='utf-8'))
    fixed, still = {}, {}
    with Game('sv', source=SOURCE) as game:
        for sp, e in report.items():
            missing = [m for ok, text in e.get('check') or [] if not ok and 'missing:' in text
                       for m in re.split(r',\s*', text.split('missing:')[1].strip())]
            if not missing:
                continue
            folder = e['folder']
            for name in missing:
                data = game.read('pokemon/data/%s/%s/%s' % (folder[:6], folder, name))
                if data is None:
                    still.setdefault(sp, []).append(name)
                    continue
                for root in (MOD_ROMFS / 'ik_pokemon/data', SV_ROOT / 'pokemon/data'):
                    dest = root / folder[:6] / folder / name
                    dest.parent.mkdir(parents=True, exist_ok=True)
                    dest.write_bytes(data)
                fixed.setdefault(sp, []).append(name)
    print(json.dumps({'fixed': fixed, 'still_missing': still}, indent=1))


if __name__ == '__main__':
    main()
