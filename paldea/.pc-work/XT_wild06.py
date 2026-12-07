"""XT round 33: xt-wild-paldea-06 = the next wild revision with the round-33 rulings (queued -04g / -05 code untouched).
  1. PW projection with the ALL-VERSIONS fixed encounters: HX merge of AO's ao-spawn-96 (built by -04g, reused) with
     private/w13/fixed-gifts-02-allver/compass-world (VT7 job) -> private/w5/wrlv-06-violet-compass-pw;
     XT_wild_paldea2 groups -> private/xt-wild-paldea-06.
  2. Fixed-encounter exemption (XT_fixed_exempt.apply, BJ = fixed-gifts-02-allver merge rows) -> xt-wild-paldea-06x.
  3. Species hold (lead ruling 2026-12-04, temp/vt/xt-request-hold-ditto.md): HOLD_SPECIES (default '132' = Ditto,
     '' = off) -> drop encount rows of those species, their entries in every spawner, and spawners left empty (with
     their transforms and spawner-scene objects, W4_scene_write round-trip checked) -> xt-wild-paldea-06d (mount this).
  4. Gates: XT_version_check 06d (14 lines > 0); held species have 0 points; every BJ merge row of a non-held species
     present at SV species/form/level/position.
  hold SRC DST     step 3 alone (post-step for any built layer, e.g. xt-wild-paldea-05 -> -05d)
  job | slotspec   slot job / D:/Games/Paldea/temp/xt/slot/XT_wild-06-spec.json (run after vt7-bj-allver-01 and -04g)
"""
import json, os, subprocess, sys, types
from hashlib import sha256
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
PRIV = Path('D:/Games/Paldea/pc-agent-20261114/private')
BJ2 = PRIV / 'w13/fixed-gifts-02-allver'
HOLD = {int(x) for x in os.environ.get('HOLD_SPECIES', '132').split(',') if x.strip()}
PY = sys.executable


def project():
    import XT_ao_rules as R
    import AO_build_spawns as AO
    assert (BJ2 / 'compass-world').exists(), 'run vt7-bj-allver-01 first'
    assert (PRIV / 'w5/ao-spawn-96-violet-compass').exists(), 'run xt-wild-paldea-04g first (AO stage reused)'
    R.apply_rules(AO)
    src = (HERE / 'PW_compass_forms.py').read_text(encoding='utf-8')
    for a, b in (("'ao-spawn-95' if preview else 'ao-spawn-94'", "'ao-spawn-97' if preview else 'ao-spawn-96'"),
                 ("'wrlv-03-violet-compass-pw-preview' if preview else 'wrlv-03-violet-compass-pw'",
                  "'wrlv-06-violet-compass-pw-preview' if preview else 'wrlv-06-violet-compass-pw'"),
                 ("PRIVATE / 'w13/fixed-gifts-01/compass-world'", "PRIVATE / 'w13/fixed-gifts-02-allver/compass-world'")):
        assert src.count(a) == 1, a
        src = src.replace(a, b)
    pw = types.ModuleType('XT_PW_r33'); pw.__file__ = str(HERE / 'PW_compass_forms.py')
    exec(compile(src.replace("if __name__ == '__main__':", 'if False:'), 'XT_PW_r33', 'exec'), pw.__dict__)
    from sv_source import fixture_or_selected
    source = fixture_or_selected()
    census = pw.plan(source)
    pw.verify_behavior(census)
    pw.project(source, census, preview=False)
    s2 = (HERE / 'XT_wild_paldea2.py').read_text(encoding='utf-8')
    for a, b in (("MERGED = PRIV / 'w5/wrlv-03-violet-compass-pw'", "MERGED = PRIV / 'w5/wrlv-06-violet-compass-pw'"),
                 ("OUT = PRIV / 'xt-wild-paldea-02'", "OUT = PRIV / 'xt-wild-paldea-06'"),
                 ("(OUT / 'xt-wild-paldea-02.json')", "(OUT / 'xt-wild-paldea-06.json')"),
                 ("print(OUT / 'xt-wild-paldea-02.json')", "print(OUT / 'xt-wild-paldea-06.json')")):
        assert s2.count(a) == 1, a
        s2 = s2.replace(a, b)
    m = types.ModuleType('XT_wild_paldea6'); m.__file__ = str(HERE / 'XT_wild_paldea2.py')
    exec(compile(s2.replace("if __name__ == '__main__':", 'if False:'), 'XT_wild_paldea6', 'exec'), m.__dict__)
    m.build()


