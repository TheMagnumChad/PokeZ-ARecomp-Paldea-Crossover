"""XN: house-route (NS_house) close-ups of other converted characters with an XN layer, without editing NS_house.py.
NS_house picks the staged character by NS_VARIANT from its NT_PACKS table (pack set, key, template id, version) and
verifies every pack file against that pack's manifest. This file
  packs   builds pack set private/w24/<SET> for KEYS: rel-03 pack hard-linked + the layer's files for that pack, with
          a rewritten pack-manifest.json (rel-03 is not touched)
  stage V builds NS stage private/ns-ek5-house-<V>-01 by running NS_house's own source with XN rows added to NT_PACKS
  specs   writes plans + specs (D:/Games/Paldea/temp/xn/house) cloned from qj-ek5-iono: f8400/f8900 + f9250-f9330 / 10
  run P   the spec command: NS_house main(P) with the same injected rows (lead only: launches the game)
Variants: xn<name> = with the layer, xc<name> = control (rel-03, no layer).
    XN_house.py packs [set] | stage <variant> | specs [variant ...] | run <plan.json>"""
import hashlib, json, os, shutil, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
NS = HERE / 'NS_house.py'
PRIV = Path('D:/Games/Paldea/pc-agent-20261114/private')
W24 = PRIV / 'w24'
LAYER = 'xn-chars-02'
SET = 'chars3g-xn2-01'
KEYS = {'clavell': ('tr0080_principal-tr0080_00', 4009), 'penny': ('tr0050_junior-tr0050_00', 4006),
        'arven': ('tr0070_senior-tr0070_00', 4008)}
VERSION = 'w24-convert3-04'
ROWS = {**{f'xn{n}': (SET, k, t, VERSION) for n, (k, t) in KEYS.items()},
        **{f'xc{n}': ('chars3g-rel-03', k, t, VERSION) for n, (k, t) in KEYS.items()}}
# round 13: Iono on xn-chars-04 (emission, hair cut-outs, metal, detail normals) + control
SETS = {SET: (LAYER, KEYS), 'chars3g-xn4-01': ('xn-chars-04', {'iono': ('tr0240_electricity-tr0240_00', 4027)})}
ROWS.update({'xn4iono': ('chars3g-xn4-01', 'tr0240_electricity-tr0240_00', 4027, VERSION),
             'xc4iono': ('chars3g-rel-03', 'tr0240_electricity-tr0240_00', 4027, VERSION)})
# round 17: all four on xn-chars-07 (tone rule off; hair shadow, mouth, glint, cloth shade, lenses, metal, emission...)
KEYS7 = dict(KEYS, iono=('tr0240_electricity-tr0240_00', 4027))
SETS['chars3g-xn7-01'] = ('xn-chars-07', KEYS7)
ROWS.update({f'xn7{n}': ('chars3g-xn7-01', k, t, VERSION) for n, (k, t) in KEYS7.items()})
OUT = Path('D:/Games/Paldea/temp/xn/house')
BASE_SPEC = Path('D:/Games/Paldea/temp/qj/qj-ek5-iono-spec.json')
CAPS = [8400, 8900] + list(range(9250, 9331, 10))


def ns_namespace():
    """NS_house's module namespace with the XN rows in NT_PACKS (source unchanged on disk)."""
    src = NS.read_text(encoding='utf-8')
    anchor = 'TD_NAMED = ('
    assert src.count(anchor) == 1, 'NS_house changed: re-check the injection anchor'
    src = src.replace(anchor, 'NT_PACKS.update(XN_ROWS)\n' + anchor, 1)
    g = {'__name__': 'NS_house_xn', '__file__': str(NS), 'XN_ROWS': ROWS}
    sys.path.insert(0, str(HERE))
    exec(compile(src, str(NS), 'exec'), g)
    return g


def packs(set_name=SET):
    layer, keys = SETS[set_name]
    doc = json.loads((PRIV / layer / f'{layer}.json').read_text(encoding='utf-8'))
    for name, (key, _) in keys.items():
        src, dst = W24 / 'chars3g-rel-03' / key, W24 / set_name / key
        assert not dst.exists(), dst
        man = json.loads((src / 'pack-manifest.json').read_text(encoding='utf-8'))
        for rel in man['files']:
            t = dst / 'romfs' / rel
            t.parent.mkdir(parents=True, exist_ok=True)
            os.link(src / 'romfs' / rel, t)
        n = 0
        for member, r in doc['files'].items():
            if r['pack'] != key:
                continue
            t = dst / 'romfs' / member
            t.unlink(missing_ok=True)
            t.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(PRIV / layer / 'romfs' / member, t)
            raw = t.read_bytes()
            assert hashlib.sha256(raw).hexdigest() == r['sha256']
            man['files'][member] = dict(man['files'].get(member, {}), sha256=r['sha256'], size=len(raw))
            n += 1
        man['xn_layer'] = {'layer': layer, 'files': n, 'source_set': 'chars3g-rel-03'}
        (dst / 'pack-manifest.json').write_text(json.dumps(man, indent=1), encoding='utf-8')
        print(name, key, 'layer files', n)


def specs(only=None):
    OUT.mkdir(parents=True, exist_ok=True)
    base = json.loads(BASE_SPEC.read_text(encoding='utf-8'))
    plan0 = json.loads(Path(base['command'][-1]).read_text(encoding='utf-8'))
    out = []
    for variant in (only or ROWS):
        label = f'xn-ek5-{variant}'
        for d in ('runs', 'unified-za-qa'):
            assert not (PRIV / d / label).exists(), label
        plan = dict(plan0, label=label, capture_frames=CAPS)
        pp, sp = OUT / f'{label}.json', OUT / f'{label}-spec.json'
        pp.write_text(json.dumps(plan, indent=1), encoding='utf-8')
        what = (f'WITH {SETS[ROWS[variant][0]][0]}' if variant.startswith('xn') else 'CONTROL (rel-03, no XN layer)')
        spec = dict(base, label=label,
                    command=[base['command'][0], '-B', str(HERE / 'XN_house.py').replace('\\', '/'), 'run', pp.as_posix()],
                    env=dict(base['env'], NS_VARIANT=variant),
                    purpose=f'XN house close-up {variant}: {ROWS[variant][1]} {what} on the Mom spot (NS_house route, '
                            f'stage ns-ek5-house-{variant}-01). Captures f8400/8900 + f9250-9330 every 10 (~2 m, facing).')
        sp.write_text(json.dumps(spec, indent=1), encoding='utf-8')
        out.append(sp.as_posix())
    print('\n'.join(out))


def main(a):
    if a[:1] == ['packs']:
        return packs(*a[1:2])
    if a[:1] == ['specs']:
        return specs(a[1:] or None)
    if a[:1] == ['stage'] and len(a) == 2:
        assert a[1] in ROWS, a[1]
        os.environ['NS_VARIANT'] = a[1]
        return ns_namespace()['main'](['--stage'])
    if a[:1] == ['run'] and len(a) >= 2:
        assert os.environ.get('NS_VARIANT') in ROWS, os.environ.get('NS_VARIANT')
        return ns_namespace()['main'](a[1:])
    print(__doc__)
    return 2


if __name__ == '__main__':
    raise SystemExit(main(sys.argv[1:]))
