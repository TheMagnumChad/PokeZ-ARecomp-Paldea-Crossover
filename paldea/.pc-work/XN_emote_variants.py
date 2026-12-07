"""XN round 35: per-placement emote idle packs (Laugh / Cheer: the SV motions with no Z-A NPC action). Static.

A variant pack = the placement's own pack (base or race key) under a new template whose motion controller is a copy of
the base's with ONE resource changed: the stand-idle slot 00001_defaultwait01_loop.tranm names a new clip holding SV's
loop (same-length names, so the copied .tracn / .tracr stay valid byte-for-byte elsewhere):
  .tracn  <stem>_base.tracr -> <stem>_x<emo>.tracr          (the other 7 controller files stay the base's)
  .tracr  <stem>_00001_defaultwait01_loop.tranm -> <stem>_00001_xn<emo>01_loop_idle1.tranm
  clip    Cheer: the pack's own 00607_gesture01_loop.tranm (already SV cheer01_loop on this rig: file copy)
          Laugh: SV laugh01_loop baked exactly as the converter does (W24_convert2.baked, cc_base rig -> pack rig; raw
                 SV bytes when the pack plays its own SV set); proven per key by re-baking laugh01_start == slot 00579
  descr.  trsot / ccdatam / ccdata of the placement's key, stem swapped (as W24_convert3.build_race); ccdata names the
          new .tracn; a race key's model files are carried at their own paths (identical bytes to the race pack)
Packs go INTO the DT set (XN_EMOTE_SET, default chars3g-xnpc-01) as new key dirs '<key>-xn<emo>' only (refuses an
existing dir); manifest 'base' = the motion base key (DT v3 patch stages base + variant). Map for the DT hook:
D:/Games/Paldea/temp/xn/emote-packs.json {SV placement name: [source key, variant key, template id]}.
    XN_emote_variants.py            build in memory + proofs, print
    XN_emote_variants.py --stage    write the 7 packs + the map (slot job, after XN_slot-06)
Round 36, generic trainers (Ball): SV ballponpon01_loop (the waiting trainer's ball bounce) as the stand-idle of one
variant per generic key of the route stage (race keys too) whose SV set has the clip, template ids 5400+, packs into the W24
v3 set the -sv overlay reads (XN_BALL_SET, default W24_convert3.ROOT; route: chars3g-xna3full-01), map D:/Games/Paldea/temp/xn/ball-packs.json.
Not for Nemona (own-animation rule: her SV set has no ballponpon01). Hook: sv_swap() via the unapplied
XN_patches_r36/W24_sv_ball.patch, opt-in W24_SV_BALL_IDLE=1 (off = byte-identical overlay).
    XN_emote_variants.py --ball [--stage]
"""
import hashlib
import json
import os
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
W24 = Path('D:/Games/Paldea/pc-agent-20261114/private/w24')
SET = W24 / os.environ.get('XN_EMOTE_SET', 'chars3g-xnpc-01')
MAP = Path('D:/Games/Paldea/temp/xn/emote-packs.json')
BASE_ID = 5300
EMO = {'Laugh': ('lgh', 'laugh01_loop'), 'Cheer': ('chr', 'cheer01_loop'), 'Ball': ('bal', 'ballponpon01_loop')}
BALL_MAP, BALL_ID = Path('D:/Games/Paldea/temp/xn/ball-packs.json'), 5400
IDLE = '00001_defaultwait01_loop'


def sha(b):
    return hashlib.sha256(b).hexdigest()


def require(ok, why):
    if not ok:
        raise ValueError(why)


def placements():
    """Ready rows of emote-variants.tsv (XN_emote_map.py): [(SV name, emote, source key)]."""
    out = []
    for line in Path('D:/Games/Paldea/temp/xn/emote-variants.tsv').read_text(encoding='utf-8').splitlines()[1:]:
        f = line.split('\t')
        if f[3] in EMO and f[8] != 'missing SV clip':
            out.append((f[2], f[3], f[4].split(' (')[0]))
    return out


