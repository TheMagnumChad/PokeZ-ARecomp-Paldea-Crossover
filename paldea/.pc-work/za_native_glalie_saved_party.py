"""Verify the evolved stock member through its native Save and fresh Continue."""

from argparse import ArgumentParser
import json

from verify_violet_academy_party_persistence import launcher_contract, prefixes
from za_native_hotel_saved_pose_compare import checked_pose_run, sealed_mains
from za_native_snorunt_evolution_rule import (
    BLOCK_A_POSITIONS, MAIN_SHA, MAIN_SIZE, QA, RUN, next_seed, party_identity, selected_identity,
)
from za_native_station_profile_diff import HEX_SHA


COMMIT = 'stock-evolve-snorunt-commit-01'
RELOAD = 'stock-evolve-glalie-reload-01'
COMMIT_CONTROL = '7a6e63980d26758b319e28b22fdce53f49e4d262b4935f7ec115a2f552cabc42'
RELOAD_CONTROL = 'ba6cd72f4cb9305185961c0d5ccd885af86d01f345c43a1c58e08edca761a939'
COMMIT_RECEIPT = '2dc1fed2aa10c4ffe87b393f4f589bc85420d8287d33bea4315182a68a57351b'
EVOLVED_MAIN = 'a9449b5e9c6eb47dd9f74007a85d75ee18c97e93ba8d42cf9c8fda3cc07b1084'
COMMIT_FRAMES = (
    (11880, '31cb353b29b2809c1c5d811009fce482528240df5ed0b6eda24037186a942bee'),
    (14370, 'be2f908d3d055056b3cd820f9f714279c4b1b5ae422febd476bb6ba7d0278db1'),
)


def individual_identity(slot):
    ec = int.from_bytes(slot[:4], 'little')
    base = 8 + 0x50 * BLOCK_A_POSITIONS[((ec >> 13) & 31) % 24]
    # The pinned launcher decodes trainer ID at 0x0c and PID at 0x1c of block A.
    wanted = {base + offset for offset in (4, 6, 20, 22)}
    words = []
    seed = ec
    for at in range(8, max(wanted) + 1, 2):
        seed = next_seed(seed)
        if at in wanted:
            words.append(int.from_bytes(slot[at:at + 2], 'little') ^ (seed >> 16))
    return ec, tuple(words)


def compare(before, evolved, continued, contract):
    if evolved == before or continued != evolved:
        raise ValueError('Expected changed native Save and identical independent Continue')
    source, target = (prefixes(raw, contract) for raw in (before, evolved))
    if (party_identity(source[0]), party_identity(target[0])) != ((361, 0, 34), (362, 0, 42)):
        raise ValueError('The exact Snorunt to Glalie species, form and level did not persist')
    if source[1:] != target[1:] or individual_identity(source[0]) != individual_identity(target[0]):
        raise ValueError('The original individual or another ordered party slot changed')
    return {'kind': 'za_stock_glalie_evolution_persistence', 'slot': 1, 'before_species_form_level': [361, 0, 34],
            'after_species_form_level': [362, 0, 42], 'same_individual': True, 'other_five_slots_unchanged': True,
            'committed_and_reloaded_mains_identical': True}


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--reload-receipt-sha256', required=True)
    parser.add_argument('--reload-frame', type=int, choices=(3100, 3400, 3650), required=True)
    parser.add_argument('--reload-frame-sha256', required=True)
    args = parser.parse_args()
    if not all(HEX_SHA.fullmatch(value) for value in (args.reload_receipt_sha256, args.reload_frame_sha256)):
        parser.error('Expected exact reviewed receipt and render SHA-256 values')
    selected_identity()
    commit, commit_root = checked_pose_run(COMMIT, COMMIT_CONTROL, COMMIT_RECEIPT, COMMIT_FRAMES)
    reload, reload_root = checked_pose_run(RELOAD, RELOAD_CONTROL, args.reload_receipt_sha256,
                                          ((args.reload_frame, args.reload_frame_sha256),))
    if commit['qa_save_seed'] != 'stock-evolve-snorunt-save-01' or reload['qa_save_seed'] != COMMIT:
        raise ValueError('Expected original Snorunt seed and the exact evolved seed on Continue')
    paths = ((QA / RUN / 'save/save_0/main', MAIN_SHA), (commit_root / 'save/save_0/main', EVOLVED_MAIN),
             (reload_root / 'save/save_0/main', EVOLVED_MAIN))
    before, evolved, continued = sealed_mains(paths, expected_size=MAIN_SIZE)
    print(json.dumps(compare(before, evolved, continued, launcher_contract()), allow_nan=False), flush=True)


if __name__ == '__main__':
    main()
