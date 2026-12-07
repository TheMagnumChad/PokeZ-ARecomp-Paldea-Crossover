"""Classify the exact visible map draw family in a signed private Poco replay."""

from argparse import ArgumentParser
from collections import Counter
import json
import re
from unittest.mock import patch

import za_poco_map_family_observer as family


draw, replay, require = family.draw, family.replay, family.require
DRAW = re.compile(
    r'draw (?P<frame>\d{4}) (?P<order>\d{1,2}) source=(?P<source>\d{1,2}) target=(?P<target>\d{1,2}) '
    r'kind=(?P<kind>cpu|gpu|unknown) role=(?P<role>[0-6]) content=(?P<content>[0-9a-f]{16}) '
    r'texture=(?P<texture>\d{1,4}x\d{1,4}/\d{1,2}/\d{1,10}) '
    r'attachment=(?P<attachment>\d{1,4}x\d{1,4}/\d{1,10}) direct=(?P<direct>[01]/\d{1,10}/\d{1,10}) '
    r'write=(?P<write>\d{1,3}) blend=(?P<blend>[01]) rgb=(?P<rgb>\d{1,2},\d{1,2},\d{1,2}) '
    r'a=(?P<a>\d{1,2},\d{1,2},\d{1,2}) cb3=(?P<cb3>[0-3]) red=(?P<red>[0-2]) alpha=(?P<alpha>[0-3]) '
    r'norm=(?P<norm>[01]) alpha1=(?P<alpha1>[0-3]) vp=(?P<viewport>[01](?:,-?\d{1,9}\.\d\d){4}) '
    r'sc=(?P<scissor>[01](?:,-?\d{1,10}){4})')
CLOSE = re.compile(r'close (\d{4}) seen=(\d{1,3}) logged=(\d{1,2})')
PRESENT = re.compile(r'present (\d{4}) target=(\d{1,2})')


def parse(log, expected_frames, count_limit=64):
    rows, closes, present = {}, {}, {}
    for line in (line.removeprefix(family.PREFIX) for line in log.splitlines() if line.startswith(family.PREFIX)):
        one, close, shown = DRAW.fullmatch(line), CLOSE.fullmatch(line), PRESENT.fullmatch(line)
        require(one or close or shown, 'Malformed bounded map layer observation.')
        frame = int((one or close or shown)[1])
        require(frame in expected_frames and frame not in closes, 'Unexpected renderer frame or row after its close.')
        if one:
            queue = rows.setdefault(frame, [])
            row = one.groupdict()
            del row['frame']
            for key in ('order', 'source', 'target', 'role', 'write', 'blend', 'cb3', 'red', 'alpha', 'norm', 'alpha1'):
                row[key] = int(row[key])
            require(row['order'] == len(queue) + 1 <= count_limit
                    and all(0 <= row[key] <= count_limit for key in ('source', 'target'))
                    and (row['kind'] == 'cpu' or row['content'] == '0' * 16),
                    'Map layer order or frame-local ordinal escaped the bounded row count.')
            queue.append(row)
        elif close:
            seen, logged = map(int, close.groups()[1:])
            require(seen == logged == len(rows.get(frame, ())) <= count_limit, 'A map layer frame was incomplete or capped.')
            closes[frame] = seen
        else:
            target = int(shown[2])
            require(0 <= target <= count_limit, 'The final target ordinal escaped its frame bound.')
            targets = present.setdefault(frame, [])
            require(len(targets) < 4 and (not target or any(row['target'] == target for row in rows.get(frame, ()))),
                    'Unexpected repeated presentation or a final target with no earlier owner.')
            targets.append(target)
    require(tuple(closes) == tuple(expected_frames), 'The agreed renderer frames did not all close.')
    return rows, closes, present


def run():
    rows, atlas_role = family.admission()
    base, _ = replay.control('late')
    plan = base | {'label': family.RUN}
    runner, control_sha = family.adapt(plan, rows, atlas_role)
    with patch.dict(replay.RUNS, {'late': family.RUN}), patch.object(replay, 'control', return_value=(plan, control_sha)):
        with replay.route('late'):
            status = runner()
            if status != 0:
                return status
            _, identity, report = replay.readback('late', released=False)
    stock = json.loads(draw.pinned(draw.STOCK / 'build-receipt.json', 16 << 10, draw.STOCK_RECEIPT_SHA))
    expected_host = family.select_host(stock, rows, atlas_role)[1]
    require(identity == (replay.ARRIVAL_MAIN_SHA, expected_host, stock['library_sha256']),
            'The exact signed map control, observer host or stock game library changed.')
    log = draw.bounded_bytes(replay.QA / family.RUN / 'game.log', draw.MAX_LOG_BYTES).decode('utf-8', errors='replace')
    layers, counts, present = parse(log, family.FRAMES)
    references = {frame: 7 if frame < 3600 else 33 for frame in family.FRAMES}
    summaries = {frame: {
        'known_texture_shape_counts': dict(Counter(row['kind'] + ':' + row['texture'] for row in layers.get(frame, ()))),
        'atlas_draws': [row for row in layers.get(frame, ()) if row['role'] == atlas_role],
        'direct_present_targets': present.get(frame, []),
    } for frame in family.FRAMES}
    print(json.dumps(report | {'kind': 'za_poco_map_full_shader_family_recorded_draws',
            'family_draw_count_by_frame': counts, 'same_count_as_sealed_skip_difference': counts == references,
            'exact_known_atlas_role': atlas_role, 'renderer_frame_summaries': summaries,
            'game_assets_or_uniforms_written': False, 'paldea_region_map_enabled': False}), flush=True)
    return 0


def self_test():
    rows, role = family.admission()
    base, _ = replay.control('late')
    runner, digest = family.adapt(base | {'label': family.RUN}, rows, role)
    assert callable(runner) and len(digest) == 64
    lead = f'draw 3750 1 source=1 target=1 kind=cpu role={role} content=3cdbbaa18ecd9835 texture=4096x4096/1/133 attachment=1920x1080/37 '
    tail = 'direct=0/6/1 write=15 blend=1 rgb=6,7,0 a=1,0,0 cb3=1 red=2 alpha=3 norm=1 alpha1=2 vp=1,0.00,0.00,1920.00,1080.00 sc=1,0,0,1920,1080'
    text = '\n'.join(family.PREFIX + value for value in (lead + tail, 'present 3750 target=1', 'close 3750 seen=1 logged=1'))
    picked, counts, shown = parse(text, (3750,))
    assert picked[3750][0]['alpha1'] == 2 and counts == {3750: 1} and shown == {3750: [1]}
    try:
        parse(text.replace('seen=1', 'seen=2'), (3750,))
    except ValueError:
        pass
    else:
        raise AssertionError('An incomplete renderer frame qualified.')
    print('Exact signed adapter, known opaque atlas row, ordered presentation and capped-frame checks passed.')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--self-test', action='store_true')
    mode.add_argument('--run', action='store_true')
    if parser.parse_args().self_test:
        self_test()
    else:
        raise SystemExit(run())
