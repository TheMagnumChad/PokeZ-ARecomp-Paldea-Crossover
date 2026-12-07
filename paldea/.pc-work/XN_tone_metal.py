"""XN round 23: SV's own per-character colour choices for Mom, and the two metal-rule gaps (read xn-chars-all-03).
mom k     Mom (tr0880) has no ccdata races; her .trmmt set 'normal' group color_skin has 4 choices (skin, hair, eye,
          brow, lash), picked in SV by the player's skin tone. The converter baked choice 0 (= the .trtmr default,
          SV's darkest). Writes choice k into all-03's Mom material files by channel ratio: every converted Vec4
          param P<suffix> (BaseColor*, ShadowingColor*) whose SV source param changes is scaled by sv_k/sv_0 (shadow
          by its own base layer's ratio). Validated by 'check' on the Youngster (race00 -> race01..03, converted by the
          converter itself) -> private/xn-mom-tone-c<k>
check     ratio method vs the converter's own race packs (max abs error per race)
metal     metal rule, two gaps: (a) see-through materials (stock obj02 rebuild skipped the rule) and (b) SV metallic
          maps on a shared path (../../share/cm_*). SV map -> SpecularMaskMap + stock glossy values, texture staged
          in the pack folder with cm_* internal names renamed as the rule does -> private/xn-metal-01 (all packs)"""
import hashlib, json, posixpath, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import numpy as np  # noqa: E402
import W24_convert as V, W24_extract as X, W24_race as R  # noqa: E402
from XN_char_fix_all import METAL_SPEC  # noqa: E402

PRIV = Path('D:/Games/Paldea/pc-agent-20261114/private')
REL, L3 = PRIV / 'w24/chars3g-rel-03', PRIV / 'xn-chars-all-03'
MOM_TRMMT = 'chara/model_tr/tr0880_mother/tr0880_00.trmmt'
MOM_DIR = 'ik_chara/model_uq/tr4113_00_motherxx'


def src(member):
    for root in [L3 / 'romfs'] + sorted(REL.glob('*/romfs')):
        if (root / member).is_file():
            return root / member
    raise FileNotFoundError(member)


def recolour(doc, vals0, valsk):
    """BaseColor*: + (sv_k - sv_0) (the converter writes SV's value, the iris fold adds a constant on top);
    ShadowingColorLayer<N>: x (new base / old base) of the same layer (the shadow rule is a ratio of the base);
    plain ShadowingColor (hair) stays: the hair shadow rule is a fixed neutral value."""
    n = 0
    for m in doc['Materials']:
        a, b = vals0.get(m['Name'], {}).get('vec', {}), valsk.get(m['Name'], {}).get('vec', {})
        have = {p['Name']: p for p in m.get('Vec4fParams', [])}
        for name, v0 in a.items():
            vk, p = b.get(name), have.get(name)
            if not vk or not p or not p.get('Value') or not name.startswith('BaseColor'):
                continue
            old = dict(p['Value'])
            p['Value'] = dict(old, **{c: max(0.0, old[c] + vk[c] - v0[c]) for c in 'XYZ'})
            n += 1
            sh = have.get('ShadowingColor' + name[len('BaseColor'):]) if name != 'BaseColor' else None
            if sh and sh.get('Value'):
                sh['Value'] = dict(sh['Value'], **{c: sh['Value'][c] * (p['Value'][c] / old[c] if old[c] > 1e-6 else 1.0)
                                                   for c in 'XYZ'})
                n += 1
    return n


def write(root, rows, member, raw):
    p = root / 'romfs' / member
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(raw)
    rows[member] = {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}


def mom(k, pm):
    raw = X.fetch('sv', [MOM_TRMMT])[MOM_TRMMT]
    cur, first = R.group_curves(raw, 'normal', 'color_skin')
    v0, _ = R.values(cur, first)
    vk, _ = R.values(cur, first + k)
    root = PRIV / f'xn-mom-tone-c{k}'
    assert not root.exists(), root
    rows, n = {}, 0
    for f in sorted(p.name for p in (L3 / 'romfs' / MOM_DIR).glob('*.trmtr')):
        member = f'{MOM_DIR}/{f}'
        doc = V.fb_json(src(member), pm.TRMTR)
        n += recolour(doc, v0, vk)
        write(root, rows, member, V.fb_bytes(doc, pm.TRMTR, f))
    (root / f'{root.name}.json').write_text(json.dumps({'files': {m: dict(r, pack='tr0880_mother-tr0880_00')
                                                                  for m, r in rows.items()},
                                                        'choice': k, 'built_on': 'xn-chars-all-03'}, indent=1))
    print(root, len(rows), 'files,', n, 'params')


