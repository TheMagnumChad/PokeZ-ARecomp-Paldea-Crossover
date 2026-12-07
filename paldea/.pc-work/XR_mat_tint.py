"""XR16: per-species shadow tint + stock occlusion / mid-area contrast for the port materials (lead XR16 item 1).
The W12 port gives every IkCharacter material the template's mauve ShadowingColorLayer1..4 (0.35, 0.25, 0.30),
OcclusionStrength 1.0 and MidAreaContrast 0. Stock Z-A sets the shadow tint per material from the body colour.
Rule measured on 623 stock _00_00 body materials (temp/xr/xr16/tint_survey.py, grid.py): effective body colour
E = albedo mean (alpha > 0.5, layer-mask R weighted) x BaseColorLayer1; tint T = ShadowingColorLayer1, in HSV:
  - tint value ~0.33 whatever the body's value (corr 0.14); tint saturation ~0.4 (0.54 for greens);
  - tint hue is pulled into the cool/violet band, by body hue (60-degree bins, circular mean):
      body  30 (warm) -> 340   90 (yellow-green) -> 228   150 (green) -> 237   210 (blue) -> 260
      body 270 (violet) -> 282   330 (pink) -> 334     grey bodies (sat <= 0.15) -> 282, sat 0.34, val 0.36
  T for a port material = HSV(interpolated bin hue/sat/val at the body's hue) -> RGB, set on layers 1-4
  (the port's layer mask is white, so layer 1 is the body; 2-4 keep the same value as the template did).
Also on those materials: OcclusionStrength 1.5 (stock median; mode 1.0, mean 1.72), MidAreaContrast 0.1 (stock
median and mode). MidAreaHueOffset (port 30, stock median 20) is left alone.
Only materials still holding the template mauve are touched (eyes etc. that W12 already set are not).
Base stack = vhn-109zr's: xr-rim-first-02 > xr-mat-masks-all-01 > xr-first-areas-01 > xr-w12-mats-01 > pin.
  XR_mat_tint.py [NAME] [folders...]     (Codex python) -> private/NAME (default xr-mat-tint-first-01, the 11 FIRST)"""
import colorsys, hashlib, json, sys
from pathlib import Path
import numpy as np
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import XR_mat_classes as MC  # noqa: E402

PRIV = MC.PRIV
STACK = [PRIV / 'xr-rim-first-02/romfs', PRIV / 'xr-mat-masks-all-01/romfs', PRIV / 'xr-first-areas-01/romfs',
         PRIV / 'xr-w12-mats-01/romfs', MC.PIN]
MAUVE = (0.35, 0.25, 0.3)
BINS = [(30, 340.3, 0.4, 0.342), (90, 228.3, 0.54, 0.332), (150, 236.8, 0.415, 0.358), (210, 259.8, 0.4, 0.347),
        (270, 282.3, 0.4, 0.3), (330, 334.1, 0.5, 0.275)]
GREY = (282.0, 0.338, 0.356)
FLOATS = {'OcclusionStrength': 1.5, 'MidAreaContrast': 0.1}