def man(key):
    return json.loads((SET / key / 'pack-manifest.json').read_text(encoding='utf-8'))


def rd(key, rel):
    return Path('\\\\?\\' + str(SET / key / 'romfs' / rel).replace('/', '\\')).read_bytes()


def clip(bkey, bm, emo, cache):
    """The idle clip bytes for (motion base key, emote) and its proof."""
    import W24_convert2 as C2
    import W24_secondary as S
    stem = bm['template']['path'].split('/')[-2][:9]
    new = bm['template']['path'].split('/')[-2][:-1]
    mot = f'ik_chara/motion_uq/{new}'
    sv_body = bm['motion']['sv_body']
    svc = cache.setdefault(sv_body, C2.controller_clips('sv', sv_body))
    if emo == 'Cheer':
        hit = next((a for a in C2.sv_action('00607_gesture01_loop') if a in svc), None)
        require(hit == 'cheer01_loop', f'{bkey}: gesture01_loop slot is not SV cheer01_loop ({hit})')
        return rd(bkey, f'{mot}/{stem}_00607_gesture01_loop.tranm'), 'copy of own SV cheer01_loop slot'
    want = EMO[emo][1]
    require(want in svc and 'laugh01_start' in svc, f'{bkey}: no SV {want} / laugh01_start in {sv_body}')
    have = rd(bkey, f'{mot}/{stem}_00579_laugh01.tranm')
    raw = lambda a: C2.V1.sv_path(svc[a]['tranm']).read_bytes()  # noqa: E731
    own = raw('laugh01_start') == have              # converter used the raw SV clip (own set or same rig)
    if own:
        loop = raw(want)
    else:
        sv_rig = cache.setdefault('rig', C2.rig_from_model('sv', 'chara/model_cc_base/model/cc_base.trmdl'))
        skl = f'ik_chara/model_uq/{new}/{stem}.trskl'
        ref = W24 / os.environ.get('XN_RIG_REF', 'chars3g-full-02') / bkey / 'romfs' / skl   # clips baked before a rig fix
        for raw_skl in [rd(bkey, skl)] + ([ref.read_bytes()] if ref.is_file() else []):
            char_rig = S.rig_of(raw_skl)
            start = C2.baked(sv_rig, char_rig, svc['laugh01_start']['tranm'], 'sv', 'svcc')
            if start == have:
                break
        require(start == have, f'{bkey}: re-baked laugh01_start != pack slot 00579 (pipeline differs; refusing)')
        loop = C2.baked(sv_rig, char_rig, svc[want]['tranm'], 'sv', 'svcc')
    return loop, f'SV {want} ' + ('raw like slot 00579 (proven equal)' if own else 'baked like slot 00579 (proven equal)')


def ball_rows():
    """Every generic key the route stage uses (XN_BALL_ROUTE, default xn-generic-variants-route-01; race keys too)
    whose SV body set has ballponpon01_loop; Nemona (tr0040) excluded: [(key, 'Ball', key)]."""
    import W24_convert2 as C2
    route = W24 / 'sv-stages' / os.environ.get('XN_BALL_ROUTE', 'xn-generic-variants-route-01') / 'sv-manifest.json'
    keys, sets, out = sorted(set(json.loads(route.read_text(encoding='utf-8'))['npcs'].values())), {}, []
    for k in keys:
        if k.startswith('tr0040_') or not (SET / k).is_dir():
            continue
        km = man(k)
        body = man(km.get('base') or k)['motion']['sv_body']
        if body and 'ballponpon01_loop' in sets.setdefault(body, C2.controller_clips('sv', body)):
            out.append((k, 'Ball', k))
    return out


