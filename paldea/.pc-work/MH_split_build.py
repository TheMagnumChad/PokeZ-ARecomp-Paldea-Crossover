"""VX: run an MH build in two queue specs, so a long label stays under the 3600 s spec cap (static wrapper; the build
itself is MH_build.build, unchanged).
  MH_split_build.py prepare <label>   prepared(<label>) with every plain prepared(...) result kept in a private memo
                                     (D:/Games/Paldea/temp/mh-prep/<MH_build sha16>/<label>.pkl); earlier labels' entries
                                     are reused, so prepare mh-80 then prepare mh-81 splits the chain further
  MH_split_build.py self-test <label> MH_build.self_test(<label>) with its predecessor from the memo
  MH_split_build.py build <label>     MH_build.build(<label>) from the memo: compile + relink + manifest only
Integrity: the memo directory is keyed on MH_build.py's sha256; on load every file whose sha256 the plan pins (any
'sources_sha256' / 'module_sources' / 'authored_hook_sha256'-style entry naming a .pc-work file) must still match, else
it refuses (run prepare again). Nothing game-derived leaves D:.
"""
import hashlib
import json
import pickle
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
ROOT = Path('D:/Games/Paldea/temp/mh-prep')


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def pinned(plan):
    """{file name in .pc-work: sha256} for every file the plan pins by name."""
    out = {}

    def walk(v):
        if isinstance(v, dict):
            for k, x in v.items():
                if isinstance(k, str) and isinstance(x, str) and len(x) == 64 and (HERE / k).is_file():
                    out[k] = x
                walk(x)
        elif isinstance(v, list):
            for x in v:
                walk(x)
    walk(plan)
    return out


def memo_dir():
    return ROOT / sha(HERE / 'MH_build.py')[:16]


def load(label):
    f = memo_dir() / f'{label}.pkl'
    if not f.exists():
        raise SystemExit(f'no prepared {label} for this MH_build.py: run "prepare {label}" first')
    out = pickle.loads(f.read_bytes())
    stale = sorted(k for k, v in pinned(out[2]).items() if sha(HERE / k) != v)
    if stale:
        raise SystemExit(f'prepared {label} is stale (changed since prepare: {stale}): run "prepare {label}" again')
    return out


def wrap(M):
    real = M.prepared

    def prepared(build_label=M.BUILD, **kw):
        if kw:
            return real(build_label, **kw)
        f = memo_dir() / f'{build_label}.pkl'
        if f.exists():
            return load(build_label)
        out = real(build_label)
        f.parent.mkdir(parents=True, exist_ok=True)
        tmp = f.with_suffix('.tmp')
        tmp.write_bytes(pickle.dumps(out))
        tmp.replace(f)
        return out
    M.prepared = prepared


if __name__ == '__main__':
    import MH_build as M
    cmd, label = sys.argv[1], sys.argv[2]
    if label not in M.BUILD_LABELS:
        raise SystemExit(f'unknown label {label}')
    wrap(M)
    if cmd == 'prepare':
        plan = M.prepared(label)[2]
        print(json.dumps({'prepared': label, 'memo': str(memo_dir()), 'pinned_files': len(pinned(plan))}))
    elif cmd == 'self-test':   # the label's own self-test, its predecessor read from the memo (prepare <base> first)
        M.self_test(label)
    elif cmd == 'build':
        load(label)
        M.build(label)
        print(json.dumps({'built': label}))
    else:
        raise SystemExit(__doc__)
