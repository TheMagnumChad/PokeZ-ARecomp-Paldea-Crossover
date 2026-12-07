"""XT round 2 (W11): xt-daynight-02, a Paldea light profile taken from the player's Violet master, not authored.

Profile = BC5_sky.project(violet, za)    BC4 ground rows (Violet curves) + Violet sky on Z-A's SkySimple dome
        + Violet's Fog group (root entry 4) filtered to FogIntensity, DistanceFogColorNear/Far, HorizonFogColor
        + ProbeMain.DiffuseProbeColor/Intensity rebuilt from Violet GILightCommon.Color x Intensity.
Why GI -> probe: Violet's DiffuseProbeColor is flat white; unbaked SV ground takes its hour-varying ambient from
GILightCommon (keys 0/5/7/12/18/18.5/19). Imported terrain has no lightmap, so Z-A's only ambient input for it is
the diffuse probe. Hue = Violet GI colour normalised to max 1. Level = Violet GI colour max x Intensity, scaled so
12:00 = 0.5 (BC3's calibrated noon). FogIntensity is scaled the same way onto Z-A's own 12:00 value; fog colours are
Violet's as-is. Every curve is resampled with BC5's Track (Violet's own interpolation) at hourly + Violet key times
and written as linear keys. Selector stays env_bc_wrld5 (the BC5 release name), bound to p1_wrlv: this layer is the
BC5 sky binding for VH runs.
Usage: XT_daynight2.py build | table | --check      outputs: private/xt-daynight-02, D:/Games/Paldea/temp/xt/
"""
import json
import sys
from pathlib import Path
from struct import pack_into, unpack_from

WORK = Path(__file__).resolve().parent
sys.path.insert(0, str(WORK))

import BC3_assets as B  # noqa: E402
import BC5_sky as S  # noqa: E402
from XT_daynight import Buf, sha, PRIVATE  # noqa: E402

OUT = PRIVATE / 'xt-daynight-02'
TEMP = Path('D:/Games/Paldea/temp/xt')
HOURS8 = (0, 3, 6, 9, 12, 15, 18, 21)
FOG_ROWS = {3: ('FogIntensity',), 4: ('DistanceFogColorNear', 'DistanceFogColorFar', 'HorizonFogColor')}
LINEAR = 1        # point f4: BC5.Track treats 4 as hermite, anything else as linear (donor dir_0 points use 1)


def masters():
    from W9_archive import Game
    with Game('violet') as v, Game('za') as z:
        return v.read_required(B.MASTER), z.read_required(B.ZA_MASTER)


def sampled(body, group, name, width):
    return S.tracks(body, S.groups(body)[group], name, width)


def key_hours(*track_sets):
    hrs = set(range(25)) | {t for ts in track_sets for tr in ts for t in tr.times}
    hrs = sorted(h for h in hrs if 0 <= h <= 24)
    assert len(hrs) <= 64, 'profile reader accepts 64 keys'
    return hrs


def derived(violet, stock, gi_hue=False):
    """{name: (width, base, [channel keys])} for the rows this layer writes, plus the samplers for the table."""
    gi_c, gi_i = sampled(violet, 'GILightCommon', 'Color', 4), sampled(violet, 'GILightCommon', 'Intensity', 1)[0]
    hrs = key_hours(gi_c, [gi_i])
    level = lambda h: max(gi_c[i](h) for i in range(3)) * gi_i(h)          # noqa: E731
    noon = level(12)
    assert noon > 0
    rgb = lambda h: tuple(gi_c[i](h) / max(max(gi_c[j](h) for j in range(3)), 1e-6) for i in range(3))  # noqa
    if not gi_hue:      # Violet's GI is blue at every hour; on Z-A's probe that is BC3's navy-sand bug -> neutral hue
        rgb = lambda h: (1., 1., 1.)  # noqa: E731
    rows = {('ProbeMain', 4, 'DiffuseProbeColor'): (4, (1., 1., 1., 1.), [[(h, rgb(h)[i]) for h in hrs]
                                                                          for i in range(3)] + [[]]),
            ('ProbeMain', 3, 'DiffuseProbeIntensity'): (1, (0.5,), [[(h, 0.5 * level(h) / noon) for h in hrs]])}
    fi_v = sampled(violet, 'Fog', 'FogIntensity', 1)[0]
    # Z-A's FogIntensity keys are stored out of order (16.0 before 15.5): BC5.Track refuses them, so sort + linear
    zk = sorted(B.summary(stock)['Fog.FogIntensity']['keys'][0])
    fi_z12 = next(v0 + (v1 - v0) * (12 - t0) / (t1 - t0) for (t0, v0), (t1, v1) in zip(zk, zk[1:]) if t0 <= 12 <= t1)
    k = fi_z12 / fi_v(12) if fi_v(12) else 1.
    hrs_f = key_hours([fi_v])
    rows[('Fog', 3, 'FogIntensity')] = (1, (fi_v.base * k,), [[(h, fi_v(h) * k) for h in hrs_f]])
    for name in FOG_ROWS[4]:
        tr = sampled(violet, 'Fog', name, 4)
        hrs_c = key_hours(tr)
        rows[('Fog', 4, name)] = (4, tuple(t.base for t in tr), [[(h, tr[i](h)) for h in hrs_c] for i in range(4)])
    return rows, {'gi_rgb': rgb, 'gi_level': level, 'noon': noon, 'fog_k': k}


