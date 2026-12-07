"""XD8: SV's real on-screen Titan size vs the Z-A model the Titan form draws (read-only; mesh copies stay on D:).
SV size per phase = SV model extent (full-detail .trmsh POSITION bbox, as XR_size: SV draws models at file size)
x the Titan actor's SRT scale (Violet nushi_*_010/_020 trsog, titan-sites.tsv). Z-A cfg scale for that phase =
SV size / Z-A model extent (same axis), so the Titan matches SV whatever Z-A's own normal size for the species is.
Writes D:/Games/Paldea/temp/xd/titan-sv-sizes.json. Usage: XD8_sv_sizes.py"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True
import W12_env  # noqa: E402,F401  (toolkit path)

W12_env.toolkit()
from za_trinity import read_meshes  # noqa: E402
from W9_archive import Game  # noqa: E402
import XD7_titan_form as X7  # noqa: E402

MESH = Path('D:/Games/Paldea/temp/xd/meshes')          # private game-derived copies, D: only
OUT = Path('D:/Games/Paldea/temp/xd/titan-sv-sizes.json')
# dev slot -> (Z-A model folder, SV model folder, SV phase-1 SRT, SV phase-2 SRT, SV actors)
SV = {962: ('pm1066/pm1066_00_00', 'pm1066/pm1066_00_00', 5.0, 5.0, 'nushi_iwa_fp_1066 / _020'),
      959: ('pm1063/pm1063_00_00', 'pm1063/pm1063_00_00', 5.0, 5.0, 'nushi_hiko_fp_1063_010 / _020'),
      944: ('pm1048/pm1048_00_00', 'pm1048/pm1048_00_00', 5.0, 8.0, 'nushi_hagane_fp_1048_010 / _020'),
      986: ('pm1090/pm1090_00_00', 'pm1090/pm1090_00_00', 8.0, 8.0, 'nushi_jimen_fp_1090_010 / _020'),
      931: ('pm1035/pm1035_00_00', 'pm1035/pm1035_00_00', 2.5, 2.5, 'nushi_dragon_fp_1035_010 / _020'),
      952: ('pm1056/pm1056_11_00', 'pm1056/pm1056_11_00', 2.0, 2.0, 'nushi_dragon_fp_1056_020')}


def extent(read, folder):
    """(height, length, width) in m of the full-detail mesh, files fetched by `read(rel)` into MESH."""
    model = folder.split('/')[1]
    d = MESH / folder
    d.mkdir(parents=True, exist_ok=True)
    for ext in ('.trmsh', '.trmbf'):
        body = read(f'{folder}/{model}{ext}')
        if body is None:
            raise ValueError(f'missing {folder}/{model}{ext}')
        (d / (model + ext)).write_bytes(body)
    lo, hi = [1e9] * 3, [-1e9] * 3
    for sm in read_meshes(str(d / (model + '.trmsh'))):
        p = sm.attrs['POSITION']
        for a in range(3):
            lo[a], hi[a] = min(lo[a], float(p[:, a].min())), max(hi[a], float(p[:, a].max()))
    return {'height': round(hi[1], 3), 'length': round(hi[2] - lo[2], 3), 'width': round(hi[0] - lo[0], 3)}


def main():
    served = X7.Served()
    za_read = lambda rel: served.read('ik_pokemon/data/' + rel)  # noqa: E731
    out = {}
    with Game('violet') as g:
        def sv_read(rel):
            rel = 'pokemon/data/' + rel
            own = g.owners([rel])[rel]
            return g.read(rel, own[0]) if own else None
        for dev, (za_f, sv_f, s1, s2, actors) in SV.items():
            sv, za = extent(sv_read, sv_f), extent(za_read, za_f)
            axis = max(sv, key=sv.get)                  # the body's longest axis decides the match
            k = sv[axis] / za[axis]
            out[dev] = {'stem': X7.TITANS[dev][1], 'sv_actor': actors, 'sv_model': sv, 'za_model': za, 'axis': axis,
                        'sv_size_m': [round(sv[axis] * s1, 2), round(sv[axis] * s2, 2)], 'sv_srt': [s1, s2],
                        'za_cfg': [round(s1 * k, 4), round(s2 * k, 4)]}
    OUT.write_text(json.dumps(out, indent=1), encoding='utf-8')
    for dev, r in out.items():
        print(r['stem'], r['axis'], 'SV m', r['sv_size_m'], 'cfg', r['za_cfg'], 'sv', r['sv_model'], 'za', r['za_model'])


if __name__ == '__main__':
    main()
