"""Resolve only the retained first-catch Pokédex artwork window and control key."""

from collections import Counter
from hashlib import sha256
import json
import os

from probe_world_resources import _Budget, fnv
from violet_lechonk_battle_attribution import (
    IMAGE, MODELS, PROBE, PRIVATE, WORK, battle_history, bounded, fingerprints, kind, model_queries, trace_history, whole_owner,
)
from violet_scene_dependencies import archive_members
from violet_scene_enrollment_attribution import select_cuts
from violet_scene_stage import source_stamp
from za_native_station_profile_diff import load_control
from za_native_station_threshold_trace import attribute, difference
from za_native_trace_packs import load_archive_index


LABEL = 'retained-poco-catch-01'
RUN = PROBE / 'qa/bedroom-route-retained-poco-catch-01'
CONTROL_SHA = 'f113651b804a25eede1d6d705d5b7b09850854e9498747cf0c7efd3a30db246a'
RECEIPT_SHA = '108a72f61fd020ba108f5c18710150b9c422c5ffced99999ccdbeafef220cba3'
TRACE_SHA = '20ce714a27b02b9c5366628c3f989661a9e212a35c5c48b59a9a5c4c815f2379'
BATTLE_REPORT = PRIVATE / 'runs/paldea-violet-lechonk-battle-attribution-01/child.log'
BATTLE_REPORT_SHA = 'd37fde179aa03ef2bde748e1e3281842ffb5f3c9de7d91e34da49cc282550486'
FRAMES = {5580: '575bac29b119a8da4fb66fba9e5487f4d01fae0b6f49a2cae37b98888c1328ac',
          5880: '5dacaf8754fc28c078e0d13ff0ac818789aa26f06be0a3cf192dbf853ca97b39',
          6180: 'f0546416517c5c7d8e36515b88423ba514680bdc7ad0cf5fc833b96603dcd0aa'}
STOCK_MODEL = 'pokemon/data/pm1010/pm1010_00_00/pm1010_00_00.trmdl'
STOCK_SPAN = (6_775_899_632, 3_466_272)


def history(previous):
    control, control_sha = load_control(WORK / f'story-violet-reference-{LABEL}.json')
    raw, _ = bounded(RUN / 'receipt.json', 64 * 1024)
    receipt = json.loads(raw)
    slot = f'paldea-violet-reference-{LABEL}'
    job = json.loads(bounded(PRIVATE / 'runs' / slot / 'profile.json', 64 * 1024)[0])
    if (control_sha != CONTROL_SHA or sha256(raw).hexdigest() != RECEIPT_SHA
            or control['script'] != previous['scheduled_inputs'] + ['4810 X 10', '5110 A 10']
            or receipt['scheduled_inputs'] != control['script']
            or (job['label'], job['status'], job['exit_code']) != (slot, 'passed', 0)
            or not all(job[key] is True for key in ('all_children_exited', 'lease_released'))
            or not all(receipt[key] is True for key in ('passed', 'complete_capture_series', 'source_checkpoint_unchanged'))
            or any(receipt[key] != previous[key] for key in ('retained_seed_sha256', 'launcher_build'))
            or receipt['archive_trace']['probe_sha256'] != previous['archive_trace']['probe_sha256']
            or receipt['archive_trace']['trace_sha256'] != TRACE_SHA):
        raise ValueError('Expected the exact held-battle prefix and reviewed catch replay')
    archive, stat = trace_history(RUN, TRACE_SHA, 1718)
    clocks = {}
    for frame, expected in FRAMES.items():
        file = f'f{frame:05}.png'
        image, shot_stat = bounded(RUN / 'frames' / file, 8 * 1024**2)
        if sha256(image).hexdigest() != expected or receipt['frame_sha256'][file] != expected:
            raise ValueError('The reviewed catch, EXP, or Pokédex capture changed')
        clocks[frame] = shot_stat.st_mtime_ns
    birth = getattr(stat, 'st_birthtime_ns', None)
    if birth is None and os.name == 'nt':
        birth = stat.st_ctime_ns
    return receipt, archive, select_cuts(list(FRAMES), clocks, birth, None, 5580)


