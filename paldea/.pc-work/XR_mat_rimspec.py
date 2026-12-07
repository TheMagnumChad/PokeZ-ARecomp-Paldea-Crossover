"""XR19: rim light + layer-1 specular for the port body materials, from the stock medians of their body colour class
(PROPOSAL layer, on top of the shadow tint layer, so one zoo run tests everything left after 110zt).
Survey (D:/Games/Paldea/temp/xr/xr19/rimspec_survey.py -> rimspec-survey.json): 710 stock _00_00 IkCharacter body
materials, class = grey (sat <= 0.15) or the tint rule's 60-degree hue bin of the body colour E (XR_mat_tint.body_colour).
Every first-area port body still holds the W12 template: RimLight 0.8/0.4/3.0, BackRim 0.05, Specular 0.04/0/0,
SpecularLayer1 0/0/0, ReflectionsBlur 0. Stock matches it on RimLightIntensity, BackRimLightIntensity, SpecularIntensity/
Offset/Contrast, Metallic and ReflectionsBlur (all classes), so those are left alone. Set here, per class median:
RimLightOffset, RimLightContrast, SpecularLayer1Intensity/Offset/Contrast (layer 1 = the body: the port's layer mask is white).
  XR_mat_rimspec.py [NAME] [folders...]   (Codex python) -> private/NAME (default xr-mat-rimspec-first-01, the 11 FIRST)"""
import colorsys, hashlib, json, sys
from pathlib import Path
import numpy as np
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import XR_mat_classes as MC  # noqa: E402
import XR_mat_tint as T  # noqa: E402

PRIV = MC.PRIV
STACK = [PRIV / 'xr-mat-tint-first-01/romfs'] + T.STACK
#            RimLightOffset RimLightContrast SpecularLayer1Intensity SpecularLayer1Offset SpecularLayer1Contrast (stock medians)
MED = {'grey': (0.39, 3.0, 0.0, 0.0, 0.0), 'hue30': (0.4, 3.0, 0.03, 0.0, 1.0), 'hue90': (0.35, 3.0, 0.06, 0.15, 1.0),
       'hue150': (0.3, 3.0, 0.04, 0.0, 1.0), 'hue210': (0.4, 3.0, 0.01, 0.0, 0.0), 'hue270': (0.4, 3.0, 0.05, 0.25, 1.0),
       'hue330': (0.3, 2.0, 0.04, 0.0, 1.0)}
KEYS = ('RimLightOffset', 'RimLightContrast', 'SpecularLayer1Intensity', 'SpecularLayer1Offset', 'SpecularLayer1Contrast')


def cls(e):
    h, s, _ = colorsys.rgb_to_hsv(*np.clip(e, 0, 1))
    return 'grey' if s <= 0.15 else 'hue%d' % (30 + 60 * int(((h * 360) % 360) // 60))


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
                if m['Shader'][0]['Name'] != 'IkCharacter' or not m['Name'].startswith('body'):
                    continue
                c = cls(T.body_colour(d, m))
                was = {k: MC.fl(m).get(k) for k in KEYS}
                for k, v in zip(KEYS, MED[c]):
                    assert MC.setf(m, k, v), (rel, m['Name'], k)
                rows.append(f'{tr}:{m["Name"]}\t{c}\t' + '\t'.join(f'{was[k]}->{v}' for k, v in zip(KEYS, MED[c])))
                n += 1
            if n:
                dst = out / 'romfs' / rel
                dst.parent.mkdir(parents=True, exist_ok=True)
                MC.R1.TK.from_json(json.dumps(j), MC.R1.TK.schema_for(str(src / rel)), str(dst))
                assert json.loads(MC.R1.TK.to_json(str(dst))) == j, rel
                files[rel] = dst.read_bytes()
    man = {k: {'bytes': len(v), 'sha256': hashlib.sha256(v).hexdigest()} for k, v in sorted(files.items())}
    mj = json.dumps({'source': 'XR_mat_rimspec.py', 'proposal': True, 'mount_after': ['xr-mat-tint-first-01', 'xr-rim-first-02',
                     'xr-mat-masks-all-01', 'xr-first-areas-01'], 'replaces_layers': ['xr-mat-tint-first-01'], 'files': man}, indent=0)
    (out / f'{name}.json').write_text(mj)
    tsv = Path('D:/Games/Paldea/temp/xr/xr19') / f'{name}.tsv'
    tsv.write_text('material\tclass\t' + '\t'.join(KEYS) + '\n' + '\n'.join(rows) + '\n')
    print(name, len(man), 'trmtr,', len(rows), 'materials; sha256', hashlib.sha256(mj.encode()).hexdigest(), '\n', tsv)


if __name__ == '__main__':
    a = sys.argv[1:]
    build(a[0] if a else 'xr-mat-rimspec-first-01', a[1:] or MC.R1.FIRST)
