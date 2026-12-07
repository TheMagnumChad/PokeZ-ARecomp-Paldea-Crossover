"""One held control with two independent private-save legs on the same QA-open stage."""
import json
import os
import sys
from pathlib import Path

import PG_progression as pg
import W25b_run
import W25_glaseado as dz

HERE = Path(__file__).resolve().parent
ROOT = pg.w.PRIVATE / ('chatgpt/ET/r1' + (pg.w.TALK_SUFFIX if pg.w.TF20 else ''))
LABEL = 'et-combined-a01' + pg.PARTY_SUFFIX


def write(name, body):
    path = HERE / name
    path.write_text(json.dumps(body, indent=2) + '\n', encoding='utf-8')
    return path.as_posix()


def specs():
    base = ROOT / 'stock-qa-open'
    manifest = json.loads((base / 'manifest.json').read_bytes())
    pg_sha = pg.w.sha((ROOT / ('pg2' if pg.w.TF20 else 'pg') / 'stock-qa-open/manifest.json').read_bytes())
    leader = json.loads((HERE / 'PG_pg-badge-a01-tf7.json').read_bytes())
    course = dz.replay(base, manifest)
    paths = []
    for leg, plan in [('leader', leader), ('course', course)]:
        plan['label'] = LABEL + '-' + leg
        plan['w6t_ingredient'].update(et_combined=True, qa_label=plan['label'], pg_sha256=pg_sha,
            w25_layout='field', w25_gate='qa-open', w25_sha256=pg.w.sha((base / 'manifest.json').read_bytes()))
        frames = plan['capture_frames']
        plan['capture_frames'] = [frames[round(i * (len(frames)-1)/8)] for i in range(9)] if len(frames)>9 else frames
        assert plan['stop_frame'] <= 15800
        paths.append(write(f"ET_{plan['label']}.json", plan))
    spec = json.loads((HERE / 'PG_pg-badge-a01-tf7-spec.json').read_bytes())
    spec.update(label='paldea-unified-za-' + LABEL, timeout_seconds=3600,
                purpose='QA-open Katy battle and Glaseado timed course on the combined Fix 7 stage. Each leg uses a fresh private save and checks its saved result.')
    spec['command'][2] = Path(__file__).resolve().as_posix()
    spec['command'][-1:] = paths
    write(f'ET_{LABEL}-spec.json', spec)


if __name__ == '__main__':
    os.environ['PG_ET_ROOT'] = str(ROOT)
    if '--specs' in sys.argv:
        specs()
    else:
        leader, course = map(Path, sys.argv[-2:])
        pg.W25_run.mount = pg.mount
        result = pg.run(leader)
        sys.exit(result or pg.W25_run.run(course))