def opening_reads(catch, battle, cuts):
    new, _ = difference(catch, battle)
    reverse, _ = difference(battle, catch)
    opened = [row for row in new if cuts[1] < row[3] <= cuts[2]]
    if (len(new) != 92 or reverse or len(opened) != 30 or opened[0][0] != 1682 or opened[-1][0] != 1718
            or sum(cuts[1] < ms <= cuts[2] for _, _, _, ms in catch) != 38):
        raise ValueError('The exact 30 new post-EXP range witnesses changed')
    return opened


def main():
    raw, _ = bounded(BATTLE_REPORT, 64 * 1024)
    proof = json.loads(raw)
    if (sha256(raw).hexdigest() != BATTLE_REPORT_SHA or proof['exact_candidate_model_owner_already_read_in_both_before_contact']
            != {'pm1010_00_00': True}):
        raise ValueError('Expected the established local species model path control')
    previous, battle, _ = battle_history(fingerprints())
    receipt, catch, cuts = history(previous)
    new = opening_reads(catch, battle, cuts)
    index, _ = bounded(IMAGE.parent / 'index.json', 64 * 1024**2)
    digest = sha256(index).hexdigest()
    if any(item['bound_sha256']['source_romfs_index'] != digest for item in (previous, receipt)):
        raise ValueError('Expected the original Violet source index used for both runs')
    stamp = source_stamp(IMAGE)
    starts, names, size, _ = load_archive_index(IMAGE)
    indexed = {name: (starts[i], starts[i + 1] - starts[i]) for i, name in enumerate(names) if name}
    widths = {name: pair[1] for name, pair in indexed.items()}
    held = [(i, at, at + width, ms) for i, (_, at, width, ms) in enumerate(battle, 1)]
    if any(end > size for _, _, end, _ in held + new):
        raise ValueError('A recorded read exceeds the source archive extent')
    observed = [(row, whole_owner(row, widths)) for row in attribute(starts, names, new, held)]
    queries, capped = model_queries(owner for _, owner in observed if owner)
    queries[STOCK_MODEL] = 'stock_control'
    keys = {path: fnv(path) for path in queries}
    if len(set(keys.values())) != len(keys):
        raise ValueError('The bounded model key set collided')
    directory = archive_members(IMAGE, stamp[0], keys.values(), _Budget())
    control = directory[keys[STOCK_MODEL]]
    if len(control) != 1 or indexed.get(control[0]) != STOCK_SPAN or not any((at, width) == STOCK_SPAN for _, at, width, _ in catch):
        raise ValueError('The exact existing pm1010 positive path and full render-owner read changed')
    exact = [{'ordinal': row['ordinal'], 'storage_ms': row['first_read_ms'], 'model_label': label}
             for row, owner in observed if owner for path, label in queries.items() if directory[keys[path]] == [owner]]
    if stamp != source_stamp(IMAGE):
        raise ValueError('The original Violet archive changed during attribution')
    print(json.dumps({'verified_frames_caught_exp_dex': list(FRAMES), 'catch_only_ranges_after_exp_before_art': len(new),
                      'whole_named_owner_counts_by_class': dict(Counter(kind(owner) for _, owner in observed if owner)),
                      'exact_model_owner_witnesses': exact, 'positive_stock_model_path_owner_read_verified': True,
                      'earlier_candidate_root_owner_counts': {name: len(directory[keys[path]]) for name, path in MODELS.items()},
                      'additional_family_probes_withheld_by_bound': capped, 'pack_payloads_opened': 0,
                      'dex_art_render_or_species_model_binding_verified_by_reads': False}, indent=2), flush=True)


if __name__ == '__main__':
    main()
