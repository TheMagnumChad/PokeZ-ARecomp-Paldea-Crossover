"""VY: compose the always-loaded block scenes (p1_bk<b>[_0].trscn) of a stack into ONE layer mounted last, so the
part layers stop rewriting each other's bk file (as XU_col_rebase does for ground scenes).
For each bk written by any layer in the stack: SV's own bk + every object/dep any layer ADDED (versions are compared
to SV's bk, so a layer built on a predecessor contributes nothing twice), minus any dep a layer REMOVED (reported).
  VY_bk_compose.py audit SPEC [LAYER_ROMFS...]          links per bk, version order, LOST links of the last writer
  VY_bk_compose.py build SPEC OUT [LAYER_ROMFS...]      write OUT/romfs + OUT/<name>.json (mount OUT last)
LAYER_ROMFS = extra layer romfs dirs mounted after the spec's VH_EXTRA (e.g. XT's xt-ambient-sound-route-01/romfs).
"""
import glob, hashlib, json, os, sys
from pathlib import Path

import W4_scene_write as W


def stack(spec, extra=()):
    s = json.loads(Path(spec).read_text()); out = []
    for e in s['env']['VH_EXTRA'].split(';'):
        p, _, v = e.partition('|'); d = os.path.dirname(p)
        out.append((os.path.basename(d) + ('|' + v if v else ''), os.path.join(d, v, 'romfs') if v else os.path.join(d, 'romfs')))
    return out + [(Path(x).parent.name, x) for x in extra]


def versions(layers):
    ver = {}
    for name, r in layers:
        for h in glob.glob(r + '/**/p1_bk????.trscn', recursive=True) + glob.glob(r + '/**/p1_bk????_0.trscn', recursive=True):
            rel = os.path.relpath(h, r).replace(os.sep, '/')
            ver.setdefault(rel, []).append((name, W.parse(Path(h).read_bytes())))
    return ver


def compose(rel, vs):
    import VY_stream_variants as SV
    b = SV._read(rel)
    base = b if isinstance(b, dict) else W.parse(bytes(b))
    key = lambda o: (o['type'], bytes(o['payload']))
    have = {key(o) for o in base['objects']}; objs = list(base['objects']); deps = list(base['deps'])
    removed = set()
    for _, s in vs:
        removed |= set(base['deps']) - set(s['deps'])
        for o in s['objects']:
            if key(o) not in have:
                have.add(key(o)); objs.append(o)
        deps += [d for d in s['deps'] if d not in deps]
    out = dict(base, objects=objs, deps=[d for d in deps if d not in removed])
    body = W.write(out); assert W.parse(body) == out
    return body, sorted(x.split('/')[-1][:-6] for x in set(out['deps']) - set(base['deps'])), sorted(removed)


def main():
    mode, spec = sys.argv[1], sys.argv[2]
    out_dir = sys.argv[3] if mode == 'build' else None
    ver = versions(stack(spec, sys.argv[4 if mode == 'build' else 3:]))
    files, rep = {}, {}
    for rel, vs in sorted(ver.items()):
        body, links, removed = compose(rel, vs)
        lost = sorted(set(links) - {x.split('/')[-1][:-6] for x in vs[-1][1]['deps']})
        rep[rel.split('/')[-1]] = {'order': [n for n, _ in vs], 'links': links, 'lost_by_last_writer': lost, 'removed': removed}
        files[rel] = body
        if not rel.endswith('_0.trscn'):
            print(rel.split('/')[-1][:-6], '>'.join(n.split('-')[0] for n, _ in vs), links, 'LOST' if lost else '', lost or '')
    if out_dir:
        root = Path(out_dir); assert not root.exists(), root
        rows = {}
        for rel, body in files.items():
            d = root / 'romfs' / rel; d.parent.mkdir(parents=True, exist_ok=True); d.write_bytes(body)
            rows[rel] = {'sha256': hashlib.sha256(body).hexdigest(), 'bytes': len(body)}
        (root / f'{root.name}.json').write_text(json.dumps({'src': 'VY_bk_compose.py ' + spec, 'report': rep, 'files': rows}, indent=1))
        print(root)


if __name__ == '__main__':
    main()
