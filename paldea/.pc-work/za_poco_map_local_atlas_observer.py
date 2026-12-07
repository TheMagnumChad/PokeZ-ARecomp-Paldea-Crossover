"""Present the exact private Paldea atlas on the qualified native Poco map draw."""

from argparse import ArgumentParser
import json
from pathlib import Path
import re
import sys
from unittest.mock import patch

import za_poco_map_quad_recenter_observer as recenter
import za_poco_map_quad_recenter_qa as controls


draw, replay, require = recenter.draw, recenter.replay, recenter.require
RUN = 'poco-map-local-atlas-01'
BUILD = 'paldea-unified-za-poco-map-local-atlas-build-01'
OUT = replay.PRIVATE / 'za-poco-map-local-atlas-host-01'
STAGE = 'paldea-violet-paldea-private-map-atlas-01'
FILE = 'violet-paldea-private-map-atlas-01/map_field_00.arc'
STAGE_PINS = ('8c1f7a7d78db46271fa25361501974e3117b4fdc5784aba6222c95c5f964c9e9',
              'a25f634ea81cfad40144daee3a0515425dfe5a579ec02c03c6ba91fa5e8f6c98')


def admitted_asset():
    base = replay.PRIVATE / 'runs' / STAGE
    profile = json.loads(draw.pinned(base / 'profile.json', 16 << 10, STAGE_PINS[0]))
    stage = json.loads(draw.pinned(base / 'child.log', 32 << 10, STAGE_PINS[1]).splitlines()[-1])
    require((profile['label'], profile['status'], profile['exit_code']) == (STAGE, 'passed', 0)
            and profile['all_children_exited'] is profile['lease_released'] is True
            and stage['kind'] == 'violet_private_paldea_map_atlas_stage'
            and stage['staged_file_relative_to_private'] == FILE
            and stage['source_atlas_size'] == [3000, 3000] and stage['stored_atlas_size'] == [4096, 4096]
            and (stage['tile_count'], stage['bc1_format_code'], stage['mip_count']) == (100, 0x1a01, 1)
            and stage['normalized_uv_transform'] == {'scale': [1, 1], 'offset': [0, 0],
                                                     'tile_columns': '+first', 'tile_rows': '9-second'}
            and stage['arc_bytes'] == controls.intake.STOCK_WIDTH and stage['mip_bytes'] == 8_388_608
            and stage['unchanged_outside_exact_mip'] is True
            and all(re.fullmatch('[0-9a-f]{64}', stage[key]) for key in ('outer_arc_sha256', 'mip_sha256'))
            and re.fullmatch('[0-9a-f]{16}', stage['mip_native_full_hash'])
            and stage['mip_native_full_hash'] not in (recenter.CHECKER, '3cdbbaa18ecd9835', '870bbdba1e0874f4'),
            'The released private atlas recipe or exact opaque mip changed.')
    return stage


def admission():
    return recenter.admission()


def source_changes(raw, rows, mip_hash):
    require(re.fullmatch('[0-9a-f]{16}', mip_hash) and mip_hash != recenter.CHECKER,
            'Expected the admitted non-checker native mip hash.')
    source = recenter.source_changes(raw, rows)
    previous = f'UINT64_C(0x{recenter.CHECKER})'.encode('ascii')
    require(source.count(previous) == 2, 'The exact atlas binding and draw gates changed.')
    return source.replace(previous, f'UINT64_C(0x{mip_hash})'.encode('ascii'))


def host_fields(rows, role, stage):
    fields = recenter.host_fields(rows, role)
    del fields['exact_checker_full_mip_hash']
    return fields | {'kind': 'za_poco_private_paldea_atlas_host',
                     'authored_local_atlas_adapter_sha256': draw.digest(Path(__file__)),
                     'local_stage_receipt_sha256': STAGE_PINS[1],
                     'local_atlas_mip_sha256': stage['mip_sha256'],
                     'exact_local_atlas_fast_hash': stage['mip_native_full_hash']}


