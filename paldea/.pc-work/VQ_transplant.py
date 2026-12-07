"""VQ49: block-level save transplant (offline). New supplied seed = DST seed with the listed save blocks taken from SRC
seed; every other block (party included) stays DST's. Blocks must sit at the same offset with the same width in both
saves (true for the lumiose-open-01 lineage); the encrypted bytes are swapped by XOR with the plain difference (the
keystream depends only on key and position), then the save is re-signed and every block read back.

usage: VQ_transplant.py SRC_SEED DST_SEED NEW_SEED KEY[,KEY...]     (seeds = _supplied-saves entries; keys hex)
       VQ_transplant.py --diff A_SEED B_SEED                          (list differing blocks)
"""
import hashlib
import json
import sys
from pathlib import Path
from struct import unpack_from

sys.path.insert(0, str(Path(__file__).resolve().parent))
import BO_check as base  # noqa: E402
import za_native_hotel_save_location_token as records  # noqa: E402

SUP = Path('D:/Games/Paldea/pc-agent-20261114/private/unified-za-qa/_supplied-saves')


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def blocks(raw):
    c = base.contract()
    old = records.MAX_SMALL_BYTES
    records.MAX_SMALL_BYTES = 1 << 26
    try:
        _, h = records.headers(raw, c, include_party=True)
        out = {}
        for k, hd in h.items():
            try:
                out[k] = (hd, bytes(records.small_payload(raw, k, hd, c[0])))
            except Exception:
                out[k] = (hd, None)
        return out
    finally:
        records.MAX_SMALL_BYTES = old


def signer():
    with base.staged_main_path().open('rb') as f:
        ro = unpack_from('<I', f.read(256), 0x24)[0]
    with (base.PRIVATE / 'w9/za/main.rodata.bin').open('rb') as f:
        f.seek(base.SAVE_AUTH - ro)
        auth = f.read(128)
    return lambda data: hashlib.sha256(auth[:64] + data + auth[64:]).digest()


def diff(a_raw, b_raw):
    A, B = blocks(a_raw), blocks(b_raw)
    rows = []
    for k, (ha, pa) in A.items():
        hb, pb = B[k]
        if pa != pb:
            rows.append({'key': f'{k:#x}', 'kind': ha.kind, 'width': ha.width,
                         'bytes_differ': sum(x != y for x, y in zip(pa, pb)) if pa and pb and len(pa) == len(pb) else None,
                         'same_place': ha.offset == hb.offset and ha.width == hb.width})
    return rows


def transplant(src_raw, dst_raw, keys):
    sign = signer()
    require(sign(src_raw[:-32]) == src_raw[-32:] and sign(dst_raw[:-32]) == dst_raw[-32:], 'VQ: a seed signature failed')
    S, D = blocks(src_raw), blocks(dst_raw)
    body = bytearray(dst_raw[:-32])
    for k in keys:
        (hs, ps), (hd, pd) = S[k], D[k]
        require(ps is not None and pd is not None and hs.offset == hd.offset and hs.width == hd.width and len(ps) == len(pd),
                f'VQ: block {k:#x} is not at the same place/width in both saves')
        o = hd.offset
        body[o:o + len(pd)] = bytes(x ^ y ^ z for x, y, z in zip(body[o:o + len(pd)], pd, ps))
    out = bytes(body) + sign(bytes(body))
    R = blocks(out)
    for k, (h, p) in R.items():
        want = S[k][1] if k in keys else D[k][1]
        require(p == want, f'VQ: block {k:#x} read back wrong after the transplant')
    return out


if __name__ == '__main__':
    a = sys.argv[1:]
    if a[:1] == ['--diff'] and len(a) == 3:
        for r in diff(*((SUP / n / 'save/save_0/main').read_bytes() for n in a[1:])):
            print(json.dumps(r))
    elif len(a) == 4:
        src, dst, new, keys = a[0], a[1], a[2], [int(k, 16) for k in a[3].split(',')]
        out_dir = SUP / new
        require(not out_dir.exists(), f'VQ: {out_dir} exists')
        raw = transplant((SUP / src / 'save/save_0/main').read_bytes(), (SUP / dst / 'save/save_0/main').read_bytes(), keys)
        (out_dir / 'save/save_0').mkdir(parents=True)
        for part in ('main', 'backup'):               # backup = main, so the game cannot fall back to another party
            (out_dir / 'save/save_0' / part).write_bytes(raw)
        (out_dir / 'receipt.json').write_text(json.dumps({
            'kind': 'user_supplied_za_save', 'source_archive_unchanged': True, 'size': len(raw),
            'main_sha256': hashlib.sha256(raw).hexdigest(),
            'fixture': f'VQ49 transplant: {dst} with blocks {[f"{k:#x}" for k in keys]} taken from {src}; backup = main'},
            indent=1), encoding='utf-8')
        print(out_dir, hashlib.sha256(raw).hexdigest())
    else:
        raise SystemExit(__doc__)
