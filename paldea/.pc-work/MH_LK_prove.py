"""LK: prove that adding mh-29 (KD block) and mh-30 (LINEAR entries) plus the kd-moves owner filter to MH_build.py leaves every earlier label unchanged.

MH17_prove shape, with two differences: the old builder is the pre-LK working copy (mh-28 newest),
saved at OLD with its digest pinned in OLD_SHA, and each label is prepared by the old and the new builder back to
back (other tasks edit shared sources such as W6C_build.py while this runs; a source edited between the two halves
of one label shows as a difference and the label is rerun once). Compares originals, merged units and the plan minus
builder_sha256, and the plan against MH_<label>-manifest.json on disk. Writes MH_LK_prove.json. No compiler, no game.
usage: MH_JJ_prove.py [--labels mh-17,mh-18,...]
"""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import sys
import time

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True
import MH17_prove as P  # noqa: E402  (load, fingerprint, on_disk)

OLD = Path('D:/Games/Paldea/temp/MH_build.pre-lk.py')
OLD_SHA = 'b88aae9b95d66cb6d3e60a78660049788e6a883cca72425ec6099cfd32b4b960'   # MH_build.py before LK (mh-28 newest)
RECEIPT = HERE / 'MH_LK_prove.json'
NEW_LABELS = ('mh-29', 'mh-30')


def one(module, label):
    import contextlib
    import io
    with contextlib.redirect_stdout(io.StringIO()):
        result = module.prepared(label)
    return P.fingerprint(result), P.on_disk(label, result[2])


def main():
    cli = ArgumentParser(description=__doc__)
    cli.add_argument('--labels')
    args = cli.parse_args()
    raw = OLD.read_bytes()
    if sha256(raw).hexdigest() != OLD_SHA:
        raise SystemExit(f'{OLD} is not the pre-LK builder')
    old = P.load(raw.decode('utf-8'))
    new = P.load(P.TARGET.read_bytes().decode('utf-8'))
    assert all(x in new.BUILD_LABELS and x not in old.BUILD_LABELS for x in NEW_LABELS)
    labels = [x for x in (args.labels.split(',') if args.labels else old.BUILD_LABELS) if x >= 'mh-04' and x not in NEW_LABELS]
    rows = {}
    for label in labels:
        for attempt in (1, 2):
            t = time.monotonic()
            before, disk_before = one(old, label)
            after, disk_after = one(new, label)
            same = before == after
            if same or attempt == 2:
                break
            print(f'{label}: differs on attempt 1 (a shared source may have changed mid-label); rerunning', flush=True)
        rows[label] = {'identical_minus_builder_sha256': same, 'manifest_on_disk_equal_old': disk_before,
                       'manifest_on_disk_equal_new': disk_after, 'attempts': attempt, 'fingerprint': after,
                       **({} if same else {'old_fingerprint': before})}
        print(f'{label} {time.monotonic() - t:.0f}s same={same} disk={disk_after}', flush=True)
    receipt = {'old_builder_sha256': OLD_SHA, 'new_builder_sha256': sha256(P.TARGET.read_bytes()).hexdigest(),
               'labels': labels, 'all_identical': all(r['identical_minus_builder_sha256'] for r in rows.values()),
               'rows': rows,
               'note': 'originals, merged units and plan (builder_sha256 removed) per label, old vs new builder back to '
                       'back; on-disk columns compare each plan with MH_<label>-manifest.json minus builder_sha256'}
    RECEIPT.write_text(json.dumps(receipt, indent=1) + '\n', encoding='utf-8')
    print(json.dumps({'all_identical': receipt['all_identical'], 'labels': len(labels)}))
    return 0 if receipt['all_identical'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
