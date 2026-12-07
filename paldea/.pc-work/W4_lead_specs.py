"""W4 (Claude-2): write the TR-W4-5..8 run specs for the lead (same method as ChatGPT's
terrain-only Mesagoza control unified-za-w4-mesa-terrain-a01, which reached field control).
Each control uses the staged overlay's own terrain-supported start_position. Writes JSON only."""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
PY = 'C:/Users/sjbel/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe'
STAGING = Path(r'D:\Games\Paldea\pc-agent-20261114\private\claude2\w4-staging')
BOOT = '900:A:10,1850:PLUS:10,2080:Y:10,2280:DOWN:10,2380:DOWN:10,2680:A:10,3010:A:10'
ORBIT = ',4550:RSTICK_RIGHT:90,5030:RSTICK_RIGHT:90,5510:RSTICK_RIGHT:90,5990:RSTICK_RIGHT:90,6250:STICK_UP:1200'
ORBIT_CAPS = [2780, 4210, 4770, 5250, 5730, 6210, 7490, 7900]
# 60 s walk in 15 s blocks, then menu Save (same buttons as w4-strip-a01), for the connected regions.
WALK = ',4540:STICK_UP:900,5520:STICK_UP:900,6500:STICK_UP:900,7480:STICK_UP:900,8580:X:10,8950:R:10,9310:A:10'
WALK_CAPS = [2780, 4220, 5530, 6510, 7490, 8470, 8860, 9200, 9640]

RUNS = [  # (label, purpose, area, kind, slot timeout s)
    ('w4-msa1-a01', 'TR-W4-5b Mesagoza city, AnimationComponent pruned, no plants', 'p1_msa1', 'orbit', 600),
    ('w4-msa2-a01', 'TR-W4-5c Mesagoza plain Model+Collision roots only', 'p1_msa2', 'orbit', 600),
    ('w4-tt02-sup-01', 'TR-W4-5d Los Platos at the terrain-supported start', 'p1_tt02', 'orbit', 500),
    ('w4-sky-0501-01', 'TR-W4-6 sky on the Poco tile', 'p1_0501', 'orbit', 500),
    ('w4-reg1-a01', 'TR-W4-7 16-tile region: load, walk north 60 s, Save', 'p1_reg1', 'walk', 1200),
    ('w4-wrld-a01', 'TR-W4-8 whole Paldea: load, walk 60 s, Save (only after TR-W4-7 passes)', 'p1_wrld', 'walk', 3000),
    # 2026-11-29: collider fix (W4_collider_convert: W4_PLACE_COL=za, W4_ANIM_COMPANIONS=1)
    ('w4-st08-a01', 'W4 collider fix (swap): tt08, components untouched, original collider paths serve Z-A blocks, animation companions', 'p1_st08', 'orbit', 500),
    ('w4-zt08-a01', 'W4 collider fix: tt08 with Z-A place colliders and animation companions', 'p1_zt08', 'orbit', 500),
    # written by W4_dlc_stage.py at the end of its slot staging job (start comes from the staged manifest)
    ('w4-dlc1-a01', 'W4 Kitakami p1_dlc1 with AQ towns and Z-A place colliders: load, walk 60 s, Save', 'p1_dlc1', 'walk', 1500),
    ('w4-dlc2-a01', 'W4 Blueberry p1_dlc2 with AQ places and Z-A place colliders: load, walk 60 s, Save', 'p1_dlc2', 'walk', 1500),
]


def write(labels=None, runs=None):
    """labels None = every run (as before); otherwise only the named labels. runs: extra
    (label, purpose, area, kind, timeout) rows, e.g. from a staging job."""
    out = []
    for label, purpose, area, kind, timeout in (RUNS if runs is None else runs):
        if labels is not None and label not in labels:
            continue
        start = json.loads((STAGING / area / 'overlay' / 'overlay-manifest.json').read_text())['start_position']
        walk = kind == 'walk'
        control = {'label': label, 'stop_frame': 9800 if walk else 8020,
                   'capture_frames': WALK_CAPS if walk else ORBIT_CAPS,
                   'input': BOOT + (WALK if walk else ORBIT), 'trace_reads': True,
                   'supplied_save_seed': 'lumiose-open-01',
                   'w4_area_ingredient': {'area': area, 'travel_position': start}}
        plan = HERE / f'unified-za-{label}.json'
        spec = HERE / f'unified-za-{label}-spec.json'
        plan.write_text(json.dumps(control, indent=2) + '\n')
        spec.write_text(json.dumps({'label': f'paldea-unified-za-{label}', 'purpose': purpose, 'cwd': HERE.as_posix(),
                                    'timeout_seconds': timeout,
                                    'command': [PY, '-B', (HERE / 'run_w4_lead_qa.py').as_posix(),
                                                plan.as_posix()]}, indent=2) + '\n')
        out.append(spec.name)
    return out


if __name__ == '__main__':
    import sys
    print('\n'.join(write(sys.argv[1:] or None)))
