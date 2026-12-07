"""VX: MH_smoke.host_pin without recomposing the label (static; used by MH_mh76..mh81 checks).

MH_smoke.host_pin re-runs MH_build.prepared(label) to compare the build receipt's merged unit hashes. From mh-76 on that
is a chain of compositions (40+ min for mh-79), longer than a smoke spec's timeout. The receipt's merged_unit_sha256 is
written by MH_build.build from plan['units'][u]['merged_sha256'], and the label's self-test writes the same plan as
MH_<label>-manifest.json, so comparing the receipt with the manifest is the same proof, in milliseconds. A manifest
older than the build (sources changed after the self-test) fails the comparison: rerun the self-test, or rebuild.
"""
import json
from pathlib import Path

import MH_smoke as smoke

HERE = Path(__file__).resolve().parent
av = smoke.av


def host_pin(build_label, build_run=None):
    if build_run is not None:
        smoke.require(av.label(build_run), 'Build run must be a private run label')
    receipt = av.PRIVATE / f'za-{build_label}' / 'receipt.json'
    if not receipt.is_file():
        return None
    av.check_release(build_run or build_label)
    body = json.loads(receipt.read_bytes())
    manifest = json.loads((HERE / f'MH_{build_label}-manifest.json').read_bytes())
    want = {u: v['merged_sha256'] for u, v in manifest['units'].items()}
    smoke.require(body['kind'] == smoke.HOST_KIND and body['merged_unit_sha256'] == want,
                  f'za-{build_label} does not match MH_{build_label}-manifest.json (stale manifest: rerun the self-test; '
                  f'else rebuild under a fresh label)')
    return av.digest(receipt)