def build():
    stage = admitted_asset()
    rows, role = admission()
    stock = draw.pinned(draw.REPO / draw.EXEC, 1 << 20, draw.EXEC_SHA)
    changed = source_changes(stock, rows, stage['mip_native_full_hash'])
    draw.relink(OUT, {draw.EXEC: stock}, {draw.EXEC: changed}, host_fields(rows, role, stage))


def select_host(stock, rows, role):
    with patch.object(draw, 'OUT', OUT), patch.object(draw, 'BUILD', BUILD):
        return draw.select_host(stock, host_fields(rows, role, admitted_asset()))


def adapt(plan, rows, role):
    require(plan['label'] == RUN and plan['input'] == '900:A:10,3600:PLUS:10'
            and plan['qa_save_seed'] == 'poco-gare-arrival-01', 'Expected the signed private Poco art replay.')
    original = draw.patch_exact

    def activate(source, anchor, replacement):
        if anchor == draw.START_CHILD:
            replacement = f"    env[{recenter.ENV!r}] = '1'\n".encode('ascii') + replacement
        return original(source, anchor, replacement)

    with patch.object(draw, 'patch_exact', activate):
        return draw.adapt(plan, lambda stock: select_host(stock, rows, role))


def run():
    from za_poco_map_loose_texture_probe import bntx_span, mips
    from za_poco_map_local_atlas_visual import measure

    stage = admitted_asset()
    payload = draw.pinned(replay.PRIVATE / FILE, stage['arc_bytes'], stage['outer_arc_sha256'])
    require(len(payload) == stage['arc_bytes'], 'The complete private atlas ARC length changed.')
    ui, _, bntx = mips.atlas.readers()
    container, _ = bntx_span(payload, ui)
    records, spans = mips.first_mips(container, bntx)
    (body,) = [body for row, body in zip(records, spans, strict=True)
               if row['whole_stored_sha256'] == stage['mip_sha256']]
    require(len(body) == stage['mip_bytes'] and f'{mips.tex_hash_full(body):016x}' == stage['mip_native_full_hash'],
            'The exact private atlas mip identity changed.')
    _, library = controls.comparison()
    status, report, placement = controls.replay_atlas(sys.modules[__name__], payload, stage['outer_arc_sha256'],
                                                     stage['mip_native_full_hash'], library)
    if status:
        return status
    visual = measure(body, report, placement)
    print(json.dumps(report | {'kind': 'za_poco_private_local_paldea_atlas_preview',
                               'local_arc_sha256': stage['outer_arc_sha256'],
                               'local_atlas_mip_sha256': stage['mip_sha256'],
                               'verified_mip_sample_in_all_six_settled_frames': True,
                               'placement_by_renderer_frame': placement, 'atlas_visual': visual,
                               'current_region_gate_verified': False, 'native_pan_or_marker_alignment_verified': False,
                               'paldea_fast_travel_enabled': False, 'raw_asset_output_bytes': 0}), flush=True)
    return 0


def self_test():
    rows, role = admission()
    stock = draw.pinned(draw.REPO / draw.EXEC, 1 << 20, draw.EXEC_SHA)
    example = 'deadbeef12345678'
    changed = source_changes(stock, rows, example)
    assert changed.count(example.encode('ascii')) == 2 and recenter.CHECKER.encode('ascii') not in changed
    stage = admitted_asset()
    assert source_changes(stock, rows, stage['mip_native_full_hash']).count(stage['mip_native_full_hash'].encode('ascii')) == 2
    prior, _ = replay.control('late')
    runner, digest = adapt(prior | {'label': RUN}, rows, role)
    assert recenter.ENV in runner.__code__.co_consts and len(digest) == 64
    print('Exact one-unit atlas hash retarget and signed hidden replay adapter passed.')


if __name__ == '__main__':
    cli = ArgumentParser(description=__doc__)
    mode = cli.add_mutually_exclusive_group(required=True)
    mode.add_argument('--self-test', action='store_true')
    mode.add_argument('--build', action='store_true')
    mode.add_argument('--run', action='store_true')
    args = cli.parse_args()
    if args.self_test:
        self_test()
    elif args.build:
        build()
    else:
        raise SystemExit(run())
