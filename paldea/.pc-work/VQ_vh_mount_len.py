"""VQ94: lint-time mount-path check for VH specs (the deep lint missed VH_EXTRA layers: vhn-99xvp reached 264 chars and
failed only at the launch guard). VH mounts the frozen base overlay and every VH_EXTRA layer into
private/unified-za-qa/<label>/data/mods/test-overlay/romfs/<member>; the longest member must stay <= 259 characters
(Windows MAX_PATH without extended-length paths: see VQ_long_paths.md).

  VQ_vh_mount_len.py SPEC [SPEC ...]     prints 'OK <len>' / 'FAIL <len> <path>' per spec; exit 1 on any FAIL
  check(spec_dict) -> (length, path)     for BF_spec_lint --deep (hook: VQ_patches/BF_vh_mount_len.patch)
Members come from each layer manifest's file list when it has one, else from the files under <layer dir>/romfs
(an upper bound for '|variant' layers that ship several variants side by side).
"""
import json
import os
import sys
from functools import lru_cache
from pathlib import Path

QA = Path('D:/Games/Paldea/pc-agent-20261114/private/unified-za-qa')
STORE = Path('D:/Games/Paldea/pc-agent-20261114/private/vp-overlays')
LIMIT = 259


def wlen(p):
    return len(str(p).encode('utf-16-le', 'surrogatepass')) // 2


@lru_cache(maxsize=512)
def _walk_longest(root):
    best = ''
    for d, _, files in os.walk(root):
        for n in files:
            rel = os.path.relpath(os.path.join(d, n), root)
            if wlen(rel) > wlen(best):
                best = rel
    return best


def _layer_longest(entry):
    path = Path(entry.split('|', 1)[0])
    rels = []
    try:
        m = json.loads(path.read_text(encoding='utf-8-sig'))
        files = m.get('files') if isinstance(m, dict) else None
        if isinstance(files, list):
            for r in files:
                v = r if isinstance(r, str) else next((r[k] for k in ('path', 'relative_file', 'rel', 'member') if
                                                       isinstance(r, dict) and k in r), None)
                if isinstance(v, str):
                    rels.append(v.replace('\\', '/').removeprefix('romfs/'))
        elif isinstance(files, dict):
            rels = [k.replace('\\', '/').removeprefix('romfs/') for k in files]
    except (OSError, ValueError):
        pass
    if not rels and (path.parent / 'romfs').is_dir():
        rels = [_walk_longest(str(path.parent / 'romfs'))]
    return max(rels, key=wlen, default='')


def check(spec):
    e, label = spec.get('env', {}), spec['label']
    prefix = QA / label / 'data' / 'mods' / 'test-overlay' / 'romfs'
    rels = [_layer_longest(x) for x in e.get('VH_EXTRA', '').split(';') if x.strip()]
    if e.get('VH_OVERLAY') and (STORE / e['VH_OVERLAY'] / 'romfs').is_dir():
        rels.append(_walk_longest(str(STORE / e['VH_OVERLAY'] / 'romfs')))
    rel = max(rels, key=wlen, default='')
    path = str(prefix / rel) if rel else ''
    return (wlen(path) if path else 0), path.replace('/', '\\')


def main(argv):
    bad = 0
    for a in argv:
        s = json.loads(Path(a).read_text(encoding='utf-8-sig'))
        n, p = check(s)
        ok = n <= LIMIT
        bad += not ok
        print(f'{s["label"]}: {"OK" if ok else "FAIL"} {n}' + ('' if ok else f' (limit {LIMIT}; shorten the layer names or the '
                                                                f'label by {n - LIMIT}) {p}'), flush=True)
    return 1 if bad else 0


if __name__ == '__main__':
    raise SystemExit(main(sys.argv[1:]))
