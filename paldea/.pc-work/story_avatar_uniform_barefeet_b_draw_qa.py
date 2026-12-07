"""Admit only the exact hidden calf marker replay and summarize matching draws."""

from collections import Counter
import re

from build_za_barefeet_b_draw_host import ENV_FLAG, EXPECTED, OUT, PRESENT_COUNTS, REPORT_SHA
from story_avatar_uniform_barefeet_b_marker import DRAW_RUN, control, verified_reads
from story_avatar_uniform_trace import pinned


HOST_RECEIPT_SHA = 'd847d6ea0607bec326b75a8b428f7c21d70ebc977f828da15e7d07d0dc8fa2d4'
LINE = re.compile(r'\[qa-barefeet-b\] present (\d+) mode (\d+) topology (\d+) indices 312 stride 48 instances (\d+) '
                  r'colors ([0-9a-f]{2}) writes ([0-9a-f]{2}) depth ([01]) discard ([01]) ibo ([0-9a-f]{16}) vbo ([0-9a-f]{16})')


def select_host(trial, stock):
    if trial != control() | {'label': DRAW_RUN, 'barefeet_b_draw_probe': True}:
        raise ValueError('Expected only the exact marked field control with the bounded observer enabled')
    probe = pinned(OUT / 'receipt.json', HOST_RECEIPT_SHA)
    exe = OUT / 'lasrecomp.exe'
    if (exe.resolve(strict=True) != exe or probe['kind'] != 'za_barefeet_b_cpu_visible_host_draw_probe'
            or not all(probe[key] is True for key in ('passed', 'offline', 'stock_import_symbol_set_matched',
                                                       'stock_inputs_unchanged', 'transient_cpu_mapped_direct_indexed_only'))
            or probe['fingerprint_receipt_sha256'] != REPORT_SHA or probe['enabled_by'] != ENV_FLAG + '=1'
            or probe['stock_host_sha256'] != stock['host_sha256']
            or probe['expected_unchanged_library_sha256'] != stock['library_sha256']
            or tuple(probe['observed_present_counts']) != PRESENT_COUNTS):
        raise ValueError('The sealed private renderer and stock library contract changed')
    return exe, probe['host_sha256']


def summarize(log):
    rows, counts = [], Counter()
    for line in log.splitlines():
        if not line.startswith('[qa-barefeet-b] '):
            continue
        match = LINE.fullmatch(line)
        if match is None:
            raise ValueError('Invalid bounded draw marker')
        present, mode, topology, instances, colors, writes, depth, discard, index, vertex = match.groups()
        present = int(present)
        counts[present] += 1
        if (present not in PRESENT_COUNTS or counts[present] > 4 or index != EXPECTED['ibo'][1]
                or vertex not in {EXPECTED['marked_vbo'][1], EXPECTED['original_vbo'][1]}
                or int(writes, 16) & ~int(colors, 16) or discard == '1' and writes != '00'):
            raise ValueError('Draw marker violates the sealed fingerprint, frame or render-state bounds')
        rows.append({'present': present, 'mode': int(mode), 'vulkan_topology': int(topology), 'instances': int(instances),
                     'color_attachment_mask': colors, 'color_write_mask': writes, 'depth_attachment': depth == '1',
                     'raster_discard': discard == '1', 'marked_vertices': vertex == EXPECTED['marked_vbo'][1]})
    return rows


def readback(out, log, layer_state):
    _, assets = layer_state
    draws = summarize(log)
    return {'verified_file_count': len(verified_reads(out, assets)), 'exact_draws': draws,
            'marked_color_write_draw_observed': any(row['marked_vertices'] and row['color_write_mask'] != '00' for row in draws),
            'visible_pixels_verified': False, 'unobservable_draws_excluded': False}


if __name__ == '__main__':
    sample = '[qa-barefeet-b] present 2500 mode 4 topology 3 indices 312 stride 48 instances 1 colors 03 writes 01 depth 1 discard 0 ibo 389a101a5fcaabee vbo 3336125406123a38'
    assert summarize('unrelated log') == [] and summarize(sample)[0]['marked_vertices']
    try:
        summarize((sample + '\n') * 5)
    except ValueError:
        pass
    else:
        raise AssertionError('Excess draw rows accepted')
    print('Synthetic marked draw, empty observer, and quantity refusal passed')
