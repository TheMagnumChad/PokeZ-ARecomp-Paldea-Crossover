"""Prepare the typed Spewpa form 18 definition for a registered native placement."""

from math import ceil, floor, isfinite
import re
import sys

import violet_compass_fixed_species_wild_membership as membership
from za_native_hotel_saved_pose_compare import released_report

WILD = membership.wild
LINEAGE_JOB = 'paldea-za-compass-spewpa-evolution-lineage-01'
LINEAGE_SHA = 'f33ea10e1c2400181881a413428e78cca0a168b593f88c788fa677bf5e7f3593'
SOURCE_SHA = '6955830c9e22aa8643fc397a03ca60f9bd746804c1571ae4c15c326239ede5e8'
TARGET = (666, 18)
ELIGIBLE_SELECTOR = (1, 15, 17)  # Area One, flower biome, admitted source substance.


def source_form():
    """Read only under lead-approved source staging. No output files or running game."""
    _, _, restored, receipt = membership.admission(None)
    original = membership.payloads(restored, receipt)
    schemas, _ = WILD.stock_schemas()
    schema, digest = schemas['']
    if digest != receipt['tables'][0]['stock_schema_sha256']:
        raise ValueError('The restored base reflection changed.')
    budget = membership.inventory._Budget()
    shape, eligible = WILD.reflected_shape(original[''], schema, budget)
    if shape['edition_union_eligible'] != membership.REQUIRED_ELIGIBLE['']:
        raise ValueError('The restored base roster row count changed.')
    membership.required_form({'base': eligible})
    at, = eligible[membership.RESTORED_FORM]
    row = WILD._Reader(memoryview(original['']), budget).table(at)
    fields = WILD.species_shape(schema)
    values = [WILD.field_value(row, fields[name]) for name in ('minlevel', 'maxlevel')]
    if any(not value['value_verified'] for value in values):
        raise ValueError('The restored source level bounds are unverified.')
    levels = tuple(value['value'] for value in values)
    if levels != (8, 20):
        raise ValueError('The restored source level bounds changed.')
    return membership.RESTORED_FORM, levels


def canonical_definition(source, definition_id, point, levels):
    key, source_levels = source
    if (key, tuple(source_levels)) != (membership.RESTORED_FORM, (8, 20)):
        raise ValueError('Expected the exact eligible restored base form.')
    if not re.fullmatch(r'[a-z][a-z0-9_]{0,63}', definition_id) or tuple(point) != ELIGIBLE_SELECTOR:
        raise ValueError('Expected a named definition for an admitted Area One flower point.')
    if (len(levels) != 2 or any(type(level) not in (int, float) or not isfinite(level) for level in levels)
            or not 1 <= levels[0] <= levels[1] <= 100):
        raise ValueError('Invalid typed source point level bounds.')
    low, high = max(source_levels[0], ceil(levels[0])), min(source_levels[1], floor(levels[1]))
    if low > high:
        raise ValueError('Species and point have no common integer level.')
    return dict(id=definition_id, devNo=key[0], formNo=key[1], minLevel=low, maxLevel=high)


def retained_authorities():
    source = released_report('paldea-violet-compass-fixed-species-wild-membership-01', SOURCE_SHA)
    _, _, _, receipt = membership.admission(None)
    lineage = released_report(LINEAGE_JOB, LINEAGE_SHA)
    row = receipt['restored_base']
    stored, = lineage['restored_form']['routes']
    if (source['restored_wild_roster_receipt_sha256'] != membership.WILD_RECEIPT
            or row['restored_species_form'] != list(membership.RESTORED_FORM)
            or row['sha256'] != membership.RESTORED_SHA
            or lineage['restored_form']['source_species_form'] != list(membership.RESTORED_FORM)
            or stored['target_key_as_stored'] != list(TARGET) or stored['method_id'] != 4
            or stored['level_threshold'] != 12 or stored['exact_target_personal_key_present'] is not True):
        raise ValueError('The restored roster or original native evolutionary lineage changed.')
    return stored


def self_test():
    retained_authorities()
    source = (membership.RESTORED_FORM, (8, 20))
    args = ('paldea_area01_spewpa_18', ELIGIBLE_SELECTOR)
    assert canonical_definition(source, *args, (9.2, 21)) == {
        'id': args[0], 'devNo': 665, 'formNo': 18, 'minLevel': 10, 'maxLevel': 20}
    for invalid in (
            (((665, 0), (8, 20)), *args, (9, 20)),
            (source, args[0], (1, 1, 17), (9, 20)),
            (source, *args, (1, 7)),
            (source, *args, (float('nan'), 20))):
        try:
            canonical_definition(*invalid)
        except ValueError:
            continue
        raise AssertionError('An ineligible source or placement qualified.')
    print('Retained roster and native lineage admitted. Canonical form and level translation passed.')


if __name__ == '__main__':
    if sys.argv[1:] != ['--self-test']:
        raise SystemExit('Use --self-test. The lead owns any source or native job.')
    self_test()
