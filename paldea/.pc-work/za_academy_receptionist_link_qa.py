"""Verify the repaired private receptionist registration in a fresh hidden profile."""

import json
from unittest.mock import patch

import za_paldea_launcher_qa as launcher
import za_paldea_world_qa as world
from za_academy_receptionist_scope import PLACEMENT_DB
from za_native_hotel_saved_pose_compare import released_report
from za_native_station_profile_diff import bounded_bytes


RUN = 'clerk-03'


def run():
    data = world.QA / RUN / 'data/za'
    source = released_report('paldea-unified-za-academy-placement-link-01',
                             '5a1637f2ae8915171dbcfd0b191ea73fb90cc1ab3a56668786c7df54eaf4174f')
    if data.parents[1].exists():
        raise ValueError('Expected a fresh private launcher profile')
    with (patch.multiple(launcher, LAUNCHER_RECEPTION_UNIQUE_RUN=RUN, LAUNCHER_RECEPTION_UNIQUE_DATA=data),
          patch.multiple(world, LAUNCHER_RECEPTION_UNIQUE_DATA=data,
                         RECEPTION_DRIVER_PROFILES=(*world.RECEPTION_DRIVER_PROFILES, data),
                         RECEPTION_DRIVER_FIT_PROFILES=(*world.RECEPTION_DRIVER_FIT_PROFILES, data),
                         RECEPTION_DRIVER_OUTFIT_PROFILES=(*world.RECEPTION_DRIVER_OUTFIT_PROFILES, data))):
        launcher.main(academy_reception_unique=True)
    receipt = json.loads(bounded_bytes(data.parents[1] / 'receipt.json', 512 << 10))
    actor = receipt['native_driver_at_reception']
    placement = actor['private_receptionist_scope']['outputs'][PLACEMENT_DB]
    if (placement['sha256'] != source['placement_sha256'] or not receipt['same_complete_save_and_party']
            or not actor['unique_appearance_complete']):
        raise ValueError('The corrected private placement was not admitted as a live Academy receptionist')


if __name__ == '__main__':
    run()
