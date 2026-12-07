"""WJ r23: install step `ct-habitat` (the needs_upstream entry of WJ_steps_overlay.json), in WJ_player_steps' pattern.

Builds CT's habitat stage for the selected SV copy and profile with WJ_ct_allver (all-versions + National-only rows):
  chatgpt/CT/{ws}w17-sv-pokedex-03-{edition}-{profile}-projection-03avn-seal-01
CT keys its own output through sv_source.workspace, so this needs no root rewrite. `check` rebuilds the stage into a
scratch root (D:/Games/Paldea/temp/wj/ct-step/<profile>/) and byte-compares every file with the staged seal.
  WJ_ct_habitat_step.py build|check --profile stock|compass|compass-partial [--edition E] [--config C] [--launcher-root L]
W21 step (proposed in WJ_steps_overlay.json r23 notes): depends w17-dex, w13-compass-apply, wj-dex-order;
outputs chatgpt/CT/{ws}w17-sv-pokedex-03-{edition}-{profile}-projection-03avn-seal-01 (manifest.json).
"""
from hashlib import sha256
import json
from pathlib import Path
import sys
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import WJ_ct_allver as av             # noqa: E402

SCRATCH = Path('D:/Games/Paldea/temp/wj/ct-step')


def files(root):
    return {p.relative_to(root).as_posix(): sha256(p.read_bytes()).hexdigest() for p in sorted(root.rglob('*')) if p.is_file()}


def build(profile):
    av.install(national=True)
    return av.ct.stage(profile) | {'national_added': av.NATIONAL_ADDED}


def check(profile):
    av.install(national=True)
    staged = av.seal(profile, av.PROJECTION)
    scratch = SCRATCH / profile
    with patch.object(av.ct, 'ROOT', scratch):
        rebuilt = av.seal(profile, av.PROJECTION)
        if not rebuilt.exists():                 # a kept scratch build from an earlier check is compared again
            av.ct.stage(profile)
    a, b = files(staged), files(rebuilt)
    diff = sorted(p for p in a.keys() | b.keys() if a.get(p) != b.get(p))
    return {'staged': str(staged), 'rebuilt': str(rebuilt), 'files': len(a), 'equal': not diff, 'differ': diff[:10]}


if __name__ == '__main__':
    args = sys.argv[1:]
    action, profile = args[0], args[args.index('--profile') + 1]
    rest = [a for i, a in enumerate(args[1:], 1) if a != '--profile' and args[i - 1] != '--profile']
    av.W17_edition.resolve(rest)
    out = build(profile) if action == 'build' else check(profile)
    print(json.dumps(out))
    raise SystemExit(0 if action == 'build' or out['equal'] else 1)
