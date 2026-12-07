"""Replay the stock trousers with only their byte-identical BNTX exposed loose."""

from io import BytesIO
import json
from pathlib import Path, PurePosixPath
import sys
from tempfile import TemporaryDirectory
from time import monotonic

from story_avatar_native_lwb_body_probe import PACK, PACK_BYTES, PACK_START, STOCK_READ, exact_stock_member
from story_avatar_uniform_bottoms_pilot import pose_capture_digests
from story_avatar_uniform_shorts_color_pilot import ORIGINAL_COLOR_SHA, PREFLIGHT, PREFLIGHT_SHA
from story_avatar_uniform_shorts_material_identity import STOCK_CONTROL_SHA, STOCK_MATERIAL, STOCK
from story_avatar_uniform_top_albedo_pilot import checked_texture
from story_avatar_uniform_top_bntx import TEXTURE_LIMIT, checked_directory, container
from story_avatar_uniform_trace import TRACE_CAP, bounded, pinned
from verify_violet_academy_walk_runtime import completed_run, cover, scoped_readback
from violet_scene_dependencies import Archive, _Budget, fnv
from violet_scene_stage import asset_path, source_stamp
from za_native_scene_delivery import QA, ingredient
from za_native_station_asset_identity import covered_member
from za_native_trace_packs import INPUT, PACK_ARCHIVE, PRIVATE, trace_rows


NAME = 'za-lwb-albedo-identity-01'
LIVE = 'paldea-story-avatar-lwb-albedo-identity-01'
STOCK_JOB = 'paldea-story-avatar-za-footwear-stock-03'
LAYER = Path('mods/za-lwb-albedo-identity/romfs')
LEAF = 'p2_lwb0001_00_bottoms_00_alb.bntx'
LOGICAL = (PurePosixPath(STOCK_MATERIAL).parent / LEAF).as_posix()
RELATIVE = LAYER / asset_path(LOGICAL)
KEY, SIZE = 0x7a9f094c4736227b, 708720
ENCODED_AT, ENCODED_BYTES = 4712225856, 62793
HERE = Path(__file__).resolve().parent


def control():
    stock = pinned(HERE / 'story-avatar-za-footwear-stock-03.json', STOCK_CONTROL_SHA)
    trial = json.loads(bounded(HERE / f'story-avatar-{NAME}.json', 4096)[0])
    if trial != (stock | {'label': NAME, 'violet_uniform_bottoms_pilot_ingredient': NAME}):
        raise ValueError('Expected the exact stock pose, startup, camera and one loose albedo control')
    return trial


def admission():
    proof = pinned(PRIVATE / 'runs' / PREFLIGHT / 'child.log', PREFLIGHT_SHA)
    prior = proof['stock']
    member, coverage = prior['archive_member'], prior['native_encoded_member_coverage']
    if (proof['kind'] != 'exact_shorts_color_split_layout_preflight' or proof['payloads_written'] != 0
            or (prior['logical_path'], fnv(LOGICAL), member['member_hash'], member['pack'], member['encoding'],
                member['decoded_sha256'], member['decoded_size_declared'], member['encoded_bytes'], coverage['archive_offset'])
            != (LOGICAL, KEY, f'{KEY:016x}', PACK, 'oodle', ORIGINAL_COLOR_SHA, SIZE, ENCODED_BYTES, ENCODED_AT)):
        raise ValueError('Expected the one exact admitted stock bottoms albedo')
    return prior


def manifest():
    return {'kind': 'za_stock_lwb_single_albedo_byte_identity', 'source_preflight_sha256': PREFLIGHT_SHA,
            'files': [{'logical_path': LOGICAL, 'relative_file': RELATIVE.as_posix(), 'size': SIZE, 'sha256': ORIGINAL_COLOR_SHA}],
            'source_bytes_unchanged': True, 'native_packed_range': [ENCODED_AT, ENCODED_BYTES], 'runtime_loose_read_verified': False}


