"""Apply the fitted Violet head only to the verified separate Academy desk outfit."""

from hashlib import sha256
from posixpath import dirname, relpath
from struct import pack_into

from violet_academy_receptionist_parts import PART as DONOR_PART
from violet_academy_receptionist_renderer import sealed_job
from violet_scene_bedroom_mother_actor import direct_strings
from violet_scene_compose import align
from violet_scene_dependencies import _Budget
from violet_scene_enrollment_attribution import require
from za_academy_reception_qa import RECEPTIONIST_RENDERER_SHA
from za_academy_receptionist_driver_head import HEAD_MATERIAL_MAP, HEAD_SOURCE
from za_academy_receptionist_female_outfit import FEMALE_PART, OUTFIT_PATHS, OUTFIT_MODEL
from za_academy_receptionist_head_fit import child_rows
from za_academy_receptionist_head_parameters import VIOLET_PIN, assignment, parameter_vector
from za_academy_receptionist_scope import OUTFIT_RECEIPT_SHA, table_root
from za_native_station_profile_diff import bounded_bytes
from za_paldea_world_qa import (
    LAUNCHER_RECEPTION_DRIVER_OUTFIT_DATA, LAUNCHER_RECEPTION_DRIVER_OUTFIT_RUN, LAYER,
    RECEPTION_TWO_ACTOR_DATA, sealed_receipt,
)
from za_poco_spawner_graft import append_reference


FEMALE_OUTFIT_RECEIPT = '4ac1064dec32734a0d1638cd78e69ed48884abaf5d7a3d8223d8835ba2e5c95c'
FEMALE_OUTFIT_RUN = 'acad-two-outfit-01'
HEAD_FILE_COUNT = 46


def drop_named_row(candidate, owner, slot, rows, name):
    """Rewrite only the leading vector words while preserving each surviving table."""
    start = owner.pointer(slot, required=True)
    kept = [row.at for row in rows if direct_strings(row).get(0) != name]
    require(len(kept) == len(rows) - 1 and all(at > start + 4 * len(rows) for at in kept),
            'The optional stock hair vector does not have one safely removable entry')
    pack_into('<I', candidate, start, len(kept))
    for index, target in enumerate(kept, 1):
        cell = start + 4 * index
        pack_into('<I', candidate, cell, target - cell)
    return start, start + 4 * (len(kept) + 1)


def adjust(part, violet, *, omit_stock_hair=True):
    budget = _Budget()
    root = table_root(part, budget)
    variant, = child_rows(root, 3)
    arms = child_rows(variant, 1)
    models = child_rows(root, 0)
    by_name = {direct_strings(row).get(0): row for row in models}
    face, hair, dress = (by_name[label] for label in ('face', 'hrs', 'drs'))
    require(len(models) == len(by_name) == 4 and set(by_name) == {'default', 'face', 'hrs', 'drs'}
            and direct_strings(variant) == {0: 'ra00'}
            and [direct_strings(row) for row in arms] == [{0: name, 1: 'normal'} for name in ('face', 'drs', 'hrs')]
            and direct_strings(face).get(2, '').endswith('/df_face1002_00.trmdl')
            and direct_strings(hair).get(2, '').endswith('/df_hrs0005_00.trmdl')
            and direct_strings(dress).get(2, '').endswith('/' + OUTFIT_MODEL.rsplit('/', 1)[-1])
            and (len(violet), sha256(violet).hexdigest()) == VIOLET_PIN,
            'Expected the exact separate female outfit and original Violet part')
    original = assignment(violet, ('race00', 'race03', 'race01', 'race02'), ('lwb', 'head', 'upb'), 1)
    spans, words = parameter_vector(original)
    out = bytearray(part)
    changed = []
    for slot, path in ((2, HEAD_SOURCE), (3, HEAD_MATERIAL_MAP)):
        cell = face.field(slot, 4, required=True)
        append_reference(out, cell, relpath(path, dirname(FEMALE_PART)).encode('ascii'), string=True)
        changed.append((cell, cell + 4))
    start = align(len(out), 4)
    shift = start - spans[0][0]
    out.extend(bytes(spans[-1][1] + shift - len(out)))
    for lo, hi in spans:
        out[lo + shift:hi + shift] = violet[lo:hi]
    cell = arms[0].field(2, 4, required=True)
    pack_into('<I', out, cell, start - cell)
    changed.append((cell, cell + 4))
    if omit_stock_hair:
        changed.extend((drop_named_row(out, root, 0, models, 'hrs'),
                        drop_named_row(out, variant, 1, arms, 'hrs')))

    result = bytes(out)
    checked = table_root(result, budget)
    new_variant, = child_rows(checked, 3)
    new_arms = child_rows(new_variant, 1)
    new_models = child_rows(checked, 0)
    layout = [(row.at, direct_strings(row)) for row in new_models]
    wanted = [(row.at, direct_strings(row)) for row in models if not (omit_stock_hair and row.at == hair.at)]
    expected_face = direct_strings(face) | {2: relpath(HEAD_SOURCE, dirname(FEMALE_PART)),
                                           3: relpath(HEAD_MATERIAL_MAP, dirname(FEMALE_PART))}
    wanted = [(at, expected_face if at == face.at else fields) for at, fields in wanted]
    copied, new_words = parameter_vector(new_arms[0])
    reverted = bytearray(result[:len(part)])
    for lo, hi in changed:
        reverted[lo:hi] = part[lo:hi]
    require(layout == wanted and new_variant.at == variant.at
            and [row.at for row in new_arms] == [row.at for row in arms[:2 if omit_stock_hair else 3]]
            and copied == [(lo + shift, hi + shift) for lo, hi in spans] and new_words == words
            and all(result[lo + shift:hi + shift] == violet[lo:hi] for lo, hi in spans)
            and reverted == part,
            'The face rewrite did not preserve the dress, body and unrelated recipe bytes')
    return result, {'appearance_variant': 'ra00', 'stock_separate_hair_role_omitted': omit_stock_hair,
                    'female_part_sha256': sha256(result).hexdigest(), 'changed_stock_spans': changed}


