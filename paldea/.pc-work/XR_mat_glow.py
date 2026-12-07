"""XR15: material classes (e) Paradox inner glow / iridescence (built) and (d) whole-body emission (PROPOSAL only).
(e) xr-mat-glow-01: the port material goes back to SV's own shader where SV's switch set equals a stock Z-A one:
    InsideEmissionParallax  exact stock match (16 of 17 SV materials; Iron Treads body_c is the 1 that is not: it
                            also turns on EnableEmissionColorMap with 1 layer, a variant no stock material has -> left)
    Iridescence             SV leaves IridescenceType/BlendType/InterpolateType unset; stock's only material sets
                            Old/Mix/Smooth. Those 3 are filled with stock's values (= the engine defaults, inferred)
                            so the set equals stock's.
  The material is the stock template (shader, switches, samplers, param list) with SV's textures per slot and SV's
  float/vec values where SV has the name. Built for the first species a player meets with each: Miraidon (pm1103_11_00,
  the opening ride Legend) and Rabsca (pm1027_00_00). Miraidon's SV glow reads SV's shared particle mask
  (share/particle/pm_particle_msk), which Z-A does not ship: it is copied from the player's SV copy to the same path.
(d) xr-mat-emis-01 (PROPOSAL, do not roll out): IkCharacter has no emission-map switch; the only stock route is a swap to
    FresnelEffect with EnableEmissionMaskMap (45 stock materials). Test species Rellor (pm1026_00_00 body_b: SV lights
    the whole body with its own albedo at 0.2). Template stock pm0362_00_00 body_a_00; slots: BaseColorMap/NormalMap/
    AOMap = SV's, BaseColorMap1 (the emission mask in pm0362) = the folder's white mask (SV's emission map is the
    albedo itself = whole body), NormalMap1 = SV normal, FresnelMaskMap = black mask (no fresnel rim),
    LocalSpecularProbe = the port's probe; EmissionIntensity = SV's. Everything else stock. Risk: FresnelEffect has no
    IkCharacter toon/shadow ramp, so the body will light differently from every other Pokemon (that is why d is risky).
Base trmtr stack: xr-mat-metal-01 > xr-mat-gloss-01 > xr-mat-masks-all-02 > ... (XR_mat_classes.BASE).
  XR_mat_glow.py e | d       (Codex python; needs cryptography for the SV read in e)"""
import copy, glob, hashlib, json, sys
from pathlib import Path
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import XR_mat_classes as MC  # noqa: E402

PRIV, ZA, SV = MC.PRIV, MC.ZA, MC.SV
STACK = [PRIV / 'xr-mat-metal-01/romfs', PRIV / 'xr-mat-gloss-01/romfs'] + MC.BASE
OUT = MC.OUT
IRID_FILL = {'IridescenceType': 'Old', 'IridescenceBlendType': 'Mix', 'IridescenceInterpolateType': 'Smooth'}
E_SET = {'pm1103_11_00': None, 'pm1027_00_00': None}
D_SET = {'pm1026_00_00': ['body_b']}
SHARE = 'share/particle/pm_particle_msk/pm_particle_msk.bntx'


def stock_by_shader(names):
    out = {}
    for p in glob.glob(str(ZA / 'pm*/pm*_??_??/*.trmtr')):
        for m in MC.mats(p)['Materials']:
            if m['Shader'][0]['Name'] in names:
                out.setdefault(m['Shader'][0]['Name'], []).append(m)
    return out


def from_template(t, s, files):
    """stock template t, SV material s, files = {slot: file} -> new material (stock records, SV values)."""
    t = copy.deepcopy(t)
    for x in t['Textures']:
        x['File'] = files[x['Name']]
    sf = MC.fl(s)
    for q in t['FloatParams']:
        MC.put(q, sf.get(q['Name'], q.get('Value', 0.0)))
    sv = {q['Name']: q['Value'] for q in s.get('Vec4fParams', []) if 'Value' in q}
    for q in t.get('Vec4fParams', []):
        if q['Name'] in sv:
            q['Value'] = sv[q['Name']]
    t['AlphaType'] = s.get('AlphaType', t.get('AlphaType'))
    return t


