"""Replay the sealed Wide preview with only the unshifted cuff-free shorts pair."""

from argparse import ArgumentParser
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path


NAME = 'violet-uniform-wide-contrast-01'
RUN = 'supplied-wardrobe-wide-violet-01'
LIVE = f'paldea-unified-za-{RUN}'
BASE = 'supplied-wardrobe-cargo-01'
FRAME = 4480
STOP = 4590
REMOVED_TAIL = ',4650:DOWN:10,4970:DOWN:10'


def check_control(stock, trial):
    if (stock['label'] != BASE or stock['supplied_save_seed'] != 'lumiose-open-01'
            or not stock['input'].endswith(',3660:L:10,4330:DOWN:10' + REMOVED_TAIL)
            or FRAME not in stock['capture_frames']):
        raise ValueError('Expected the exact archived Wide preview in the supplied-save branch')
    expected = stock | {'label': RUN, 'stop_frame': STOP, 'input': stock['input'].removesuffix(REMOVED_TAIL),
                        'capture_frames': [frame for frame in stock['capture_frames'] if frame <= FRAME],
                        'violet_uniform_bottoms_pilot_ingredient': NAME}
    if trial != expected:
        raise ValueError('Wide contrast must preserve the original inputs through Wide with no equip confirmation')
    return trial


def control():
    from story_avatar_uniform_trace import bounded, pinned
    from story_avatar_za_wardrobe_bottoms_attribution import HISTORY

    root = Path(__file__).resolve().parent
    stock = pinned(root / f'unified-za-{BASE}.json', HISTORY[BASE][0])
    trial = json.loads(bounded(root / f'unified-za-{RUN}.json', 4096)[0])
    return check_control(stock, trial)


def shorts_pair():
    from story_avatar_uniform_bottoms_pilot import LIMIT, STOCK_BUFFER, STOCK_MESH
    from story_avatar_uniform_cuff_only import KIND, NAME as CUFF, RUN as CUFF_RUN
    from story_avatar_uniform_shared_lower_albedo import LAYER
    from story_avatar_uniform_shorts_refit_pilot import CUFF_LIVE, CUFF_LIVE_SHA, CUFF_SHA
    from story_avatar_uniform_trace import bounded, pinned
    from violet_scene_stage import asset_path
    from za_native_scene_delivery import ingredient
    from za_native_trace_packs import PRIVATE

    root = ingredient(CUFF)
    manifest = pinned(root / 'receipt.json', CUFF_SHA)
    readback = pinned(PRIVATE / 'runs' / CUFF_LIVE / 'child.log', CUFF_LIVE_SHA)
    rows = manifest['files']
    if (manifest['kind'] != KIND or manifest['active_original_row_ordinals'] != [0, 2]
            or manifest['material_or_texture_changes'] != 0 or manifest['other_lods_untouched'] is not True
            or len(rows) != 2 or {row['logical_path'] for row in rows} != {STOCK_MESH, STOCK_BUFFER}
            or readback['run'] != CUFF_RUN or len(readback['mounted_full_read_bytes']) != 6):
        raise ValueError('Expected exactly the previously rendered pair before the position refit')
    bodies = {}
    for row in rows:
        logical = row['logical_path']
        target = LAYER / asset_path(logical)
        body = bounded(root / target, LIMIT)[0]
        if (target.as_posix() != row['relative_file'] or len(body) != row['size']
                or readback['mounted_full_read_bytes'].get(logical) != len(body)
                or sha256(body).hexdigest() != row['sha256']):
            raise ValueError('The original unshifted cuff-free source pair changed')
        bodies[logical] = body
    return rows, bodies


def mount(name, data):
    from story_avatar_uniform_cuff_only import copy_assets
    from za_native_scene_delivery import QA

    if name != NAME or data != QA / RUN / 'data' or data.resolve(strict=True) != data or (data / 'mods').exists():
        raise ValueError('Expected the fresh matched Wide contrast profile')
    control()
    _, bodies = shorts_pair()
    copy_assets(data, bodies)


