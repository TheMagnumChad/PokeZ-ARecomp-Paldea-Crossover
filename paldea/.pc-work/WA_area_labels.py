"""WA: SV area-name labels for the map (positions, zoom flags, English text) with Compass applied. Read-only.
Rows: private/w13/compass-applied/violet-fixture/.../ymap_place_name_data_array.bin (Compass delta-02 applied to Violet).
Text: label -> Violet ymap_mission_place_name / ymap_place_name, overridden by Compass's ymap_place_name (read from the
player's Compass zip in memory; nothing written from it).   python -B WA_area_labels.py  -> temp/wa/pins4/area-labels.json
"""
import glob, json, struct, sys, zipfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import XA_fbr
from add_delibitite_messages import crypt

D = Path('D:/Games/Paldea/pc-agent-20261114/private/riding/extract/violet/wa-place')
ROWS = Path('D:/Games/Paldea/pc-agent-20261114/private/w13/compass-applied/violet-fixture/romfs/world/data/ui/ymap/ymap_place_name_data/ymap_place_name_data_array.bin')
OUT = Path('D:/Games/Paldea/temp/wa/pins4/area-labels.json')


def text(tbl, dat):
    count = struct.unpack_from('<I', tbl, 4)[0]
    at, names = 8, []
    for _ in range(count):
        key, w = struct.unpack_from('<QH', tbl, at); at += 10
        names.append(tbl[at:at + w - 1].decode('ascii')); at += w
    sec = struct.unpack_from('<I', dat, 12)[0]
    out = {}
    for i, n in enumerate(names):
        if i >= struct.unpack_from('<H', dat, 2)[0]:
            break
        off, ln, _ = struct.unpack_from('<IHH', dat, sec + 4 + 8 * i)
        out[n] = crypt(dat[sec + off:sec + off + ln * 2], i).decode('utf-16-le', 'replace').split('\0')[0]   # Compass strings carry padding after the terminator
    return out


def build():
    T = {}
    for n in ('ymap_mission_place_name', 'ymap_place_name'):
        T.update(text((D / f'message__dat__English__common__{n}.tbl').read_bytes(), (D / f'message__dat__English__common__{n}.dat').read_bytes()))
    z = zipfile.ZipFile(glob.glob('D:/Games/Paldea/Pokemon_Compass_v2.1.1.1_VIOLET_Standalone-*.zip')[0])
    C = text(z.read('romfs/message/dat/English/common/ymap_place_name.tbl'), z.read('romfs/message/dat/English/common/ymap_place_name.dat'))
    changed = {k: [T.get(k), v] for k, v in C.items() if T.get(k) != v}
    T.update(C)
    rows = list(XA_fbr.decode(ROWS.read_bytes(), (D / 'world__data__ui__ymap__ymap_place_name_data__ymap_place_name_data_array.bfbs').read_bytes()).values())[0]
    out = [{'id': r['ID'], 'label': r['PlaceNameMstxtLabl'], 'text': T.get(r['PlaceNameMstxtLabl']), 'x': r['Field3DPos']['x'],
            'z': r['Field3DPos']['z'], 'zoom': [bool(r.get(k)) for k in ('IsDisplayInZoomOut', 'IsDisplayInZoomNormal', 'IsDisplayInZoomIn')]}
           for r in rows]
    OUT.write_text(json.dumps({'rows': out, 'compass_text_changes': changed}, indent=1, ensure_ascii=False), encoding='utf-8')
    return out, changed


if __name__ == '__main__':
    rows, ch = build()
    print(len(rows), 'labels;', len(ch), 'Compass text changes')
    for r in rows:
        print(r['id'], repr(r['text']), round(r['x'] / 5000, 3), round(r['z'] / 5000, 3), r['zoom'])
