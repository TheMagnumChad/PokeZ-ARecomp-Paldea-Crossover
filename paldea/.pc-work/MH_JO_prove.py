"""JO: prove that folding the JM flag sidecar into mh-22 leaves mh-04..mh-21 unchanged (MH_II_prove copy).

The old builder is MH_build.py as it stood before JO (saved at OLD, digest pinned). mh-22..26 are expected to differ
(only runtime/main.c's cv-sidecar define block and the cv_sidecar plan field; self_test_linear proves that part).
Original II notes follow.

MH17_prove shape, with two differences: the old builder is the pre-II working copy (git HEAD predates mh-17..19b),
saved at OLD with its digest pinned in OLD_SHA, and each label is prepared by the old and the new builder back to
back (other tasks edit shared sources such as W6C_build.py while this runs; a source edited between the two halves
of one label shows as a difference and the label is rerun once). Compares originals, merged units and the plan minus
builder_sha256, and the plan against MH_<label>-manifest.json on disk. Writes MH_II_prove.json. No compiler, no game.
usage: MH_II_prove.py [--labels mh-17,mh-18,...]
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

OLD = Path('D:/Games/Paldea/temp/jo/MH_build.pre-jo.py')
OLD_SHA = '78734982466226a5cead692f98ad526d7f0e3a8aa7f6ac82ec0e458ba566b514'   # MH_build.py before JO
RECEIPT = HERE / 'MH_JO_prove.json'
FOLDED = ('mh-22', 'mh-23', 'mh-25', 'mh-26')   # differ by design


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
        raise SystemExit(f'{OLD} is not the pre-JO builder')
    old = P.load(raw.decode('utf-8'))
    new = P.load(P.TARGET.read_bytes().decode('utf-8'))
    # JP added mh-24 (eggs, on mh-23) concurrently; it is new, so it has no old side to compare
    assert set(new.BUILD_LABELS) - set(old.BUILD_LABELS) <= {'mh-24'} and set(old.BUILD_LABELS) <= set(new.BUILD_LABELS)
    assert new.CVS_FOLD_LABEL == 'mh-22'
    labels = [x for x in (args.labels.split(',') if args.labels else old.BUILD_LABELS) if x >= 'mh-04']
    rows = {}
    for label in labels:
        for attempt in (1, 2):
            t = time.monotonic()
            before, disk_before = one(old, label)
            after, disk_after = one(new, label)
            same = before == after
            if label in FOLDED:   # by design: only main.c's merged text differs, originals equal
                diff = sorted(u for u in after['merged'] if before['merged'].get(u) != after['merged'][u])
                same = before['originals'] == after['originals'] and diff == ['runtime/main.c']
            if same or attempt == 2:
                break
            print(f'{label}: differs on attempt 1 (a shared source may have changed mid-label); rerunning', flush=True)
        rows[label] = {'identical_minus_builder_sha256' if label not in FOLDED else 'only_main_c_differs': same, 'manifest_on_disk_equal_old': disk_before,
                       'manifest_on_disk_equal_new': disk_after, 'attempts': attempt, 'fingerprint': after,
                       **({} if same else {'old_fingerprint': before})}
        print(f'{label} {time.monotonic() - t:.0f}s same={same} disk={disk_after}', flush=True)
    receipt = {'old_builder_sha256': OLD_SHA, 'new_builder_sha256': sha256(P.TARGET.read_bytes()).hexdigest(),
               'labels': labels, 'all_identical': all(r.get('identical_minus_builder_sha256', r.get('only_main_c_differs')) for r in rows.values()),
               'folded_labels': list(FOLDED),
               'rows': rows,
               'note': 'originals, merged units and plan (builder_sha256 removed) per label, old vs new builder back to '
                       'back; on-disk columns compare each plan with MH_<label>-manifest.json minus builder_sha256'}
    RECEIPT.write_text(json.dumps(receipt, indent=1) + '\n', encoding='utf-8')
    print(json.dumps({'all_identical': receipt['all_identical'], 'labels': len(labels)}))
    return 0 if receipt['all_identical'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
