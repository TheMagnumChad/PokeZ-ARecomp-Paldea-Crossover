"""XN: per-pack VH manifests for an xn-chars layer, so a run mounts (and launch-hashes) only the packs it loads.
The subset json sits next to the layer's romfs (VH_nemona.extra_trees reads <json dir>/romfs), rows copied from the
layer's own manifest (every file of the named base packs, their race-variant material files included).
    XN_pack_manifest.py <layer> <name> <pack key> [<pack key> ...]   -> private/<layer>/<layer>-<name>.json
    XN_pack_manifest.py <layer> --check <name>                        re-hash the subset's files"""
import hashlib, json, sys
from pathlib import Path

PRIV = Path('D:/Games/Paldea/pc-agent-20261114/private')


def subset(layer, name, keys):
    root = PRIV / layer
    doc = json.loads((root / f'{layer}.json').read_text(encoding='utf-8'))
    rows = {m: r for m, r in doc['files'].items() if r['pack'] in keys}
    missing = sorted(set(keys) - {r['pack'] for r in rows.values()})
    assert not missing, f'no files for {missing}'
    out = root / f'{layer}-{name}.json'
    out.write_text(json.dumps({'source': doc['source'], 'layer': layer, 'packs': sorted(keys), 'files': rows},
                              indent=1), encoding='utf-8')
    return out, len(rows), sum(r['bytes'] for r in rows.values())


def check(layer, name):
    root = PRIV / layer
    doc = json.loads((root / f'{layer}-{name}.json').read_text(encoding='utf-8'))
    bad = [m for m, r in doc['files'].items()
           if hashlib.sha256((root / 'romfs' / m).read_bytes()).hexdigest() != r['sha256']]
    return len(doc['files']), bad


if __name__ == '__main__':
    a = sys.argv[1:]
    if len(a) == 3 and a[1] == '--check':
        n, bad = check(a[0], a[2])
        print('check', n, 'files', 'ok' if not bad else f'BAD {bad[:5]}')
        sys.exit(1 if bad else 0)
    assert len(a) >= 3, __doc__
    p, n, b = subset(a[0], a[1], a[2:])
    print(p, n, 'files', round(b / 2**20, 2), 'MB')