def tint(e):
    h, s, _ = colorsys.rgb_to_hsv(*np.clip(e, 0, 1))
    if s <= 0.15:
        th, ts, tv = GREY
    else:
        h *= 360
        i = int(((h - 30) % 360) // 60)
        a, b = BINS[i], BINS[(i + 1) % 6]
        f = ((h - a[0]) % 360) / 60
        th = (a[1] + f * (((b[1] - a[1] + 180) % 360) - 180)) % 360
        ts, tv = a[2] + f * (b[2] - a[2]), a[3] + f * (b[3] - a[3])
    return [round(x, 6) for x in colorsys.hsv_to_rgb(th / 360, ts, tv)]


def tex(p):
    t = MC.R1.zf.Bntx(Path(p).read_bytes()).textures[0]
    return np.asarray(t.decode(0, min(2, t.mip_count - 1)).convert('RGBA'), np.float32) / 255


def body_colour(d, m):
    tx = {t['Name']: t['File'] for t in m['Textures']}
    alb = tex(MC.served(STACK, f'{d}/{tx["BaseColorMap"]}') / d / tx['BaseColorMap'])
    w = (alb[..., 3] > 0.5).astype(np.float32)
    lp = MC.served(STACK, f'{d}/{tx.get("LayerMaskMap", "")}')
    if lp and tx.get('LayerMaskMap'):
        lym = tex(lp / d / tx['LayerMaskMap'])
        if lym.shape[:2] == alb.shape[:2]:
            w = w * lym[..., 0]
    bc = next(q['Value'] for q in m['Vec4fParams'] if q['Name'] == 'BaseColorLayer1')
    return (alb[..., :3] * w[..., None]).sum((0, 1)) / max(w.sum(), 1) * np.array([bc.get(k, 0.0) for k in 'XYZ'])


def build(name, folders):
    out = PRIV / name
    assert not out.exists(), out
    files, rows = {}, []
    for folder in folders:
        d = f'ik_pokemon/data/{folder[:6]}/{folder}'
        for tr in sorted({p.name for s in STACK for p in (s / d).glob('*.trmtr')}):
            rel = f'{d}/{tr}'
            src = MC.served(STACK, rel)
            j = MC.mats(src / rel)
            n = 0
            for m in j['Materials']:
                if m['Shader'][0]['Name'] != 'IkCharacter':
                    continue
                sc = {q['Name']: q for q in m.get('Vec4fParams', []) if q['Name'].startswith('ShadowingColorLayer')}
                v = sc.get('ShadowingColorLayer1', {}).get('Value', {})
                if tuple(round(v.get(k, 0.0), 4) for k in 'XYZ') != MAUVE:
                    continue
                e = body_colour(d, m)
                t = tint(e)
                for q in sc.values():
                    q['Value'] = dict(q['Value'], X=t[0], Y=t[1], Z=t[2])
                for k, val in FLOATS.items():
                    assert MC.setf(m, k, val), (rel, m['Name'], k)
                eh = colorsys.rgb_to_hsv(*np.clip(e, 0, 1))
                rows.append(f'{tr}:{m["Name"]}\t{tuple(round(float(x), 3) for x in e)}\thue {eh[0] * 360:.0f} sat {eh[1]:.2f}'
                            f'\t{tuple(t)}\thue {colorsys.rgb_to_hsv(*t)[0] * 360:.0f}')
                n += 1
            if n:
                dst = out / 'romfs' / rel
                dst.parent.mkdir(parents=True, exist_ok=True)
                MC.R1.TK.from_json(json.dumps(j), MC.R1.TK.schema_for(str(src / rel)), str(dst))
                assert json.loads(MC.R1.TK.to_json(str(dst))) == j, rel
                files[rel] = dst.read_bytes()
    man = {k: {'bytes': len(v), 'sha256': hashlib.sha256(v).hexdigest()} for k, v in sorted(files.items())}
    mj = json.dumps({'source': 'XR_mat_tint.py', 'proposal': True, 'mount_after': ['xr-first-areas-01', 'xr-mat-masks-all-01',
                     'xr-rim-first-02'], 'replaces_layers': [], 'files': man}, indent=0)
    (out / f'{name}.json').write_text(mj)
    tsv = Path('D:/Games/Paldea/temp/xr/xr16') / f'{name}.tsv'
    tsv.write_text('material\tbody colour E\tbody hsv\tnew shadow tint (was 0.35,0.25,0.30)\ttint hue\n' + '\n'.join(rows) + '\n')
    print(name, len(man), 'trmtr,', len(rows), 'materials; sha256', hashlib.sha256(mj.encode()).hexdigest(), '\n', tsv)


if __name__ == '__main__':
    a = sys.argv[1:]
    build(a[0] if a else 'xr-mat-tint-first-01', a[1:] or MC.R1.FIRST)
