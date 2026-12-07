"""MH17: prove that adding mh-17 to MH_build.py leaves every earlier label unchanged.

MH_build.py's own digest is stored in each plan as builder_sha256, so editing the builder changes that one field
only. This script loads the committed MH_build.py (git HEAD, pinned digest = the builder_sha256 in
MH_mh-16-manifest.json) and the working copy as two in-memory modules (both with __file__ = the real path, so every
HERE-relative read is the same), runs prepared(label) for every earlier label, and compares the originals, the merged
units and the plan minus builder_sha256. It also compares each plan with the MH_<label>-manifest.json on disk (minus
builder_sha256) where one exists. Writes MH17_prove.json. No compiler, no game, no lock.
usage: MH17_prove.py [--labels mh-04,mh-05,...]
"""
from argparse import ArgumentParser
import contextlib
from hashlib import sha256
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import time
import types

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True
TARGET = HERE / 'MH_build.py'
BASE_SHA = '66f484af3681cdfb5f25bee5f804b10be39b12df175fc55de9d1cf935c1e84a7'   # MH_mh-16-manifest builder_sha256
RECEIPT = HERE / 'MH17_prove.json'


def committed():
    env = dict(os.environ, GIT_NO_LAZY_FETCH='1')
    raw = subprocess.run(['git', '-c', 'protocol.allow=never', 'show', 'HEAD:.pc-work/MH_build.py'], cwd=HERE,
                         env=env, capture_output=True, check=True).stdout
    if sha256(raw).hexdigest() != BASE_SHA:
        raise SystemExit('git HEAD MH_build.py is not the mh-16 builder (builder_sha256 differs)')
    return raw.decode('utf-8')


def load(source):
    sys.modules.pop('MH_build', None)
    module = types.ModuleType('MH_build')
    module.__file__ = str(TARGET)
    sys.modules['MH_build'] = module
    exec(compile(source, str(TARGET), 'exec'), module.__dict__)
    return module


def stripped(plan):
    return {k: v for k, v in plan.items() if k != 'builder_sha256'}


def fingerprint(result):
    originals, merged, plan = result
    return {'originals': {u: sha256(b).hexdigest() for u, b in sorted(originals.items())},
            'merged': {u: sha256(b).hexdigest() for u, b in sorted(merged.items())},
            'plan': sha256(json.dumps(stripped(plan), sort_keys=True).encode()).hexdigest()}


def on_disk(label, plan):
    path = HERE / f'MH_{label}-manifest.json'
    if not path.is_file():
        return None
    disk = json.loads(path.read_text(encoding='utf-8-sig'))
    return json.dumps(stripped(disk), sort_keys=True) == json.dumps(stripped(json.loads(json.dumps(plan))),
                                                                     sort_keys=True)


def run(module, labels, tag):
    prints, disk = {}, {}
    for label in labels:
        t = time.monotonic()
        with contextlib.redirect_stdout(io.StringIO()):
            result = module.prepared(label)
        prints[label] = fingerprint(result)
        disk[label] = on_disk(label, result[2])
        print(f'{tag} {label} {time.monotonic() - t:.0f}s manifest_on_disk_equal={disk[label]}', flush=True)
    return prints, disk


def main():
    cli = ArgumentParser(description=__doc__)
    cli.add_argument('--labels')
    args = cli.parse_args()
    current_sha = sha256(TARGET.read_bytes()).hexdigest()
    old = load(committed())
    labels = [x for x in (args.labels.split(',') if args.labels else old.BUILD_LABELS) if x >= 'mh-04']
    before, disk_before = run(old, labels, 'committed')
    new = load(TARGET.read_bytes().decode('utf-8'))
    assert 'mh-17' in new.BUILD_LABELS and 'mh-17' not in old.BUILD_LABELS
    after, disk_after = run(new, labels, 'working')
    same = {label: before[label] == after[label] for label in labels}
    receipt = {'committed_builder_sha256': BASE_SHA, 'working_builder_sha256': current_sha, 'labels': labels,
               'identical_minus_builder_sha256': same, 'all_identical': all(same.values()),
               'fingerprints': after, 'manifest_on_disk_equal_committed': disk_before,
               'manifest_on_disk_equal_working': disk_after,
               'note': 'originals, merged units and plan (builder_sha256 removed) per label; the on-disk columns '
                       'compare each plan with MH_<label>-manifest.json minus builder_sha256 (None = no file)'}
    RECEIPT.write_text(json.dumps(receipt, indent=1) + '\n', encoding='utf-8')
    print(json.dumps({k: receipt[k] for k in ('labels', 'all_identical', 'manifest_on_disk_equal_working')}))
    return 0 if receipt['all_identical'] and disk_before == disk_after else 1


if __name__ == '__main__':
    raise SystemExit(main())