def build(rows=None, base_id=BASE_ID):
    if rows is None:
        rows = placements()
        require(len(rows) == 7, f'ready placements {len(rows)} (want 7)')
    ids = {man(p.parent.name)['template']['id'] for p in [q.parent / 'pack-manifest.json' for q in SET.glob('*/romfs')]
           if p.is_file()}
    cache, packs, mp, n = {}, {}, {}, 0
    for name, emo, key in rows:
        code, _ = EMO[emo]
        vkey = f'{key}-xn{code}'
        km = man(key)
        bkey = km.get('base') or key
        bm = man(bkey) if bkey != key else km
        tid = base_id + n
        while tid in ids:
            tid += 1
        ids.add(tid)
        n = tid - base_id + 1
        bnew = bm['template']['path'].split('/')[-2][:-1]
        bstem, kstem = bnew[:9], km['template']['path'].split('/')[-2][:9]
        knew = km['template']['path'].split('/')[-2][:-1]
        rstem = f'tr{tid:04d}_00'
        rnew = rstem + knew[9:]
        require(len(rstem) == len(kstem) and len(rnew) == len(knew), f'{vkey}: name length')
        mot = f'ik_chara/motion_uq/{bnew}'
        files = {}
        # motion: new .tracn naming a new .tracr, the .tracr naming the new idle clip
        old_r, new_r = f'{bstem}_base.tracr', f'{bstem}_x{code}.tracr'
        old_c, new_c = f'{bstem}_{IDLE}.tranm', f'{bstem}_00001_xn{code}01_loop_idle1.tranm'
        require(len(old_r) == len(new_r) and len(old_c) == len(new_c), 'same-length names')
        tracn = rd(bkey, f'{mot}/{bstem}_base.tracn')
        require(tracn.count(old_r.encode()) == 1, f'{bkey}: .tracn names its .tracr {tracn.count(old_r.encode())}x')
        tracr = rd(bkey, f'{mot}/{old_r}')
        require(tracr.count(old_c.encode()) == 1, f'{bkey}: .tracr names the idle clip {tracr.count(old_c.encode())}x')
        files[f'{mot}/{bstem}_x{code}.tracn'] = tracn.replace(old_r.encode(), new_r.encode())
        files[f'{mot}/{new_r}'] = tracr.replace(old_c.encode(), new_c.encode())
        files[f'{mot}/{new_c}'], how = clip(bkey, bm, emo, cache)
        # descriptors: the placement key's own, stem swapped; ccdata names the new .tracn
        tso = km['template']['path'].removesuffix('.trsot') + '_0.trsot'
        cdm = f'ik_chara/savm_uq/{knew}/{knew}.ccdatam'
        cd = f'ik_chara/sav_uq/{kstem}/{kstem}.ccdata'
        full = lambda raw: raw.replace(kstem.encode(), rstem.encode())  # noqa: E731
        files[f'world/ik_obj_template/npc/{rnew}_/{rnew}_0.trsot'] = full(rd(key, tso))
        files[f'ik_chara/savm_uq/{rnew}/{rnew}.ccdatam'] = full(rd(key, cdm))
        old_n, new_n = f'{bnew}/{bstem}_base.tracn', f'{bnew}/{bstem}_x{code}.tracn'
        ccd = rd(key, cd)
        require(ccd.count(old_n.encode()) == 1, f'{key}: ccdata names the base .tracn {ccd.count(old_n.encode())}x')
        files[f'ik_chara/sav_uq/{rstem}/{rstem}.ccdata'] = ccd.replace(old_n.encode(), new_n.encode())
        for rel, raw in files.items():
            if rel.endswith(('.trsot', '.ccdatam')):
                require(kstem.encode() not in raw, f'{vkey}: source stem left in {rel}')
        if bkey != key:                                   # race key: carry its model files (identical bytes)
            for rel in km['files']:
                if not rel.endswith(('.trsot', '.ccdatam', '.ccdata')):
                    files[rel] = rd(key, rel)
        info = {'key': vkey, 'base': bkey, 'source_key': key, 'emote': emo, 'idle_clip': how, 'name': km['name'],
                'folder': km['folder'], 'version': km['version'],
                'template': {'id': tid, 'path': f'world/ik_obj_template/npc/{rnew}_/{rnew}.trsot', 'type': 'uq'},
                'files': {r: {'sha256': sha(b), 'bytes': len(b)} for r, b in files.items()}, 'native_verified': False}
        packs[vkey] = (files, info)
        mp[name] = [key, vkey, tid]
    return packs, mp


