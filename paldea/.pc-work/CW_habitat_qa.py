"""Admit the future closed CW host and replay three Paldea Habitat views for the lead."""

import json
from pathlib import Path
import re
import sys
from unittest.mock import patch

import CW_habitat_overlay as cw


BUILD_JOB = 'paldea-unified-za-w17-habitat-overlay-host-01-build'
LABEL = 'w17-habitat-overlay-a01'
WINDOWS = {'Fletchling': (5370, 5620), 'Fletchinder': (6750, 7000), 'Houndour': (8330, 8610)}
DRAW = re.compile(r'\[w17-cw\] draw frame=(\d+) region=paldea slot=(\d+) form=(\d+) cells=(\d+) mask_sha256=([0-9a-f]{64})')


def preflight(path):
    stage, manifest_sha, _ = cw.replay_stage()
    plan = json.loads(path.read_bytes())
    label = LABEL if stage == cw.LEGACY_OUT else LABEL + '-seal-01'
    if plan['label'] != label or plan['w17_pokedex_ingredient'] != 'lumiose':
        raise ValueError('Unexpected CW replay plan')
    if cw.digest((stage / 'manifest.json').read_bytes()) != manifest_sha:
        raise ValueError('CW replay needs the pinned -03b stage')
    return cw.check(stage)['profiles']['compass']['regions']['paldea']['witnesses']


def verify_draws(log, witnesses):
    draws = [(int(fr), int(slot), int(form), int(cells), sha) for fr, slot, form, cells, sha in DRAW.findall(log)]
    for species, witness in witnesses.items():
        lo, hi = WINDOWS[species]
        expected = (witness['slot'], witness['form'], witness['lit_cells'], witness['mask_sha256'])
        if not any(lo <= fr <= hi and (slot, form, cells, sha) == expected for fr, slot, form, cells, sha in draws):
            raise ValueError(f'{species} CW map draw did not match its expected cells before the capture')


def run(path):
    from CT_habitat_qa import ENV, HOOK, full, views

    witnesses = preflight(path)
    stage, manifest_sha, host = cw.replay_stage()
    build_job = BUILD_JOB if host == cw.HOST else BUILD_JOB + '-seal-01'
    receipt_path = host / 'receipt.json'
    if not receipt_path.is_file():
        raise ValueError(f'CW replay is gated on lead build {build_job}')
    receipt = json.loads(receipt_path.read_bytes())
    if (receipt.get('ct_habitat_hook_sha256') != views.digest(HOOK)
            or receipt.get('cw_habitat_manifest_sha256') != manifest_sha):
        raise ValueError('CW host receipt does not admit this CT hook and overlay stage')
    env = {ENV: '1', 'LARECOMP_W17_HABITAT_OVERLAY': stage.as_posix(), 'LARECOMP_W17_HABITAT_PROFILE': 'compass'}
    with patch.multiple(full, OUT=host, BUILD_JOB=build_job):
        status = full.run(str(path), '', w12_02=True, flags=False, layer='CT_dex_distribution', extra_env=env)
    if status not in (None, 0):
        return status
    log = views.PRIVATE / 'unified-za-qa' / json.loads(path.read_bytes())['label'] / 'game.log'
    verify_draws(log.read_text(encoding='utf-8', errors='replace'), witnesses)
    print('CW draw readback passed for all three Paldea entries')
    return 0


if __name__ == '__main__':
    plan = Path(sys.argv[-1])
    if sys.argv[1] == '--check':
        print(json.dumps(preflight(plan), sort_keys=True))
    else:
        raise SystemExit(run(plan))
