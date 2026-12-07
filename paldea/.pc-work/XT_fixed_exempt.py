"""XT round 32: fixed-encounter exemption as a wrapper revision (the queued 04g job's code is not touched).
XT_wild_towns' town rule parks every wild point inside a town footprint 1000 m below; on xt-wild-paldea-02 that hit
three SV fixed encounters merged by HX (spn_bj_*: Drizzile 817 L25, Zoroark 571 L46, Ditto 132 L15).
  apply SRC DST   new layer DST = SRC with every spn_bj_ transform whose position differs from BJ's merge row
                  (fixed-gifts-01/compass-merge-rows.json) set back to SV's position, in the transform table and in
                  any spawner scene holding the name (none for HX's bj rows: created via createScenePath); other files hard-linked
  job [SRC DST]   slot job: apply (default xt-wild-paldea-04 -> -05), then XT_version_check DST and
                  XT_fixed_check DST --gate; exit 1 if either fails (DST stays on disk, not to be mounted)
  slotspec        writes D:/Games/Paldea/temp/xt/slot/XT_wild-05-spec.json
"""
import json, math, os, struct, subprocess, sys
from hashlib import sha256
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
PRIV = Path('D:/Games/Paldea/pc-agent-20261114/private')
BJ = PRIV / 'w13/fixed-gifts-01/compass-merge-rows.json'
PY = sys.executable


def apply(src, dst):
    import W5R_build as w5r
    from W9_flat_write import encode
    out = PRIV / dst
    assert not out.exists(), out
    want = {t['Name']: t['Position'] for t in json.loads(BJ.read_text(encoding='utf-8'))['transform']}
    man = json.loads((PRIV / src / f'{src}.json').read_text())
    tpath, = [p for p in man['files'] if p.endswith('/pokemon_spawner_transform_array.bin')]
    sch, _, _ = w5r.table('transform')
    tree = sch.decode((PRIV / src / 'romfs' / tpath).read_bytes(), enum_names=False)
    swaps = {}
    for g in tree['values']:
        for r in g['root']:
            w = want.get(r['Name'])
            if w and math.dist([r['Position'][a] for a in 'XYZ'], [w[a] for a in 'XYZ']) > 0.01:
                old = struct.pack('<3f', *(r['Position'][a] for a in 'XYZ'))
                new = struct.pack('<3f', *(w[a] for a in 'XYZ'))
                r['Position'] = dict(zip('XYZ', struct.unpack('<3f', new)))
                swaps[r['Name'].encode()] = (old, new)
    bodies = {tpath: encode(sch, tree)}
    assert sch.decode(bodies[tpath], enum_names=False) == tree
    found = set()
    for rel in man['files']:
        if not rel.endswith('.trscn') or ('_ps_z' not in rel and '_pokemon_spawner_z' not in rel):
            continue
        b = (PRIV / src / 'romfs' / rel).read_bytes()
        nb = b
        for name, (old, new) in swaps.items():
            if name in nb:
                assert nb.count(old) == 1, (rel, name)
                nb = nb.replace(old, new)
                found.add(name)
        if nb != b:
            bodies[rel] = nb
    # HX's spn_bj_ rows have no scene object (the spawner creates them from createScenePath), so usually none found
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
    names = sorted(n.decode() for n in swaps)
    (out / f'{dst}.json').write_text(json.dumps({**{k: v for k, v in man.items() if k != 'files'}, 'src': 'XT_fixed_exempt.py',
        'from_layer': src, 'restored': names, 'note': f'{src} with {len(names)} SV fixed encounters back at SV positions',
        'files': rows}, indent=0))
    print(dst, 'restored', len(names), names, '; scene files', len(bodies) - 1)


def job(src='xt-wild-paldea-04', dst='xt-wild-paldea-05'):
    apply(src, dst)
    a = subprocess.run([PY, '-B', 'XT_version_check.py', dst], cwd=HERE).returncode
    b = subprocess.run([PY, '-B', 'XT_fixed_check.py', dst, f'D:/Games/Paldea/temp/xt/fixed-check-{dst}.json', '--gate'],
                       cwd=HERE).returncode
    print('version check', 'PASS' if not a else 'FAIL', '; fixed check', 'PASS' if not b else 'FAIL')
    sys.exit(1 if a or b else 0)


def slotspec():
    p = Path('D:/Games/Paldea/temp/xt/slot/XT_wild-05-spec.json')
    assert not p.exists(), p
    p.write_text(json.dumps({'label': 'xt-wild-paldea-05',
        'purpose': 'XT round 32 (static, no game launch; run AFTER xt-wild-paldea-04g): fixed-encounter exemption as a new '
                   'revision: private/xt-wild-paldea-04 -> private/xt-wild-paldea-05 with every HX-merged SV fixed encounter '
                   '(spn_bj_*) the town rule parked 1000 m below set back to SV position (expected 3: Drizzile L25, Zoroark '
                   'L46, Ditto L15). Gates: XT_version_check (14 Paldea exclusive lines > 0) and XT_fixed_check --gate (all 393 '
                   'merged fixed rows present with SV species/form/level/position). Exit 1 if either fails. New folder only.',
        'cwd': str(HERE.as_posix()), 'timeout_seconds': 1800,
        'command': [PY.replace('\\', '/'), '-B', 'XT_fixed_exempt.py', 'job'], 'env': {'PYTHONIOENCODING': 'utf-8'}}, indent=1))
    print(p)


if __name__ == '__main__':
    a = sys.argv[1:]
    {'apply': lambda: apply(a[1], a[2]), 'job': lambda: job(*a[1:3]), 'slotspec': slotspec}[a[0]]()
