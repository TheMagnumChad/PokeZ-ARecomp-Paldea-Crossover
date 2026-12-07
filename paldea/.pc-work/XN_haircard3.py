"""XN round 42: xn-haircard-c = the third hair-fringe option (stock Z-A soft-alpha path), ready if 88hc1sb/88hc2sb fail.
New file; XN_haircard / XN_haircard2 unchanged. Static.

Measured (D:/Games/Paldea/temp/xn/r42/hair-alpha.md): no stock Z-A hair uses texture alpha (every hairstyle albedo is alpha
1.0, mask sh_black_msk). Nemona's hairup is a strand-card sheet: 32% of the 512x512 sheet covered, 61% of the covered
texels partial alpha, strand edges 1 texel (median) to 3 texels (p90) wide. An alpha test cut (her shipped hairup:
IkCharacter, AlphaType Opaque, DiscardValue 0.45, the stock tr0018_00_00 hairstyle form) turns those into hard
on/off strands. Stock Z-A's own soft-alpha material is IkCharacterTransparent + AlphaType Blend + EnableAlphaTest
(tr0021 / tr0023 'obj'); its switches, texture slots and parameter set equal her hairup's. So option c changes three
fields of hairup only, in both material sets, on the shipped layer xn-chars-all-03:
  Shader name IkCharacter -> IkCharacterTransparent, AlphaType Opaque -> Blend, DiscardValue 0.45 -> 0.10
(keep strands down to alpha 0.1 and blend them, so only the empty sheet is cut). Everything else is byte-identical.
    XN_haircard3.py build      -> private/xn-haircard-c (romfs + xn-haircard-c.json, VH form); refuses an existing stage
    XN_haircard3.py check      rebuilds in memory and compares with the stage
"""
import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True
import W24_convert as V  # noqa: E402

PRIV = Path('D:/Games/Paldea/pc-agent-20261114/private')
BASE = PRIV / 'xn-chars-all-03/romfs'
MDIR = 'ik_chara/model_uq/tr4003_00_friendxx'
FILES = ('tr4003_00.trmtr', 'tr4003_00_00.trmtr')
ROOT = PRIV / 'xn-haircard-c'
CUT = 0.10


def files():
    _, pm = V.toolkit()
    out, changed = {}, []
    for f in FILES:
        doc = V.fb_json(BASE / MDIR / f, pm.TRMTR)
        hits = [m for m in doc['Materials'] if m['Name'] == 'hairup']
        if len(hits) != 1:
            raise SystemExit(f'{f}: {len(hits)} hairup materials')
        m = hits[0]
        if m['Shader'][0].get('Name') != 'IkCharacter' or m.get('AlphaType') != 'Opaque':
            raise SystemExit(f'{f}: hairup is not the converted IkCharacter/Opaque form')
        m['Shader'][0]['Name'] = 'IkCharacterTransparent'
        m['AlphaType'] = 'Blend'
        dv = [p for p in m['FloatParams'] if p['Name'] == 'DiscardValue']
        if len(dv) != 1:
            raise SystemExit(f'{f}: no single DiscardValue')
        old = dv[0].get('Value')
        dv[0]['Value'] = CUT
        out[f'{MDIR}/{f}'] = V.fb_bytes(doc, pm.TRMTR, f)
        changed.append({'file': f, 'shader': 'IkCharacter -> IkCharacterTransparent', 'alpha_type': 'Opaque -> Blend',
                        'discard_value': [old, CUT]})
    return out, changed


def build():
    if ROOT.exists():
        raise SystemExit(f'{ROOT} exists')
    out, changed = files()
    rows = {}
    for rel, raw in out.items():
        t = ROOT / 'romfs' / rel
        t.parent.mkdir(parents=True, exist_ok=True)
        with open(t, 'xb') as fh:
            fh.write(raw)
        rows[rel] = {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}
    doc = {'kind': 'xn-haircard-c', 'native_verified': False, 'built_on': 'xn-chars-all-03', 'files': rows,
           'changed': changed, 'stock_model': 'tr0021_00_co_boss / tr0023_00_researcher obj (IkCharacterTransparent, Blend, '
           'EnableAlphaTest)', 'mount': 'above xn-chars-all-03 (replaces its two material files); exclusive with '
           'xn-haircard-a2 / -b2'}
    (ROOT / 'xn-haircard-c.json').write_text(json.dumps(doc, indent=1), encoding='utf-8')
    return {'stage': str(ROOT), 'files': len(rows), 'changed': changed}


def check():
    doc = json.loads((ROOT / 'xn-haircard-c.json').read_bytes())
    out, _ = files()
    bad = [r for r, b in out.items() if doc['files'].get(r, {}).get('sha256') != hashlib.sha256(b).hexdigest()]
    return {'files': len(out), 'identical': not bad and len(out) == len(doc['files']), 'differ': bad}


if __name__ == '__main__':
    a = sys.argv[1:]
    if a == ['build']:
        print(json.dumps(build()))
    elif a == ['check']:
        print(json.dumps(check()))
    else:
        raise SystemExit(__doc__)
