"""DG completion bindings for the seven W7-02 system mirrors."""

from hashlib import sha256

from DD_progress_flags import CHAMPION, LAYER, MIRRORS, STAGE, STAR_BASES, registered


CHAMPION_SOURCE = 'chairperson_01'
STAR_BOSSES = {f'spn_pld_star_{base}_01': STAR_BASES[crew] for base, crew in (
    ('segin', 'AKU'), ('navi', 'DOKU'), ('ruchbah', 'FAIRY'),
    ('schedar', 'HONOO'), ('caph', 'KAKUTOU'),
)}


def set_true(name):
    return {'code': 8, 'params': [name, 'TRUE']}


def receipt(sets, flag_table=None):
    if set(sets.values()) - MIRRORS.keys():
        raise ValueError('DG writer targets a flag outside the seven W7-02 mirrors')
    if flag_table is None:
        flag_table, _ = registered(STAGE / LAYER, required=MIRRORS)
    return {'progression_mirror_sets': sets, 'w7_flag_table_sha256': sha256(flag_table).hexdigest()}