def sample_rows(rows, key, h):
    """Linear sample of a written row (what Z-A will interpolate)."""
    w, base, chans = rows[key]
    out = []
    for ch, b in zip(chans, base):
        if not ch:
            out.append(b)
            continue
        for (t0, v0), (t1, v1) in zip(ch, ch[1:]):
            if t0 <= h <= t1:
                out.append(v0 + (v1 - v0) * ((h - t0) / (t1 - t0) if t1 > t0 else 0))
                break
        else:
            out.append(ch[-1][1])
    return tuple(out)


def build_profile(violet, stock, gi_hue=False):
    body = S.project(violet, stock)                          # BC4 ground + Violet sky, root count 4
    rows, _ = derived(violet, stock, gi_hue)
    r = B._Reader(memoryview(body), B._Budget())
    root_vec = r.root.pointer(1, required=True)
    assert unpack_from('<I', body, root_vec)[0] == 4, 'BC5 root layout changed'
    vg = B._groups(B._Reader(memoryview(violet), B._Budget()))
    assert 'Fog' not in B._groups(r), 'BC5 already exposes Fog'
    out = Buf(body)
    pack_into('<I', out.b, root_vec, 5)                        # Violet's Fog group is still in the copied bytes
    out.link(root_vec + 4 + 4 * 4, vg['Fog'].at)
    groups = B._groups(B._Reader(memoryview(bytes(out.b)), B._Budget()))
    plan = {}
    for (g, slot, name), spec in rows.items():
        plan.setdefault((g, slot), {})[name] = spec
    keep = {('ProbeMain', 4): ('SpecularProbeColor',),
            ('ProbeMain', 3): ('SpecularProbeIntensity', 'SpecularProbeSaturation')}
    for (g, slot), new in plan.items():
        grp = groups[g]
        cur = B._rows(B._Reader(memoryview(bytes(out.b)), B._Budget()), grp, slot)
        targets = [cur[n].at for n in keep.get((g, slot), ())]
        targets += [out.row(n, w_base[1], w_base[2], LINEAR) for n, w_base in new.items()]
        vec = grp.pointer(slot, required=True)
        assert len(targets) <= unpack_from('<I', out.b, vec)[0], f'{g}.{slot} vector would grow'
        pack_into('<I', out.b, vec, len(targets))
        for i, at in enumerate(targets):
            out.link(vec + 4 + 4 * i, at)
    result = bytes(out.b)
    got = B.summary(result)
    for (g, slot, name), (w, base, chans) in rows.items():
        keys = got[f'{g}.{name}']['keys']
        assert [[round(v, 4) for _, v in c] for c in keys] == [[round(v, 4) for _, v in c] for c in chans if c] or \
            [[round(v, 4) for _, v in c] for c in keys if c] == [[round(v, 4) for _, v in c] for c in chans if c], \
            f'{g}.{name} readback'
    before = B.summary(body)
    for k in before:
        if not k.startswith('ProbeMain.Diffuse'):
            assert got[k] == before[k], f'{k} changed'
    return result, rows


def build():
    violet, stock = masters()
    import VY_env
    reg = S.registry_with_light((Path(VY_env.STORE_REG) / VY_env.REG).read_bytes(), 'p1_wrlv')
    variants = {}
    for name, gi_hue in (('light', False), ('light-gihue', True)):
        prof, rows = build_profile(violet, stock, gi_hue)
        variants[name] = {}
        for rel, raw in {S.LIGHT_PATH: prof, VY_env.REG: reg}.items():
            p = OUT / name / 'romfs' / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(raw)
            variants[name][rel] = {'sha256': sha(raw), 'bytes': len(raw)}
        if name == 'light':
            table(violet, stock, rows)
    (OUT / 'xt-daynight-02.json').write_text(json.dumps({'variants': variants,
        'violet_master_sha256': sha(violet), 'za_master_sha256': sha(stock),
        'note': 'XT2: BC5 sky + Violet fog + Violet GI ambient level (light: neutral hue; light-gihue: Violet GI '
                'hue), selector env_bc_wrld5 on p1_wrlv. Supersedes xt-daynight-01 and vy13 env (same registry '
                'member): never stack them.'}, indent=1))
    print({n: {k: v['bytes'] for k, v in r.items()} for n, r in variants.items()})


