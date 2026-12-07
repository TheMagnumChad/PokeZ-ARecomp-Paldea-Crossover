"""Verify a native map appearance change from one private authored BC1 mip."""

from argparse import ArgumentParser
from hashlib import sha256
import json
import re
from unittest.mock import patch

from verify_violet_academy_walk_runtime import scoped_readback
import za_poco_map_arc_intake as intake
import za_poco_map_family_qa as witness


family, draw, replay, require = witness.family, witness.draw, witness.replay, witness.require
RUN = 'poco-map-loose-texture-probe-01'
ROOT = replay.QA / RUN


def prepare():
    from za_poco_map_loose_texture_probe import replacement

    payload, texture_hash = replacement()
    digest = sha256(payload).hexdigest()
    require(len(payload) == intake.STOCK_WIDTH and digest != intake.STOCK_SHA
            and re.fullmatch('[0-9a-f]{16}', texture_hash) is not None
            and int(texture_hash, 16) != family.image.TARGET[0], 'The authored private map test did not uniquely replace the requested mip.')
    rows, role = family.admission()
    base, _ = replay.control('late')
    plan = base | {'label': RUN}
    runner, control_sha = family.adapt(plan, rows, role)
    return payload, texture_hash, digest, plan, control_sha, runner, rows, role


def matched_texture(layers, texture_hash):
    targets = family.image.TREATMENT_FRAMES
    return all(len([row for row in layers.get(frame, ()) if
                    (row['order'], row['kind'], row['content'], row['texture'], row['target'])
                    == (2, 'cpu', texture_hash, '4096x4096/1/133', 1)]) == 1 for frame in targets)


def run():
    payload, texture_hash, digest, plan, control_sha, runner, rows, role = prepare()
    original = replay.scene.mount

    def mount(name, data):
        require(name == replay.scene.OUTDOOR_MODE and data == ROOT / 'data' and data.resolve(strict=True) == data,
                'Expected only the new private Poco visual control mount.')
        mounted = original(name, data)
        dst = data / intake.RELATIVE
        dst.parent.mkdir(parents=True, exist_ok=False)
        with dst.open('xb') as stream:
            stream.write(payload)
        return mounted

    with patch.dict(replay.RUNS, {'late': RUN}), patch.object(replay, 'control', return_value=(plan, control_sha)):
        with replay.route('late'), patch.object(replay.scene, 'mount', mount):
            status = runner()
            if status != 0:
                return status
            _, identity, report = replay.readback('late', released=False)
    stock = json.loads(draw.pinned(draw.STOCK / 'build-receipt.json', 16 << 10, draw.STOCK_RECEIPT_SHA))
    require(identity == (replay.ARRIVAL_MAIN_SHA, family.select_host(stock, rows, role)[1], stock['library_sha256']),
            'The private art replacement changed the signed save, observer host or stock game library.')
    delivery = scoped_readback(ROOT, [intake.ROW | {'sha256': digest}])
    require(delivery['all_focused_full_native_ranges'], 'The exact private replacement map ARC was not fully read.')
    log = draw.bounded_bytes(ROOT / 'game.log', draw.MAX_LOG_BYTES).decode('utf-8', errors='replace')
    layers, counts, present = witness.parse(log, family.FRAMES)
    matched = matched_texture(layers, texture_hash)
    baseline, _ = draw.observe('late', rows, family.image.FINGERPRINTS[0], released=True)
    colors = {str(frame): family.image.differences(family.image.captured(baseline, frame), family.image.captured(report, frame))
              for frame in family.image.CAPTURES}
    field_colors = family.image.differences(family.image.captured(baseline, 3400), family.image.captured(report, 3400))
    visible = all(max(row['mean_absolute_rgb_delta']) >= 15 for row in colors.values())
    print(json.dumps(report | {'kind': 'za_poco_private_exact_map_mip_replacement',
            'native_contiguous_replacement_arc_read': True, 'outer_arc_sha256': digest,
            'mip_native_full_hash': texture_hash, 'exact_uploaded_test_mip_used_on_six_map_draws': matched,
            'family_draw_count_by_frame': counts, 'direct_present_target_by_frame': present,
            'f3400_field_aperture_color_difference': field_colors, 'f3750_and_f4050_map_color_difference': colors,
            'visible_same_size_map_texture_replacement_verified': matched and visible,
            'scope': 'private_signed_poco_only'}), flush=True)
    return 0


def self_test():
    _, marker, digest, plan, control_sha, runner, _, _ = prepare()
    assert callable(runner) and plan['label'] == RUN and len(control_sha) == len(digest) == 64
    expected = {'order': 2, 'kind': 'cpu', 'content': marker, 'texture': '4096x4096/1/133', 'target': 1}
    frames = {frame: [expected] for frame in family.image.TREATMENT_FRAMES}
    assert matched_texture(frames, marker)
    frames[3750] = [{'order': 2, 'kind': 'cpu', 'content': '0' * 16, 'texture': '4096x4096/1/133', 'target': 1}]
    assert not matched_texture(frames, marker)
    print('Exact private SARC span, known runner, repeated content fingerprint, and digest mismatch controls passed.')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--self-test', action='store_true')
    mode.add_argument('--run', action='store_true')
    if parser.parse_args().self_test:
        self_test()
    else:
        raise SystemExit(run())
