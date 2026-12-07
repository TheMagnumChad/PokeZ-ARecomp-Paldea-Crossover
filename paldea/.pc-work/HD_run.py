"""Run one generated HD control through the pinned ET/PG production mounts."""
import hashlib
import json
from pathlib import Path
import sys
import types

import W25b_run  # Preserve the lower W25 mount before PG installs its overlay.
import W25M_run as host
from AS_run_w18_mega import QA, SAVE_MAIN


def run(path):
    plan = json.loads(path.read_bytes())
    label = plan['label']
    out = QA / label
    if out.exists():
        raise ValueError(f'Used QA label {label}')
    result = dict(label=label, observation=plan['hd_observation'], status='failed')
    try:
        seed = plan.get('qa_save_seed')
        if seed:
            prior = json.loads((QA / seed / 'HD-result.json').read_bytes())
            digest = hashlib.sha256((QA / seed / SAVE_MAIN).read_bytes()).hexdigest()
            if prior['status'] != 'captured' or prior['save_sha256'] != digest:
                raise ValueError(f'Predecessor evidence or save changed: {seed}')
            result.update(seed=seed, seed_sha256=digest)
        pg = host.mount_like_ey()
        module = None
        if any(k.endswith('_host') for k in plan):
            module, env, prefix = host.run.module_of(plan)
            if not host.run.host_pin():
                raise ValueError('Missing pinned mh-14 host')
            shim = types.ModuleType('run_unified_za_qa')
            shim.__dict__.update(host.run.runner(env))
            sys.modules[shim.__name__] = shim
        if pg.W25_run.run(path):
            raise ValueError('QA receipt or authenticated flag check failed')
        if module:
            result['module'] = host.run.log_checks(module, env, prefix, label)
        frames = [f'data/build/frames/frame_{n:05}.png' for n in plan['capture_frames']]
        if not all((out / f).is_file() for f in frames):
            raise ValueError('Incomplete transition captures')
        outcome = json.loads((out / 'W25-outcome.json').read_bytes())
        result.update(status='captured', frames=frames, **outcome)
    except Exception as exc:
        result['error'] = str(exc)
    # Preflight failures must not occupy a future QA seed directory.
    dest = out / 'HD-result.json' if out.exists() else path.parent / f'{label}-preflight.json'
    dest.write_text(json.dumps(result, indent=2), encoding='utf-8')
    return int(result['status'] != 'captured')


if __name__ == '__main__':
    sys.exit(run(Path(sys.argv[-1])))
