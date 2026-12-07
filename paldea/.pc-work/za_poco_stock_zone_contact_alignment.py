"""Align the exact original negative-winding sheet to verified Violet support in memory."""

from fractions import Fraction
from hashlib import sha256
import json
from math import isfinite

from build_za_hotel_host_clock import require
from za_native_hotel_saved_pose_compare import released_report
from za_poco_independent_scene import support_height
from za_poco_stock_wild_instance import poco_origin
from za_poco_stock_zone_contact_wire import GROUND_JOB, GROUND_SHA, observe_contact
from za_poco_stock_zone_grounding import F32, HEIGHT_TOLERANCE, REBASED_SCENE_SHA, one_y_cell
from za_poco_wild_zone_qa import SCENE_BYTES, VOLUME_JOB, VOLUME_SHA


CONTACT_JOB = 'paldea-za-poco-stock-zone-contact-wire-02'
CONTACT_SHA = 'dfdb719cdc5b73e350b3cb046f64aea43ccfe16a844251d1b97fbaeb68f5ded2'
FOOT_RESIDUAL = 0.014057861328126364
STRICT_QUAD = {'section_ordinal': 0, 'primitive_ordinal': 18, 'primitive_shape': 'admitted_planar_quad',
               'strict_triangle_interior': True, 'positive_y_winding': False}
IDENTITY_MODEL_POSE = {'pos': [0., 0., 0.], 'rot': [0., 0., 0.], 'scale': [1., 1., 1.]}


def contact_authority():
    receipt = released_report(CONTACT_JOB, CONTACT_SHA)
    ground = released_report(GROUND_JOB, GROUND_SHA)
    model = receipt['contact_model_shape']
    require(receipt['kind'] == 'za_private_poco_one_strict_original_volume_contact_and_model_wire'
            and receipt['previous_complete_ray_receipt_sha256'] == GROUND_SHA and receipt['one_contact_y_winding'] == 'negative'
            and receipt['strict_exact_contact_source_primitives'] == [STRICT_QUAD]
            and model['status'] == 'exact_model_shape_slots_and_collider_path' and model['all_pose_fields_explicit'] is True
            and model['stored_model_pose'] == IDENTITY_MODEL_POSE
            and model['original_root_xz_maps_to_mesh_xz_zero_for_that_transform'] is True
            and ground['exact_original_violet_saved_foot_support'] is True
            and ground['saved_foot_to_original_violet_floor_difference'] == FOOT_RESIDUAL,
            'The exact negative-winding contact, identity component transform or Violet foot support changed')
    return receipt


def projected_error(desired, actual):
    require(isfinite(actual) and abs(actual) < 100_000 and F32.unpack(F32.pack(actual))[0] == actual,
            'The stored scene Y must be a bounded finite native F32')
    bits = int.from_bytes(F32.pack(actual), 'little')
    neighbors = (1, 0x80000001) if actual == 0 else (bits - 1, bits + 1)
    error = abs(desired - Fraction(actual))
    distances = [abs(desired - Fraction(F32.unpack(value.to_bytes(4, 'little'))[0])) for value in neighbors]
    require(error <= min(distances) and error <= HEIGHT_TOLERANCE, 'A closer F32 or out-of-tolerance separation remains')
    return error


def align_contact(body, terrain):
    authority = contact_authority()
    contact, local_y, bounds = observe_contact(body)
    require(json.loads(json.dumps(contact)) == authority and len(bounds) == 4,
            'The exact independently reconstructed strict quad or component transform changed')
    saved = poco_origin()
    support = Fraction(support_height(terrain, saved[0], saved[2]))
    foot = Fraction(saved[1])
    require(float(foot - support) == FOOT_RESIDUAL, 'The unchanged signed player foot did not reproduce its independently checked support residual')
    low, high = bounds[STRICT_QUAD['section_ordinal']]
    require(low[0] <= 0 <= high[0] and low[2] <= 0 <= high[2] and low[1] <= local_y <= high[1],
            'The exact strict original face contact escaped its independent section bounds')
    target = support - local_y
    output, actual = one_y_cell(body, saved, float(target), released_report(VOLUME_JOB, VOLUME_SHA))
    error = projected_error(target, actual)
    require(len(output) == SCENE_BYTES, 'Expected an unchanged-size diagnostic with only the stored Y field changed')
    local_foot = foot - Fraction(actual)
    foot_in_bounds = min(lo[1] for lo, _ in bounds) <= local_foot <= max(hi[1] for _, hi in bounds)
    return output, {'contact_wire_report_sha256': CONTACT_SHA, 'rebased_source_scene_sha256': REBASED_SCENE_SHA,
                    'aligned_scene_sha256': sha256(output).hexdigest(), 'aligned_scene_bytes': len(output),
                    'signed_foot_to_independent_violet_floor_difference': FOOT_RESIDUAL,
                    'represented_f32_sheet_to_violet_support_separation': float(error),
                    'exact_sheet_contact_within_corroborated_local_section_box': True,
                    'saved_foot_within_local_union_y_after_alignment': foot_in_bounds,
                    'only_exact_scene_object_y_changed': True, 'root_y_delta': actual - saved[1],
                    'new_mesh_contact_occurrence_or_native_zone_occupancy_verified': False}


def self_test():
    assert projected_error(Fraction(11, 8), 1.375) == 0
    try:
        projected_error(Fraction(11, 8), 1.376953125)
    except ValueError:
        pass
    else:
        raise AssertionError('A hand offset was accepted despite the exact representable support geometry')
    floor, native_contact = Fraction(123, 8), Fraction(-1, 32)
    goal = floor - native_contact
    assert projected_error(goal, float(goal)) == 0 and Fraction(float(goal)) + native_contact == floor
    contact_authority()
    print('Nearest native F32, strict sheet-to-support projection and exact released contact authority passed.')


if __name__ == '__main__':
    self_test()
