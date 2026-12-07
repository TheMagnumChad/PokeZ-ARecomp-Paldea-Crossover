"""Seal one standalone user-supplied main for the private Violet 4.0.0 reference."""

from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import re
import struct
from tempfile import TemporaryDirectory

from build_violet_reference_pack_trace import PROBE, STOCK_BUILD_ID
from violet_reference_crossover import PRIVATE
from violet_scene_enrollment_attribution import bounded


SUPPLIED_MAIN = 'violet-reference-supplied-main-01'
SEED = PRIVATE / SUPPLIED_MAIN
SUPPLIED_MAIN_BYTES = 3_236_463
TITLE_ID, DISPLAY_VERSION = '01008F6008C5E000', '4.0.0'
ACCOUNT_QA_SHA = '29d533696260218c8c2868cb9b58994decff17702d47a0e9230ac1571e8a4854'
ACCOUNT_SLOT_SHA = '811e555e4ec1eb12a76c4c75edaf7306d9befa47215e71001fa152aa936e2509'
HEX = re.compile(r'[0-9a-f]{64}')


def native_main_path(profile, account):
    lo, hi = struct.unpack('<QQ', account)
    return profile / 'save' / f'{hi:016x}{lo:016x}' / 'main'


def read_receipt(path, expected):
    raw, _ = bounded(path, 64 * 1024)
    if not HEX.fullmatch(expected) or sha256(raw).hexdigest() != expected:
        raise ValueError('The exact private Violet seed or account provenance receipt changed.')
    return json.loads(raw)


def reference_account():
    reference = PROBE / 'qa/progression-first-field-01'
    source = reference / 'profile/account.uid'
    qa = read_receipt(reference / 'receipt.json', ACCOUNT_QA_SHA)
    slot = read_receipt(PRIVATE / 'runs/paldea-violet-reference-first-field-01/profile.json', ACCOUNT_SLOT_SHA)
    if (qa['launcher_build'] != STOCK_BUILD_ID or not qa['passed'] or not qa['fresh_private_profile']
            or qa['global_input_or_desktop_switch'] is not False
            or qa['launch_command'][-2:] != ['--profile', str(reference / 'profile')]
            or slot['status'] != 'passed' or not slot['lease_released'] or not slot['all_children_exited']):
        raise ValueError('Use the exact completed fresh Violet reference account.')
    account, _ = bounded(source, 16)
    if len(account) != 16:
        raise ValueError('The exact private reference account must have 16 bytes.')
    return account


def stage(source):
    if (not source.is_absolute() or source.name != 'main' or source.resolve(strict=True) != source
            or source.parent.parent.name.casefold() in ('save', 'save-tx')
            or SEED.exists() or SEED.resolve() != SEED):
        raise ValueError('Provide one standalone main and a fresh direct private seed destination.')
    payload, _ = bounded(source, SUPPLIED_MAIN_BYTES)
    if len(payload) != SUPPLIED_MAIN_BYTES:
        raise ValueError('The supplied main must have exactly 3,236,463 bytes.')
    account = reference_account()
    receipt = {'kind': 'user_supplied_violet_main', 'target_title_id': TITLE_ID, 'target_display_version': DISPLAY_VERSION,
               'main_bytes': SUPPLIED_MAIN_BYTES, 'main_sha256': sha256(payload).hexdigest(),
               'account_sha256': sha256(account).hexdigest(), 'reference_account_qa_sha256': ACCOUNT_QA_SHA,
               'source_main_copied_byte_exact': True}
    with TemporaryDirectory(dir=SEED.parent, prefix=f'.{SUPPLIED_MAIN}-') as scratch:
        temporary = Path(scratch)
        profile = temporary / 'profile'
        main = native_main_path(profile, account)
        main.parent.mkdir(parents=True)
        for path, data in ((profile / 'account.uid', account), (main, payload)):
            with path.open('xb') as stream:
                stream.write(data)
            if bounded(path, len(data))[0] != data:
                raise ValueError('Private Violet seed copy readback changed.')
        raw = (json.dumps(receipt, indent=2) + '\n').encode('utf-8')
        with (temporary / 'receipt.json').open('xb') as stream:
            stream.write(raw)
        temporary.rename(SEED)
    return {'private_seed': SUPPLIED_MAIN, 'receipt_sha256': sha256(raw).hexdigest(),
            'main_bytes': SUPPLIED_MAIN_BYTES, 'source_main_copied_byte_exact': True}


def sealed_seed(expected):
    receipt = read_receipt(SEED / 'receipt.json', expected)
    if ((receipt['kind'], receipt['target_title_id'], receipt['target_display_version'], receipt['main_bytes'],
         receipt['reference_account_qa_sha256'], receipt['source_main_copied_byte_exact'])
            != ('user_supplied_violet_main', TITLE_ID, DISPLAY_VERSION, SUPPLIED_MAIN_BYTES, ACCOUNT_QA_SHA, True)
            or not all(HEX.fullmatch(receipt[key]) for key in ('main_sha256', 'account_sha256'))):
        raise ValueError('Expected the one sealed private supplied Violet main.')
    return SEED / 'profile', {leaf: receipt[key] for leaf, key in
                              (('account.uid', 'account_sha256'), ('main', 'main_sha256'))}


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, required=True, help='Standalone main explicitly provided for the private test')
    print(json.dumps(stage(parser.parse_args().source)), flush=True)


if __name__ == '__main__':
    main()
