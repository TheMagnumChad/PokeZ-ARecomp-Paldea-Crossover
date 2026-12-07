"""XN: flag converted-material shadow leftovers in W24 packs (read-only).
Per IkCharacter material, for the base and every active layer (LayerMaskScaleN > 0): lit = BaseColor(LayerN),
shadow = ShadowingColor(LayerN). Flags:
  cyan      shadow is the host's unused-layer placeholder (0,1,1)
  flat      shadow >= 0.85 x lit in every channel (no terminator; skin/eye/lash classes when not intended)
  bright    shadow > 1.05 x lit in some channel (lighter in shade)
  hue       shadow/lit channel ratios differ > 3x (shade shifts the colour, e.g. orange skin -> purple)
    XN_sweep.py <trmtr> [...]           one file, every flagged row
    XN_sweep.py --set <w24 set dir>     count per flag and per material role over every pack (base key trmtr only)"""
import collections, json, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import W24_convert as V  # noqa: E402

CYAN = (0.0, 1.0, 1.0)


def rows(doc):
    for m in doc['Materials']:
        if m['Shader'][0]['Name'] != 'IkCharacter':
            continue
        vec = {v['Name']: [float(v['Value'].get(c, 0)) for c in 'XYZ'] for v in m.get('Vec4fParams', []) if 'Value' in v}
        fl = {f['Name']: f.get('Value', 0.0) for f in m.get('FloatParams', [])}
        sw = {v['Name']: v['Value'] for v in m['Shader'][0].get('Values', [])}
        tex = {t['Name']: t['File'] for t in m.get('Textures', [])}
        layered = 'black_msk' not in tex.get('LayerMaskMap', 'black_msk')
        pairs = [('base', vec.get('BaseColor', [1, 1, 1]), vec.get('ShadowingColor'))]
        if layered:
            pairs += [(f'L{k}', vec.get(f'BaseColorLayer{k}', [1, 1, 1]), vec.get(f'ShadowingColorLayer{k}'))
                      for k in range(1, 5) if fl.get(f'LayerMaskScale{k}', 0) > 0]
        for slot, lit, sh in pairs:
            if sh is None:
                continue
            r = [s / l if l > 1e-3 else 1.0 for s, l in zip(sh, lit)]
            flags = []
            if all(abs(a - b) < 1e-3 for a, b in zip(sh, CYAN)):
                flags.append('cyan')
            elif min(r) >= 0.85:
                flags.append('flat')
            if max(r) > 1.05 and 'cyan' not in flags:
                flags.append('bright')
            if min(r) > 1e-3 and max(r) / min(r) > 3 and 'cyan' not in flags:
                flags.append('hue')
            yield m['Name'], slot, lit, sh, flags


def main(a):
    _, pm = V.toolkit()
    if a[:1] == ['--set']:
        root = Path(a[1]); cnt = collections.Counter(); packs = collections.defaultdict(set); n = 0
        for man in sorted(root.glob('*/pack-manifest.json')):
            d = json.loads(man.read_text(encoding='utf-8'))
            if d.get('base'):
                continue
            new = d['template']['path'].split('/')[-2][:-1]
            for p in (man.parent / 'romfs/ik_chara/model_uq' / new).glob(f'{new[:9]}.trmtr'):
                n += 1
                for name, slot, _, _, flags in rows(V.fb_json(p, pm.TRMTR)):
                    role = 'eye' if name == 'eye' else 'lash/brow' if name in ('eyebrow', 'eyelash') else \
                        'skin' if V.ROLE.get(name, '').endswith('skin') or name.endswith('_skin') or name == 'face' else 'other'
                    for f in flags:
                        cnt[f, role] += 1; packs[f, role].add(d['key'])
        print('packs scanned', n)
        for (f, role), c in sorted(cnt.items()):
            print(f'{f:7s} {role:10s} rows {c:5d} packs {len(packs[f, role]):4d}')
        return
    for p in a:
        for name, slot, lit, sh, flags in rows(V.fb_json(p, pm.TRMTR)):
            if flags:
                print(Path(p).name, name, slot, [round(x, 3) for x in lit], [round(x, 3) for x in sh], flags)


if __name__ == '__main__':
    main(sys.argv[1:])
