"""TR-KE-3 replay of the retained Boxes route under the party write trace."""
import json
import os
from pathlib import Path
import re
import sys

import MH_module_run as run
from OB_build import ENV

HERE = Path(__file__).resolve().parent
STOCK = HERE / 'MX_mx-egg-party-01.json'
TRACE_ENV = {'LARECOMP_HJ_PICNIC': '1', 'LARECOMP_HJ_EGG': 'trace', ENV: '1'}


def main(argv):
    check = argv[:1] == ['--check']
    paths = argv[1:] if check else argv
    run.require(len(paths) == 1, 'usage: OB_run.py [--check] <plan.json>')
    path = Path(paths[0])
    plan = json.loads(path.read_bytes())
    label = plan.pop('label')
    baseline = json.loads(STOCK.read_bytes())
    baseline.pop('label')
    baseline.pop('hj3_host')
    run.require(plan == baseline, 'OB must reuse the complete retained MX route')
    run.require(re.fullmatch(r'ob-egg-party-[0-9]{2}[a-z]?', label), 'expected a fresh OB run label')
    output = run.QA / label
    run.require(not output.exists() and not (run.PRIVATE / 'runs' / label).exists(), f'{label} already used')
    seed = run.QA / plan['qa_save_seed'] / 'save/save_0/main'
    run.require(seed.is_file(), 'retained private route seed missing')
    host = os.environ.get('OB_MH_HOST', '')
    run.require(re.fullmatch(r'mh-[0-9]{2}[a-z]?', host), 'set OB_MH_HOST to the lead-assigned host label')
    if check:
        print(f'OB plan check passed for {label} on {host}')
        return 0

    run.HOST_JOB, run.HOST_DIR = host, f'za-{host}'
    run.require(run.host_pin() is not None, f'{host} needs its closed build receipt')
    seed_hash = run.digest(seed)
    status = run.runner(TRACE_ENV)['main'](path)
    if status:
        return status
    installs, parties, writes, missing = [], set(), [], []
    with (output / 'game.log').open(encoding='utf-8', errors='replace') as log:
        for line in log:
            if line.startswith(('[ob] installed ', '[hj3] installed ')):
                installs.append(line.strip())
            elif line.startswith('[hj3] trace party_ref ') and ' live=1' in line:
                parties.add(dict(re.findall(r'(\w+)=(\w+)', line))['party'])
            elif line.startswith('[ob] trace write '):
                writes.append(dict(re.findall(r'(\w+)=([^\s]+)', line)))
            elif line.startswith('[ob] trace snapshot-missing '):
                missing.append(line.strip())
    deposit = [write for write in writes if write.get('op') == 'remove' and write.get('lr') == '29e4d28'
               and 6760 <= int(write['f']) <= 7555 and write['party'] in parties and write['slot'] == '5'
               and write['count'] == '6->5' and write['changed'] == '1'
               and write['present'] == '0' and write['old_present'] == '1'
               and write['old_species'] == '448' and write['old_form'] == '0' and write['old_egg'] == '0']
    final_hash = run.digest(output / 'save/save_0/main')
    unchanged = final_hash == seed_hash == run.digest(seed)
    report = {'host': host, 'label': label, 'install': installs, 'live_party_pointers': sorted(parties),
              'writes': writes, 'snapshot_missing': missing, 'boxes_deposit': deposit,
              'seed_main_sha256': seed_hash, 'final_main_sha256': final_hash, 'main_unchanged': unchanged}
    (output / 'mh-module-run.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    run.require('[ob] installed hooks=3/3' in installs and any('mode=trace hooks=8/8' in line for line in installs),
                'OB/HJ3 hook installation incomplete. See mh-module-run.json')
    run.require(unchanged and deposit, 'TR-KE-3 incomplete. See mh-module-run.json and retained captures')
    print(f'{label}: live Lucario slot 5 removed, 6->5, private main unchanged')
    return 0


if __name__ == '__main__':
    raise SystemExit(main(sys.argv[1:]))
