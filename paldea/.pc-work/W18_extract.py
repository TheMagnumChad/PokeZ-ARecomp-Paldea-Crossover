"""W18 (custom paradox species): unpack Violet's own Raichu, Venusaur and Avalugg model folders (pm0026_00_00, pm0003_00_00, pm0751_00_00)
onto private D:, so the reskin mods (mesh/skeleton/textures only) can be laid over a complete SV folder
(animations, eye textures, locators) before porting. Same reader as W12_materialize.py.
Writes only under D:/Games/Paldea/pc-agent-20261114/private/w18-paradox-fakemon/sv-base. Tera Python.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from W9_archive import Game  # noqa: E402
import W12_materialize as M  # noqa: E402
from sv_source import fixture_or_selected
from W17_msg import Msg, text

BASE = Path(r'D:\Games\Paldea\pc-agent-20261114\private\w18-paradox-fakemon')
SOURCE = fixture_or_selected()
OUT = SOURCE.workspace(BASE) / 'sv-base'
STEMS = ('pm0026_00_00', 'pm0003_00_00', 'pm0751_00_00')

if __name__ == '__main__':
    rep = {}
    with Game('sv', source=SOURCE) as sv:
        folders = M.folders_of(sv.read_required(M.CATALOG['violet']))
        stems = (*STEMS, 'pm0235_00_00', 'pm0143_00_00', 'pm0330_00_00') if SOURCE.game else STEMS
        for stem in stems:
            rep[stem] = M.unpack_folder(sv, 'violet', stem, folders.get(stem, set()), OUT)
        if SOURCE.game:
            path = 'message/dat/English/common/wazaname'
            names = Msg(sv.read_required(path + '.dat'), sv.read_required(path + '.tbl'))
            (OUT.parent / 'sv-names-en.json').write_text(json.dumps({'wazaname': [text(units) for units, _ in names.lines]}), encoding='utf-8')
    print(json.dumps(rep))
