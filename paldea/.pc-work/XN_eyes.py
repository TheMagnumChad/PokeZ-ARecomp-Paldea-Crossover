"""XN: Nemona eye look-at variant. The pack's .tralk aims the SV *_eyeball_segoff joints (SV's own forward/up axes;
in world they point straight ahead, yaw +-1.8 deg, pitch -7.2 deg) and turns them up to 8 deg (QJ cap). With no
eyelid follow, any turn slides the iris under the fixed SV lid: xn-face-02 sets the eye limits to 0 (iris held at the
SV rest, as in SV's idle face). Head look-at is unchanged.
    XN_eyes.py build   -> private/xn-face-02 (+ xn-face-02.json, VH_EXTRA form)"""
import hashlib, json, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import W24_secondary as S  # noqa: E402

PRIV = Path('D:/Games/Paldea/pc-agent-20261114/private')
MEM = 'ik_chara/motion_uq/tr4003_00_friendxx/tr4003_00_base.tralk'
SRC = PRIV / 'w24/chars3g-rel-03/tr0040_friend-tr0040_00/romfs' / MEM
EYES = ('left_eyeball_segoff', 'right_eyeball_segoff')


def locked(raw):
    doc = S.decode(raw, 'lk_root')
    n = 0
    for e in doc[4]:
        if e[0] in EYES:
            for f in (8, 9, 10, 11):
                e[f] = 0.0
            n += 1
    assert n == 2, n
    out = S.encode(doc, 'lk_root')
    back = S.decode(out, 'lk_root')
    assert all(e[f] == 0.0 for e in back[4] if e[0] in EYES for f in (8, 9, 10, 11))
    assert [e for e in back[4] if e[0] not in EYES] == [e for e in S.decode(raw, 'lk_root')[4] if e[0] not in EYES]
    return out


if __name__ == '__main__':
    # XN_eyes.py build [<source .tralk> <name>]   (default: rel-03's tralk -> xn-face-02)
    assert sys.argv[1:2] == ['build'] and len(sys.argv) in (2, 4), __doc__
    src, name = (Path(sys.argv[2]), sys.argv[3]) if len(sys.argv) == 4 else (SRC, 'xn-face-02')
    root = PRIV / name
    assert not root.exists(), root
    raw = locked(src.read_bytes())
    dst = root / 'romfs' / MEM
    dst.parent.mkdir(parents=True)
    dst.write_bytes(raw)
    (root / f'{name}.json').write_text(json.dumps({'source': str(src), 'files': {MEM: {
        'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}}}, indent=1), encoding='utf-8')
    print(root / f'{name}.json')
