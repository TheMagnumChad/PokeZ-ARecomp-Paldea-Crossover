"""Verify the complete release set before exposing it to W21."""
import json
import os
from hashlib import sha256

import JU_w24_rebuild as rebuild


def main():
    os.environ.update(W24_C3_OUT=rebuild.OUT_NAME, W24_C3_EXTRA='1', W24_C3_REV='04')
    import W24_convert3 as converter

    marker = converter.ROOT / 'ko-verified'
    marker.unlink(missing_ok=True)
    if rebuild.verify():
        return 1
    jx, kj = ('chars3g-jx-02', 'chars3g-kj-02') if rebuild.OUT_NAME == 'chars3g-full-01' else ('chars3g-jx-03', 'chars3g-kj-03')  # OX: -03 = SV-fill + PG eyes
    references = {key: jx for key in converter.EXTRA}
    references['tr0240_electricity-tr0240_00'] = kj
    for key, reference in references.items():
        pack = converter.ROOT / key
        expected = converter.X.W24 / reference / key / 'pack-manifest.json'
        files = json.loads((pack / 'pack-manifest.json').read_bytes())['files']
        if files != json.loads(expected.read_bytes())['files']:
            raise ValueError(f'{key} differs from {reference}')
        for rel, metadata in files.items():
            if sha256((pack / 'romfs' / rel).read_bytes()).hexdigest() != metadata['sha256']:
                raise ValueError(f'{key}: {rel} differs from its manifest')
    marker.touch()
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
