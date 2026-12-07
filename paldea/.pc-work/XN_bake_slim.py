"""XN: minimal face bake. xn-bake-02's four face clips (blink, mouth01-03) also hold rest tracks on the hair-spring
chain (back_hair_01-03, front_hair_*) and the SV eye rig (eyescale, pupils, eye highlights): the joint family VY saw
held at rest where pg-02 animates it. Keep only the rz_face_* tracks (the bake itself); everything else in
xn-bake-02 (model with the 48 rz joints + skin, .tracr, patched .tracl masks) is copied unchanged.
    XN_bake_slim.py build <xn-bake-02 dir> <new name>   -> private/<new name>"""
import hashlib, json, shutil, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, r'D:\Games\Paldea\Lumiose-Toolkit-2.1.0-windows\Lumiose Toolkit\source')
import W24_tranm as T  # noqa: E402
import za_trinity as zt  # noqa: E402

PRIV = Path('D:/Games/Paldea/pc-agent-20261114/private')
SLOTS = ('08000_eyeblink01', '08101_mouth01', '08102_mouth02', '08103_mouth03')


def slim(path):
    a = zt.Animation(str(path))
    keep = [(j, ch) for j, ch in sorted(a.tracks.items()) if j.startswith('rz_face')]
    assert keep, path
    raw = T.write_tranm(int(a.frames), int(a.fps), bool(a.loop), keep)
    import tempfile, os
    with tempfile.TemporaryDirectory() as td:                      # readback: same rz tracks, nothing else
        p = Path(td) / 'x.tranm'
        p.write_bytes(raw)
        b = zt.Animation(str(p))
        assert sorted(b.tracks) == [j for j, _ in keep] and int(b.frames) == int(a.frames)
    return raw, len(a.tracks) - len(keep)


if __name__ == '__main__':
    assert sys.argv[1:2] == ['build'] and len(sys.argv) == 4, __doc__
    src, name = Path(sys.argv[2]), sys.argv[3]
    root = PRIV / name
    assert not root.exists(), root
    doc = json.loads(next(src.glob('*.json')).read_text(encoding='utf-8'))
    rows, dropped = {}, {}
    for m in doc['files']:
        dst = root / 'romfs' / m
        dst.parent.mkdir(parents=True, exist_ok=True)
        slot = next((s for s in SLOTS if m.endswith(f'_{s}.tranm')), None)
        if slot:
            raw, n = slim(src / 'romfs' / m)
            dst.write_bytes(raw)
            dropped[slot] = n
        else:
            shutil.copyfile(src / 'romfs' / m, dst)
        b = dst.read_bytes()
        rows[m] = {'bytes': len(b), 'sha256': hashlib.sha256(b).hexdigest()}
    assert len(dropped) == 4, dropped
    (root / f'{name}.json').write_text(json.dumps({'source': doc['source'], 'files': rows, 'masks': doc.get('masks'),
                                                   'dropped_non_rz_tracks': dropped}, indent=1), encoding='utf-8')
    print(root / f'{name}.json', dropped)
