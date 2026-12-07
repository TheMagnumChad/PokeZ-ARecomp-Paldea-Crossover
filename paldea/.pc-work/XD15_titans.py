"""XD15: titan-scale-05 (titan-scale-04 + the battle-type wiring the intros need + Bombirdier's descent intro),
its Klawf proof twin xd-klawf-t06, and the cmd-25 Herba proof twin xd-klawf-h01 (host za-mh-82 placeholder).

Why 05: the game picks a boss intro from the battle-type row (event_battle_type s1, a file name under the fixed
prefix ik_demo/ee/m_bousou_cmn/), never from the species (W9_paldea_set.py header; w9-absol-t1rt-10's
romfs-reads.log reads m_pldt_08.trtml from row boss_pld_tera_08). Every served Titan boss row has
s13 = boss_pld_titan -> m_bousou_pm0718_010 (stock), so titan-scale-04's m_bousou_pm0962/0944/0986 are never read and
xd-klawf-t05 shows the stock intro. 05 adds:
  event_battle_type.bin   the group's file + boss_pld_titan_{klawf,orthworm,iron_treads,bombirdier} -> m_bousou_pm<dev>
  boss_btl_data_global    the group's file with the four phase-1 rows (spn_pld_titan_<k>_01) on those types; phase-2
                          rows (and Dondozo/Tatsugiri) stay on boss_pld_titan (SV plays no entrance in phase 2)
  m_bousou_pm0959.trtml   Bombirdier (no SV entrance clip): pm0718_010 with ATK raised DROP m at f69 (stock's
                          relative f69 move) and lowered DROP m over f88-208 with pm0718_100's landing ease, its own
                          roars kept (no once action: nothing in its served set to select)
Both tables are WHOLE files from the candidate group: the overlay wrapper refuses to mount if the group's copies
changed since the build (sha in the manifest).
usage: XD15_titans.py scale | spec | dry | check <plan> | run <plan>"""
import copy
import hashlib
import json
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True

import XD14_titans as X14  # noqa: E402

PRIV = X14.PRIV
SRC, OUT = PRIV / 'xd/titan-scale-04', PRIV / 'xd/titan-scale-05'
BT = 'ik_event/bin/event_battle_type/event_battle_type.bin'
BOSS = 'ik_event/bin/event_boss_battle_data/boss_btl_data_global.bin'
TYPES = {'klawf': 962, 'orthworm': 944, 'iron_treads': 986, 'bombirdier': 959}
DROP = 12.0
LANDING = X14.DEMO + 'm_bousou_pm0718_100.trtml'
T06, H01, HOST82 = 'xd-klawf-t06', 'xd-klawf-h01', 'za-mh-82'
HERBA = PRIV / 'xd/herba-grant-01'


def sha(b):
    return hashlib.sha256(b).hexdigest()


def bombirdier(donor, landing):
    import RT_hatch_timeline as R
    m = copy.deepcopy(donor)
    m[0] = [t for t in m[0] if t.get(0) != 'm_bousou_pm0718_10_roar01']
    for t in m[0]:
        for ln in t.get(2, []):
            ln[2] = [c for c in ln.get(2, []) if c.get(1) != 'Title/Message/ShowZigarudeBattleStartMessage']
    up = next(c for t, _, c in R.clips(m) if t.get(0) == 'ATK' and c.get(1) == 'GameObject/SetTranslation')
    x, y, z = R.pval(up, 'Translation')
    R.set_pval(up, 'Translation', (x, y + DROP, z))
    ease = next(R.pval(c, 'EasingType') for t, _, c in R.clips(landing)
                if t.get(0) == 'ATK' and c.get(1) == 'GameObject/SetTranslation' and c.get(2))
    down = copy.deepcopy(up)
    down[2], down[3] = 88, 208
    R.set_pval(down, 'Translation', (0.0, -DROP, 0.0))
    R.set_pval(down, 'EasingType', ease)
    atk = next(t for t in m[0] if t.get(0) == 'ATK' and t.get(5) == 2 and t.get(2))
    atk[2].append({0: '', 2: [down]})
    R.counts(m)
    body = R.build(R.parse(R.build(m)))
    X14.require(R.build(R.parse(body)) == body, 'Bombirdier timeline rebuild not stable')
    return body, dict(name='Bombirdier', frames=m[1], drop_m=DROP, window=[88, 208], ease=ease)


