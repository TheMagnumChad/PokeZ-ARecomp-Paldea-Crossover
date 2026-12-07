"""XN round 22: first-hour cast close-ups on the house route (NS_house Mom spot, seed of qj-ek5-iono) with
xn-chars-all-03. Same mechanism as XN_house.py (imported, not edited): pack set chars3g-xna3-01 = rel-03 packs + the
all-03 files of each, one NS stage per variant, specs in D:/Games/Paldea/temp/xn/house. Clavell/Penny/Arven/Iono need
none: their all-03 files are byte-identical to xn-chars-07 (queued xn-ek5-xn7* specs already show all-03).
    XN_house_a3.py packs | stage <variant> | specs | run <plan.json>"""
import json, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import XN_house as H  # noqa: E402

SET = 'chars3g-xna3-01'
KEYS = {'mom': 'tr0880_mother-tr0880_00', 'yng': 'tr0360_tanpan-tr0360_00', 'vilm': 'tr1500_villagerm-tr1500_00',
        'vilf': 'tr1510_villagerf-tr1510_00', 'vilpc': 'tr1370_villagepc-tr1370_00', 'vilfs': 'tr1380_villagefs-tr1380_00',
        'psm': 'tr0660_sinfantm-tr0660_00_03', 'skf': 'tr0670_schildf-tr0670_00_00', 'stm': 'tr0630_syouthm-tr0630_00_01',
        'stf': 'tr0680_syouthf-tr0680_00_00'}


def tid(key):
    man = json.loads((H.W24 / 'chars3g-rel-03' / key / 'pack-manifest.json').read_text(encoding='utf-8'))
    return int(man['template']['path'].split('/')[-2][2:6])


TK = {n: (k, tid(k)) for n, k in KEYS.items()}
H.SETS[SET] = ('xn-chars-all-03', TK)
H.ROWS.update({f'a3{n}': (SET, k, t, H.VERSION) for n, (k, t) in TK.items()})


def specs():
    base = json.loads(H.BASE_SPEC.read_text(encoding='utf-8'))
    plan0 = json.loads(Path(base['command'][-1]).read_text(encoding='utf-8'))
    out = []
    for n, (k, _) in TK.items():
        v, label = f'a3{n}', f'xn-ek5-a3{n}'
        for d in ('runs', 'unified-za-qa'):
            assert not (H.PRIV / d / label).exists(), label
        pp, sp = H.OUT / f'{label}.json', H.OUT / f'{label}-spec.json'
        assert not sp.exists(), sp
        pp.write_text(json.dumps(dict(plan0, label=label, capture_frames=H.CAPS), indent=1), encoding='utf-8')
        sp.write_text(json.dumps(dict(base, label=label,
                                      command=[base['command'][0], '-B', (HERE / 'XN_house_a3.py').as_posix(), 'run', pp.as_posix()],
                                      env=dict(base['env'], NS_VARIANT=v),
                                      purpose=f'XN first-hour close-up {v}: {k} WITH xn-chars-all-03 on the Mom spot (NS_house '
                                              f'route, stage ns-ek5-house-{v}-01). Captures f8400/8900 + f9250-9330 every 10 '
                                              f'(~2 m, facing). Check: brows/lashes, iris colour, eye glint, eyes forward, '
                                              f'neutral shadows, no green palm.'), indent=1), encoding='utf-8')
        out.append(sp.as_posix())
    print('\n'.join(out))


if __name__ == '__main__':
    a = sys.argv[1:]
    if a == ['packs']:
        H.packs(SET)
    elif a == ['specs']:
        specs()
    else:
        raise SystemExit(H.main(a))