def staged_inputs():
    female = sealed_receipt(FEMALE_OUTFIT_RUN, FEMALE_OUTFIT_RECEIPT)
    witness = female['academy_two_actor_visual_control']
    outfit_reads = witness['outfit_delivery']['files']
    require(female['status'] == 'passed' and female['same_complete_save_and_party'] and witness['passed']
            and witness['exact_outfit_core_delivered'] and len(outfit_reads) == 20
            and all(row['complete_native_read_range'] for row in outfit_reads),
            'The native separate female outfit control is no longer exact')
    files = {}
    for row in outfit_reads:
        path = row['logical_path']
        raw = bounded_bytes(RECEPTION_TWO_ACTOR_DATA['outfit'] / LAYER / path, row['expected_bytes'])
        require(len(raw) == row['expected_bytes'] and sha256(raw).hexdigest() == row['mounted_sha256'],
                'A fitted female outfit input changed')
        files[path] = raw
    renderer = sealed_job('paldea-violet-academy-receptionist-renderer-02', RECEPTIONIST_RENDERER_SHA)
    male = sealed_receipt(LAUNCHER_RECEPTION_DRIVER_OUTFIT_RUN, OUTFIT_RECEIPT_SHA)
    fitted = male['native_driver_at_reception']['fitted_violet_head']['fit']['outputs']
    pending = [HEAD_SOURCE, HEAD_MATERIAL_MAP]
    head = set()
    while pending:
        path = pending.pop()
        if path not in head:
            head.add(path)
            pending.extend(renderer['source_dependencies'].get(path, []))
    require(len(head) == HEAD_FILE_COUNT and not head & files.keys() and fitted.keys() <= head,
            'The verified Violet head and dress closures are no longer independent')
    for path in head | {DONOR_PART}:
        pin = fitted.get(path) or renderer['files'][path]
        raw = bounded_bytes(LAUNCHER_RECEPTION_DRIVER_OUTFIT_DATA / LAYER / path, pin['bytes'])
        require((len(raw), sha256(raw).hexdigest()) == (pin['bytes'], pin['sha256']),
                'An exact fitted Violet head resource changed')
        files[path] = raw
    return files, head


def prepare(*, omit_stock_hair=True):
    from za_academy_receptionist_female_rig import inspect

    rig = inspect()
    require(rig['reuse_male_head_fit_verified'], f'The exact stock female face rig cannot use this head fit: {rig}')
    files, head = staged_inputs()
    files[FEMALE_PART], edit = adjust(files[FEMALE_PART], files.pop(DONOR_PART), omit_stock_hair=omit_stock_hair)
    return files, edit | {'female_rig': rig, 'head_paths': sorted(head),
                          'required_appearance_paths': sorted(OUTFIT_PATHS | {FEMALE_PART} |
                                                              {path for path in head if not path.endswith('.bntx')}),
                          'native_appearance_verified': False}