def tables(group):
    from W9_flat import guess
    from W9_flat_write import encode_guess
    raw_bt, raw_boss = (group / 'romfs' / BT).read_bytes(), (group / 'romfs' / BOSS).read_bytes()
    bt = guess(raw_bt, depth=8)
    items = bt['s0']['items']
    have = {r['s0'] for r in items}
    for k, dev in TYPES.items():
        X14.require(f'boss_pld_titan_{k}' not in have, f'battle type exists boss_pld_titan_{k}')
        items.append({'s0': f'boss_pld_titan_{k}', 's1': f'm_bousou_pm{dev:04d}'})
    bt['s0']['_vector_of_tables'] = len(items)
    boss = guess(raw_boss, depth=8)
    moved = {}
    for r in boss['s0']['items']:
        for k in TYPES:
            if r.get('s0') == f'spn_pld_titan_{k}_01':
                X14.require(r.get('s13') == 'boss_pld_titan', f'{r["s0"]} s13 {r.get("s13")}')
                r['s13'] = moved[r['s0']] = f'boss_pld_titan_{k}'
    X14.require(len(moved) == len(TYPES), f'phase-1 rows {moved}')
    out_bt, out_boss = encode_guess(bt), encode_guess(boss)
    X14.require(guess(out_bt, depth=8) == bt and guess(out_boss, depth=8) == boss, 'table readback')
    return {BT: out_bt, BOSS: out_boss}, {BT: sha(raw_bt), BOSS: sha(raw_boss)}, moved


def scale():
    import XD8_titan_scale3 as T3
    X14.require(not OUT.exists(), f'{OUT} exists')
    group = T3.xd_group()
    files, base, moved = tables(group)
    rel = f'{X14.DEMO}m_bousou_pm0959.trtml'
    body, info = bombirdier(X14.za_timeline(X14.DONOR), X14.za_timeline(LANDING))
    files[rel] = body
    for k, dev in TYPES.items():
        X14.require(f'{X14.DEMO}m_bousou_pm{dev:04d}.trtml' in files or
                    (SRC / 'romfs' / X14.DEMO / f'm_bousou_pm{dev:04d}.trtml').is_file(), f'intro for {k}')
    shutil.copytree(SRC, OUT)
    for r, b in files.items():
        t = OUT / 'romfs' / r
        t.parent.mkdir(parents=True, exist_ok=True)
        t.write_bytes(b)
    man = json.loads((SRC / 'manifest.json').read_text(encoding='utf-8'))
    man['intros'][rel] = info
    for r, b in files.items():
        man['files'][r] = {'size': len(b), 'sha256': sha(b)}
    man.update(variant='titan-scale-04 + battle-type rows per Titan (phase 1) + Bombirdier descent intro',
               base_layer=str(SRC), battle_tables_group=group.name, battle_tables_base=base, battle_types=moved)
    (OUT / 'manifest.json').write_text(json.dumps(man, indent=1), encoding='utf-8')
    print(json.dumps({'moved': moved, 'bombirdier': info, 'group': group.name}))


# ------------------------------------------------------------------ overlay keys (on the XD chain)
import XD12_shape as S  # noqa: E402  (XD chain: XD2 memory, XD8 titan_scale, XD9 ground/arrival, stock_shape key)

XD = S.XD
_overlay = XD.overlay


def overlay(value, overlay_romfs):
    value = dict(value)
    herba = value.pop('herba', False)
    state = _overlay(value, overlay_romfs)
    if value.get('titan_scale') == OUT.name:
        rec = json.loads((Path(overlay_romfs).parents[3] / 'vp-shared.json').read_text(encoding='utf-8'))
        group = Path(rec['candidates']['entry'])
        man = json.loads((OUT / 'manifest.json').read_text(encoding='utf-8'))
        for rel, want in man['battle_tables_base'].items():
            XD.require(sha((group / 'romfs' / rel).read_bytes()) == want,
                       f'XD15: group {group.name} {rel} changed since titan-scale-05 was built (rebuild 05)')
        state = dict(state, battle_types=man['battle_types'])
    if herba:
        src = HERBA / 'romfs'
        n = 0
        for p in (q for q in src.rglob('*') if q.is_file()):
            t = Path(overlay_romfs) / p.relative_to(src)
            XD.require(not t.exists(), f'XD15: two overlay writers for {t}')
            t.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(p, t)
            n += 1
        state = dict(state, herba=n)
    return state


XD.overlay = overlay


def plans():
    import XD2_klawf as XD2
    t = json.loads((HERE / 'XD14_xd-klawf-t05.json').read_text(encoding='utf-8'))
    t['label'] = T06
    t[XD.KEY] = dict(t[XD.KEY], titan_scale=OUT.name)
    h = dict(XD2.plans()['b02'], label=H01)
    h[XD.KEY] = dict(h[XD.KEY], herba=True, titan_scale='titan-scale-03d')   # XD8 needs a scale; 03d = l02's
    return {T06: t, H01: h}


