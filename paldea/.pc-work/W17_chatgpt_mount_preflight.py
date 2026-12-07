"""Exercise the exact W17 mount and flatc fallback on an independent W12 copy."""

from hashlib import sha256
import json
import shutil

from W17_chatgpt_remap_readback import PRIVATE, SOURCE, readback
import W17_mount as mount


DATA = PRIVATE / 'chatgpt' / 'W17' / 'dry-01'


if __name__ == '__main__':
    evidence = readback()
    if DATA.resolve() != DATA:
        raise ValueError('The private dry-run path is redirected')
    personal = DATA / 'mods' / SOURCE.name / 'romfs' / mount.PERSONAL
    source = SOURCE / 'romfs' / mount.PERSONAL
    if sha256(source.read_bytes()).hexdigest() != evidence['w12_personal_sha256']:
        raise ValueError('Sealed W12 personal changed before staging the dry copy')
    personal.parent.mkdir(parents=True, exist_ok=False)
    with personal.open('xb') as target, source.open('rb') as original:
        shutil.copyfileobj(original, target)
    result = mount.mount(DATA, 'hyperspace')
    if (sha256(source.read_bytes()).hexdigest() != evidence['w12_personal_sha256']
            or result['contents_rows'] != evidence['total_native_rows_candidate']
            or result['rows_needing_flatc'] != evidence['native_number_rows_needing_flatc']):
        raise ValueError('Dry run differed from the verified private mount prediction')
    result['patched_personal_sha256'] = sha256(personal.read_bytes()).hexdigest()
    result['manifest_sha256'] = evidence['manifest_sha256']
    with (DATA / 'readback.json').open('x', encoding='utf-8') as out:
        json.dump(result, out, indent=2)
        out.write('\n')
    print(json.dumps(result))
