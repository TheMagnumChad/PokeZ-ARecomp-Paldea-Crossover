"""XN round 26: SV outfit pieces (masks, hats, bags, glasses) per variant for the W24 v3 converter. Opt-in
W24_C3_PIECES=1 (hook: XN_patches/W24_pieces.patch, the last lines of W24_convert3.py; needs W24_C3_OUT).

SV records (decoded statically 2026-12-04):
  * .ccdata race entry picks (part, set, [(group, choice)]) for every group it drives: color_*, vis_*, discard_*.
  * .trmmt set group {0 name, 2 first frame, 3 last frame, 4 {0 nested curve table}, 5 ?, 6 ?}; choice k is the
    curve value at frame (first + k). (color_* groups: first = 300 / 0, last = first + 3, what W24_race already
    uses; vis_* groups: 350..351, choice 0 = shown, 1 = hidden.)
  * vis_* curve table: root {1 [mesh {0 name, 5 {2 {0 track type u8, 1 track}}}]}; track type 3 = stepped bool:
    {0 [u16 key frames], 1 [u32 bit words]}, bit i = value from key i on.
    Track type 1 = constant bool {0 u8}. SV sometimes lists '<mesh>_lod1' with its own track (tr0620 cap: LOD1
    constant shown while LOD0/LOD2 switch); the port lets every LOD follow LOD0 so a hidden piece never pops in.
  * What SV draws for a mesh: the set's mesh flag (1025 shown / absent hidden), then each picked vis group's value.
    'Default' below = the set's mesh flag; vis_pieces --default reports whether that ever differs from choice 0.
  * discard_* groups drive DiscardMaskValue (SV's hair cut under hats). The converter gives every hair material
    Z-A's neutral black DiscardMaskMap, so a discard pick has nothing to cut in Z-A: counted, not converted.

Keys (W24_C3_PIECES=1): a template per distinct (colour, pieces). Existing keys keep their id and name; the base key
keeps only the entries whose pieces equal race00's; an entry no key draws correctly joins an existing key of the
same base with the same colour + pieces, else a new key '<base>-<race>' with id PIECES_BASE_ID + n (after the
two-part range 5100..5201), ordered by key name. Base and race packs get their entry's visibility in their .trmmt.

    XN_pieces.py keys [--twopart] [--hats]   dry key-table diff (pieces off vs on; every existing id kept)
    XN_pieces.py stage [src] [dst] [--dry] [--hats <set>]   xna3full -> chars3g-xnpc-01 (links + .trmmt, hats, cuts)
    XN_pieces.py verify [dst]                hashes, only recorded files differ, pieces and hair cuts drawn
    XN_pieces.py count                placements (route + DT towns) whose SV pick shows / hides a piece vs default
    XN_pieces.py default              classes where a vis group's choice 0 differs from the set's mesh flag
"""
import json
import os
import re
import struct
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
PIECES_BASE_ID = 5202
_VIS_CACHE = {}
_HOOKED = {}
HATS = os.environ.get('W24_C3_HATS') == '1'


def _table():
    import W24_extract  # noqa: F401  (puts the toolkit on sys.path)
    from za_trinity import Table
    return Table


def _raw(path):
    import W24_extract as X
    return X.fetch('sv', [path])[path]


