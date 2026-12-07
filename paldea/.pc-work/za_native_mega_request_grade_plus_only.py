"""Replay the exact stock Plus pulse with the follow-up X cast removed."""

from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path

import za_native_mega_plus_ring_readback as ring
import za_native_mega_request_grade_plus_x as plus
from za_native_mega_request_grade_qa import QA, REPORT, SEED, collect, completed_run, control_bytes, released_host, require
from za_native_station_profile_diff import HEX_SHA, bounded_bytes


LABEL = 'mega-request-grade-plus-only-01'
NO_CAST = 'no_light_of_ruin_cast_same_companion_form'
PLUS_X_CONTROL_SHA = '7a70fe66bfacbc7f1d62d757d0a8e7479f3ad3098e02742796064700c03b4a3a'
X_SUFFIX = f',{plus.PULSE_AT}:X:{plus.PULSE_DURATION}'
PLUS_SUFFIX = f',{plus.PLUS_AT}:PLUS:{plus.PLUS_DURATION}'


def without_cast(control):
    require(sha256(control_bytes(control)).hexdigest() == PLUS_X_CONTROL_SHA
            and control['label'] == plus.LABEL and control['input'].endswith(PLUS_SUFFIX + X_SUFFIX),
            'The exact released Plus-to-X control changed')
    return control | {'label': LABEL, 'input': control['input'].removesuffix(X_SUFFIX)}


def prepare():
    evidence = plus.confirmed_input()
    fields, scopes, source, helper = plus.preparation()
    return evidence, fields, without_cast(scopes['plusx']), source, helper


def run():
    evidence, fields, control, source, helper = prepare()
    host, library_sha, build_sha = released_host(fields)
    namespace = {'__name__': 'private_mega_grade_plus_only', '_request_grade_control': control_bytes(control),
                 '_request_grade_host': host, '_request_grade_helper': helper, '_request_grade_seed': SEED,
                 '_request_grade_enable': plus.qa.ENV, '_request_grade_harness': plus.FROZEN_HASHES}
    exec(compile(source, str(plus.FROZEN), 'exec'), namespace)
    require(namespace['main']() == 0, 'The exact hidden Plus-only replay did not pass')
    report = collect(control, host[1], library_sha, build_sha)
    with (QA / LABEL / REPORT).open('x', encoding='utf-8') as stream:
        json.dump(report, stream, allow_nan=False, indent=2)
    print(json.dumps(report | evidence | {'source_plus_x_control_sha256': PLUS_X_CONTROL_SHA}, allow_nan=False), flush=True)


def check_review(review, control):
    require(set(review) == {'label', 'lock_frame', 'response_frame', 'lock', 'response', 'lock_sha256', 'response_sha256'}
            and review['label'] == control['label'] == LABEL
            and all(review[f'{stage}_frame'] == frame and frame in control['capture_frames']
                    and HEX_SHA.fullmatch(review[f'{stage}_sha256']) for stage, frame in ring.FRAMES.items())
            and review['lock'] == plus.LOCK_OUTCOME and review['response'] == NO_CAST,
            'Expected reviewed frame pins for the same Fletchling lock and same-form Floette with no Light of Ruin cast')


def check_no_move_band(report):
    bands = report['request_descriptor_bands']
    require(set(bands) == {'before_input', 'at_or_after_input'}
            and all(set(observed) <= {'outside_move_bands'} for observed in bands.values())
            and sum(sum(observed.values()) for observed in bands.values()) == report['request_state_entries_in_exact_window'],
            'The complete Plus-only profile contains a move-band request or an incomplete grade census')


def visible_contrast(previous, counts, variant_shifts):
    arms = previous['arms']
    total = previous['angular_samples_per_capture']

    def percent(count):
        return round(count * 100 / total, 2)

    change = counts['response'] - counts['lock']
    deltas = {}
    for arm, row in arms.items():
        old = row['filled_arc_samples']
        deltas[arm] = {'response_percentage_points': percent(counts['response'] - old['response']),
                       'change_percentage_points': percent(change - (old['response'] - old['lock']))}
    return {'capture_frames': ring.FRAMES, 'angular_samples_per_capture': total,
            'arms': arms | {'plus_only': {'filled_arc_samples': counts,
                                         'visible_fill_percent': {stage: percent(count) for stage, count in counts.items()},
                                         'visible_change_percentage_points': percent(change)}},
            'plus_only_minus_reference': deltas,
            'starting_fill_sample_difference_vs_x': counts['lock'] - arms['x']['filled_arc_samples']['lock'],
            'max_sampling_variant_shift_percentage_points': max(previous['max_sampling_variant_shift_percentage_points'],
                                                                percent(max(variant_shifts)))}


