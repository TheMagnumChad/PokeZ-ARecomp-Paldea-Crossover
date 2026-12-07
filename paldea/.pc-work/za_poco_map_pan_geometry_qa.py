"""Attribute the exact signed Poco map stroke to original position and UV inputs."""

from argparse import ArgumentParser
import json
import re

import za_poco_map_local_atlas_pan_qa as pan
import za_poco_map_pan_geometry_observer as geometry


draw, replay, require, controls = pan.draw, pan.replay, pan.require, pan.controls
ROW = re.compile(r'(\d{4}) clip=(inside|outside|ambiguous|degenerate|withheld) '
                 r'reason=(qualified|source|pipeline|vertex_stage|vertex_cb3|index_snapshot|vertex_snapshot|viewport_scissor|'
                 r'uv_address|vertex_binding|binary32_lane) '
                 r'rect=(-?\d{1,4}(?:,-?\d{1,4}){3}) position=(na|baseline|same|changed|withheld) '
                 r'vertex_uv=(na|baseline|same|changed|withheld) '
                 r'projection=(na|baseline|same|translation_only|extent_changed|mixed|withheld)')
COUNTS = (33, 33, 33, 36, 36, 36)


def read_geometry(log):
    samples = {}
    for line in log.splitlines():
        if not line.startswith(geometry.PREFIX):
            continue
        row = ROW.fullmatch(line.removeprefix(geometry.PREFIX))
        require(row, 'Malformed private native map movement geometry observation.')
        frame, clip, reason, points, position, uv, projection = row.groups()
        frame = int(frame)
        rect = list(map(int, points.split(',')))
        x0, y0, x1, y1 = rect
        compared = {pan.PRE: {'baseline', 'withheld'}, pan.POST: {'same', 'changed', 'withheld'}}.get(frame, {'na'})
        projected = {'same', 'translation_only', 'extent_changed', 'mixed', 'withheld'} if frame == pan.POST else compared
        require(frame in pan.atlas.recenter.FRAMES and frame not in samples
                and (clip == 'withheld') == (reason != 'qualified') and position in compared and uv in compared
                and projection in projected
                and ((clip == 'inside' and 0 <= x0 < x1 <= 1920 and 0 <= y0 < y1 <= 1080)
                     or (clip != 'inside' and rect == [-1] * 4)),
                'Native map geometry escaped the allowed frame or output scope.')
        samples[frame] = {'clip': clip, 'reason': reason, 'bounds_px': rect if clip == 'inside' else None,
                          'position_inputs': position, 'vertex_uv_inputs': uv, 'projected_relation': projection}
    require(tuple(samples) == pan.atlas.recenter.FRAMES, 'Expected all six exact original geometry samples.')
    return samples


def run():
    stage = pan.atlas.admitted_asset()
    _, signed_identity = pan.baseline(stage)
    payload = draw.pinned(replay.PRIVATE / pan.atlas.FILE, stage['arc_bytes'], stage['outer_arc_sha256'])
    require(len(payload) == stage['arc_bytes'], 'The signed private atlas package changed size.')
    status, report, placement = controls.replay_atlas(
        geometry, payload, stage['outer_arc_sha256'], stage['mip_native_full_hash'], signed_identity[2],
        plan=geometry.plan(), controller=pan.controller, late_counts=COUNTS)
    if status:
        return status
    root = replay.QA / geometry.RUN
    pan.recorded_input(draw.bounded_bytes(root / pan.RECORDED, 512))
    log = draw.bounded_bytes(root / 'game.log', draw.MAX_LOG_BYTES).decode('utf-8', errors='replace')
    samples = read_geometry(log)
    require(all(samples[frame]['clip'] == 'outside' and placement[frame]['applied']
                for frame in pan.atlas.recenter.FRAMES[:3]), 'The original starting geometry changed.')
    print(json.dumps(report | {'kind': 'za_poco_original_map_geometry_after_exact_stroke',
                               'exact_native_atlas_draws_and_input_verified': True,
                               'original_geometry_by_frame': samples, 'private_placement_by_frame': placement,
                               'original_after_stroke_clip': samples[pan.POST]['clip'],
                               'position_input_comparison': samples[pan.POST]['position_inputs'],
                               'vertex_uv_input_comparison': samples[pan.POST]['vertex_uv_inputs'],
                               'projected_relation': samples[pan.POST]['projected_relation'],
                               'pan_or_zoom_controls_enabled': False, 'raw_geometry_output_bytes': 0}), flush=True)
    return 0


def self_test():
    rows = []
    for frame in pan.atlas.recenter.FRAMES:
        pos, uv = {pan.PRE: ('baseline', 'baseline'), pan.POST: ('changed', 'same')}.get(frame, ('na', 'na'))
        relation = {pan.PRE: 'baseline', pan.POST: 'translation_only'}.get(frame, 'na')
        geometry_text = ('outside rect=-1,-1,-1,-1' if frame < pan.POST - 1 else 'inside rect=100,200,900,1000')
        clip, rect = geometry_text.split()
        rows.append(f'{geometry.PREFIX}{frame} clip={clip} reason=qualified {rect} position={pos} vertex_uv={uv} '
                    f'projection={relation}')
    samples = read_geometry('\n'.join(rows))
    assert samples[pan.PRE]['clip'] == 'outside' and samples[pan.POST]['clip'] == 'inside'
    assert samples[pan.POST]['position_inputs'] == 'changed' and samples[pan.POST]['vertex_uv_inputs'] == 'same'
    assert samples[pan.POST]['projected_relation'] == 'translation_only'
    assert geometry.plan() == pan.plan() | {'label': geometry.RUN}
    print('Exact geometry frame, comparison source and unchanged original stick plan checks passed.')


if __name__ == '__main__':
    cli = ArgumentParser(description=__doc__)
    mode = cli.add_mutually_exclusive_group(required=True)
    mode.add_argument('--self-test', action='store_true')
    mode.add_argument('--run', action='store_true')
    if cli.parse_args().self_test:
        self_test()
    else:
        raise SystemExit(run())
