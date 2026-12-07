"""XN round 24: route trainers (sealed W6T tf22 stage w6t-03-t1-f3-r2-tf22) as SV's own variant picks, with the
xn-chars-all-03 fixes in every pack. Nothing existing is edited:
  packs   pack set private/w24/chars3g-xna3full-01 = every chars3g-rel-03 pack hard-linked, each file all-03 ships
          linked from all-03 instead (manifest sha rewritten; all-03's new files added to the pack its json names)
  build   W24_sv_overlay.build('w6t', <tf22 stage>, rev v3) with W24_C3_OUT=chars3g-xna3full-01 and OO_overlay's
          tf22 alias_row (each pld_tr_ name row keeps its own alias) -> private/w24/sv-stages/xn-generic-variants-route-01
          (SV pick per trainer = CharacterCreationMaster entry -> race/outfit pack; else sha mod n, as the overlay does)
  table   trainer -> SV entry -> W24 key -> template id + all-03 coverage -> D:/Games/Paldea/temp/xn/route-variants.tsv
    XN_variants_route.py packs | build | table
  r26: XN_SET=<pack set> XN_ROUTE=<stage name> W24_C3_PIECES=1 build / table (pieces set; packs stays xna3full)"""
import json, os, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
os.environ['W24_C3_OUT'] = os.environ.get('XN_SET', 'chars3g-xna3full-01')   # r26: XN_SET=chars3g-xnpc-01 (pieces)
PRIV = Path('D:/Games/Paldea/pc-agent-20261114/private')
REL, L3, SET = PRIV / 'w24/chars3g-rel-03', PRIV / 'xn-chars-all-03', PRIV / 'w24' / os.environ['W24_C3_OUT']
BASE = PRIV / 'w6t-03-t1-f3-r2-tf22'
NAME = os.environ.get('XN_ROUTE', 'xn-generic-variants-route-01')    # r26: XN_ROUTE=xn-generic-variants-route-02


def packs():
    import hashlib
    assert not SET.exists(), SET
    doc = json.loads((L3 / 'xn-chars-all-03.json').read_text(encoding='utf-8'))['files']
    listed = {}
    mans = {}
    for mp in sorted(REL.glob('*/pack-manifest.json')):
        mans[mp.parent.name] = json.loads(mp.read_text(encoding='utf-8'))
        for rel in mans[mp.parent.name]['files']:
            listed.setdefault(rel, []).append(mp.parent.name)
    n_l3 = 0
    for key, man in mans.items():
        for rel in list(man['files']) + [m for m, r in doc.items() if r['pack'] == key and m not in listed]:
            src = (L3 / 'romfs' / rel) if rel in doc else (REL / key / 'romfs' / rel)
            t = SET / key / 'romfs' / rel
            t.parent.mkdir(parents=True, exist_ok=True)
            os.link(src, t)
            if rel in doc:
                man['files'][rel] = dict(man['files'].get(rel, {}), sha256=doc[rel]['sha256'], size=doc[rel]['bytes'])
                n_l3 += 1
        man['xn_layer'] = {'layer': 'xn-chars-all-03', 'source_set': 'chars3g-rel-03'}
        (SET / key / 'pack-manifest.json').write_text(json.dumps(man, indent=1), encoding='utf-8')
    for m, r in doc.items():                                   # every all-03 file landed with its bytes
        hits = [SET / k / 'romfs' / m for k in listed.get(m, [r['pack']])]
        assert all(hashlib.sha256(h.read_bytes()).hexdigest() == r['sha256'] for h in hits), m
    print(SET, len(mans), 'packs,', n_l3, 'all-03 files placed')


def build():
    argv = sys.argv[:]
    import OO_overlay as OO                                    # sets the tf22 generator flags + its alias_row
    sys.argv = argv
    if os.environ.get('W24_C3_PIECES') == '1':                # r26: pieces keys (hook, or installed here)
        import W24_convert3 as C3, XN_pieces
        if not getattr(C3, '_XN_PIECES', False):
            XN_pieces.install(C3)
    import W24_sv_overlay as O
    O.alias_row = OO.alias_row
    m = O.build('w6t', BASE, name=NAME, rev='v3')
    print(NAME, 'npcs', len(m['npcs']), 'sv-picked', len(m['sv_picked']), 'unconverted', len(m['unconverted']),
          'templates', len(m['templates']), 'files', len(m['files']))


def table():
    import collections
    import W24_race as R
    m = json.loads((PRIV / 'w24/sv-stages' / NAME / 'sv-manifest.json').read_text(encoding='utf-8'))
    tr = {t['npc']: t for t in json.loads((BASE / 'overlay/overlay-manifest.json').read_text())['trainers']}
    rep = json.loads((L3 / 'xn-chars-all-03-report.json').read_text(encoding='utf-8'))
    l3 = json.loads((L3 / 'xn-chars-all-03.json').read_text(encoding='utf-8'))['files']
    picks = R.load_picks()
    rows, cov = ['area\ttrainer\tSV entry\tW24 key\ttemplate\tpack exists\tall-03 (base fixes / variant material)'], collections.Counter()
    for npc, key in sorted(m['npcs'].items()):
        t = tr.get(npc, {})
        base = key.split('-race')[0]
        pm = json.loads((SET / key / 'pack-manifest.json').read_text()) if (SET / key / 'pack-manifest.json').is_file() else None
        a = rep.get(base, {}).get('applied', {})
        fixes = '+'.join(k for k, f in (('vis', 'visibility_meshes'), ('iris', 'mat_iris'), ('glint', 'mat_glint'),
                                        ('palm', 'mat_shadow'), ('eyes', 'eye_lookat')) if a.get(f))
        var_ok = 'base' if key == base else ('yes' if pm and all(r in l3 for r in pm['files'] if r.endswith('.trmtr')) else 'NO')
        cov[(fixes == 'vis+iris+glint+palm+eyes', var_ok)] += 1
        sp = picks.get(t.get('sv_id', ''), {}).get('entry', '-')
        rows.append(f"{t.get('sv_id', npc).split('_')[0]}\t{npc}\t{sp}\t{key}\t{m['templates'][key]}\t{bool(pm)}\t{fixes or '-'} / {var_ok}")
    out = Path('D:/Games/Paldea/temp/xn/route-variants' + ('' if NAME.endswith('-01') else '-' + NAME[-2:]) + '.tsv')
    out.write_text('\n'.join(rows) + '\n', encoding='utf-8')
    print(out, len(rows) - 1, 'trainers; coverage', dict(cov))


if __name__ == '__main__':
    {'packs': packs, 'build': build, 'table': table}[sys.argv[1]]()
