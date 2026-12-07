"""Verify staged move graphs and prepare the lead's isolated Wild Zone 1 replay."""
import json
from pathlib import Path
import re
import struct
import sys
from tempfile import NamedTemporaryFile

from AS_run_w18_mega import pokemon_codec
from BO_moves import IMAGES, MOD, PAIRS, PRIVATE, STAGE, TABLES, ZA_MOVES, CHILDREN
from BO_moves import digest, numbered, read_members, scalar, timeline, timeline_args
from verify_violet_academy_party_persistence import LAUNCHER, PREFIX, STRIDE, party_block
from W9_boss_build import T, za_table
from W9_flat import Buf, Schema
from W9_flat_write import encode
from za_academy_area_registry import SAVE_AUTH
from za_native_archive_audit import staged_main_path
from za_native_hotel_save_location_token import headers

QA = PRIVATE/'unified-za-qa'
SEED = QA/'stock-wild-target-01/save/save_0/main'
SEED_SHA = 'bd098bc06c631ec5f34f234e85effa2ef38df54ff214048da95c91c39701d6fc'
MANIFEST_SHA = 'ac5427e45f993ef43eb7bf4ccaa5aa4f74e62cafe205a32d74cb219aae9e4e96'
PLAN = Path(__file__).with_name('BO_battle_plan.json')
LABEL = 'bo-w20-z1a'


def verify_overlay():
    manifest = (STAGE/'overlay-manifest.json').read_bytes()
    assert digest(manifest) == MANIFEST_SHA
    report = json.loads(manifest)
    layers = {}
    for f in report['files']:
        k = f['logical_path']
        assert f['relative_file'] == f'mods/{MOD}/romfs/{k}' and '..' not in Path(k).parts
        raw = (STAGE/f['relative_file']).read_bytes()
        assert (len(raw),digest(raw)) == (f['size'],f['sha256'])
        layers[k] = raw
    assert set(layers) == {ZA_MOVES, *(v+'.bin' for v in TABLES.values()), *(timeline(i) for i,_ in PAIRS)}
    base = read_members(IMAGES['za'],list(report['za_sha256']))
    assert {k:digest(v) for k,v in base.items()} == report['za_sha256']
    sv = read_members(IMAGES['violet'],[ZA_MOVES])[ZA_MOVES]
    assert digest(sv) == report['source_sha256']
    source, original, main = map(numbered, (sv,base[ZA_MOVES],layers[ZA_MOVES]))
    all_rows = {}
    for k,stem in TABLES.items():
        schema = Schema(base[stem+'.bfbs'])
        before, after = (schema.decode(data[stem+'.bin'],enum_names=False)['values'] for data in (base,layers))
        assert after[:len(before)] == before and len(after)-len(before) == report['added_rows'][k]
        all_rows[k] = [g['root'][0] for g in after]
    def lookup(name,key):
        rows = {}
        for r in all_rows[name]:
            rows.setdefault(r[key],[]).append(r)
        return rows
    bullets = lookup('bullet_param','bulletId')
    attacks = lookup('attack_param','attackId')
    ai = lookup('waza_param','wazaId')
    personal = lookup('personal_waza_param','wazaID')
    assert len(main) == len(original) and set(main) == set(original)
    for i in original:
        assert scalar(main[i],1,'B') == (1 if i in dict(PAIRS) else scalar(original[i],1,'B'))
    effects = set()
    details = []
    for i,d in PAIRS:
        src = source[i]
        assert all(scalar(main[i],k,'B') == scalar(src,k,'B') for k in (2,4,5,6,7))
        args = [a for _,_,a in timeline_args(layers[timeline(i)])]
        tb = Buf(layers[timeline(i)])
        if (deps := tb.root().field_at(7)) is not None:
            vec = tb.deref(deps)
            effects.update(tb.string(vec+4+4*j) for j in range(tb.u('I',vec)))
        first = {a['BulletID'][0] for a in args if 'BulletID' in a}
        hits = []
        for ext in (0,1):
            row, = ai[i+1000*ext]
            p, = (r for r in personal[i] if r['extentionType']==ext)
            assert (row['hitPer'],p['power'],p['type'],p['damageType']) == (
                min(100,scalar(src,6,'B')),scalar(src,5,'B'),scalar(src,2,'B'),scalar(src,4,'B'))
            replace = {row[f'replaceBulletId{n}']:row[f'overwriteBulletId{n}'] for n in range(1,6)
                       if row[f'replaceBulletId{n}']>0}
            found, seen = set(), set()
            def visit(key):
                key = replace.get(key,key)
                if key in seen:
                    return
                seen.add(key)
                bullet, = bullets[key]
                attack, = attacks[bullet['attackId']]
                found.add(attack['wazaId'])
                if bullet['objectTemplatePath']:
                    effects.add(bullet['objectTemplatePath'])
                for elem in bullet['impactEffectParams'] or []:
                    if elem['impactEffectObjectPath']:
                        effects.add(elem['impactEffectObjectPath'])
                for field in CHILDREN:
                    if bullet[field]>0:
                        visit(bullet[field])
            for key in first:
                visit(key)
            assert found-{0} == {i+ext*1000}, (i,ext,found)
            hits.append(sorted(found))
        details.append({'move':i,'donor':d,'hit_ids':hits})
    # Object template handles resolve to numbered scene members, as in the stock W9 effect loader.
    paths = {k:[k, k.removesuffix('.trsot')+'_0.trsot'] for k in effects}
    assets = read_members(IMAGES['za'],sorted({p for pair in paths.values() for p in pair}),optional=True)
    assert all(any(p in assets for p in pair) for pair in paths.values()), [k for k,v in paths.items() if not set(v)&assets.keys()]
    return layers, dict(manifest_sha256=MANIFEST_SHA, checked_graphs=len(details)*2, moves=details,
                        stock_effect_members={k:digest(v) for k,v in sorted(assets.items())})


