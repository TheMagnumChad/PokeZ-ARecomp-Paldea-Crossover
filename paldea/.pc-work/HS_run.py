"""Run one HS Levincia control (HS_levincia.py specs) on the HS combined + PG stages. HH_run with HS roots.

  HS_run.py --stock --tf7 --doubles skip --w12 03b <control.json>
Launches only when the lead's slot runner calls it. Seeds: a predecessor HD-, HH- or HS-result.json.
"""
import hashlib
import json
import os
from pathlib import Path
import sys

import W25b_run  # noqa: F401  (keeps the lower W25 mount before PG installs its overlay, as HD_run)
import W25_run as R
import W25M_run as host
from AS_run_w18_mega import QA, SAVE_MAIN


def stage_for(value):
    """W25_run.stage_for for HS: same identity checks, HS root instead of ET/r1."""
    if not value.get('hs_root'):
        return _stage_for(value)
    root = Path(value['hs_root']) / (value['league_profile'] + '-' + value['w25_gate'])
    raw = R.g._long(root / 'manifest.json').read_bytes()
    if R.w.sha(raw) != value['w25_sha256']:
        raise ValueError('HS stage identity changed')
    m = json.loads(raw)
    if (m.get('hh') or {}).get('spots') != 30 or len((m.get('hs') or {}).get('decoys', ())) != 36:
        raise ValueError('not an HS stage')
    for k, e in m['files'].items():
        body = R.g._long(root / 'romfs' / k).read_bytes()
        if (len(body), R.w.sha(body)) != (e['bytes'], e['sha256']):
            raise ValueError(f'HS staged file changed: {k}')
    return root, m


_stage_for = R.stage_for


def _seed(seed):
    for name in ('HS-result.json', 'HH-result.json', 'HD-result.json'):
        p = QA / seed / name
        if p.is_file():
            return json.loads(p.read_bytes())
    raise ValueError(f'No predecessor result for seed {seed}')


def run(path):
    plan = json.loads(path.read_bytes())
    label = plan['label']
    out = QA / label
    if out.exists():
        raise ValueError(f'Used QA label {label}')
    result = dict(label=label, observation=plan['hd_observation'], status='failed')
    try:
        hs = Path(plan['w6t_ingredient']['hs_root'])
        seed = plan.get('qa_save_seed')
        if seed:
            prior = _seed(seed)
            digest = hashlib.sha256((QA / seed / SAVE_MAIN).read_bytes()).hexdigest()
            if prior['status'] != 'captured' or prior['save_sha256'] != digest:
                raise ValueError(f'Predecessor evidence or save changed: {seed}')
            result.update(seed=seed, seed_sha256=digest)
        pg = host.mount_like_ey()
        os.environ['PG_ET_ROOT'] = str(hs)          # PG stage_for / lower read the HS PG and combined stages
        R.stage_for = stage_for
        if pg.W25_run.run(path):
            raise ValueError('QA receipt or authenticated flag check failed')
        frames = [f'data/build/frames/frame_{n:05}.png' for n in plan['capture_frames']]
        if not all((out / f).is_file() for f in frames):
            raise ValueError('Incomplete transition captures')
        outcome = json.loads((out / 'W25-outcome.json').read_bytes())
        result.update(status='captured', frames=frames, **outcome)
    except Exception as exc:
        result['error'] = str(exc)
    dest = out / 'HS-result.json' if out.exists() else path.parent / f'{label}-preflight.json'
    dest.write_text(json.dumps(result, indent=2), encoding='utf-8')
    return int(result['status'] != 'captured')


if __name__ == '__main__':
    sys.exit(run(Path(sys.argv[-1])))
