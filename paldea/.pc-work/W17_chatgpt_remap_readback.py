"""Build and verify a separate W17 overlay with the sealed W12 species remap."""

from hashlib import sha256
import json

from O_closed_anchors import PRIVATE
from W17_msg import Msg
from za_w12_for_w17 import SOURCE
import W17_dex as dex
import W17_mount as mount


STAGING = PRIVATE / 'chatgpt' / 'W17' / 'remap-01'
REMAP_SHA = '87e244d8ea56767f59f7bfd456469ebe824f72add1dbd217aac974a59b4e3237'
STOCK_OVERLAY = 'f6472536dae59f558da58d2cd9051964303123c50f7c4a5c8760fde850d707ea'


def readback():
    original_manifest = dex.OVERLAY / 'overlay-manifest.json'
    if sha256(original_manifest.read_bytes()).hexdigest() != STOCK_OVERLAY:
        raise ValueError('The queued W17 text manifest changed')
    if sha256(dex.REMAP.read_bytes()).hexdigest() != REMAP_SHA or STAGING.resolve() != STAGING:
        raise ValueError('Unexpected W12 remap or redirected private output')
    slots, ready = dex.load_remap()
    if not ready or set(slots) != set(range(1011, 1026)) or len(set(slots.values())) != 15:
        raise ValueError('The exact W12 15-slot remap changed')
    dex.W17 = mount.W17 = STAGING
    dex.OVERLAY = mount.OVERLAY = STAGING / 'overlay'
    dex.MOD_ROOT = dex.OVERLAY / 'mods' / dex.MOD / 'romfs'
    if not STAGING.exists():
        STAGING.mkdir(parents=True, exist_ok=False)
        dex.build()
    manifest, plan = mount.verify()
    if not manifest['remap_ready'] or plan['remap'] != {str(k): v for k, v in slots.items()}:
        raise ValueError('Private overlay does not use the exact sealed remap')

    for lang in dex.ZA_LANGS:
        folder = dex.MOD_ROOT / 'ik_message' / 'dat' / lang / 'common'
        output = Msg((folder / 'zukan_comment_A.dat').read_bytes(), (folder / 'zukan_comment_A.tbl').read_bytes())
        violet, _, _ = dex.msg(dex.SV_FILES, 'message', dex.SV_LANG[lang], 'zukan_comment_B')
        for dev, slot in slots.items():
            source = violet.get(f'ZKN_COMMENT_B_{dev:03d}_000')
            if source is None or dex.placeholder(source[0]) or output.get(f'ZKN_COMMENT_A_{slot:03d}_000') != source:
                raise ValueError(f'{lang}: exact remapped comment did not round-trip for {dev}')

    raw = (SOURCE / 'romfs' / mount.PERSONAL).read_bytes()
    present = {row.struct(0, 'HH') for row in mount.root(raw).vector_tables(0) if row.scalar(1, 'B')}
    by_dev = {row['dev']: row for row in plan['species']}
    playable = [d for d in plan['append_order_devs'] if (by_dev[d]['slot'], 0) in present]
    numbers = {by_dev[d]['slot']: 365 + index for index, d in enumerate(playable)}
    if len(numbers) != len(playable) or not set(slots.values()) <= numbers.keys():
        raise ValueError('The numbered view loses or duplicates a remapped base form')
    stock = mount.stock_contents()
    mount.contents_bytes(stock + [(len(stock) + 1 + i, by_dev[dev]['slot'], mount.SECTION)
                                  for i, dev in enumerate(playable)])
    _, needs_flatc = mount.number_rows(raw, numbers)
    if sha256(original_manifest.read_bytes()).hexdigest() != STOCK_OVERLAY:
        raise ValueError('The queued W17 text manifest was modified')

    private_manifest = mount.OVERLAY / 'overlay-manifest.json'
    result = {'manifest_sha256': sha256(private_manifest.read_bytes()).hexdigest(),
              'plan_sha256': manifest['plan_sha256'], 'w12_personal_sha256': sha256(raw).hexdigest(),
              'files': len(manifest['files']), 'languages': len(dex.ZA_LANGS),
              'remapped_base_comments': len(dex.ZA_LANGS) * len(slots), 'new_native_rows_candidate': len(numbers),
              'total_native_rows_candidate': len(stock) + len(numbers), 'native_number_rows_needing_flatc': len(needs_flatc),
              'section_candidate': mount.SECTION, 'queued_overlay_sha256': STOCK_OVERLAY}
    metadata = STAGING / 'readback.json'
    payload = (json.dumps(result, indent=2) + '\n').encode()
    if metadata.exists():
        if metadata.read_bytes() != payload:
            raise ValueError('Existing readback differs from current inputs')
    else:
        with metadata.open('xb') as output:
            output.write(payload)
    return result


if __name__ == '__main__':
    print(json.dumps(readback()))
