"""Extend the Violet door stage with the opening's lighthouse threshold."""
import argparse

import UM_doors as um
from RN_open import LH
from UF_doors import du, info, oy, stage

STAGE = du.source.SV_SOURCE.workspace(um.STAGE.parent) / 'oy-doors-04'
ROOM = 'a_w01_i01'
AREA = 'p1_um13'
KEYS = ('uv_lhouse_a', 'uv_lhouse_b')
STOPPER = ('stopper_legend_0100', 'legend_0100')


def classify(outer, inner, imported):
    if inner['source_zone'] != ROOM:
        return um.classify(outer, inner, imported)
    data = info(outer)
    oy.require(imported[ROOM] == AREA and (data['stopperId'], data['stopperFlag']) == STOPPER
               and all(info(end)['fadeType'] == 'black' for end in (outer, inner)),
               'Violet lighthouse doorway changed')
    return 'UF', AREA, 'Opening lighthouse contact guarded by SI Arven completion'


def stopper():
    return dict(room=ROOM, area=AREA, point=KEYS[1], marker=STOPPER[0],
                event=STOPPER[1], source_demo='d110', opening_flag=LH)


def build():
    assets, scenes, audit, report = um.build(STAGE, classify, {ROOM: KEYS})
    report['lighthouse_stopper'] = stopper()
    return assets, scenes, audit, report


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode', choices=('stage', 'check'))
    stage(STAGE, check=parser.parse_args().mode == 'check', builder=build)
