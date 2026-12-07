"""UC run layer: QD's sealed -03b + moves-03b mount, plus the QB texture layer and the UC Ogerpon mask-texture layer."""
import json
import os
import shutil
import sys
from functools import partial
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import MH_build as MH
import QD_w22_layer as QD
import W12_qb_texture_layer as QB
import W17_w12_02 as W12
import W22_run as R

LABELS = {'uc-og-teal-a01', 'uc-og-wellspring-a01', 'uc-og-hearthflame-a01', 'uc-og-cornerstone-a01',
          'uc-terapagos-a01'}
UC_TEXTURES = 'w12-sv-pokemon-uc-og-textures-01'


def link_layer(src, data, name):
    manifest = json.loads((src / 'overlay-manifest.json').read_bytes())
    target = Path(data) / 'mods' / name
    target.mkdir(parents=True, exist_ok=False)
    for row in manifest['files']:
        s, d = src / row['relative_file'], target / row['relative_file']
        d.parent.mkdir(parents=True, exist_ok=True)
        if s.stat().st_size != row['size']:
            raise ValueError(f'{name}: {row["relative_file"]} size differs from manifest')
        try:
            os.link(s, d)
        except OSError:
            shutil.copyfile(s, d)
    shutil.copyfile(src / 'overlay-manifest.json', target / 'overlay-manifest.json')


def mount(value, data):
    manifest, pins = MH.mh39_seal(MH.MH39_LAYER)
    moves = QD.staged_moves(pins)
    w12_mount = partial(W12.mount_w12, source=MH.MH39_LAYER, seal=(manifest, pins['manifest_sha256']))
    state = R.mount(value, data, labels=LABELS, w12_mount=w12_mount, moves_stage=moves)
    QB.mount(data)                                                  # QB 27-file texture repair (stacks after -03b)
    link_layer(QB.MODS / UC_TEXTURES, data, UC_TEXTURES)           # UC: Ogerpon pm1120_12..14 body_b textures
    return dict(state, qb_textures=QB.OUTPUT.name, uc_textures=UC_TEXTURES)