def contract():
    # The launcher's whole-file pin predates UI edits. Pin the actual stock party parser used here.
    text = LAUNCHER.read_text(encoding='utf8').split('static bool party_block(',1)[1].split('static void party_decrypt(',1)[0]
    assert digest(text.encode()) == '57817e42b1811936bfc4699f10307b908359925f2dfd76f89d88b04f2e82f5c8'
    pad = re.search(r'pad\[0x7F\] = \{([^}]+)',text)[1]
    widths = re.search(r'width\[18\] = \{([^}]+)',text)[1]
    key = re.search(r'if \(key == (0x[0-9A-F]+)\)',text)[1]
    return bytes(int(x,16) for x in re.findall('0x[0-9A-F]{2}',pad)), tuple(map(int,widths.split(','))), int(key,16)


def qa_party():
    raw = SEED.read_bytes()
    assert digest(raw) == SEED_SHA
    with staged_main_path().open('rb') as f:
        head = f.read(256)
    rodata = PRIVATE/'w9/za/main.rodata.bin'
    with rodata.open('rb') as f:
        f.seek(SAVE_AUTH-struct.unpack_from('<I',head,0x24)[0])
        auth = f.read(128)
    def sign(body):
        from hashlib import sha256
        return sha256(auth[:64]+body+auth[64:]).digest()
    assert len(auth)==128 and sign(raw[:-32])==raw[-32:]
    layout = contract()
    party = bytearray(party_block(raw,layout,complete_slots=True))
    h = headers(raw,layout,include_party=True)[1][layout[2]]
    body = bytearray(raw[:-32])
    op, seal = pokemon_codec()
    # Slot 1 leads the party. Slot 2 is the Floette already selected in the stock lock-on capture.
    for slot, known in enumerate(((591,577,446,583),(617,76,202,182))):
        offset = slot*STRIDE
        before = bytes(party[offset:offset+PREFIX])
        mon = op(before)
        assert mon is not None and struct.unpack_from('<4H',mon,0x72)==known
        struct.pack_into('<2H',mon,0x72,10,1)
        mon[0x7a:0x7c] = bytes((35,35))
        mon[0x7e:0x80] = bytes(2)
        # A resident level-3 Fletchling can predate the encounter overlay. Use low-level QA
        # companions so the first hit leaves a target for the second even on that save path.
        level, hp, *other = struct.unpack_from('<7H',mon,0x148)
        assert level==100 and hp==struct.unpack_from('<H',mon,0x8a)[0]
        qa_level = 3
        xp = (5*qa_level**3//4, qa_level**3)[slot]  # Diancie is Slow; Floette is Medium Fast.
        struct.pack_into('<I',mon,0x10,xp)
        hp = (hp-level-10)*qa_level//level + qa_level+10
        struct.pack_into('<H',mon,0x8a,hp)
        struct.pack_into('<7H',mon,0x148,qa_level,hp,*((s-5)*qa_level//level+5 for s in other))
        after = seal(mon)
        readback = op(after)
        assert readback is not None and readback[:6]+readback[8:] == mon[:6]+mon[8:]
        assert struct.unpack_from('<4H',readback,0x72)==(10,1,*known[2:])
        start = h.offset+offset
        body[start:start+PREFIX] = bytes(x^y^z for x,y,z in zip(body[start:start+PREFIX],before,after,strict=True))
        party[offset:offset+PREFIX] = after
    candidate = bytes(body)+sign(body)
    assert party_block(candidate,layout,complete_slots=True)==party and sign(candidate[:-32])==candidate[-32:]
    assert digest(SEED.read_bytes())==SEED_SHA
    return candidate


def qa_encounters():
    # Keep the native spawns and levels; a newly generated Fletchling gets room for repeat casts.
    schema, rows, original = za_table('encount')
    ids = []
    for group in rows['values']:
        for row in group['root']:
            if 'a0102' in row['id'] and row['devNo']==661:
                row['strengthenValue']['hp']=220
                ids.append(row['id'])
    assert ids
    out = encode(schema, rows)
    assert schema.decode(out,enum_names=False)==rows
    return T['encount']+'.bin',out,dict(source_sha256=digest(original),sha256=digest(out),changed_rows=len(ids))


def mount(value, data):
    assert value == 'scratch-pound'
    data = Path(data)
    assert data.resolve(strict=True)==QA/LABEL/'data'
    target = data.parent/'save/save_0/main'
    assert target.resolve(strict=True)==target and target.stat().st_nlink==1 and not target.samefile(SEED)
    assert digest(target.read_bytes())==SEED_SHA
    files, checks = verify_overlay()
    save = qa_party()
    path, encounters, modified = qa_encounters()
    files[path] = encounters
    mod = data/'mods'/MOD
    mod.mkdir(exist_ok=False,parents=True)
    (mod/'mod.json').write_text(json.dumps({'name':MOD,'version':'1','author':'BO'}))
    for k,v in files.items():
        dst = mod/'romfs'/k
        dst.parent.mkdir(parents=True,exist_ok=True)
        dst.write_bytes(v)
        assert dst.read_bytes()==v
    with NamedTemporaryFile(dir=target.parent,prefix='BO_',delete=False) as tmp:
        tmp.write(save)
        pending = Path(tmp.name)
    pending.replace(target)
    assert digest(SEED.read_bytes())==SEED_SHA and target.read_bytes()==save
    return dict(mode='scratch-pound',manifest_sha256=MANIFEST_SHA,graphs=checks['checked_graphs'],
                qa_save_sha256=digest(save),qa_encounter=modified)


def main():
    if sys.argv[1:]==['--check']:
        _, checks = verify_overlay()
        checks['seed_sha256'] = SEED_SHA
        checks['qa_seed_sha256'] = digest(qa_party())
        _, _, checks['qa_encounter'] = qa_encounters()
        out = STAGE.parent/'BO_checks.json'
        raw = (json.dumps(checks,indent=2)+'\n').encode()
        with NamedTemporaryFile(prefix='BO_',dir=out.parent,delete=False) as f:
            f.write(raw)
            pending = Path(f.name)
        pending.replace(out)
        assert out.read_bytes()==raw
        print(checks['checked_graphs'],'graphs,',len(checks['stock_effect_members']),'stock effects; QA seed',checks['qa_seed_sha256'])
        return 0
    assert len(sys.argv)==2 and Path(sys.argv[1]).resolve()==PLAN.resolve()
    import run_unified_za_qa as qa
    qa.LAYERS['bo_moves_ingredient'] = 'BO_check'
    status = qa.main(str(PLAN))
    if status:
        return status
    run = QA/LABEL
    names = {line.split()[0] for line in (run/'romfs-reads.log').read_text().splitlines() if line.strip()}
    expected = [ZA_MOVES, *(v+'.bin' for v in TABLES.values()), timeline(10), timeline(1)]
    frames = json.loads(PLAN.read_bytes())['capture_frames']
    photos = {n:digest((run/'data/build/frames'/f'frame_{n:05}.png').read_bytes()) for n in frames}
    missing = sorted(set(expected)-names)
    review = dict(missing_reads=missing, capture_sha256=photos, visual_review='pending',
                  require='Named wild lock; Scratch and Pound each animate, reduce target HP and enter cooldown.')
    (run/'BO_result.json').write_text(json.dumps(review,indent=2)+'\n',encoding='utf8')
    if missing:
        print('Incomplete move delivery. See BO_result.json in the private run.')
        return 1
    print('Move resources read. Review both lock-on hits in the private captures.')
    return 0


if __name__=='__main__':
    raise SystemExit(main())
