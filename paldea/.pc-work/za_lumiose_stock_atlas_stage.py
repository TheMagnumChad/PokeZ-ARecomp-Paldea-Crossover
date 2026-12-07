"""Stage the exact stock Lumiose _01 ARC for private native map work."""

from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory

import za_poco_map_loose_texture_probe as probe


source, prior, require = probe.mips.source, probe.mips.prior, probe.require
PRIVATE = prior.PRIVATE
OUT = PRIVATE / 'za-lumiose-stock-atlas-01'
FILE = OUT / 'map_field_01.arc'
ARC_SHA = 'a39b6c518875950990c74d4efe720a4e604ab34af922a62cb8c32e45d4c8fc0c'
ARC_BYTES = 8_469_660
OWNER, SPAN, ORDINAL, _, (LOGICAL, _) = source.VIEWS['01']


def describe(member, target):
    require((member['logical_path'], member['decoded_bytes'], member['decoded_sha256']) == (LOGICAL, ARC_BYTES, ARC_SHA)
            and (OWNER, SPAN, ORDINAL) == ('arc/uidatamapview_map_field_01.truiv.trpak', (4036223008, 771552), 806)
            and target['whole_stored_tex_hash_full_hex'] == probe.VARIANT_01_HASH,
            'The stock Lumiose _01 identity changed.')
    return {'kind': 'za_private_stock_lumiose_atlas_stage', 'logical_path': LOGICAL,
            'staged_file_relative_to_private': FILE.relative_to(PRIVATE).as_posix(),
            'outer_arc_sha256': ARC_SHA, 'arc_bytes': ARC_BYTES,
            'mip_native_full_hash': probe.VARIANT_01_HASH, 'mip_sha256': target['whole_stored_sha256'],
            'source_owner': OWNER, 'source_owner_offset_and_width': list(SPAN), 'source_whole_read_ordinal': ORDINAL,
            'source_arc_identity_child_sha256': probe.mips.binding.CHILD,
            'source_mip_child_sha256': probe.geography.RUNS['source'][1],
            'raw_payload_output_bytes': 0, 'native_game_started': False, 'source_or_arc_modified': False}


def stage():
    require(PRIVATE.resolve(strict=True) == PRIVATE and OUT.resolve() == OUT and OUT.parent == PRIVATE
            and not OUT.exists(), 'Expected a fresh direct private _01 staging root.')
    with probe.read_variant_01() as (raw, member, target):
        proof = describe(member, target)
        require((len(raw), sha256(raw).hexdigest()) == (ARC_BYTES, ARC_SHA), 'The retained stock ARC bytes changed.')

    with TemporaryDirectory(dir=PRIVATE, prefix='za-lumiose-atlas-stage-') as temp:
        wrapper = Path(temp)
        require(wrapper.resolve(strict=True) == wrapper and wrapper.parent == PRIVATE,
                'The private work directory escaped its root.')
        pending = wrapper / OUT.name
        pending.mkdir()
        asset = pending / FILE.name
        with asset.open('xb') as stream:
            stream.write(raw)
        require(prior.pinned(asset, ARC_BYTES, ARC_SHA) == raw and not OUT.exists(),
                'The exact private ARC readback or fresh output root changed.')
        pending.rename(OUT)
    return proof


def self_test():
    member, target = probe.admit_variant_01()
    proof = describe(member, target)
    assert proof['staged_file_relative_to_private'] == 'za-lumiose-stock-atlas-01/map_field_01.arc'
    try:
        describe(member | {'decoded_sha256': '0' * 64}, target)
    except ValueError:
        print(json.dumps(proof | {'staged': False}, allow_nan=False), flush=True)
        return
    raise AssertionError('Admitted a changed stock ARC.')


if __name__ == '__main__':
    cli = ArgumentParser(description=__doc__)
    modes = cli.add_mutually_exclusive_group(required=True)
    modes.add_argument('--stage', action='store_true')
    modes.add_argument('--self-test', action='store_true')
    if cli.parse_args().stage:
        print(json.dumps(stage() | {'staged': True}, allow_nan=False), flush=True)
    else:
        self_test()
