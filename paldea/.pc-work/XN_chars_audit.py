"""XN: per-character audit of the Nemona faults over every W24 base pack (read-only).
Fault = present in the shipped set (chars3g-rel-03); fixable = the xn-chars-07 rule for it applied to this pack
(from its report). Columns: brows/lashes hidden (LOD0 VisibilityShapes), iris dark (SV eye emission not folded),
glint missing (eyelight mesh collapsed), eyes not forward (eye look-at limits > 0), hair glint lost (SV alpha-tested
hair cards: the proven cut-out template has no hair specular), baked shadows (host-template shadow colours),
green palm (cyan placeholder on an active skin layer).
    XN_chars_audit.py [layer]   -> D:/Games/Paldea/temp/xn/chars-audit.tsv + hand-work list"""
import collections, json, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, r'D:\Games\Paldea\Lumiose-Toolkit-2.1.0-windows\Lumiose Toolkit\source')
import W24_convert as V  # noqa: E402
import W24_secondary as S  # noqa: E402
import XN_sweep as SW  # noqa: E402
from XN_char_fix_all import emission, sv_alpha_tested  # noqa: E402
from za_trinity import Table  # noqa: E402

PRIV = Path('D:/Games/Paldea/pc-agent-20261114/private')
SET = PRIV / 'w24/chars3g-rel-03'
COLS = ['brows_lashes', 'iris', 'glint', 'eyes_forward', 'hair_glint', 'baked_shadows', 'green_palm']


def main(layer='xn-chars-07'):
    _, pm = V.toolkit()
    rep = json.loads((PRIV / layer / f'{layer}-report.json').read_text(encoding='utf-8'))
    rows, hand = [], collections.defaultdict(list)
    for man in sorted(SET.glob('*/pack-manifest.json')):
        d = json.loads(man.read_text(encoding='utf-8'))
        if d.get('base'):
            continue
        key, new = d['key'], d['template']['path'].split('/')[-2][:-1]
        stem, md = new[:9], man.parent / 'romfs/ik_chara/model_uq' / new
        a = rep.get(key, {}).get('applied', {})
        f, fx = {}, {}
        sh = md / f'{stem}.trmsh'
        meshes = Table.root(sh.read_bytes()).tables(1) if sh.is_file() else []
        f['brows_lashes'] = any(m.has(11) and m.tables(11) for m in meshes)
        fx['brows_lashes'] = bool(a.get('visibility_meshes'))
        svm = {}
        for sv in sorted({c[0] for c in d.get('v3_material_calls') or []}):
            if V.sv_path(sv).is_file():
                for m in V.fb_json(V.sv_path(sv), pm.TRMTR)['Materials']:
                    svm.setdefault(m['Name'], m)
        eye = svm.get('eye')
        f['iris'] = bool(eye and any(any(v) for v in emission(eye).values()))
        fx['iris'] = bool(a.get('mat_iris'))
        f['glint'] = any(m.string(0).startswith('eyelight') for m in meshes)
        fx['glint'] = bool(a.get('glint_buffers'))
        lk = man.parent / 'romfs/ik_chara/motion_uq' / new / f'{stem}_base.tralk'
        try:
            ents = S.decode(lk.read_bytes(), 'lk_root')[4] if lk.is_file() else []
            f['eyes_forward'] = any(e[0].endswith('_eyeball_segoff') and max(e.get(k, 0) for k in (8, 9, 10, 11)) > 0
                                    for e in ents)
        except Exception:  # noqa: BLE001
            f['eyes_forward'] = False
        fx['eyes_forward'] = bool(a.get('eye_lookat'))
        f['hair_glint'] = any(n.startswith('hair') and sv_alpha_tested(m) is not None for n, m in svm.items())
        fx['hair_glint'] = False
        cyan = shadow = False
        for p in md.glob(f'{stem}*.trmtr'):
            for name, slot, lit, shc, flags in SW.rows(V.fb_json(p, pm.TRMTR)):
                cyan |= 'cyan' in flags and name.endswith('_skin')
                shadow |= bool(flags)
        f['baked_shadows'], fx['baked_shadows'] = shadow, bool(a.get('mat_shadow') or a.get('mat_hair_shadow'))
        f['green_palm'], fx['green_palm'] = cyan, cyan and bool(a.get('mat_shadow'))
        name = d.get('name') or key
        rows.append([name, key] + [f"{'yes' if f[c] else 'no'}/{'yes' if (fx[c] or not f[c]) else 'NO'}" for c in COLS])
        for c in COLS:
            if f[c] and not fx[c]:
                hand[c].append(name)
        for s in rep.get(key, {}).get('skipped', []):
            if not s.startswith('glint: no eyelight') and not s.startswith('visibility: no mesh'):
                hand['other: ' + s.split(':')[0]].append(name)
    out = Path('D:/Games/Paldea/temp/xn/chars-audit.tsv')
    out.write_text('character\tpack\t' + '\t'.join(f'{c} (fault/fixed)' for c in COLS) + '\n' +
                   '\n'.join('\t'.join(r) for r in rows) + '\n', encoding='utf-8')
    print(out, len(rows), 'characters')
    for c in COLS:
        n = sum(r[2 + COLS.index(c)].startswith('yes') for r in rows)
        print(f'{c:14s} fault in {n:3d}, not fixed {len(hand[c]):3d}', hand[c][:6])
    for k, v in hand.items():
        if k.startswith('other'):
            print(k, len(v), v[:6])


if __name__ == '__main__':
    main(*sys.argv[1:2])