SEE = {T06: ('xd-klawf-t06 = xd-klawf-t05 on titan-scale-05 (05 adds the battle-type rows that make the game read '
             'm_bousou_pm0962; t05 can only show the stock Zygarde-style intro). Expect about f9300-9750: Klawf high on '
             'the cliff face, walljumpdown, ~4 m drop, wallland onto the ground, then the fight. romfs-reads.log must '
             'list ik_demo/ee/m_bousou_cmn/m_bousou_pm0962.trtml (not m_bousou_pm0718_010). Fail: pm0718_010 read '
             '(row not served), Klawf floats or sinks after landing (clip rate 30 vs 60), stock roar instead of the chain '
             '(once_action_int 10 not selecting search01).'),
       H01: ('xd-klawf-h01 = xd-klawf-b06 (Klawf reward talk after the win, seed site-xd-klawf-won) with the herba-grant-01 '
             'rows mounted, on the host carrying XD12_tf_grant_anycaller.patch (placeholder za-mh-82: re-point to the '
             'real label). Expect: Arven herb talk, then game.log "[tf-open] resolved gift 2709" and the Sweet Herba '
             'Mystica in the Bag (capture after the talk). Fail: no tf-open line (host lacks the patch or cmd 25 '
             'never reached the resolver), line present but no Bag row (grant path).')}


def main():
    cmd = sys.argv[1]
    if cmd == 'scale':
        scale()
    elif cmd == 'spec':
        for label, p in plans().items():
            (HERE / f'XD15_{label}.json').write_text(json.dumps(p, indent=1), encoding='utf-8')
            base = 'XD14_xd-klawf-t05-spec.json' if label == T06 else 'XD12_xd-klawf-t04-spec.json'
            d = json.loads((HERE / base).read_text(encoding='utf-8'))
            d['label'] = label
            d['command'][2:] = [Path(__file__).as_posix(), 'run', (HERE / f'XD15_{label}.json').as_posix()]
            i = d['purpose'].find('Hidden, muted')
            d['purpose'] = (f'XD15 {label} on {HOST82 if label == H01 else d["env"]["VP_TEST_HOST"]} + pc6gc, VX shared '
                            'build + candidate_layers ' + json.dumps(p['candidate_layers']) + ' + XD overlay. '
                            + SEE[label] + ' ' + (d['purpose'][i:] if i >= 0 else ''))
            if label == H01:
                d['env'] = dict(d['env'], VP_TEST_HOST=HOST82)
            (HERE / f'XD15_{label}-spec.json').write_text(json.dumps(d, indent=1), encoding='utf-8')
            print(HERE / f'XD15_{label}-spec.json')
    elif cmd == 'dry':
        import XD8_titan_scale3 as T3
        for label, p in plans().items():
            d = Path('D:/Games/Paldea/temp/xd/xd15-dry') / label
            shutil.rmtree(d, ignore_errors=True)
            ov = d / 'data' / 'mods' / 'test-overlay' / 'romfs'
            ov.mkdir(parents=True)
            pin = json.loads(Path('D:/Games/Paldea/shared-build/current.json').read_text(encoding='utf-8'))
            (d / 'vp-shared.json').write_text(json.dumps({'pin': pin, 'candidates': {'entry': str(T3.xd_group())}}))
            try:
                st = XD.overlay(p[XD.KEY], str(ov))
                print(label, json.dumps({'files': sum(1 for f in ov.rglob('*') if f.is_file()),
                                         **{k: st.get(k) for k in ('titan_scale', 'titan_files', 'battle_types', 'herba',
                                                                   'memory')}}))
            finally:
                shutil.rmtree(d, ignore_errors=True)
    elif cmd == 'check':
        print(json.dumps(XD.static(json.loads(Path(sys.argv[2]).read_text(encoding='utf-8-sig')))))
    else:
        plan = json.loads(Path(sys.argv[2]).read_text(encoding='utf-8-sig'))
        status = XD.run(sys.argv[2])
        if status or plan['label'] != H01:
            raise SystemExit(status)
        log = (XD.QA / H01 / 'game.log').read_text(encoding='utf-8', errors='replace')
        XD.require('[tf-open] resolved gift 2709' in log, 'no "[tf-open] resolved gift 2709": cmd 25 did not resolve')
        print('herba: [tf-open] resolved gift 2709')


if __name__ == '__main__':
    main()