def vis_groups(trmmt_path, set_name):
    """{group: {'first': f, 'last': l, 'meshes': {mesh: [(frame, bool)]}}} of the vis_* groups of one SV set."""
    k = (trmmt_path, set_name)
    if k in _VIS_CACHE:
        return _VIS_CACHE[k]
    T = _table()
    raw = _raw(trmmt_path)
    out = {}
    sets = [s for s in T.root(raw).tables(2) if s.string(0) == set_name] or T.root(raw).tables(2)[:1]
    for s in sets[:1]:
        for g in s.tables(3):
            if not g.string(0).startswith('vis_') or not g.has(4):
                continue
            st, n = g.table(4).vector(0)
            blob = raw[st:st + n]
            meshes = {}
            for m in T.root(blob).tables(1):
                if re.search(r'_lod\d$', m.string(0)):
                    continue                          # LOD shapes follow their LOD0 mesh (see overlay)
                tr = m.table(5).table(2) if m.has(5) and m.table(5).has(2) else None
                if tr is not None and tr.scalar(0, 'B') == 1:     # constant bool {0 u8}
                    meshes[m.string(0)] = [(0, bool(tr.table(1).scalar(0, 'B')))]
                    continue
                if tr is None or tr.scalar(0, 'B') != 3:
                    raise ValueError(f'{trmmt_path} {g.string(0)} {m.string(0)}: vis track type '
                                     f'{tr.scalar(0, "B") if tr else None}')
                u = tr.table(1)
                fs, fn = u.vector(0)
                bs, bn = u.vector(1)
                frames = struct.unpack_from(f'<{fn}H', blob, fs)
                words = struct.unpack_from(f'<{bn}I', blob, bs)
                meshes[m.string(0)] = [(f, bool(words[i // 32] >> (i % 32) & 1)) for i, f in enumerate(frames)]
            out[g.string(0)] = {'first': g.u32(2), 'last': g.u32(3), 'meshes': meshes}
    _VIS_CACHE[k] = out
    return out


def _step(keys, frame):
    v = keys[0][1]
    for f, b in keys:
        if f <= frame:
            v = b
    return v


def static_flags(trmmt_path, set_name):
    T = _table()
    sets = [s for s in T.root(_raw(trmmt_path)).tables(2) if s.string(0) == set_name] or \
        T.root(_raw(trmmt_path)).tables(2)[:1]
    return {e.string(0): e.has(1) and e.u32(1) != 0 for e in sets[0].tables(2)} if sets else {}


def entry_pieces(variant, entry):
    """{mesh: shown} for the meshes the entry's picked vis_* groups drive (SV's value at first + choice)."""
    import W24_race as R
    m = re.search(r'(race\d\d(?:_\d\d)?(?:_mask)?)$', entry)
    picks = R.race_entries(variant['ccdata']).get(m.group(1) if m else entry, [])
    parts = {p['name']: p for p in variant['parts']}
    out = {}
    for part, set_name, groups in picks:
        p = parts.get(part)
        if not p or not p.get('trmmt'):
            continue
        vg = vis_groups(p['trmmt'], set_name)
        for g, choice in groups:
            if g in vg:
                for mesh, keys in vg[g]['meshes'].items():
                    out[mesh] = _step(keys, vg[g]['first'] + choice)
    return out


def entry_sig(variant, entry):
    """The pieces an entry changes against the sets' mesh flags (the default SV draws): sorted ((mesh, shown))."""
    import W24_race as R
    m = re.search(r'(race\d\d(?:_\d\d)?(?:_mask)?)$', entry)
    sets = {p: s for p, s, _ in R.race_entries(variant['ccdata']).get(m.group(1) if m else entry, [])}
    static = {}
    for p in variant['parts']:
        if p.get('trmmt'):
            static.update(static_flags(p['trmmt'], sets.get(p['name'], p.get('mode') or 'normal')))
    return tuple(sorted((k, v) for k, v in entry_pieces(variant, entry).items() if static.get(k, True) != v))


def cut_values(variant, entry):
    """{material: DiscardMaskValue} of the entry's discard_* picks (SV's hair cut under a hat), non-zero only. SV discards
    a texel where its DiscardMaskMap value < DiscardMaskValue (crown ~0, lower hair ~0.8)."""
    import W24_race as R
    T = _table()
    m = re.search(r'(race\d\d(?:_\d\d)?(?:_mask)?)$', entry)
    parts = {p['name']: p for p in variant['parts']}
    out = {}
    for part, set_name, groups in R.race_entries(variant['ccdata']).get(m.group(1) if m else entry, []):
        p = parts.get(part)
        if not p or not p.get('trmmt'):
            continue
        raw = _raw(p['trmmt'])
        sets = [s for s in T.root(raw).tables(2) if s.string(0) == set_name] or T.root(raw).tables(2)[:1]
        first = {g.string(0): g.u32(2) for g in sets[0].tables(3)} if sets else {}
        for g, choice in groups:
            if g.startswith('discard_') and g in first:
                curves, _ = R.group_curves(raw, set_name, g)
                vals, _ = R.values(curves, first[g] + choice)
                for mat, d in vals.items():
                    v = d['float'].get('DiscardMaskValue')
                    if v:
                        out[mat] = round(float(v), 4)
    return out


def overlay(vis, pieces):
    """part_visibility's {shape key: shown} with an entry's pieces on top (LOD shapes follow their LOD0 mesh)."""
    C3 = _HOOKED.get('C3') or __import__('W24_convert3')   # the hooked module (may run as __main__)
    out = dict(vis)
    for mesh, shown in pieces.items():
        base = C3._shape_key(mesh)
        hit = [k for k in out if re.sub(r'_lod\d$', '', k) == base] or [base]
        for k in hit:
            out[k] = shown
    return out


def merged(base_manifest):
    """The base pack's .trmmt is the converter's merged form (composed classes); single SV models keep SV's own."""
    t = (base_manifest.get('compose') or {}).get('trmmt')
    return isinstance(t, dict) and t.get('mode') == 'w24h-merged'


# ------------------------------------------------------------------ converter hook
def install(C3):
    if getattr(C3, '_XN_PIECES', False):
        return
    if not C3.OUT_NAME or not C3.FIXED_MMT:
        raise ValueError('W24_C3_PIECES=1 needs REV 04 and W24_C3_OUT=chars3g-<new set>')
    if HATS and os.environ.get('W24_C3_PIECES') != '1':
        raise ValueError('W24_C3_HATS=1 needs W24_C3_PIECES=1 (SV shows or hides each hat per pick)')
    if HATS:                                          # compose the headwear part W24_convert2.sv_parts leaves out
        sv0 = C3.C2.sv_parts

        def sv_parts(variant):
            ps = sv0(dict(variant, parts=[dict(p, name='hdw*') if p['name'] == 'hdw' else p for p in variant['parts']]))
            return [dict(p, name='hdw') if p['name'] == 'hdw*' else p for p in ps]
        C3.C2.sv_parts = sv_parts
    if os.environ.get('W24_C3_HALFSIT') == '1':       # r30: Z-A NPC posture 3 (popActionId 13991) plays sit02_loop:
        a = C3.C2.ALIAS['sit02_loop']                 # carry SV's own halfsit01 there (no placement uses chairwait02)
        if a[0] != 'halfsit01_loop':
            C3.C2.ALIAS['sit02_loop'] = ['halfsit01_loop'] + a
    C3._XN_PIECES = True
    _HOOKED['C3'] = C3
    keys0, part_vis0, build_race0 = C3.keys, C3.part_visibility, C3.build_race
    C3._xn_part_vis0 = part_vis0
    memo = {}

    def keys():
        if 'k' in memo:
            return memo['k']
        out = keys0()
        races = C3._race_table()
        by_base = {}
        for k, row in out.items():
            by_base.setdefault(row['base'] or k, []).append(k)
        new = []
        for bkey, ks in by_base.items():
            if bkey not in races or not races[bkey]:
                continue
            v = out[bkey]['variant']
            csig = {r: sig for r, (e, sig) in races[bkey].items()}
            ent = {e: r for r, (e, sig) in races[bkey].items()}
            psig = {e: (entry_sig(v, e), tuple(sorted(cut_values(v, e).items())) if HATS else ()) for e in ent}
            # each existing key keeps the entries matching its first entry's colour + pieces
            homes = []
            for k in ks:
                rs = out[k]['variant']['races']
                if not rs:
                    continue
                head = next((e for e in rs if e.endswith(str(out[k]['race']))), rs[0]) if out[k]['race'] else rs[0]
                sig = (csig.get(ent.get(head)), psig.get(head))
                out[k]['variant'] = dict(out[k]['variant'], races=sorted(
                    e for e in rs if (csig.get(ent.get(e)), psig.get(e, sig[1])) == sig or e not in ent))
                out[k]['pieces'] = [list(x) for x in psig.get(head, ((), ()))[0]]
                out[k]['cut'] = dict(psig.get(head, ((), ()))[1])
                homes.append((sig, k))
            claimed = {e for k in ks for e in out[k]['variant']['races']}
            for e in sorted(ent):
                if e in claimed:
                    continue
                sig = (csig[ent[e]], psig[e])
                k = next((k for s, k in homes if s == sig), None)
                if k is None:
                    k = f'{bkey}-{ent[e]}'
                    if k in out:
                        k = f'{bkey}-{ent[e]}-p'
                    out[k] = {'char': out[bkey]['char'], 'variant': dict(v, races=[]), 'template_id': None,
                              'base': bkey, 'race': ent[e], 'pieces': [list(x) for x in psig[e][0]],
                              'cut': dict(psig[e][1])}
                    homes.append((sig, k))
                    new.append(k)
                out[k]['variant'] = dict(out[k]['variant'], races=sorted(out[k]['variant']['races'] + [e]))
        for n, k in enumerate(sorted(new)):
            out[k]['template_id'] = PIECES_BASE_ID + n
        ids = [r['template_id'] for r in out.values()]
        assert len(ids) == len(set(ids)), 'template id clash'
        memo['k'] = out
        return out

    def part_visibility(variant):
        vis, sets = part_vis0(variant)
        rs = sorted(variant.get('races') or [])
        head = next((e for e in rs if re.search(r'race00(_00)?$', e)), rs[0]) if rs else None
        return (overlay(vis, entry_pieces(variant, head)) if head else vis), sets

    def build_race(key, row):
        files, info = build_race0(key, row)
        rel = next(r for r in files if r.endswith('.trmmt'))
        T = _table()
        sets = T.root(files[rel]).tables(2)
        if merged(json.loads((C3.ROOT / row['base'] / 'pack-manifest.json').read_text(encoding='utf-8'))):
            vis, _ = part_visibility(row['variant'])
            shapes = [e.string(0) for e in sets[0].tables(2)]
            files[rel], hidden = C3.merged_trmmt(sets[0].strings(1)[0], shapes, vis)
            info['pieces'] = {'entry': row['variant']['races'][0], 'hidden': hidden}
        else:
            info['pieces'] = {'skipped': 'single SV model .trmmt (not the merged form)'}
        return files, info

    C3.keys, C3.part_visibility, C3.build_race = keys, part_visibility, build_race


# ------------------------------------------------------------------ reports
def _load_c3(pieces, twopart=False, out=None, hats=False):
    for m in ('W24_convert3', 'W24_race', 'W24_convert2'):
        sys.modules.pop(m, None)
    os.environ['W24_C3_PIECES'] = '1' if pieces else '0'
    os.environ['W24_C3_TWOPART'] = '1' if twopart else '0'
    global HATS
    HATS = hats
    os.environ['W24_C3_HATS'] = '1' if hats else '0'
    if out is None:                                   # own scratch key cache per mode (a cache is per set)
        os.environ['W24_C3_OUT'] = 'chars3g-xnpc-dry' + ('-tp' if twopart else '')
    if twopart:                                       # the two-part patch, applied to copies (make_patch.py)
        import importlib.util as iu
        for m in ('W24_race', 'W24_convert3'):
            spec = iu.spec_from_file_location(m, f'D:/Games/Paldea/temp/xn/patch/b/{m}.py')
            sys.modules[m] = iu.module_from_spec(spec)
            spec.loader.exec_module(sys.modules[m])
    import W24_convert3 as C3
    if pieces and not getattr(C3, '_XN_PIECES', False):
        install(C3)                                   # hook not applied yet: install directly (dry run)
    return C3


def cmd_keys(twopart, hats=False):
    off = _load_c3(False, twopart).keys()
    a = {k: r['template_id'] for k, r in off.items()}
    ra = {k: r['variant']['races'] for k, r in off.items()}
    C3 = _load_c3(True, twopart, hats=hats)
    full = C3.keys()
    b = {k: r['template_id'] for k, r in full.items()}
    moved = {k: (a[k], b.get(k)) for k in a if b.get(k) != a[k]}
    print('existing keys whose entry list changed:', sum(1 for k in a if k in b and k in ra and ra[k] != full[k]['variant']['races']))
    added = sorted((b[k], k) for k in b if k not in a)
    print('keys off', len(a), 'on', len(b), 'moved', len(moved), 'new', len(added),
          'new ids', added[0][0] if added else '-', '..', added[-1][0] if added else '-')
    out = Path('D:/Games/Paldea/temp/xn/pieces-keys' + ('-twopart' if twopart else '') + ('-hats' if hats else '') + '.tsv')
    out.write_text('key\ttemplate_id\tbase\trace\tentries\tpieces\tcut\n' + ''.join(
        f"{k}\t{r['template_id']}\t{r['base'] or ''}\t{r.get('race') or ''}\t{' '.join(r['variant']['races'])}\t"
        f"{json.dumps(r.get('pieces', []))}\t{json.dumps(r.get('cut', {}))}\n" for k, r in sorted(full.items(), key=lambda x: x[1]['template_id'])),
        encoding='utf-8')
    print(out.as_posix(), 'moved:', list(moved.items())[:5])


P = Path('D:/Games/Paldea/pc-agent-20261114/private/')


def _variants():
    cast = json.loads((P / 'w24/cast.json').read_text(encoding='utf-8'))
    var = {v['ccdata']: v for c in cast for v in c.get('variants', [])}
    return {e['entry']: var.get(e['ccdata']) for c in cast for e in c.get('entries', [])}


def _groups():
    """Route trainers (the xn-generic-variants-route-01 picks) and DT towns -> [SV entry]."""
    import W24_race as R
    picks = R.load_picks()
    sv = json.loads((P / 'w24/sv-stages/xn-generic-variants-route-01/sv-manifest.json').read_text(encoding='utf-8'))
    m = json.loads((P / 'w6t-03-t1-f3-r2-tf22/overlay/overlay-manifest.json').read_text(encoding='utf-8'))
    ids = {t['npc']: t['sv_id'] for t in m['trainers']}
    out = {'route trainers': [picks[ids[n]]['entry'] for n in sv['sv_picked'] if ids.get(n) in picks]}
    for name, rel, towns in (('Cabo Poco', 'dt-combined-a01', ('t01',)), ('Los Platos', 'dt-combined-a01', ('t02',)),
                             ('Mesagoza city', 'dt-mesagoza-city-a02', None), ('DT union', 'dt-combined-a01', None)):
        rows = json.loads((P / f'chatgpt/DT/{rel}/placements.json').read_text(encoding='utf-8'))
        out[name] = [r['appearance'] for r in rows if towns is None or r['town'] in towns]
    return out


def cmd_stage(src='chars3g-xna3full-01', dst='chars3g-xnpc-01', dry=False, hats=None):
    """Fast exact path for packs that exist: dst = every src pack hard-linked, only its .trmmt regenerated with the
    entry's pieces (the converter's own part_visibility + merged_trmmt; nothing after conversion edits a .trmmt).
    Self-check per pack: with pieces off the regenerated .trmmt is byte-identical to src's, else the run stops.
    hats=<set> (W24_C3_HATS): hat-class keys come from that set (converter rebuild with hdw composed, run with
    pieces on: its .trmmt must equal the regenerated one), and every key with a hair-cut pick gets XN_hats.bake."""
    import hashlib
    os.environ['W24_C3_OUT'], os.environ['W24_C3_EXTRA'] = dst, '1'
    C3 = _load_c3(True, out=dst, hats=bool(hats))
    T = _table()
    ks = C3.keys()
    S, D = P / 'w24' / src, P / 'w24' / dst
    H = P / 'w24' / hats if hats else None
    assert dry or not any(D.glob('*/pack-manifest.json')), f'{D} has packs already'   # keys.json cache is fine
    n = {'packs': 0, 'from hats set': 0, 'trmmt changed': 0, 'trmmt same': 0, 'single SV model (not merged)': 0,
         'no trmmt': 0, 'hair cut': 0}
    rows, cuts = [], []
    only = re.compile(os.environ.get('XN_PIECES_ONLY', ''))     # test subsets only (scratch dst)
    home = lambda k: H if H and (H / k / 'pack-manifest.json').is_file() else S  # noqa: E731
    for mp in sorted(S.glob('*/pack-manifest.json')):
        key = mp.parent.name
        if not only.search(key):
            continue
        K = home(key)
        n['from hats set'] += K is H
        man = json.loads((K / key / 'pack-manifest.json').read_text(encoding='utf-8'))
        row = ks[key]
        tid = row['template_id']
        bkey = row['base'] or key
        bman = json.loads((home(bkey) / bkey / 'pack-manifest.json').read_text('utf-8'))
        files_of = lambda r, K=K, key=key, bkey=bkey: (K / key / 'romfs' / r) if (K / key / 'romfs' / r).is_file()             else (home(bkey) / bkey / 'romfs' / r)  # noqa: E731
        rel = next((r for r in man['files'] if r.endswith(f'/tr{tid:04d}_00.trmmt')), None)
        new = {}
        if rel is None:
            n['no trmmt'] += 1
        else:
            old = (K / key / 'romfs' / rel).read_bytes()
            sets = T.root(old).tables(2)
            if merged(bman):
                shapes, trmtr = [e.string(0) for e in sets[0].tables(2)], sets[0].strings(1)[0]
                vis, _ = C3.part_visibility(row['variant'])
                b, hidden = C3.merged_trmmt(trmtr, shapes, vis)
                if K is H:
                    if b != old:
                        raise SystemExit(f'{key}: {hats} .trmmt is not the pieces .trmmt (rebuild without W24_C3_PIECES=1?)')
                else:
                    vis0, _ = C3._xn_part_vis0(row['variant'])
                    if C3.merged_trmmt(trmtr, shapes, vis0)[0] != old:
                        raise SystemExit(f'{key}: regenerated .trmmt (pieces off) differs from {src}: not the converter path')
                if b != old:
                    new[rel] = b
                    n['trmmt changed'] += 1
                    rows.append(f"{key}\t{tid}\t{' '.join(row['variant']['races'])}\t{' '.join(hidden)}")
                else:
                    n['trmmt same'] += 1
            else:
                n['single SV model (not merged)'] += 1
        if row.get('cut') and not dry:
            import XN_hats
            add, done = XN_hats.bake(K, key, man, bman, row['cut'], files_of)
            new.update(add)
            n['hair cut'] += bool(done)
            cuts.append(f"{key}\t{json.dumps(done)}")
        elif row.get('cut'):
            n['hair cut'] += 1
        n['packs'] += 1
        if dry:
            continue
        for r in sorted(set(man['files']) | set(new)):
            t = D / key / 'romfs' / r
            t.parent.mkdir(parents=True, exist_ok=True)
            if r in new:
                t.write_bytes(new[r])
                man['files'][r] = dict(man['files'].get(r, {}), sha256=hashlib.sha256(new[r]).hexdigest(), size=len(new[r]))
            else:
                os.link(K / key / 'romfs' / r, t)
        man['xn_pieces'] = {'source_set': K.name, 'pieces': row.get('pieces', []), 'cut': row.get('cut', {}),
                            'changed': sorted(new)}
        (D / key / 'pack-manifest.json').write_text(json.dumps(man, indent=1), encoding='utf-8')
    if H and not dry:
        missing = [k for k in ks if re.search(r'^tr06(2|3|4|5|6|7|8|9)' + B + 'd_', k) and not (H / k).is_dir()]
        assert not missing, f'hat-class keys missing from {hats}: {missing[:5]}'
    out = Path('D:/Games/Paldea/temp/xn/pieces-stage.tsv')
    out.write_text('key\ttemplate_id\tentries\thidden shapes\n' + '\n'.join(rows) + '\n', encoding='utf-8')
    if cuts:
        Path('D:/Games/Paldea/temp/xn/pieces-cuts.tsv').write_text(chr(10).join(cuts) + chr(10), encoding='utf-8')
    print(dst, 'dry' if dry else 'written', n, out.as_posix())


def cmd_verify(dst='chars3g-xnpc-01'):
    """Every dst pack against its own source set (xna3full, or the hats set for hat-class keys): same file list plus
    the files it records as changed, every file hashes to its manifest entry, every other file is the source's own
    (hard link); each changed .trmmt draws exactly the entry's pieces; each cut material samples a cut albedo on an
    alpha-tested material, and the cut albedo hides texels."""
    import hashlib
    import W24_convert as V1
    import XN_texbake as TB
    _, pm = V1.toolkit()
    T = _table()
    D = P / 'w24' / dst
    bad, n, absent, c = [], 0, set(), {'trmmt': 0, 'trmtr': 0, 'bntx': 0}
    for mp in sorted(D.glob('*/pack-manifest.json')):
        key = mp.parent.name
        man = json.loads(mp.read_text(encoding='utf-8'))
        xp = man['xn_pieces']
        S = P / 'w24' / xp['source_set']
        sman = json.loads((S / key / 'pack-manifest.json').read_text(encoding='utf-8'))
        changed = set(xp['changed'])
        if set(man['files']) != set(sman['files']) | changed:
            bad.append(f'{key}: file list')
        for rel, rec in man['files'].items():
            f = D / key / 'romfs' / rel
            if hashlib.sha256(f.read_bytes()).hexdigest() != rec['sha256']:
                bad.append(f'{key}: sha {rel}')
            if rel not in changed:
                if not os.path.samefile(f, S / key / 'romfs' / rel):
                    bad.append(f'{key}: unrecorded change {rel}')
                continue
            ext = rel.rsplit('.', 1)[-1]
            c[ext] = c.get(ext, 0) + 1
            if ext == 'trmmt':
                flags = {e.string(0): e.has(1) for e in T.root(f.read_bytes()).tables(2)[0].tables(2)}
                for mesh, shown in xp['pieces']:
                    hit = [k for k in flags if re.sub(r'_lod\d$', '', k) == mesh]
                    if not hit and shown:
                        absent.add(f'{key}: {mesh}')                # SV shows it, the composed model lacks it
                    elif any(flags[k] != shown for k in hit):
                        bad.append(f'{key}: {mesh} not {"shown" if shown else "hidden"}')
            elif ext == 'trmtr':
                for m in V1.fb_json(f, pm.TRMTR)['Materials']:
                    if m['Name'] not in xp['cut']:
                        continue
                    alb = next(t['File'] for t in m['Textures'] if t['Name'] == 'BaseColorMap')
                    sw = {v['Name']: v['Value'] for v in m['Shader'][0]['Values']}
                    tex = (f.parent / alb)
                    if sw.get('EnableAlphaTest') != 'True' or not tex.is_file() or                             (TB.decode(tex.read_bytes())[..., 3] < .5).mean() <= 0:
                        bad.append(f'{key}: cut {m["Name"]}')
        n += 1
    print(dst, n, 'packs; changed', c, ';', len(bad), 'problems', bad[:5], '| shown pieces not in the model:',
          len(absent), sorted(absent)[:4])
    return not bad


def cmd_count():
    import W24_race as R
    var = _variants()
    for name, entries in _groups().items():
        n = {'pieces differ from default': 0, 'differ from choice 0 count': 0, 'hair-cut pick': 0, 'no vis groups': 0}
        for e in entries:
            v = var.get(e)
            if not v:
                continue
            sig = entry_sig(v, e)
            n['pieces differ from default'] += bool(sig)
            m = re.search(r'(race\d\d(?:_\d\d)?(?:_mask)?)$', e)
            gs = [(g, c) for _, _, x in R.race_entries(v['ccdata']).get(m.group(1) if m else e, []) for g, c in x]
            n['differ from choice 0 count'] += any(not g.startswith('color_') and c for g, c in gs)
            n['hair-cut pick'] += any(g.startswith('discard_') and c for g, c in gs)
            n['no vis groups'] += not any(g.startswith('vis_') for g, _ in gs)
        print(f'{name}: {len(entries)} placements', n)


def cmd_default():
    """Every vis group mesh of every cast variant: set mesh flag vs choice-0 value."""
    seen, same, diff, ex = set(), 0, 0, []
    for v in {id(v): v for v in _variants().values() if v}.values():
        for p in v['parts']:
            if not p.get('trmmt') or (p['trmmt'], p.get('mode')) in seen:
                continue
            seen.add((p['trmmt'], p.get('mode')))
            st = static_flags(p['trmmt'], p.get('mode') or 'normal')
            for g, gv in vis_groups(p['trmmt'], p.get('mode') or 'normal').items():
                for mesh, keys in gv['meshes'].items():
                    if st.get(mesh, True) == _step(keys, gv['first']):
                        same += 1
                    else:
                        diff += 1
                        ex.append(f"{p['trmmt'].split('/')[-1]} {g} {mesh}")
    print('vis meshes where set flag == choice 0:', same, 'differ:', diff, ex[:6])


if __name__ == '__main__':
    mode = sys.argv[1]
    if mode == 'keys':
        cmd_keys('--twopart' in sys.argv, '--hats' in sys.argv)
    elif mode == 'stage':
        a = [x for x in sys.argv[2:] if not x.startswith('--')]
        h = sys.argv[sys.argv.index('--hats') + 1] if '--hats' in sys.argv else None
        a = [x for x in a if x != h]
        cmd_stage(*a[:2], dry='--dry' in sys.argv, hats=h)
    elif mode == 'verify':
        sys.exit(0 if cmd_verify(*[x for x in sys.argv[2:] if not x.startswith('--')][:1]) else 1)
    elif mode == 'count':
        cmd_count()
    elif mode == 'default':
        cmd_default()