def compare(path):
    evidence, fields, control, _, _ = prepare()
    raw = bounded_bytes(path, 16 << 10)
    review = json.loads(raw)
    check_review(review, control)
    out = QA / LABEL
    completed_run(out, f'paldea-unified-za-{LABEL}', control['capture_frames'])
    host, library_sha, build_sha = released_host(fields)
    report = collect(control, host[1], library_sha, build_sha)
    require(report['replay_harness'] == plus.FROZEN_HASHES and report == json.loads(bounded_bytes(out / REPORT, 16 << 10)),
            'The released Plus-only observer or frozen replay identity changed')
    check_no_move_band(report)
    counts, shift = {}, []
    for stage, frame in ring.FRAMES.items():
        capture = out / 'data/build/frames' / f'frame_{frame:05d}.png'
        counts[stage], variant_shift = ring.capture_measurement(ring.pinned(capture, 20 << 20, review[f'{stage}_sha256']))
        shift.append(variant_shift)
    return {'kind': 'za_native_mega_plus_only_visually_gated_ring_contrast', **evidence,
            'source_plus_x_control_sha256': PLUS_X_CONTROL_SHA, 'reference_visual_review_sha256': ring.REVIEW_SHA,
            'plus_only_visual_review_sha256': sha256(raw).hexdigest(), 'plus_only_grade': report,
            'no_move_band_request_in_full_window': True, **visible_contrast(ring.readback(), counts, shift)}


def self_test():
    _, fields, control, source, _ = prepare()
    _, scopes, _, _ = plus.preparation()
    assert control | {'label': plus.LABEL, 'input': control['input'] + X_SUFFIX} == scopes['plusx']
    assert fields['profile_frames'] == [3460, 3670] and all(frame in control['capture_frames'] for frame in (3470, 3520, 3600, 3660))
    compile(source, str(plus.FROZEN), 'exec')
    review = {'label': LABEL, 'lock_frame': 3470, 'response_frame': 3520, 'lock': plus.LOCK_OUTCOME, 'response': NO_CAST,
              'lock_sha256': 'a' * 64, 'response_sha256': 'b' * 64}
    report = {'request_descriptor_bands': {'before_input': {'outside_move_bands': 1},
                                          'at_or_after_input': {'outside_move_bands': 7}},
              'request_state_entries_in_exact_window': 8}
    check_review(review, control)
    check_no_move_band(report)
    for rejected in (lambda: check_review(review | {'response': plus.STICK_RESPONSE}, control),
                     lambda: check_review(review | {'lock': 'no_target'}, control),
                     lambda: check_no_move_band(report | {'request_state_entries_in_exact_window': 9}),
                     lambda: check_no_move_band(report | {'request_descriptor_bands': {
                         'before_input': {'outside_move_bands': 1}, 'at_or_after_input': {'outside_move_bands': 6, 'plus': 1},
                     }})):
        try:
            rejected()
        except ValueError:
            continue
        raise AssertionError('An unmatched frame or incomplete/no-cast grade check passed')
    result = visible_contrast(ring.readback(), {'lock': 186, 'response': 200}, [1, 0])
    assert result['starting_fill_sample_difference_vs_x'] == 0
    assert result['plus_only_minus_reference']['plusx']['change_percentage_points'] == 30.38
    print('Frozen Plus-only deletion, exact reference frames, visual gates, and no-move grade checks passed.')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--self-test', action='store_true')
    mode.add_argument('--run', action='store_true')
    mode.add_argument('--compare', type=Path)
    args = parser.parse_args()
    if args.self_test:
        self_test()
    elif args.run:
        run()
    else:
        print(json.dumps(compare(args.compare.resolve(strict=True)), allow_nan=False), flush=True)
