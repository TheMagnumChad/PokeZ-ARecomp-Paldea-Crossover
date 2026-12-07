"""Verify native delivery of the exact stock map ARC through a private loose layer."""

from argparse import ArgumentParser
import json
from pathlib import Path
from unittest.mock import patch

from verify_violet_academy_walk_runtime import scoped_readback
from violet_scene_stage import source_stamp
import za_poco_map_open_qa as map_open
import za_poco_stock_map_view_source as view_source


RUN = 'poco-map-arc-intake-01'
ROOT = map_open.QA / RUN
STOCK_PATH = 'ui/data/map/map_field_00.arc'
STOCK_WIDTH = 8_471_308
STOCK_SHA = '106583a2ed4b79da4a5715786af3970b7cc02396156e2cf42bb243703cd359dd'
CONTROL_SHA = 'cee4706fb663fa0418217cd9dae1f7889728979c6d4fea9ca690692c79c1c7a3'
RELATIVE = Path('mods') / 'poco-map-arc-intake' / 'romfs' / STOCK_PATH
ROW = {'logical_path': STOCK_PATH, 'relative_file': RELATIVE.as_posix(), 'size': STOCK_WIDTH, 'sha256': STOCK_SHA}


def stock_arc():
    view_source.exact_arc_admission()
    prior = view_source.prior
    owner, span, _, _, (path, _) = view_source.VIEWS['00']
    stamp = source_stamp(prior.IMAGE)
    if stamp[0] != prior.IMAGE_SIZE or path != STOCK_PATH:
        raise ValueError('The exact stock map source identity changed.')
    with prior.IMAGE.open('rb') as stream:
        archive = prior.Archive(prior.IMAGE, stream, prior._Budget())
        if archive.packs.get(prior.fnv(owner)) != span:
            raise ValueError('The exact stock map owner shifted.')
        metadata, payload = view_source.read_exact_arc(archive, '00')
        if (archive.total_read != span[1] or set(archive.opened) != {owner}
                or (metadata['decoded_bytes'], metadata['decoded_sha256']) != (STOCK_WIDTH, STOCK_SHA)
                or source_stamp(prior.IMAGE) != stamp):
            raise ValueError('The exact stock map ARC did not reproduce.')
    return payload


def test_control():
    _, identity, stock = map_open.readback('late', released=True)
    if stock['native_receipt_sha256'] != CONTROL_SHA:
        raise ValueError('The reviewed stock map control changed.')
    return identity, stock['capture_sha256']


def run(*, dry=False):
    baseline_identity, baseline_frames = test_control()
    runner = map_open.entrypoint()
    original_mount = map_open.scene.mount

    def mount(name, data):
        if data != ROOT / 'data' or data.resolve(strict=True) != data:
            raise ValueError('Expected only the private map ARC intake destination.')
        payload = stock_arc()
        mounted = original_mount(name, data)
        path = data / RELATIVE
        path.parent.mkdir(parents=True, exist_ok=False)
        with path.open('xb') as stream:
            stream.write(payload)
        return mounted

    with patch.dict(map_open.RUNS, {'late': RUN}):
        map_open.control('late')
        if dry:
            with map_open.route('late'):
                if RUN not in map_open.scene.OUTDOOR_FIELD_RUNS:
                    raise ValueError('The new label did not enter the exact signed Poco route.')
            print('Reviewed stock map replay and exact private intake control admitted without running the game.')
            return 0
        with map_open.route('late'), patch.object(map_open.scene, 'mount', mount):
            status = runner(map_open.control_path('late'))
        if status != 0:
            return status
        _, identity, replay = map_open.readback('late', released=False)
    if identity != baseline_identity:
        raise ValueError('Map intake used a different signed save, host or game library.')
    delivery = scoped_readback(ROOT, [ROW])
    if not delivery['all_focused_full_native_ranges']:
        raise ValueError('The exact loose stock map file was not fully read.')
    print(json.dumps({'kind': 'za_poco_native_map_arc_intake', 'exact_native_arc_delivery': True,
                      'native_receipt_sha256': replay['native_receipt_sha256'], 'same_stock_save_host_and_library': True,
                      'readback': delivery, 'stock_map_pixels_exactly_repeat_at_3750':
                          baseline_frames['3750'] == replay['capture_sha256']['3750'],
                      'active_region_or_live_texture_binding_verified': False}, allow_nan=False), flush=True)
    return 0


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--dry', action='store_true')
    raise SystemExit(run(dry=parser.parse_args().dry))