def check(pm):
    cast = {v['folder']: v for v in json.load(open(PRIV / 'w24/cast.json'))}
    var = cast['tr0360_tanpan']['variants'][0]
    v0, _ = R.race_material_values(var, 'tr0360_00_race00')
    base = V.fb_json(src('ik_chara/model_uq/tr4088_00_tanpanxx/tr4088_00.trmtr'), pm.TRMTR)
    for k, tid in ((1, 4338), (2, 4339), (3, 4340)):
        vk, _ = R.race_material_values(var, f'tr0360_00_race0{k}')
        doc = json.loads(json.dumps(base))
        recolour(doc, v0, vk)
        ref = {m['Name']: {p['Name']: p.get('Value') for p in m.get('Vec4fParams', [])} for m in
               V.fb_json(src(f'ik_chara/model_uq/tr4088_00_tanpanxx/tr{tid}_00.trmtr'), pm.TRMTR)['Materials']}
        err, worst = 0.0, None
        for m in doc['Materials']:
            for p in m.get('Vec4fParams', []):
                r = ref.get(m['Name'], {}).get(p['Name'])
                if r and p.get('Value'):
                    e = max(abs(p['Value'][c] - r[c]) for c in 'XYZ')
                    if e > err:
                        err, worst = e, (m['Name'], p['Name'])
        print(f'race0{k}: max abs error {err:.4f} at {worst}')


def metal(pm):
    from VY_char_tex_names import new_name
    from VY_tex_names import rename
    import za_formats as zf
    root = PRIV / 'xn-metal-01'
    assert not root.exists(), root
    rows, rep = {}, {}
    for man_p in sorted(REL.glob('*/pack-manifest.json')):
        man = json.loads(man_p.read_text(encoding='utf-8'))
        if man.get('base'):
            continue
        key, new = man['key'], man['template']['path'].split('/')[-2][:-1]
        md = f'ik_chara/model_uq/{new}'
        svm = {}
        for sv in sorted({c[0] for c in man.get('v3_material_calls') or []}):
            if V.sv_path(sv).is_file():
                for m in V.fb_json(V.sv_path(sv), pm.TRMTR)['Materials']:
                    svm.setdefault(m['Name'], (sv, m))
        files = sorted({p.name for d in [L3 / 'romfs' / md, man_p.parent / 'romfs' / md] if d.is_dir()
                        for p in d.glob('*.trmtr')})
        for f in files:
            doc = V.fb_json(src(f'{md}/{f}'), pm.TRMTR)
            done = []
            for m in doc['Materials']:
                sv, s = svm.get(m['Name'], (None, None))
                mtl = next((t['File'] for t in (s or {}).get('Textures', []) if t['Name'] == 'MetallicMap'), None)
                slot = next((t for t in m.get('Textures', []) if t['Name'] == 'SpecularMaskMap'), None)
                if not mtl or slot is None or m['Name'] == 'eye':
                    continue
                local = mtl.rsplit('/', 1)[-1]
                if slot['File'] == local:
                    continue                                    # the rule already did it
                if '/' not in mtl and m.get('AlphaType') != 'Blend':
                    continue                                    # pack-local, opaque: rule's own case (skipped there for a reason)
                rel = posixpath.normpath(posixpath.join(posixpath.dirname(sv), mtl))
                if not V.sv_path(rel).is_file():
                    X.fetch('sv', [rel])
                raw_t = V.sv_path(rel).read_bytes()
                for on in [t.name for t in zf.Bntx(raw_t).textures if t.name.startswith('cm_')]:
                    nn = new_name(on, new[2:6]) or ('m' + new[2:6] + '_' + on[3:])[:len(on)]
                    raw_t = rename(raw_t, on, nn)
                member_t = f'{md}/{local}'
                if member_t not in rows:
                    write(root, rows, member_t, raw_t)
                    rows[member_t]['pack'] = key
                slot['File'] = local
                for p in m.get('FloatParams', []):
                    if p['Name'] in METAL_SPEC:
                        p['Value'] = METAL_SPEC[p['Name']]
                done.append(m['Name'] + ('(blend)' if m.get('AlphaType') == 'Blend' else '(shared)'))
            if done:
                write(root, rows, f'{md}/{f}', V.fb_bytes(doc, pm.TRMTR, f))
                rows[f'{md}/{f}']['pack'] = key
                rep.setdefault(key, {})[f] = done
    (root / 'xn-metal-01.json').write_text(json.dumps({'files': rows, 'built_on': 'xn-chars-all-03'}, indent=1))
    (root / 'xn-metal-01-report.json').write_text(json.dumps(rep, indent=1))
    print(root, len(rows), 'files,', len(rep), 'packs,', sum(len(v) for d in rep.values() for v in d.values()), 'materials')


if __name__ == '__main__':
    _, PM = V.toolkit()
    a = sys.argv[1:]
    if a[:1] == ['mom']:
        mom(int(a[1]), PM)
    elif a == ['check']:
        check(PM)
    elif a == ['metal']:
        metal(PM)
    else:
        print(__doc__)