def glow(m, s, stock, rows, key, have):
    sh = s['Shader'][0]['Name']
    if sh not in ('InsideEmissionParallax', 'Iridescence') or m['Shader'][0]['Name'] != 'IkCharacter':
        return None
    want = MC.sw(s)
    if sh == 'Iridescence':
        want = {**IRID_FILL, **want}
    t = next((x for x in stock.get(sh, []) if MC.sw(x) == want), None)
    if t is None:
        rows.append(f'{key}\t{sh} SKIPPED\tno stock material with this switch set')
        return None
    files = {x['Name']: x['File'] for x in s['Textures']}
    if set(files) != {x['Name'] for x in t['Textures']}:
        rows.append(f'{key}\t{sh} SKIPPED\ttexture slots differ from stock')
        return None
    miss = [f for f in files.values() if not f.startswith('../') and f not in have]
    if miss:
        rows.append(f'{key}\t{sh} SKIPPED\tnot served: {miss}')
        return None
    n = from_template(t, s, files)
    n['Name'] = m['Name']
    rows.append(f'{key}\t{sh} (SV shader, stock switch set)\t' + ','.join(sorted(IRID_FILL) if sh == 'Iridescence' else ['exact']))
    return n


def emis(m, s, rows, key, folder):
    t = MC.stock('pm0362_00_00', 'body_a_00')
    sv = {x['Name']: x['File'] for x in s['Textures']}
    probe = next((x['File'] for x in m['Textures'] if x['Name'] == 'LocalReflectionMap'), None)
    files = {'BaseColorMap': sv['BaseColorMap'], 'NormalMap': sv['NormalMap'], 'AOMap': sv['AOMap'],
             'BaseColorMap1': f'{folder}_white_msk.bntx', 'NormalMap1': sv['NormalMap'],
             'FresnelMaskMap': f'{folder}_black_msk.bntx', 'LocalSpecularProbe': probe}
    n = from_template(t, s, files)
    n['Name'] = m['Name']
    rows.append(f'{key}\tFresnelEffect swap (PROPOSAL)\temission mask = white (SV emission map = albedo), EmissionIntensity {MC.fl(s).get("EmissionIntensity")}')
    return n


def build(cls):
    name = {'e': 'xr-mat-glow-01', 'd': 'xr-mat-emis-01'}[cls]
    out = PRIV / name
    assert not out.exists(), out
    stock = stock_by_shader({'InsideEmissionParallax', 'Iridescence'}) if cls == 'e' else {}
    files, rows, need_share = {}, [], False
    for folder, only in (E_SET if cls == 'e' else D_SET).items():
        d = f'ik_pokemon/data/{folder[:6]}/{folder}'
        have = {p.name for s in STACK for p in (s / d).glob('*.bntx')}
        for tr in sorted({p.name for s in STACK for p in (s / d).glob('*.trmtr')}):
            rel = f'{d}/{tr}'
            svp = SV / folder[:6] / folder / tr
            if not svp.is_file():
                continue
            src = MC.served(STACK, rel)
            j = MC.mats(src / rel)
            sm = {x['Name']: x for x in MC.mats(svp)['Materials']}
            n = 0
            for i, m in enumerate(j['Materials']):
                s = sm.get(m['Name'])
                if not s or (only and m['Name'] not in only):
                    continue
                key = f'{tr}:{m["Name"]}'
                new = glow(m, s, stock, rows, key, have) if cls == 'e' else emis(m, s, rows, key, folder)
                if new:
                    j['Materials'][i] = new
                    n += 1
                    need_share |= any(x['File'].endswith(SHARE) for x in new['Textures'])
            if n:
                dst = out / 'romfs' / rel
                dst.parent.mkdir(parents=True, exist_ok=True)
                MC.R1.TK.from_json(json.dumps(j), MC.R1.TK.schema_for(str(src / rel)), str(dst))
                assert json.loads(MC.R1.TK.to_json(str(dst))) == j, rel
                files[rel] = dst.read_bytes()
    if need_share:
        from W9_archive import Game
        from sv_source import fixture_or_selected
        with Game('sv', source=fixture_or_selected()) as sv:
            body = sv.read('pokemon/' + SHARE)
        assert body, SHARE
        p = out / 'romfs/ik_pokemon' / SHARE
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(body)
        files['ik_pokemon/' + SHARE] = body
        rows.append(f'ik_pokemon/{SHARE}\tSV shared particle mask\tcopied from the SV copy (Z-A has none)')
    man = {k: {'bytes': len(v), 'sha256': hashlib.sha256(v).hexdigest()} for k, v in sorted(files.items())}
    mj = json.dumps({'source': 'XR_mat_glow.py', 'proposal': True, 'class': cls, 'roll_out': cls == 'e',
                     'mount_after': ['xr-mat-masks-all-02', 'xr-mat-gloss-01', 'xr-mat-metal-01'], 'files': man}, indent=0)
    (out / f'{name}.json').write_text(mj)
    (OUT / f'{name}.tsv').write_text('material\tchange\tdetail\n' + '\n'.join(rows) + '\n')
    print(name, len(man), 'files;', '\n '.join(rows), '\nsha256', hashlib.sha256(mj.encode()).hexdigest())


if __name__ == '__main__':
    build(sys.argv[1])