def stage(rows=None, base_id=BASE_ID, out=MAP):
    packs, mp = build(rows, base_id)
    for vkey in packs:
        require(not (SET / vkey).exists(), f'{SET / vkey} exists')
    for vkey, (files, info) in packs.items():
        for rel, raw in files.items():
            t = Path('\\\\?\\' + str(SET / vkey / 'romfs' / rel).replace('/', '\\'))
            t.parent.mkdir(parents=True, exist_ok=True)
            with open(t, 'xb') as f:
                f.write(raw)
        (SET / vkey / 'pack-manifest.json').write_text(json.dumps(info, indent=1), encoding='utf-8')
    require(not out.exists(), f'{out} exists')
    out.write_text(json.dumps({'set': SET.name, 'placements': mp}, indent=1), encoding='utf-8')
    return mp


def dt_swap(mapped, packs, cast, doc=None):
    """DT resolve() hook (XN_patches_r35/DT_emote.patch, opt-in DT_SV_EMOTE_PACKS=1): the listed SV placements take
    their emote variant pack; every other row is returned unchanged."""
    doc = doc or json.loads(MAP.read_text(encoding='utf-8'))
    require(doc['set'] == cast.ROOT.name, f"emote packs were built in {doc['set']}, DT uses {cast.ROOT.name}")
    out, n = [], 0
    for r in mapped:
        hit = doc['placements'].get(r.get('name'))
        if hit:
            src, vkey, tid = hit
            require(r['key'] == src, f"{r['name']}: DT key {r['key']} != emote source {src}")
            pm = json.loads((cast.ROOT / vkey / 'pack-manifest.json').read_bytes())
            require(pm['template']['id'] == tid and pm['version'] == cast.VERSION, f'{vkey}: pack/template mismatch')
            packs[vkey] = pm
            r = dict(r, key=vkey, template_id=tid)
            n += 1
        out.append(r)
    print('XN emote packs:', n, flush=True)
    return out


def sv_swap(key, tid, root, doc=None):
    """W24_sv_overlay hook (XN_patches_r36/W24_sv_ball.patch, opt-in W24_SV_BALL_IDLE=1): a trainer key with a
    staged ball-bounce variant in the overlay's own pack root takes it; anything else is returned unchanged."""
    doc = doc or json.loads(BALL_MAP.read_text(encoding='utf-8'))
    require(doc['set'] == Path(root).name, f"ball packs were built in {doc['set']}, the overlay reads {Path(root).name}")
    hit = doc['placements'].get(key)
    if not hit:
        return key, tid
    pm = json.loads((Path(root) / hit[1] / 'pack-manifest.json').read_bytes())
    require(pm['template']['id'] == hit[2] and pm['source_key'] == key, f'{hit[1]}: pack/template mismatch')
    return hit[1], hit[2]


def ball_set():
    import W24_convert3 as C3
    return W24 / os.environ.get('XN_BALL_SET', C3.ROOT.name)


if __name__ == '__main__':
    if sys.argv[1:2] == ['--ball']:
        SET = ball_set()
        rows = ball_rows()
        if sys.argv[2:] == ['--stage']:
            print(json.dumps(stage(rows, BALL_ID, BALL_MAP)))
        else:
            packs, mp = build(rows, BALL_ID)
            print(SET.name, len(rows), 'trainer keys')
            for v, (f, i) in packs.items():
                print(i['template']['id'], v, len(f), 'files;', i['idle_clip'])
    elif sys.argv[1:] == ['--stage']:
        print(json.dumps(stage()))
    else:
        packs, mp = build()
        for v, (f, i) in packs.items():
            print(i['template']['id'], v, len(f), 'files;', i['idle_clip'])
