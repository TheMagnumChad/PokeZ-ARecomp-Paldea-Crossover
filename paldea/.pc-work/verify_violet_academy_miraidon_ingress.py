"""Verify the two reviewed stock Violet routes for the same mount input."""

from hashlib import sha256
import json
import sys

from build_violet_academy_mount_flush import BASE_SHA, RUNTIME_SHA
from violet_academy_miraidon_owners import (
    ACADEMY_COURTYARD, CONTROLS, COURTYARD_RECEIPT_SHA, FOOT, FOOT_FRAME_SHA, FOOT_SHA, MOUNT,
    MOUNT_FRAMES, MOUNT_SHA, replay,
)
from violet_poco_path_owner_delta import frame_stamp
from violet_reference_crossover import EXPECTED, TERA
from violet_scene_enrollment_attribution import PACK_ARCHIVE, PROBE, STOCK_BUILD_ID, bounded, capture_name, json_input, require


MENU = 'bedroom-route-academy-miraidon-menu-01'
MENU_SHA = 'ef6bf05751fc572ae1321cded7f663ec9ff6c0de30d36ca5563c9f8fcad02a72'
MENU_FRAMES = {
    3780: 'b4079b2958d1b8c331a8e3c4d26caa4206aedcefc7c836aac5eab0d07c1d671b',
    4080: 'be108670f11911450821f3a7e1d40b7295c06e3afc1387c3e0814ba1a90c8509',
    4380: '0e7bd23427bf1493e51db4999968b50a6d592c794a6c563018fd87b57e3f220f',
    4680: 'e2e3b3632d4944f7fbc013ec08ebee884f6fe6c962d9a0c72d3688592d03873b',
}
MENU_INPUTS = ['2100 A 10', '3900 X 10', '4210 PLUS 10']
FIELD_INPUTS = ['2100 A 10', '3900 PLUS 10', '4550 LSTICK 0 28000 100', '5050 PLUS 10']
BASELINE = {'run': FOOT, 'receipt_sha256': FOOT_SHA, 'frame': 3780, 'frame_sha256': FOOT_FRAME_SHA,
            'checkpoint': ACADEMY_COURTYARD}
INPUT_OBJECT_SHA = '435adf274725fdbfd6b4acea4b69e1f3b1cb56bdf91a05efebb1ee24f55b212c'
HID_OBJECT_SHA = 'ce4a077eabe882b3d2f3abc44f22c1b0aaea7d008f702e8eb7140ef3d1b8b75f'


def matched(menu, field):
    require(menu['baseline'] == field['baseline'] == BASELINE
            and menu['bound_sha256'] == field['bound_sha256']
            and menu['bound_sha256']['tera_prebuilt_runtime'] == RUNTIME_SHA
            and menu['scheduled_inputs'] == MENU_INPUTS and field['scheduled_inputs'] == FIELD_INPUTS,
            'academy_miraidon_ingress_checkpoint_or_input_changed')


def verify():
    probe = json_input(PROBE / 'receipt.json')
    version = json_input(TERA / EXPECTED)
    require((probe['kind'], probe['stock_build'], probe['trace_subject'], probe['probe_sha256'], probe['stock_inputs_unchanged'])
            == ('violet_reference_pack_trace_relink', STOCK_BUILD_ID, PACK_ARCHIVE, BASE_SHA, True)
            and (version['title_id'], version['display_version']) == ('01008F6008C5E000', '4.0.0'),
            'academy_miraidon_ingress_probe_version_changed')
    checkpoint = bounded(PROBE / 'qa' / ACADEMY_COURTYARD / 'receipt.json', 64 * 1024)[0]
    require(sha256(checkpoint).hexdigest() == COURTYARD_RECEIPT_SHA, 'academy_miraidon_ingress_source_checkpoint_changed')
    kind = 'violet_native_reference_bedroom_route'
    menu_inputs = [(2100, 'A'), (3900, 'X'), (4210, 'PLUS')]
    menu_path, menu, _, _ = replay(MENU, MENU_SHA, kind, 1036, menu_inputs, probe)
    field_path, field, _, _ = replay(MOUNT, MOUNT_SHA, kind, 1120, CONTROLS, probe)
    matched(menu, field)
    for path, receipt, frames in ((menu_path, menu, MENU_FRAMES), (field_path, field, MOUNT_FRAMES)):
        for frame, digest in frames.items():
            frame_stamp(path, receipt, (capture_name(frame), digest))
    return {'kind': 'violet_academy_verified_stock_mount_input_routes', 'title_version': '4.0.0',
            'courtyard_receipt_sha256': COURTYARD_RECEIPT_SHA, 'archive_probe_sha256': BASE_SHA,
            'cached_input_contract': {'host_runtime_sha256': RUNTIME_SHA, 'input_object_sha256': INPUT_OBJECT_SHA,
                                      'hid_object_sha256': HID_OBJECT_SHA, 'script_button': 'PLUS', 'button_mask': '0x400'},
            'menu': {'receipt_sha256': MENU_SHA, 'reviewed_on_foot': 3780, 'reviewed_get_on_with_lead_selected': 4080,
                     'sole_action_tick': 4210, 'reviewed_menu_closed_and_mounted': [4380, 4680]},
            'field': {'receipt_sha256': MOUNT_SHA, 'reviewed_on_foot': 3780, 'mount_action_tick': 3900,
                      'reviewed_mounted': 4080, 'dismount_action_tick': 5050, 'reviewed_dismounted': 5280},
            'title_action_callback_or_socket_identified': False}


if __name__ == '__main__':
    if len(sys.argv) != 1:
        raise SystemExit('Verify only the two sealed Academy reference runs.')
    print(json.dumps(verify()), flush=True)
