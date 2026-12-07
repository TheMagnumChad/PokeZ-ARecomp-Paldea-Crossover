"""XN round 24: house-route close-ups (NS_house Mom spot, as XN_house_a3) for Mom on SV colour choices c1/c2/c3
(xn-mom-tone-c<k>) and Clavell with xn-metal-01. Packs start from chars3g-xna3full-01 (rel-03 + all-03) and take
the variant layer's files for that pack on top (later wins, as mounting the layer after all-03 would).
    XN_house_r24.py packs | stage <variant> | specs | run <plan.json>"""
import hashlib, json, os, shutil, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import XN_house as H  # noqa: E402
import XN_house_a3 as A3  # noqa: E402

FULL = H.W24 / 'chars3g-xna3full-01'
MOM, CLAV = ('tr0880_mother-tr0880_00', 4113), ('tr0080_principal-tr0080_00', 4009)
VARS = {**{f'r24momc{k}': (f'chars3g-xnmomc{k}-01', f'xn-mom-tone-c{k}', MOM) for k in (1, 2, 3)},
        'r24clavmet': ('chars3g-xnmet-01', 'xn-metal-01', CLAV)}
H.ROWS.update({v: (s, key, tid, H.VERSION) for v, (s, _, (key, tid)) in VARS.items()})


def packs():
    for v, (set_name, layer, (key, _)) in VARS.items():
        src, dst = FULL / key, H.W24 / set_name / key
        assert not dst.exists(), dst
        man = json.loads((src / 'pack-manifest.json').read_text(encoding='utf-8'))
        for rel in man['files']:
            t = dst / 'romfs' / rel
            t.parent.mkdir(parents=True, exist_ok=True)
            os.link(src / 'romfs' / rel, t)
        doc = json.loads((H.PRIV / layer / f'{layer}.json').read_text(encoding='utf-8'))['files']
        n = 0
        for rel, r in doc.items():
            if r.get('pack') != key:
                continue
            t = dst / 'romfs' / rel
            t.unlink(missing_ok=True)
            t.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(H.PRIV / layer / 'romfs' / rel, t)
            assert hashlib.sha256(t.read_bytes()).hexdigest() == r['sha256']
            man['files'][rel] = dict(man['files'].get(rel, {}), sha256=r['sha256'], size=r['bytes'])
            n += 1
        assert n, (v, layer)
        man['xn_layer'] = {'layer': ['xn-chars-all-03', layer], 'source_set': 'chars3g-xna3full-01'}
        (dst / 'pack-manifest.json').write_text(json.dumps(man, indent=1), encoding='utf-8')
        print(v, set_name, key, 'layer files', n)


def specs():
    base = json.loads(H.BASE_SPEC.read_text(encoding='utf-8'))
    plan0 = json.loads(Path(base['command'][-1]).read_text(encoding='utf-8'))
    out = []
    what = {'r24momc1': 'Mom on SV colour choice 1 (skin L 55)', 'r24momc2': 'Mom on SV colour choice 2 (skin L 67)',
            'r24momc3': 'Mom on SV colour choice 3 (skin L 70, light hair)',
            'r24clavmet': 'Clavell with xn-metal-01 (glasses frames + metal sheen)'}
    for v in VARS:
        label = f'xn-ek5-{v}'
        for d in ('runs', 'unified-za-qa'):
            assert not (H.PRIV / d / label).exists(), label
        pp, sp = H.OUT / f'{label}.json', H.OUT / f'{label}-spec.json'
        assert not sp.exists(), sp
        pp.write_text(json.dumps(dict(plan0, label=label, capture_frames=H.CAPS), indent=1), encoding='utf-8')
        sp.write_text(json.dumps(dict(base, label=label,
                                      command=[base['command'][0], '-B', (HERE / 'XN_house_r24.py').as_posix(), 'run', pp.as_posix()],
                                      env=dict(base['env'], NS_VARIANT=v),
                                      purpose=f'XN close-up {v}: {what[v]} on all-03, Mom spot (NS_house route, stage '
                                              f'ns-ek5-house-{v}-01). Captures f8400/8900 + f9250-9330 every 10.'),
                             indent=1), encoding='utf-8')
        out.append(sp.as_posix())
    print('\n'.join(out))


if __name__ == '__main__':
    a = sys.argv[1:]
    if a == ['packs']:
        packs()
    elif a == ['specs']:
        specs()
    else:
        raise SystemExit(H.main(a))
