"""Stage the ten explicit W4 town smoke controls without mounting or launching."""

from pathlib import Path
import sys

from O_catalogue import read_pinned
from O_closed_anchors import PRIVATE, write_private


HERE = Path(__file__).resolve().parent
OUT = PRIVATE / 'chatgpt' / 'W4'
PREFIX = '900:A:10,1850:PLUS:10,2080:Y:10,2280:DOWN:10,2380:DOWN:10,2680:A:10,3010:A:10'
AREAS = [f'p1_tt{n:02d}' for n in range(1, 10)] + ['p1_tc02']


def prepare():
    rows = read_pinned('claude2/w4-staging/towns-summary.json',
                       'f067c0e1b43baae3834bf79414fe2a9a47eaf4e45b6b79575d2d6715ab63bcab')
    town = {row['area']: row['center'] for row in rows if row.get('area') in AREAS}
    if set(town) != set(AREAS):
        raise ValueError('Expected the ten ordered staged town centers')
    specs = []
    for area in AREAS:
        label = 'w4-town-' + area[3:] + '-01'
        control = {
            'label': label, 'stop_frame': 5400, 'capture_frames': [2780, 4200, 4690, 5070, 5320],
            'input': PREFIX + ',4450:RSTICK_RIGHT:360', 'trace_reads': True,
            'supplied_save_seed': 'lumiose-open-01',
            'w4_area_ingredient': {'area': area, 'travel_position': town[area]},
        }
        name = f'{label}.json'
        spec_name = f'{label}-spec.json'
        spec = {
            'label': 'paldea-unified-za-' + label, 'purpose': 'TR-W4-4 hidden town smoke test ' + area,
            'cwd': str(HERE), 'timeout_seconds': 405,
            'command': [sys.executable, '-B', str(HERE / 'run_w4_lead_qa.py'), str(OUT / name)],
        }
        assert control['capture_frames'][-1] < control['stop_frame']
        write_private('W4', name, control)
        write_private('W4', spec_name, spec)
        specs.append(str(OUT / spec_name))
    return specs


if __name__ == '__main__':
    print('\n'.join(prepare()))
