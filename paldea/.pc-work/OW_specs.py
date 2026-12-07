"""OW: write the W4C collider-window variant specs (static; writes only spec/plan JSON next to this file).

  OW_ow-w4c-st-spec.json    slot job (heavy, resumable): OW_run.py into the fresh root ow01, taper variant
                            (s band dropped only on the tiles inside the 19,228 window; see OW_window.py)
  OW_ow-wlv-a01-spec.json   native view + walk at (3650, -3150), the worst window, on ow01/p1_wrlv

Both specs carry FS_STAGE_ROOT so p1_wrlv in w4-staging is never read or replaced.
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
PY = 'C:/Users/sjbel/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe'
ROOT = 'D:/Games/Paldea/pc-agent-20261114/private/ow01'
DROP = '06_05,06_06,07_05,07_06,08_06'          # OW_window.py --taper 17900 (window 17,774)
LABEL = 'ow-wlv-3650-a01'

STAGE_ENV = {
    'PYTHONIOENCODING': 'utf-8', 'FS_STAGE_ROOT': ROOT,
    'W4V_DETAIL_COL': 'none', 'W4V_WATER_LOD': 'resident', 'W4V_CLOD_LEVEL': 'streamed',
    'W4C_COL_BANDS': 's,m,l,xl,xxl', 'W4C_S_DROP_TILES': DROP,
    'W4TOWN_COL': 'sv', 'W4_SRT_VERSION': '2', 'W4T_IDX': 'keep',
    'W4T_CLIFF_LOD': 'pin', 'W4T_CLIFF_FADE': 'min', 'W4T_CLOD_SHADOW': 'off', 'W4TOWN_COL_BANDS': 'resident,m,l,xl',
}


def main():
    import W4V_specs as S
    import W4_streamed_world as W
    pos = list(W.ground_point(3650, -3150))
    keys, caps, stop = S.view_control(True)
    plan = {'label': LABEL, 'stop_frame': stop, 'capture_frames': caps, 'input': keys, 'trace_reads': True,
            'supplied_save_seed': 'lumiose-open-01',
            'w4_area_ingredient': {'area': 'p1_wrlv', 'travel_position': pos}}
    (HERE / f'OW_{LABEL}.json').write_text(json.dumps(plan, indent=2) + '\n')
    (HERE / 'OW_ow-wlv-a01-spec.json').write_text(json.dumps({
        'label': 'paldea-unified-za-' + LABEL,
        'purpose': 'W4 collider-window variant p1_wrlv in fresh root ow01 (W4C taper: s band off on 06_05,06_06,07_05,07_06,08_06; '
                   'window 17,774 <= 18,000, was 19,228): start at the worst window (3650, -3150), 8 x 45 deg yaw after dawn, '
                   'short walk. Pass = the area loads and the walk completes with no hang/stall; no loading screen; report '
                   'trace_reads count at the first frame after arrival and rock collision near 07_06',
        'cwd': HERE.as_posix(), 'timeout_seconds': 1800,
        'command': [PY, '-B', (HERE / 'run_w4_lead_qa.py').as_posix(), (HERE / f'OW_{LABEL}.json').as_posix()],
        'env': {'FS_STAGE_ROOT': ROOT, 'W4T_IDX': 'keep'}}, indent=2) + '\n')
    (HERE / 'OW_ow-w4c-st-spec.json').write_text(json.dumps({
        'label': 'ow-w4c-st',
        'purpose': 'Slot job (static, heavy: rebuilds only W4C tiles 06_05,06_06,07_05,07_06,08_06 without the s band; ~19k other W4C '
                   'files hard-linked from the current layer) then composes p1_wrlv into the FRESH root ow01 (w4-staging untouched). '
                   'Resumable: rerun the same spec. Window must report <= 18,000 (17,774 expected).',
        'cwd': HERE.as_posix(), 'timeout_seconds': 3600,
        'command': [PY, '-B', (HERE / 'OW_run.py').as_posix()], 'env': STAGE_ENV}, indent=2) + '\n')
    print(json.dumps({'pos': pos, 'stop': stop, 'caps': len(caps)}))


if __name__ == '__main__':
    main()