def stage():
    root = ingredient(NAME)
    if root.exists():
        raise ValueError('Expected a fresh private one-file stock albedo stage')
    control()
    prior = admission()
    image = INPUT / 'za/romfs.bin'
    stamp, budget = source_stamp(image), _Budget()
    budget.deadline = monotonic() + 14
    checked_directory(image, stamp, PACK, (LOGICAL,), budget)
    with image.open('rb') as stream:
        archive = Archive(image, stream, budget)
        if archive.packs.get(fnv(PACK)) != (PACK_START, PACK_BYTES):
            raise ValueError('Expected the exact full native lower model owner interval')
        archive.read_pack(PACK, maximum_width=PACK_BYTES)
        ordinal, at, width, millis = STOCK_READ
        observed, payload = exact_stock_member(archive, LOGICAL, [(ordinal, at, at + width, millis)], TEXTURE_LIMIT)
        if (observed | {'container': container(payload)}) != prior or set(archive.opened) != {PACK} or archive.total_read != PACK_BYTES:
            raise ValueError('Native stock lower texture container, digest or exact archive extent changed')
    if source_stamp(image) != stamp:
        raise ValueError('Original native ROMFS changed while reading the stock texture')
    with TemporaryDirectory(dir=root.parent, prefix=f'.{NAME}-') as scratch:
        dest = Path(scratch)
        target = dest / RELATIVE
        target.parent.mkdir(parents=True)
        with target.open('xb') as stream:
            stream.write(payload)
        receipt = manifest()
        checked_texture(bounded(target, SIZE)[0], receipt['files'][0])
        (dest / 'receipt.json').write_text(json.dumps(receipt, indent=2) + '\n', encoding='utf-8')
        dest.rename(root)
    print(json.dumps(receipt, separators=(',', ':')), flush=True)


def prepared():
    root = ingredient(NAME)
    receipt = json.loads(bounded(root / 'receipt.json', 16 * 1024)[0])
    if receipt != manifest():
        raise ValueError('Expected the exact byte-identity one-file receipt')
    row, = receipt['files']
    return row, checked_texture(bounded(root / RELATIVE, SIZE)[0], row)


def mount_albedo_identity(name, data):
    if name != NAME or data != QA / NAME / 'data' or data.resolve(strict=True) != data or (data / 'mods').exists():
        raise ValueError('Expected the exact fresh private stock albedo identity mount')
    control()
    _, payload = prepared()
    target = data / RELATIVE
    target.parent.mkdir(parents=True)
    with target.open('xb') as stream:
        stream.write(payload)


def archive_presence(raw):
    reads = [(i, start, start + size, millis) for i, (path, start, size, millis)
             in enumerate(trace_rows(BytesIO(raw)), 1) if path == PACK_ARCHIVE.encode('ascii') and size]
    return {'entire_owner_range': covered_member(reads, PACK_START, PACK_BYTES),
            'original_encoded_texture_range': covered_member(reads, ENCODED_AT, ENCODED_BYTES)}


def verify():
    trial = control()
    row, _ = prepared()
    traces = {}
    for run, job in ((STOCK, STOCK_JOB), (NAME, LIVE)):
        directory = QA / run
        completed_run(directory, job, trial['capture_frames'])
        native = json.loads(bounded(directory / 'receipt.json', 32 * 1024)[0])
        if native['global_input_or_desktop_switch'] is not False:
            raise ValueError('Expected private run input isolation')
        traces[run], _ = bounded(directory / 'romfs-reads.log', TRACE_CAP)
    cover(traces[STOCK], {}, LOGICAL.encode('ascii'))
    packed = {run: archive_presence(raw) for run, raw in traces.items()}
    mounted = QA / NAME / 'data'
    files = [path.relative_to(mounted) for path in (mounted / 'mods').rglob('*') if path.is_file()]
    if not packed[STOCK]['original_encoded_texture_range'] or files != [RELATIVE]:
        raise ValueError('Expected complete stock archive baseline and exactly one mounted BNTX')
    observed = scoped_readback(QA / NAME, [row])['files'][0]
    print(json.dumps({'run': NAME, 'exact_stock_texture_loose_read': observed,
                      'native_archive_texture_coverage': packed, 'same_pose_capture_digests': pose_capture_digests((STOCK, NAME)),
                      'loose_native_delivery_complete': observed['complete_native_read_range'], 'appearance_review_required': True},
                     separators=(',', ':')), flush=True)


def self_test():
    control()
    prior = admission()
    assert prior['container']['width'] == 1024 and prior['archive_member']['decoded_size_declared'] == SIZE
    full = f'{PACK_ARCHIVE} {PACK_START:x} {PACK_BYTES:x} 1 0\n'.encode('ascii')
    partial = f'{PACK_ARCHIVE} {ENCODED_AT:x} {ENCODED_BYTES - 1:x} 1 0\n'.encode('ascii')
    assert archive_presence(full)['original_encoded_texture_range'] and not archive_presence(partial)['original_encoded_texture_range']
    prefix = f'{LOGICAL} 0 {SIZE - 1:x} 2 0\n'.encode('ascii')
    spans, _ = cover(prefix, {LOGICAL.encode('ascii'): SIZE}, None)
    assert spans[LOGICAL.encode('ascii')] == [(0, SIZE - 1)]
    print('Matched stock control, exact prior albedo and independent partial/packed trace checks passed.')


if __name__ == '__main__':
    {'stage': stage, 'verify': verify, 'self-test': self_test}[sys.argv[1]]()