def legwear_coverage(stock, trial):
    from story_avatar_native_leg_visibility_probe import PACK as BAREFEET
    from story_avatar_uniform_calf_sections import READ as BAREFEET_READ
    from story_avatar_za_wardrobe_romper_attribution import ARCHIVE, known_owner_coverage
    from story_avatar_za_wardrobe_skinny_descriptors import THIGHHIGH_PACK, THIGHHIGH_PREVIEW

    _, barefeet_start, barefeet_stop, _ = BAREFEET_READ
    _, thighhigh_start, thighhigh_size, _ = THIGHHIGH_PREVIEW
    result = {}
    for label, path, start, stop in (('barefeet', BAREFEET, barefeet_start, barefeet_stop),
                                     ('thighhigh', THIGHHIGH_PACK, thighhigh_start, thighhigh_start + thighhigh_size)):
        runs = {}
        for run, reads in ((BASE, stock), (RUN, trial)):
            info = known_owner_coverage(reads, start, stop)
            info['overlapping_read_intervals'] = [[i, offset, width, ms] for i, (subject, offset, width, ms) in enumerate(reads, 1)
                                                  if subject == ARCHIVE and width and offset < stop and start < offset + width]
            info['whole_read_ordinals_and_ms'] = [[i, ms] for i, (subject, offset, width, ms) in enumerate(reads, 1)
                                                  if (subject, offset, width) == (ARCHIVE, start, stop - start)]
            if (len(info['whole_read_ordinals_and_ms']) != info['exact_whole_reads']
                    or len(info['overlapping_read_intervals']) != info['overlapping_archive_reads']):
                raise ValueError('Whole and overlapping owner read accounting differ')
            runs[run] = info
        result[label] = {'owner': path, 'read_start': start, 'read_width': stop - start, 'coverage_by_run': runs}
    return result


def verify():
    from story_avatar_uniform_bottoms_pilot import mounted_readback, pose_capture_digests
    from story_avatar_uniform_trace import bounded
    from story_avatar_za_wardrobe_bottoms_attribution import HISTORY, history
    from verify_violet_academy_walk_runtime import completed_run
    from za_native_scene_delivery import QA
    from za_native_trace_packs import trace_rows

    trial = control()
    _, stock_reads = history(BASE)
    root = QA / RUN
    completed_run(root, LIVE, trial['capture_frames'])
    native = json.loads(bounded(root / 'receipt.json', 32 * 1024)[0])
    if native['supplied_seed_verified'] is not True or native['global_input_or_desktop_switch'] is not False:
        raise ValueError('Expected isolated playback of the exact supplied native seed')
    rows, bodies = shorts_pair()
    mounted = {Path(row['relative_file']): bodies[row['logical_path']] for row in rows}
    data = root / 'data'
    if {path.relative_to(data) for path in (data / 'mods').rglob('*') if path.is_file()} != mounted.keys():
        raise ValueError('Expected only the two unshifted shorts files in the private overlay')
    reads = mounted_readback(root, {'files': rows}, mounted)
    trace = bounded(root / 'romfs-reads.log', 256 * 1024)[0]
    frames = pose_capture_digests((BASE, RUN), (FRAME,))
    if frames[BASE][FRAME] != HISTORY[BASE][4][FRAME]:
        raise ValueError('The verified original Wide frame changed')
    return {'kind': 'za_same_save_wide_violet_shorts_contrast', 'run': RUN, 'baseline': BASE, 'frame': FRAME,
            'mounted_full_read_bytes': reads, 'same_frame_capture_digests': frames,
            'known_native_legwear_owner_coverage': legwear_coverage(stock_reads, list(trace_rows(BytesIO(trace)))),
            'skin_or_leggings_visibility_requires_visual_review': True}


def self_test():
    root = Path(__file__).resolve().parent
    base = json.loads((root / f'unified-za-{BASE}.json').read_bytes())
    trial = json.loads((root / f'unified-za-{RUN}.json').read_bytes())
    assert check_control(base, trial) == trial and len(RUN) <= 32 and len(NAME) <= 32
    try:
        check_control(base, trial | {'input': trial['input'] + ',4500:A:10'})
    except ValueError:
        pass
    else:
        raise AssertionError('A post-selection equip confirmation was accepted')
    return {'synthetic_matched_wide_prefix': True, 'equip_confirmation_refused': True}


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('mode', choices=('verify', 'self-test'))
    args = parser.parse_args()
    print(json.dumps((self_test if args.mode == 'self-test' else verify)(), separators=(',', ':')), flush=True)
