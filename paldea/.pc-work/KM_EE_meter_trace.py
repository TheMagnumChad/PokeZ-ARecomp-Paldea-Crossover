"""Run the reserved Absol route against the merged and smoked successor host."""
import json
import re
import sys
from pathlib import Path

import MH_module_run as run

def main(path):
    plan = json.loads(path.read_bytes())
    run.HOST_JOB = 'mh-14'
    run.HOST_DIR = 'za-' + run.HOST_JOB
    run.require(run.host_pin(), 'Build and smoke the EE successor host first')
    out = run.QA / plan['label']
    run.require(not out.exists(), 'EE run label already used')
    env = {**plan['w9t_host']['env'], **plan['ee_companion']['env']}
    status = run.runner(env)['main'](path)
    if status:
        return status
    log = (out / 'game.log').read_text(encoding='utf-8', errors='replace')
    run.require('[ee-meter] installed 1' in log and
                re.search(r'^\[w9t\] (?:hit exec \d+ |exec \d+)', log, re.M) and
                re.search(r'^\[ee-meter\] submit ', log, re.M), 'Missing Mega execute or EE submit')
    return 0

if __name__ == '__main__':
    sys.exit(main(Path(sys.argv[1])))
