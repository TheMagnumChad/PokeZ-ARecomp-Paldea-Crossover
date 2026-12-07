"""XT round 3 (W11): xt-daynight-03, the SV-faithful Paldea light profile (supersedes xt-daynight-02).

Correction to round 2: Violet's own ambient for unbaked surfaces is ProbeMain.DiffuseProbeColor/Intensity = neutral
white, flat 0.5 (BC3 already uses exactly those Violet rows). The blue GILightCommon term only reaches surfaces through
baked lightmaps (GILightCommon.LightMapWeight 1.0 by day, 0 at night), so mapping it onto the probe (xt-daynight-02)
dimmed Violet's night ambient from 0.5 to 0.14. Here:
  sv        BC5_sky.project(violet, za)  [BC4: Violet probe rows, sun/moon intensity 6.5/4.0, Violet tonemap mode 2,
            gamma 0.97 and post curves; BC5: Violet sky on SkySimple] + Violet Fog group (XT_daynight2 rows).
  sv-night  sv + night readability floor (AUTHORED): DiffuseProbeIntensity 0.7 with a moonlight tint (0.80, 0.88, 1.0)
            from 20:00 to 04:00, ramping from Violet's 0.5 neutral over 18:30-20:00 and 04:00-05:30.
Usage: XT_daynight3.py build | --check
"""
import json
import sys
from pathlib import Path
from struct import pack_into, unpack_from

sys.path.insert(0, str(Path(__file__).resolve().parent))
import BC3_assets as B  # noqa: E402
import BC5_sky as S  # noqa: E402
import XT_daynight2 as X2  # noqa: E402
from XT_daynight import Buf, sha, PRIVATE  # noqa: E402

OUT = PRIVATE / 'xt-daynight-03'
NIGHT = (0.80, 0.88, 1.0)
FLOOR = ((0.0, NIGHT, 0.7), (4.0, NIGHT, 0.7), (5.5, (1., 1., 1.), 0.5), (18.5, (1., 1., 1.), 0.5),
         (20.0, NIGHT, 0.7), (24.0, NIGHT, 0.7))


def rows_for(violet, stock, night):
    rows = {k: v for k, v in X2.derived(violet, stock)[0].items() if k[0] == 'Fog'}
    if night:
        rows[('ProbeMain', 4, 'DiffuseProbeColor')] = (4, (1., 1., 1., 1.),
                                                       [[(h, c[i]) for h, c, _ in FLOOR] for i in range(3)] + [[]])
        rows[('ProbeMain', 3, 'DiffuseProbeIntensity')] = (1, (0.5,), [[(h, v) for h, _, v in FLOOR]])
    return rows


def profile(violet, stock, night):
    body = S.project(violet, stock)
    rows = rows_for(violet, stock, night)
    r = B._Reader(memoryview(body), B._Budget())
    root_vec = r.root.pointer(1, required=True)
    assert unpack_from('<I', body, root_vec)[0] == 4 and 'Fog' not in B._groups(r), 'BC5 root layout changed'
    before = B.summary(body)
    assert all(abs(c - 1) < 1e-4 for c in before['ProbeMain.DiffuseProbeColor']['base'][:3]) and \
        not before['ProbeMain.DiffuseProbeColor']['keys'], 'BC5 probe is no longer Violet neutral'
    vg = B._groups(B._Reader(memoryview(violet), B._Budget()))
    out = Buf(body)
    pack_into('<I', out.b, root_vec, 5)
    out.link(root_vec + 4 + 4 * 4, vg['Fog'].at)
    plan = {}
    for (g, slot, name), spec in rows.items():
        plan.setdefault((g, slot), {})[name] = spec
    for (g, slot), new in plan.items():
        reader = B._Reader(memoryview(bytes(out.b)), B._Budget())
        grp = B._groups(reader)[g]
        cur = B._rows(reader, grp, slot)
        targets = [row.at for n, row in cur.items() if n not in new] if g == 'ProbeMain' else []
        targets += [out.row(n, spec[1], spec[2], X2.LINEAR) for n, spec in new.items()]
        vec = grp.pointer(slot, required=True)
        assert len(targets) <= unpack_from('<I', out.b, vec)[0], f'{g}.{slot} vector would grow'
        pack_into('<I', out.b, vec, len(targets))
        for i, at in enumerate(targets):
            out.link(vec + 4 + 4 * i, at)
    result = bytes(out.b)
    got = B.summary(result)
    for (g, _, name), (_, _, chans) in rows.items():
        keys = [c for c in got[f'{g}.{name}']['keys'] if c]
        assert [[round(v, 4) for _, v in c] for c in keys] == [[round(v, 4) for _, v in c] for c in chans if c], name
    for k in before:
        if not (night and k.startswith('ProbeMain.Diffuse')):
            assert got[k] == before[k], f'{k} changed'
    return result


def build(write=True):
    violet, stock = X2.masters()
    import VY_env
    reg = S.registry_with_light((Path(VY_env.STORE_REG) / VY_env.REG).read_bytes(), 'p1_wrlv')
    variants = {}
    for name, night in (('sv', False), ('sv-night', True)):
        prof = profile(violet, stock, night)
        if not write:
            print(name, len(prof))
            continue
        variants[name] = {}
        for rel, raw in {S.LIGHT_PATH: prof, VY_env.REG: reg}.items():
            p = OUT / name / 'romfs' / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(raw)
            variants[name][rel] = {'sha256': sha(raw), 'bytes': len(raw)}
    if write:
        (OUT / 'xt-daynight-03.json').write_text(json.dumps({'variants': variants, 'night_floor': FLOOR,
            'note': 'XT3: sv = Violet probe/sun/tonemap/sky/fog as shipped; sv-night adds an authored night ambient '
                    'floor. Supersedes xt-daynight-01/02 and vy13 env (same registry member): never stack.'}, indent=1))
        print({n: {k: v['bytes'] for k, v in r.items()} for n, r in variants.items()})


if __name__ == '__main__':
    if sys.argv[1:] == ['--check']:
        build(write=False)
        print('XT3 check passed')
    elif sys.argv[1:] == ['build']:
        assert not OUT.exists(), f'{OUT} exists'
        build()
    else:
        raise SystemExit(__doc__)
