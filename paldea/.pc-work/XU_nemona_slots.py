"""XU: Nemona's battle-slot event files clamped to her SV clip lengths (same fault class as the throw's .tracm).
Her .traef files are Lida's (host events): btl01_idle01 runs no-blink + LockMotionDetector to f221 on a 181-frame
clip, lose01_start runs no-blink to f151 on a 121-frame clip (XU_slot_audit.py). Every event start/end past the clip's
last frame is set to the clip length; nothing else changes (Lida's foley timings stay).
    XU_nemona_slots.py build -> private/xu-nemona-slots-01 (unmounted until the lead adds it); --check
"""
import hashlib, json, struct, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import W24_secondary as S  # noqa: E402
import XU_slot_audit as A  # noqa: E402

PRIV = Path('D:/Games/Paldea/pc-agent-20261114/private')
NAME = 'xu-nemona-slots-01'
STORE = Path('D:/Games/Paldea/shared-build/store/ek5@c87b927395/romfs')
MOT = 'ik_chara/motion_uq/tr4003_00_friendxx'
CLIPS = ('tr4003_00_01011_btl01_idle01', 'tr4003_00_01080_lose01_start')


def clamp(raw, n):
    """Event fields 2 (start) / 3 (end) capped at n; same bytes otherwise."""
    b = bytearray(raw)
    u32 = lambda o: struct.unpack_from('<I', b, o)[0]
    def fields(t):
        vt = t - struct.unpack_from('<i', b, t)[0]
        k = (struct.unpack_from('<H', b, vt)[0] - 4) // 2
        return [struct.unpack_from('<H', b, vt + 4 + 2 * i)[0] for i in range(k)]
    root = u32(0)
    vec = root + fields(root)[0] + u32(root + fields(root)[0])
    for k in range(u32(vec)):
        e = vec + 4 + 4 * k + u32(vec + 4 + 4 * k)
        ef = fields(e)
        for fi in (2, 3):
            if len(ef) > fi and ef[fi] and struct.unpack_from('<i', b, e + ef[fi])[0] > n:
                struct.pack_into('<i', b, e + ef[fi], n)
    return bytes(b)


def build_files():
    files = {}
    for c in CLIPS:
        n = int(S._anim((STORE / MOT / f'{c}.tranm').read_bytes()).frames)
        raw = (STORE / MOT / f'{c}.traef').read_bytes()
        out = clamp(raw, n)
        assert A.traef_end(raw) > n and A.traef_end(out) == n and len(out) == len(raw), c
        files[f'{MOT}/{c}.traef'] = out
    return files


if __name__ == '__main__':
    files = build_files()
    for k, v in files.items():
        print(k.split('/')[-1], A.traef_end(v))
    if sys.argv[1:] == ['build']:
        out = PRIV / NAME
        if out.exists():
            raise SystemExit(f'{out} exists; refusing')
        for k, v in files.items():
            (out / 'romfs' / k).parent.mkdir(parents=True, exist_ok=True)
            (out / 'romfs' / k).write_bytes(v)
        (out / f'{NAME}.json').write_text(json.dumps({'source': 'XU_nemona_slots.py (ek5 Lida .traef, clamped)',
            'files': {k: {'bytes': len(v), 'sha256': hashlib.sha256(v).hexdigest()} for k, v in files.items()}},
            indent=1))
        print(out.as_posix())
    elif sys.argv[1:] != ['--check']:
        raise SystemExit(__doc__)
