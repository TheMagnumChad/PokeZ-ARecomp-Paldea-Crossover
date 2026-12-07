"""XA: compose the p1_wrlv AREA ROOT scenes of a stack into ONE layer mounted last (VY_bk_compose's method, applied to
world/ik_scene/field/area/p1_wrlv_/p1_wrlv[_0].trscn instead of the bk block scenes).

Why: several layers rewrite the area root (XT wild/city spawners add spawner links, XA navmesh stages add resident +
imap links, ...); with plain "later wins" the last writer silently drops the others' links (xa-nav-route-01 vs
xt-wild-paldea-02). Base = the VH_OVERLAY base overlay's own roots; result = base + every object/dep any layer ADDED
(compared to the base, so a layer built on another contributes nothing twice) - deps a layer REMOVED (reported).

  XA_root_compose.py audit SPEC [LAYER_ROMFS...]
  XA_root_compose.py build SPEC OUT [LAYER_ROMFS...]   -> OUT/romfs + OUT/<name>.json (VH_EXTRA shape; mount OUT last)
"""
import hashlib
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import W4_scene_write as W  # noqa: E402
from VY_bk_compose import stack  # noqa: E402

ROOTS = ['world/ik_scene/field/area/p1_wrlv_/p1_wrlv.trscn', 'world/ik_scene/field/area/p1_wrlv_/p1_wrlv_0.trscn']
OVERLAYS = Path('D:/Games/Paldea/pc-agent-20261114/private/vp-overlays')


def compose(base, vs):
    key = lambda o: (o['type'], bytes(o['payload']))  # noqa: E731
    have = {key(o) for o in base['objects']}
    objs, deps, removed = list(base['objects']), list(base['deps']), set()
    for _, s in vs:
        removed |= set(base['deps']) - set(s['deps'])
        for o in s['objects']:
            if key(o) not in have:
                have.add(key(o))
                objs.append(o)
        deps += [d for d in s['deps'] if d not in deps]
    out = dict(base, objects=objs, deps=[d for d in deps if d not in removed])
    body = W.write(out)
    assert W.parse(body) == out
    return body, sorted(set(out['deps']) - set(base['deps'])), sorted(removed)


def main(argv):
    mode, spec = argv[0], argv[1]
    out_dir = Path(argv[2]) if mode == 'build' else None
    extra = argv[3 if mode == 'build' else 2:]
    env = json.loads(Path(spec).read_text())['env']
    base_root = OVERLAYS / env['VH_OVERLAY'] / 'romfs'
    layers = stack(spec, extra)
    files, rep = {}, {}
    for rel in ROOTS:
        base = W.parse((base_root / rel).read_bytes())
        vs = [(n, W.parse((Path(r) / rel).read_bytes())) for n, r in layers if (Path(r) / rel).is_file()]
        body, links, removed = compose(base, vs)
        lost = sorted(set(links) - set(vs[-1][1]['deps'])) if vs else []
        rep[rel.split('/')[-1]] = {'writers': [n for n, _ in vs], 'added_links': links,
                                   'lost_by_last_writer_today': lost, 'removed': removed}
        files[rel] = body
        print(rel.split('/')[-1], 'writers', [n for n, _ in vs], 'added', len(links), 'LOST today' if lost else '', lost[:4])
    if out_dir:
        assert not out_dir.exists(), out_dir
        rows = {}
        for rel, body in files.items():
            d = out_dir / 'romfs' / rel
            d.parent.mkdir(parents=True, exist_ok=True)
            d.write_bytes(body)
            rows[rel] = {'sha256': hashlib.sha256(body).hexdigest(), 'bytes': len(body)}
        (out_dir / f'{out_dir.name}.json').write_text(json.dumps({'src': 'XA_root_compose.py ' + spec, 'report': rep,
                                                                 'files': rows}, indent=1))
        print(out_dir)
    return 0


if __name__ == '__main__':
    raise SystemExit(main(sys.argv[1:]))