def hold(src, dst, species=None):
    import W5R_build as w5r
    from W9_flat_write import encode
    species = HOLD if species is None else species
    out = PRIV / dst
    assert not out.exists(), out
    man = json.loads((PRIV / src / f'{src}.json').read_text())
    remap = json.loads((PRIV / 'w12/species-remap-01.json').read_text())['map']
    slots = {int(remap.get(str(s), s)) for s in species}
    paths, trees, schs = {}, {}, {}
    for k, n in (('spawner', 'pokemon_spawner_data_array.bin'), ('transform', 'pokemon_spawner_transform_array.bin'),
                 ('encount', 'encount_data_array.bin')):
        paths[k], = [p for p in man['files'] if p.endswith('/' + n)]
        schs[k], _, _ = w5r.table(k)
        trees[k] = schs[k].decode((PRIV / src / 'romfs' / paths[k]).read_bytes(), enum_names=False)
    held = {e['id'] for g in trees['encount']['values'] for e in g['root'] if e['devNo'] in slots}
    gone_objs, n_entries, n_spawners = set(), 0, 0
    for g in trees['spawner']['values']:
        keep = []
        for s in g['root']:
            ents = s.get('encountDataInfoList') or []
            left = [e for e in ents if e.get('encountDataId') not in held]
            n_entries += len(ents) - len(left)
            if ents and not left:
                gone_objs |= {o['objectName'] for o in s.get('appearanceSpawnerObjectInfoList') or []}
                n_spawners += 1
                continue
            s['encountDataInfoList'] = left
            keep.append(s)
        g['root'] = keep
    for g in trees['encount']['values']:
        g['root'] = [e for e in g['root'] if e['id'] not in held]
    for g in trees['transform']['values']:
        g['root'] = [t for t in g['root'] if t['Name'] not in gone_objs]
    bodies = {}
    for k in trees:
        bodies[paths[k]] = encode(schs[k], trees[k])
        assert schs[k].decode(bodies[paths[k]], enum_names=False) == trees[k], k
    import W4_scene_write as W
    n_scene = 0
    for rel in man['files']:                       # drop the emptied spawners' objects from their spawner scenes
        if not rel.endswith('.trscn'):
            continue
        b = (PRIV / src / 'romfs' / rel).read_bytes()
        names = [o for o in gone_objs if o.encode() in b]
        if not names:
            continue
        s = W.parse(b)
        assert W.write(s) == b, (rel, 'scene does not round-trip')
        before = len(s['objects'])
        s['objects'] = [o for o in s['objects'] if not any(n.encode() in repr(o).encode() for n in names)]
        assert before - len(s['objects']) == len(names), (rel, names)
        nb = W.write(s)
        assert W.parse(nb) == s and not any(n.encode() in nb for n in names), rel
        bodies[rel] = nb
        n_scene += len(names)
    rows = {}
    for rel, row in man['files'].items():
        t = out / 'romfs' / rel
        t.parent.mkdir(parents=True, exist_ok=True)
        if rel in bodies:
            t.write_bytes(bodies[rel])
            rows[rel] = {'sha256': sha256(bodies[rel]).hexdigest(), 'bytes': len(bodies[rel])}
        else:
            os.link(PRIV / src / 'romfs' / rel, t)
            rows[rel] = row
    note = {'species': sorted(species), 'encount_rows': sorted(held), 'spawner_entries': n_entries,
            'spawners_dropped': n_spawners, 'objects_dropped': sorted(gone_objs), 'scene_objects_dropped': n_scene}
    (out / f'{dst}.json').write_text(json.dumps({**{k: v for k, v in man.items() if k != 'files'}, 'src': 'XT_wild06.py hold',
        'from_layer': src, 'hold': note, 'note': f'{src} with species {sorted(species)} held back (no Transform yet)',
        'files': rows}, indent=0))
    print(dst, json.dumps(note))
    return note


def gates(layer, bj):
    import XT_version_check as V
    import XT_fixed_check as F
    bad = []
    res = V.count(layer)
    bad += [f'version:{k}' for k, v in res.items() if not v]
    t = F.tables(layer)
    remap = json.loads((PRIV / 'w12/species-remap-01.json').read_text())['map']
    slots = {int(remap.get(str(s), s)) for s in HOLD}
    if any(e['devNo'] in slots for e in t['encount']):
        bad.append('held species still has encount rows')
    F.BJ = bj
    rep = F.main(layer, f'D:/Games/Paldea/temp/xt/fixed-check-{layer}.json')
    bad += [f"fixed:{b['id']}" for b in rep['bad'] if b['dev'] not in slots]
    print(json.dumps({'layer': layer, 'version': res, 'held': sorted(HOLD), 'fail': bad[:20]}))
    return not bad


def job():
    import XT_fixed_exempt as X
    project()
    X.BJ = BJ2 / 'compass-merge-rows.json'
    X.apply('xt-wild-paldea-06', 'xt-wild-paldea-06x')
    hold('xt-wild-paldea-06x', 'xt-wild-paldea-06d')
    sys.exit(0 if gates('xt-wild-paldea-06d', BJ2) else 1)


def slotspec():
    p = Path('D:/Games/Paldea/temp/xt/slot/XT_wild-06-spec.json')
    assert not p.exists(), p
    p.write_text(json.dumps({'label': 'xt-wild-paldea-06',
        'purpose': 'XT round 33 (static, no game launch; run AFTER vt7-bj-allver-01 AND xt-wild-paldea-04g, whose AO stage '
                   'ao-spawn-96 it reuses): HX merge with the all-versions fixed encounters (w13/fixed-gifts-02-allver) -> '
                   'w5/wrlv-06-violet-compass-pw -> xt-wild-paldea-06 (groups), fixed-encounter town exemption -> -06x, '
                   'Ditto hold (HOLD_SPECIES=132, lead ruling 2026-12-04) -> xt-wild-paldea-06d = the layer to mount. Gates: '
                   '14 exclusive lines > 0, Ditto 0 rows, every non-held fixed row at SV species/level/position; exit 1 '
                   'otherwise. Supersedes xt-wild-paldea-05 (which restores the fixed Ditto the ruling holds back). New folders only.',
        'cwd': HERE.as_posix(), 'timeout_seconds': 7200,
        'command': [PY.replace('\\', '/'), '-B', 'XT_wild06.py', 'job'],
        'env': {'PYTHONIOENCODING': 'utf-8', 'HOLD_SPECIES': '132'}}, indent=1))
    print(p)


if __name__ == '__main__':
    a = sys.argv[1:]
    {'hold': lambda: hold(a[1], a[2]), 'job': job, 'slotspec': slotspec,
     'gates': lambda: sys.exit(0 if gates(a[1], Path(a[2]) if len(a) > 2 else PRIV / 'w13/fixed-gifts-01') else 1)}[a[0]]()
