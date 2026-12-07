"""Mount the pinned SV text and private Bag and party witnesses for QK."""

import json
from pathlib import Path
import struct
from tempfile import NamedTemporaryFile

import IJ_tms
import NE_seed
import W21_layers
import W22_run
from AS_run_w18_mega import SAVE_MAIN, save_context
from W22_run import digest, require

LABEL = 'qk-sv-text-a01'
PARTY = 'terapagos'
IJ_MANIFEST = 'c126384a4bd5212d584a1ffd7f766939101331cf5674001ce64cbbc6bbeee64c'
# Slot, pocket, stock donor and quantity. The W19 balls share a page, as do the IJ TMs.
SAMPLES = ((2995, 1, 4, 2), (2996, 1, 4, 3), (2865, 6, 328, 1), (2896, 6, 328, 1))


def bag_fixture(source):
    _, _, contract, authenticate = save_context()
    require(authenticate(source[:-32]) == source[-32:], 'QK party save authentication failed')
    before = NE_seed.bag(source, contract)
    after = bytearray(before)
    witnesses = {slot for slot, _, _, _ in SAMPLES}
    for slot, (pocket, count, _, _) in enumerate(struct.iter_unpack('<i3I', before)):
        if (pocket == 1 and slot != 4 or pocket == 6) and count and slot not in witnesses:
            struct.pack_into('<I', after, slot * 16 + 4, 0)
    for slot, pocket, donor, count in SAMPLES:
        current, _ = struct.unpack_from('<iI', before, slot * 16)
        donor_pocket, donor_count, sort, flags = struct.unpack_from('<i3I', before, donor * 16)
        require(current in (-1, pocket) and donor_pocket == pocket and donor_count > 0, f'QK Bag slot {slot}')
        struct.pack_into('<i3I', after, slot * 16, pocket, count, sort, flags)
    start = NE_seed.payload_offset(source, contract)
    encoded = bytes(a ^ b ^ c for a, b, c in zip(source[start:start + len(before)], before, after, strict=True))
    body = source[:start] + encoded + source[start + len(before):-32]
    fixture = body + authenticate(body)
    require(NE_seed.bag(fixture, contract) == after, 'QK Bag readback differs')
    return fixture


def inputs():
    handoff = W21_layers.load_steps()['bh-handoff']
    output, = handoff['outputs']
    files = W21_layers.final_text_files(W21_layers.PRIVATE / output['path'], handoff['final_text'])
    root = IJ_tms.MOUNT_OUT
    raw = (root / 'manifest.json').read_bytes()
    require(digest(raw) == IJ_MANIFEST, 'QK IJ manifest differs from its pin')
    manifest = json.loads(raw)
    rel = 'romfs/' + W22_run.ITEM_TABLE
    table = (root / rel).read_bytes()
    require(digest(table) == manifest['files'][rel], 'QK IJ item table differs from its manifest')
    return files, table


def mount(value, data):
    require(value == 'english-bag-tms-summary' and data.parent.name == LABEL, 'unexpected QK run')
    files, table = inputs()
    state = W22_run.mount(PARTY, data, labels={LABEL})
    target = data / 'mods' / W22_run.MOD / 'romfs' / W22_run.ITEM_TABLE
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open('xb') as stream:
        stream.write(table)
    W21_layers.mount_final_text(files, data)
    save = data.parent / SAVE_MAIN
    fixture = bag_fixture(save.read_bytes())
    with NamedTemporaryFile(dir=save.parent, prefix='QK_', delete=False) as stream:
        stream.write(fixture)
        pending = Path(stream.name)
    pending.replace(save)
    return dict(state, seed=digest(fixture), items=digest(table), text_banks=len(files), language='en-US')
