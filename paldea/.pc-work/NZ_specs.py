"""NZ view specs: enter a NR-fixed interior with an NPC in view (stages rebuilt as <name>-nz1). Static authoring only.

  NZ_specs.py        write D:/Games/Paldea/temp/nz/<label>{,-spec}.json and D:/Games/Paldea/temp/nz-new-specs.txt

  nz-gg-a01    p1_acad hall (academy family), JY runner, stage jy/gg1-tf21-nz1 (JY_SUFFIX=-nz1): desk NPC.
  nz-gc-st01   p1_ei11 Area Zero station 1, NZ_gc_run, stage gc1-tf21-nz1 (GC_SUFFIX=-nz1): lock terminal NPC.
  nz-gc-lab01  p1_ei21 Zero Lab, NZ_gc_run, stage gc1-tf21-nz1: lab greeter NPC.
The two GC specs need W4Z_w4z-az-st01 and EA_ea-rooms-st01 run first (both are static lead-slot jobs, not staged yet)."""
import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
os.environ.setdefault('W6_TALK', 'tf21')
import JY_run as J  # noqa: E402

OUT = Path('D:/Games/Paldea/temp/nz')
LIST = Path('D:/Games/Paldea/temp/nz-new-specs.txt')
SUFFIX = '-nz1'
CAPS = [4220, 8800, 9000, 9260, 9380, 9500, 9620, 9900, 10200, 10500, 10750]
STOP = 11000

# room, door arrival from EA door_pairs (x, y, z) moved to 1.0 unit short of the NPC (NPC z: terminal 6.1, greeter 17.9)
ROOMS = {
    'nz-gc-st01': ('p1_ei11', [-0.09559, 0.00708, 7.1],
                   'Area Zero station 1 (p1_ei11): boots inside the room 1.0 u from the lock terminal NPC '
                   'npc_pld_gc_term1 (spawner at z 6.1), created through the interior holder ./ (NR fix). Talk: SV seal '
                   'prompt with Press it / Not yet; A sets seal 1 and shows the done line. Pass = room renders and the '
                   'terminal NPC is visible and talks.'),
    'nz-gc-lab01': ('p1_ei21', [0.0, 1.42386, 18.9],
                    'Zero Lab (p1_ei21): boots inside the lab 1.0 u from the lab greeter npc_pld_gc_lab (spawner at '
                    'z 17.9) via ./ (NR fix). Talk: lab still locked line (seal 4 not set). Pass = lab renders and the '
                    'greeter NPC is visible and talks.'),
}
GG_PURPOSE = ('p1_acad academy hall (academy family) with the NR-fixed desk NPC npc_pld_jy_gg_desk00 (./ holder, stage '
              'jy/gg1-tf21-nz1): same route as jy-gg-a01 (CE doors-02 hall only). Pass = hall renders, desk NPC visible, '
              'prompt and Enter/Not yet menu, enrollment line.')


def inputs():
    keys = [J.boot()] + J.talk_close(9200) + [f'{t}:A:8' for t in range(9740, 10700, 100)]
    return ','.join(keys)


def control(label, key, value):
    if CAPS != sorted(set(CAPS)) or len(CAPS) > 18 or max(CAPS) >= STOP - 1:
        raise ValueError('capture plan')
    return {'label': label, 'stop_frame': STOP, 'capture_frames': CAPS, 'input': inputs(), 'trace_reads': True,
            'supplied_save_seed': 'lumiose-open-01', key: value}


def write(label, runner, key, value, env, purpose, timeout):
    OUT.mkdir(parents=True, exist_ok=True)
    path, spec = OUT / f'{label}.json', OUT / f'{label}-spec.json'
    path.write_text(json.dumps(control(label, key, value), indent=2) + '\n')
    spec.write_text(json.dumps({
        'label': label, 'purpose': purpose, 'cwd': HERE.as_posix(), 'timeout_seconds': timeout,
        'command': [J.PY, '-B', (HERE / runner).as_posix(), path.as_posix()],
        'env': {'PYTHONIOENCODING': 'utf-8', 'W6_TALK': 'tf21', **env}}, indent=2) + '\n')
    return spec


def specs():
    out = [(write('nz-gg-a01', 'JY_run.py', 'jy_ingredient',
                  {'arc': 'gg', 'level': None, 'travel_position': [0.0103, 0.00098, 6.33586]},
                  {'JY_SUFFIX': SUFFIX}, GG_PURPOSE, 2400), 'runnable now (CE doors-02 + academy assets staged)')]
    for label, (room, pos, purpose) in ROOMS.items():
        out.append((write(label, 'NZ_gc_run.py', 'nz_gc', {'room': room, 'travel_position': pos},
                          {'GC_SUFFIX': SUFFIX}, purpose, 3600),
                    'HELD: needs W4Z_w4z-az-st01 then EA_ea-rooms-st01 (static lead-slot jobs) to stage first'))
    LIST.write_text('\n'.join(f'{p.as_posix()}  [{note}]' for p, note in out) + '\n', encoding='utf-8')
    return out


if __name__ == '__main__':
    for p, note in specs():
        print(p.name, '-', note)
