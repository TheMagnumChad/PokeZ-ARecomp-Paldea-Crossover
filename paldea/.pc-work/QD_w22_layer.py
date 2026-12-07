"""Mount the sealed W12 -03b layer and its moves-03b composition for positive Ogerpon QA."""

import json
import sys
from functools import partial
from unittest.mock import patch

import MH_build as MH
import W17_w12_02 as W12
import W20H_run as W20
import W22_build as W22
import W22_run as R

LABEL = 'qd-ogerpon-a01'
STAGE = W20.STAGE.with_name('moves-03b-w12-03b')
STAGE_RECEIPT = STAGE.with_name('qd-moves-03b-receipt.json')


def checked_stage(pins, manifest_sha):
    report, rows = W20.stage_files(STAGE, manifest_sha)
    R.require(report['kind'] == 'w20-moves-03b' and report['w12_personal_sha256'] == pins['personal_sha256'],
              'moves-03b personal must be composed on the sealed W12 -03b base')
    row = rows[W22.PERSONAL.removeprefix('romfs/')]
    personal = STAGE / row['relative_file']
    R.require(W22.digest(personal) == row['sha256'], 'composed personal differs from moves-03b manifest')
    form = W22.personal_rows(personal).get((832, 6))
    R.require(form and form['present'] and form['abilities'][0] == 302,
              'composed personal 832-6 must have Embody Aspect ability 302')
    return STAGE, manifest_sha


def stage():
    import W20_moves03b as moves

    _, pins = MH.mh39_seal(MH.MH39_LAYER)
    with patch.object(moves.W, 'W12_MOD', MH.MH39_LAYER):
        moves.stage(output=STAGE)
    digest = W22.digest(STAGE / 'overlay-manifest.json')
    checked_stage(pins, digest)
    MH.write_json_atomic(STAGE_RECEIPT, {'w12': pins, 'moves_manifest_sha256': digest})
    print(json.dumps({'stage': STAGE.name, 'moves_manifest_sha256': digest, 'ogerpon_832_6_ability': 302}))


def staged_moves(pins):
    receipt = json.loads(STAGE_RECEIPT.read_bytes())
    R.require(receipt['w12'] == pins, 'moves-03b stage receipt belongs to a different W12 seal or input')
    return checked_stage(pins, receipt['moves_manifest_sha256'])


def check_host(receipt):
    _, pins = MH.mh39_seal(MH.MH39_LAYER)
    R.require(all(receipt['w22_readiness'].get(k) == v for k, v in pins.items()),
              'mh-39 was built for a different W12 seal or regeneration input')
    staged_moves(pins)


def mount(value, data):
    manifest, pins = MH.mh39_seal(MH.MH39_LAYER)
    moves = staged_moves(pins)
    w12_mount = partial(W12.mount_w12, source=MH.MH39_LAYER, seal=(manifest, pins['manifest_sha256']))
    state = R.mount(value, data, labels={LABEL}, w12_mount=w12_mount, moves_stage=moves)
    return dict(state, ogerpon_832_6_ability=302)


if __name__ == '__main__':
    if sys.argv[1:] != ['stage']:
        raise SystemExit('usage: QD_w22_layer.py stage')
    stage()
