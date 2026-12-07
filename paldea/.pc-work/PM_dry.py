"""PM: static dry check of a PM_pm-*.json plan (stage hashes, travel route, frames)."""
import json, os, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
plans = sys.argv[1:]
os.environ.setdefault('BX_SV_FIXTURE', '1')
os.environ['W6_TALK'] = 'tf22'
sys.argv = [sys.argv[0], '--stock', '--tf22', '--doubles', 'skip', '--w12', '03b']
import PG_progression as pg
os.environ['PG_ET_ROOT'] = str(pg.w.PRIVATE / 'chatgpt/ET/r1-tf22')
for p in plans:
    plan = json.loads(Path(p).read_text(encoding='utf-8'))
    value = plan['w24_sv_ingredient']['base'] if 'w24_sv_ingredient' in plan else plan['w6t_ingredient']
    root, m = pg.W25_run.stage_for(value)
    import za_w4_area_layer
    t = za_w4_area_layer.route(value['area'], value['travel_position'])
    frames = [int(s.split(':')[0]) for s in plan['input'].split(',')]
    assert max(frames) < plan['stop_frame'] <= 15800 and len(plan['capture_frames']) <= 18
    print(plan['label'], 'ok', m['stage'], len(t), plan['stop_frame'], value['travel_position'])
