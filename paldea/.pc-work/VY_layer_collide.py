"""VY: layer-collision check for VH specs (read-only). For each spec: the VH_EXTRA layers in mount order, every file
written by more than one layer with DIFFERENT bytes (from the layers' own manifests' sha256), and which layer wins
(the later one). 'built-on' = the later layer's generator documents it was built on the earlier one (VY_* layers that
say so in their manifest/generator), so the overlap is intended; everything else is a silent drop to review.
Usage: VY_layer_collide.py SPEC.json [SPEC.json ...]   (exit 1 if any unreviewed collision)
"""
import json, sys
from pathlib import Path

P = Path('D:/Games/Paldea/pc-agent-20261114/private/')
# later layer -> earlier layers it was generated on top of (intended supersede)
BUILT_ON = {'vy58-mat-compose': {'vy17-opaque', 'vy31-glass', 'vy53-placeholder', 'vy55-tex-dedupe', 'vy50-shadow-proxy'},
            'vy56-ground-c8': {'vy54-ground-tile'}, 'vy59-grass-cells': {'vy5-overlay'},
            'vy53-placeholder': {'vy50-shadow-proxy', 'vy46-budget'}, 'vy55-tex-dedupe': {'vy53-placeholder', 'vy50-shadow-proxy'},
            'vy48-mesagoza-once': {'vy-overlay'}, 'vy46-budget': {'vy-overlay'}, 'vy54-ground-tile': {'vy46-budget'},
            'vy52-ground-shared': {'vy46-budget'}, 'vy25-scenery': {'vy5-overlay'}}


def shas(entry):
    path, _, var = entry.partition('|')
    p = Path(path) if Path(path).is_absolute() else P / path
    d = json.loads(p.read_text())
    if var:
        d = (d.get('variants') or d.get('presets') or {}).get(var, d.get(var, {}))
    f = d.get('files', d) if isinstance(d, dict) else {}
    out = {}
    for rel, v in f.items():
        if isinstance(v, dict) and isinstance(v.get('sha256'), str):
            out[rel] = v['sha256']
        elif isinstance(v, str) and len(v) == 64:
            out[rel] = v
    return out


def check(spec):
    s = json.loads(Path(spec).read_text())
    entries = [e for e in s['env'].get('VH_EXTRA', '').split(';') if e]
    names = [Path(e.partition('|')[0]).parent.name for e in entries]
    owner, bad, ok = {}, [], 0
    for name, e in zip(names, entries):
        try:
            files = shas(e)
        except Exception as err:                                        # noqa: BLE001
            print(f'  ? {name}: manifest unreadable ({type(err).__name__})'); continue
        for rel, h in files.items():
            if rel in owner and owner[rel][1] != h:
                prev = owner[rel][0]
                if prev in BUILT_ON.get(name, set()):
                    ok += 1
                else:
                    bad.append((prev, name, rel))
            owner[rel] = (name, h)
    pairs = {}
    for a, b, rel in bad:
        pairs.setdefault((a, b), []).append(rel)
    print(f'{Path(spec).name}: {len(entries)} layers, {len(owner)} files, intended supersedes {ok}, UNREVIEWED {len(bad)}')
    for (a, b), rels in sorted(pairs.items(), key=lambda x: -len(x[1])):
        print(f'  {b} overrides {a}: {len(rels)} files, e.g. {rels[0]}')
    return bool(bad)


if __name__ == '__main__':
    sys.exit(1 if any([check(a) for a in sys.argv[1:]]) else 0)
