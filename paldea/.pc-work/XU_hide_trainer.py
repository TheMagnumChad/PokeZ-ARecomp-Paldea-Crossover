"""XU: withhold placed trainers inside a heights layer, the way W6T withholds a trainer it cannot convert (no spawner
object, no transform row, no placement row): for each source layer (w6t-paldea-trainers, cgroup@e92751e52e) the
spawner ObjectTemplate is removed from its scene(s), its rows from placement_npc_spawner_transform and
placement_npc_spawner_data. Edits the layer's own copy if it has one, else starts from the store copy. Rewrites the
layer manifest. Generator side: XU_patches/W6T_withhold.patch (skip list in W6T convert()).
    XU_hide_trainer.py LAYER_DIR SPAWNER ...
"""
import hashlib, json, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import W4_scene_write as W  # noqa: E402
import W6C_scene as S  # noqa: E402
import XU_npc_heights as N1  # noqa: E402

LAYERS = ('w6t-paldea-trainers@d7f3290cfd', 'cgroup@e92751e52e')


def table_drop(raw, key, spawners):
    import W6C_build as WB
    from W9_flat import Schema
    from W9_flat_write import encode
    sch = Schema(WB._za(WB.L[key] + '.bfbs'))
    v = sch.decode(raw)
    gone = 0
    for g in v['values']:
        keep = []
        for r in g['root']:
            name = r.get('Name') if key == 'transform' else json.dumps(r)
            if (name in spawners) if key == 'transform' else any(f'"{s}"' in name for s in spawners):
                gone += 1
                continue
            keep.append(r)
        g['root'] = keep
    out = encode(sch, v)
    assert sch.decode(out) == v
    return out, gone


def scene_drop(raw, spawners):
    doc = W.parse(raw)
    gone = 0

    def walk(objs):
        nonlocal gone
        keep = []
        for o in objs:
            if o['type'] == 'trinity_ObjectTemplate' and S.name(o) in spawners:
                gone += 1
                continue
            o['children'] = walk(o.get('children', []))
            keep.append(o)
        return keep
    doc['objects'] = walk(doc['objects'])
    out = W.write(doc)
    assert W.parse(out) == doc
    return out, gone


if __name__ == '__main__':
    out, spawners = Path(sys.argv[1]), set(sys.argv[2:])
    import W6C_build as WB
    rels = {'transform': WB.L['transform'] + '.bin', 'placement': WB.L['placement'] + '.bin'}
    report = {}
    for lay in LAYERS:
        root = N1.STORE / lay / 'romfs'
        def src(rel):
            p = out / lay / 'romfs' / rel
            return (p if p.exists() else root / rel).read_bytes()
        for key, rel in rels.items():
            if (root / rel).exists():
                data, n = table_drop(src(rel), key, spawners)
                (out / lay / 'romfs' / rel).parent.mkdir(parents=True, exist_ok=True)
                (out / lay / 'romfs' / rel).write_bytes(data)
                report[f'{lay}:{key}'] = n
        for f in root.glob('world/ik_scene/**/*.trscn'):
            if not any(s.encode() in f.read_bytes() for s in spawners):
                continue
            rel = f.relative_to(root).as_posix()
            data, n = scene_drop(src(rel), spawners)
            if n:
                (out / lay / 'romfs' / rel).parent.mkdir(parents=True, exist_ok=True)
                (out / lay / 'romfs' / rel).write_bytes(data)
                report[f'{lay}:{rel.split("/")[-1]}'] = n
    man = out / f'{out.name}.json'
    files = {p.relative_to(out).as_posix(): {'bytes': p.stat().st_size, 'sha256': hashlib.sha256(p.read_bytes()).hexdigest()}
             for p in sorted(out.rglob('*')) if p.is_file() and '/romfs/' in p.as_posix() and p.name != man.name}
    d = json.loads(man.read_text())
    d['files'] = files
    d['withheld'] = sorted(spawners)
    man.write_text(json.dumps(d, indent=1))
    print(json.dumps(report))