def table(violet=None, stock=None, rows=None):
    from PIL import Image, ImageDraw
    if violet is None:
        violet, stock = masters()
        rows = derived(violet, stock)[0]
    _, f = derived(violet, stock)
    sky = S.Sky(violet, stock)
    gi_c, gi_i = sampled(violet, 'GILightCommon', 'Color', 4), sampled(violet, 'GILightCommon', 'Intensity', 1)[0]
    vfog = {n: sampled(violet, 'Fog', n, 4) for n in FOG_ROWS[4]}
    fi_v = sampled(violet, 'Fog', 'FogIntensity', 1)[0]
    r3 = lambda t: '(' + ', '.join(f'{x:.2f}' for x in t[:3]) + ')'   # noqa: E731
    lines = ['| hour | SV GI colour x int | layer ambient rgb x int | SV horizon fog | layer horizon fog | '
             'SV fog int | layer fog int | SV sky grad3 (zenith) | layer SkyZenithColor | layer SkyHorizonColor |',
             '|' + '---|' * 10]
    strips = []
    for h in HOURS8:
        v = sky.values(h)
        sv_gi = tuple(gi_c[i](h) for i in range(3))
        amb_rgb = sample_rows(rows, ('ProbeMain', 4, 'DiffuseProbeColor'), h)
        amb_i = sample_rows(rows, ('ProbeMain', 3, 'DiffuseProbeIntensity'), h)[0]
        hf_v = tuple(t(h) for t in vfog['HorizonFogColor'])
        hf_w = sample_rows(rows, ('Fog', 4, 'HorizonFogColor'), h)
        fi_w = sample_rows(rows, ('Fog', 3, 'FogIntensity'), h)[0]
        z3 = tuple(t(h) for t in S.tracks(violet, S.groups(violet)['Sky'], 'SkyGradationColor3', 4))
        lines.append(f'| {h:02d} | {r3(sv_gi)} x {gi_i(h):.2f} | {r3(amb_rgb)} x {amb_i:.2f} | {r3(hf_v)} | '
                     f'{r3(hf_w)} | {fi_v(h):.2f} | {fi_w:.2f} | {r3(z3)} | {r3(v["SkyZenithColor"])} | '
                     f'{r3(v["SkyHorizonColor"])} |')
        strips.append((h, [('sky zenith', v['SkyZenithColor'], 1.0), ('sky horizon', v['SkyHorizonColor'], 1.0),
                           ('ambient', amb_rgb, amb_i * 2), ('fog near', sample_rows(rows, ('Fog', 4,
                            'DistanceFogColorNear'), h), 1.0), ('fog horizon', hf_w, 1.0)]))
    TEMP.mkdir(parents=True, exist_ok=True)
    (TEMP / 'xt2-hours.md').write_text('\n'.join(lines) + '\n', encoding='utf-8')
    cw, chh = 110, 60
    img = Image.new('RGB', (cw * len(strips) + 100, chh * 5 + 24), (20, 20, 20))
    d = ImageDraw.Draw(img)
    for j, label in enumerate(s[0] for s in strips[0][1]):
        d.text((4, 24 + j * chh + 22), label, fill=(220, 220, 220))
    for i, (h, cells) in enumerate(strips):
        d.text((100 + i * cw + 40, 6), f'{h:02d}:00', fill=(220, 220, 220))
        for j, (_, rgb, scale) in enumerate(cells):
            mx = max(max(rgb[:3]), 1e-6)
            col = tuple(int(255 * min(1., (c / max(mx, 1.) * scale)) ** (1 / 2.2)) for c in rgb[:3])
            d.rectangle([100 + i * cw, 24 + j * chh, 100 + i * cw + cw - 4, 24 + j * chh + chh - 4], fill=col)
    img.save(TEMP / 'xt2-swatches.png')
    print('\n'.join(lines[:2] + lines[2:]))


def check():
    violet, stock = masters()
    a, rows = build_profile(violet, stock)
    assert build_profile(violet, stock)[0] == a
    assert abs(sample_rows(rows, ('ProbeMain', 3, 'DiffuseProbeIntensity'), 12)[0] - 0.5) < 1e-4
    print('XT2 check passed:', len(a), 'bytes,', sum(len(c) for _, _, ch in rows.values() for c in ch), 'keys')


if __name__ == '__main__':
    cmd = {'build': build, 'table': table, '--check': check}.get((sys.argv[1:] or [''])[0])
    if not cmd:
        raise SystemExit(__doc__)
    cmd()
