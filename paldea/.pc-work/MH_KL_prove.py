"""KL: prove that adding mh-28 (LINEAR entry) to MH_build.py leaves every earlier label unchanged.

MH_KB_prove shape, with one difference: other tasks (KB) were still editing MH_build.py while mh-28 was merged, so the
old builder is derived, not snapshotted: the current MH_build.py with exactly the KL text taken out (the mh-28 block
and the 'mh-28' LINK_RENAME_LABELS item), saved to OLD and its digest recorded in the receipt. Each label is prepared
by the old and the new builder back to back (a shared source edited between the two halves shows as a difference and
the label is rerun once). Compares originals, merged units and the plan minus builder_sha256, and the plan against
MH_<label>-manifest.json on disk. Writes MH_KL_prove.json. No compiler, no game.
usage: MH_KL_prove.py [--labels mh-17,mh-18,...]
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

OLD = Path('D:/Games/Paldea/temp/kl/MH_build.pre-kl.py')
RECEIPT = HERE / 'MH_KL_prove.json'
NEW_LABELS = ('mh-28',)
BLOCK_START = '# 2026-12-01 KL: mh-28 = mh-27 + sv-camera'
BLOCK_END = "BUILD_LABELS = BUILD_LABELS + ('mh-28',)\n"
RENAME = ("'mh-27', 'mh-28')   # JJ: mh-25/mh-26 inherit mh-14's rename; JP: mh-24; KB: mh-27; KL: mh-28",
          "'mh-27')   # JJ: mh-25/mh-26 inherit mh-14's rename; JP: mh-24; KB: mh-27")


def pre_kl(text):
    start, end = text.index(BLOCK_START), text.index(BLOCK_END)
    assert text.count(BLOCK_START) == text.count(BLOCK_END) == 1 and start < end and text.count(RENAME[0]) == 1
    old = text[:start] + text[end + len(BLOCK_END):]
    old = old.replace(RENAME[0], RENAME[1], 1)
    assert 'mh-28' not in old and 'KL_camera_build' not in old, 'KL text left in the derived old builder'
    return old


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
    current = P.TARGET.read_bytes().decode('utf-8')
    old_text = pre_kl(current)
    OLD.parent.mkdir(parents=True, exist_ok=True)
    OLD.write_text(old_text, encoding='utf-8', newline='')
    old_sha = sha256(old_text.encode('utf-8')).hexdigest()
    old = P.load(old_text)
    new = P.load(current)
    assert all(x in new.BUILD_LABELS and x not in old.BUILD_LABELS for x in NEW_LABELS)
    labels = [x for x in (args.labels.split(',') if args.labels else old.BUILD_LABELS) if x >= 'mh-04']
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
    receipt = {'old_builder_sha256': old_sha, 'old_builder': str(OLD), 'derived': 'current MH_build.py minus the KL text',
               'new_builder_sha256': sha256(current.encode('utf-8')).hexdigest(),
               'labels': labels, 'all_identical': all(r['identical_minus_builder_sha256'] for r in rows.values()),
               'rows': rows,
               'note': 'originals, merged units and plan (builder_sha256 removed) per label, old vs new builder back to '
                       'back; on-disk columns compare each plan with MH_<label>-manifest.json minus builder_sha256'}
    RECEIPT.write_text(json.dumps(receipt, indent=1) + '\n', encoding='utf-8')
    print(json.dumps({'all_identical': receipt['all_identical'], 'labels': len(labels)}))
    return 0 if receipt['all_identical'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
