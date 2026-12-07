"""WJ: private QA seed wj-dex-seen-01 = lumiose-open-01 with Snorlax, Smeargle and Flygon forms 0-1 seen + caught.

None of the three is in Z-A's own dex, so the post-game seed never saw them and their entry pages (Mosslax,
Decorator Smeargle, Mega Flygon form pages) cannot open. Same signed-record edit as D:/Games/Paldea/temp/pn-dex-seed.py
(132-byte record per species: caught u32, seen u32, one bit per form). Writes a NEW private copy; the source is unchanged.
Usage: WJ_seed.py [make|verify] [wj-dex-seen-01|wj-dex-seen-02]   (no arg: verify -01)
"""
from hashlib import sha256
import json
from pathlib import Path
import shutil
import struct
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import BO_check as bo  # noqa: E402
import za_native_hotel_save_location_token as decode  # noqa: E402

SOURCE = bo.QA / '_supplied-saves/lumiose-open-01'
TARGET = bo.QA / '_supplied-saves/wj-dex-seen-01'
SOURCE_MAIN = '668dd40e7946ea42539ea807ee5a985231266d83a32429752a578f5a3f93dc0d'
MAIN = Path('save/save_0/main')
KEY = 0x2D87BE5C
FORMS = {143: 0b11, 235: 0b11, 330: 0b11}   # Snorlax/Mosslax, Smeargle/Decorator, Flygon/Mega Flygon
SEEDS = {'wj-dex-seen-01': FORMS, 'wj-dex-seen-02': {**FORMS, 194: 0b11}}   # -02 adds Wooper + Paldean Wooper (r8)
SEEDS['wj-dex-seen-03'] = {**SEEDS['wj-dex-seen-02'], 25: 0b1, 906: 0b1}   # r19: + Pikachu (stock) + Sprigatito (W12 port slot 906) seen+caught


def signer(raw):
    with bo.staged_main_path().open('rb') as f:
        offset = struct.unpack_from('<I', f.read(256), 0x24)[0]
    with (bo.PRIVATE / 'w9/za/main.rodata.bin').open('rb') as f:
        f.seek(bo.SAVE_AUTH - offset)
        auth = f.read(128)
    sign = lambda body: sha256(auth[:64] + body + auth[64:]).digest()
    assert len(auth) == 128 and sign(raw[:-32]) == raw[-32:], 'source save signature'
    return sign


def edited(forms=FORMS):
    raw = (SOURCE / MAIN).read_bytes()
    assert sha256(raw).hexdigest() == SOURCE_MAIN, 'lumiose-open-01 changed'
    sign = signer(raw)
    layout = bo.contract()
    decode.MAX_SMALL_BYTES = len(raw)
    record = decode.headers(raw, layout)[1][KEY]
    assert record.width == 159848
    original = decode.small_payload(raw, KEY, record, layout[0])
    expected = bytearray(original)
    body = bytearray(raw[:-32])
    for species, bits in forms.items():
        at = species * 0x84
        caught, seen = struct.unpack_from('<II', original, at)
        struct.pack_into('<II', expected, at, caught | bits, seen | bits)
        for i in range(at, at + 8):
            body[record.offset + i] ^= original[i] ^ expected[i]
    candidate = bytes(body) + sign(bytes(body))
    assert decode.small_payload(candidate, KEY, record, layout[0]) == expected
    assert sum(a != b for a, b in zip(original, expected)) <= 6 * len(forms)
    return raw, candidate


def make(name='wj-dex-seen-01'):
    target = TARGET.with_name(name)
    raw, candidate = edited(SEEDS[name])
    target.mkdir(parents=True, exist_ok=False)
    shutil.copytree(SOURCE / 'save', target / 'save')
    (target / MAIN).write_bytes(candidate)
    (target / 'receipt.json').write_text(json.dumps({
        'kind': 'user_supplied_za_save', 'source_archive_unchanged': True, 'size': len(candidate),
        'main_sha256': sha256(candidate).hexdigest(),
        'fixture': f'Derived private QA copy of lumiose-open-01 with forms 0-1 seen+caught for {sorted(SEEDS[name])} (WJ_seed.py)'}),
        encoding='utf-8')
    assert (SOURCE / MAIN).read_bytes() == raw


def verify(name='wj-dex-seen-01'):
    target = TARGET.with_name(name)
    _, candidate = edited(SEEDS[name])
    receipt = json.loads((target / 'receipt.json').read_text(encoding='utf-8'))
    assert (target / MAIN).read_bytes() == candidate and receipt['main_sha256'] == sha256(candidate).hexdigest()
    return receipt['main_sha256']


if __name__ == '__main__':
    name = sys.argv[2] if len(sys.argv) > 2 else 'wj-dex-seen-01'
    if sys.argv[1:2] == ['make']:
        make(name)
    print(json.dumps({'seed': name, 'main_sha256': verify(name)}))
