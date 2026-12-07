"""XR15: builder for the SV Titan clips that sv-root lacks (sv-root holds only species Z-A has no model for; Dondozo
pm1035 is a Z-A stock model, so W12_materialize never unpacks it). Reads them from the selected SV copy exactly as
W12_materialize does (W9_archive.Game('sv', source=sv_source.fixture_or_selected())) and writes them by exact path to
<W12 workspace>/sv-titan/pokemon/data/... (the copy's own keyed workspace; nothing outside private/w12).
XR_titan_clips.py reads sv-root first, then this folder (XR_titan_clips.src), so the layer no longer needs XD's hand
copies in temp/xd/clips.
  XR_titan_sv.py            extract MEMBERS -> sv-titan/
  XR_titan_sv.py check      extract, then byte-compare each file with XD's hand copy (temp/xd/clips)"""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from W9_archive import Game  # noqa: E402
from sv_source import fixture_or_selected  # noqa: E402

SOURCE = fixture_or_selected()
OUT = SOURCE.workspace(Path('D:/Games/Paldea/pc-agent-20261114/private/w12')) / 'sv-titan'
MEMBERS = ['pokemon/data/pm1035/pm1035_00_00/pm1035_00_00_15290_nushieat01.tranm',
           'pokemon/data/pm1035/pm1035_00_00/pm1035_00_00_15290_nushieat01.tracm',
           'pokemon/data/pm1035/pm1035_00_00/pm1035_00_00_15290_nushieat01.traef']
HAND = Path('D:/Games/Paldea/temp/xd/clips')


def extract():
    got = {}
    with Game('sv', source=SOURCE) as sv:
        for m in MEMBERS:
            data = sv.read(m)
            if data is None:
                print('not in this SV copy:', m)
                continue
            p = OUT / m
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(data)
            got[m] = p
    print(len(got), 'files ->', OUT)
    return got


if __name__ == '__main__':
    got = extract()
    if sys.argv[1:] == ['check']:
        for m, p in got.items():
            h = HAND / Path(m).name
            print(Path(m).name, 'hand copy' if h.is_file() else 'no hand copy', (p.read_bytes() == h.read_bytes()) if h.is_file() else '')
