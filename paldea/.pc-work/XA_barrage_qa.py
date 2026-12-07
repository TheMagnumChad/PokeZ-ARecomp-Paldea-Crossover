"""XA (r21): QA-ONLY Star Barrage proof layer + spec on the default host (za-mh-75), twin of vhn-104zd. Static.

Why the court and not Segin: every VH shared-build run arrives at the Cabo Poco court (travel_position is part of the
sealed overlay key), so the base gate is out of reach without a new overlay. The data path under test is
location-free (rows key on spawner object names), so the proof uses XR's zoo ring around the arrival (xr-zoo-02:
14 single-Pokemon spawners spn_bt_99000000000001..14, Lv5) as the "yard":
  * TEST start: the first ring KO starts the attempt (sets ACTIVE, KO=1, cmd 108 600 s): the real flow starts from
    "Bring it on!" (XA_barrage_rows2.apply on UT/XS stages); UT's menu itself is UT's own spec.
  * TEST quota 3 (the real set is quota 30, built by XA_barrage_rows2.check): KO 1/2/3 write FEVT_XA_XAQA_TEST_KO_n
    and show a stock sub-113 HUD line ("10/20/30 seconds left" text used only as a visible marker); KO 3 sets CLEAR and
    stops the clock (109). NOTICE_TIME 590 / 540 write FEVT_XA_XAQA_TEST_T590 / T540 (clock running, 10 s / 60 s in).
  * names (QA base 'xaqa'): FEVT_UT_XAQA_RUSH_ACTIVE/CLEAR/TIMER (system_flag), TEMP_WORK_UT_XAQA_KO (temp_work).
Stack resolution (VX first-wins): last VH_EXTRA layer > vhn-g-84f11e411e overlay > shared mods by name > stock.

  python -B XA_barrage_qa.py build      -> private/xa-barrage-qa-01 (layer json + romfs) and the plan + spec
  python -B XA_barrage_qa.py readback RUN_DIR   -> verdict from game.log [var] lines (+ captures listed for the lead)
"""
import hashlib
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True
import XA_barrage_rows2 as R  # noqa: E402

PRIV = Path('D:/Games/Paldea/pc-agent-20261114/private')
VH = Path('D:/Games/Paldea/temp/vh')
SNAP = VH / 'snap-84f11e411e'
TWIN = 'vhn-104zd'
LABEL = 'vhn-111xb'
LAYER = PRIV / 'xa-barrage-qa-01'
OVERLAY = PRIV / 'vp-overlays/vhn-g-84f11e411e/romfs'
STORE = Path('D:/Games/Paldea/shared-build/store')
BASE = 'xaqa'
RING = [f'spn_bt_99{i:012d}' for i in range(1, 15)]
TEST = dict(quota=3, notices=(590, 540))
MARK = ('sub_113', 'chara_001_ob_n', ['msg_Ev_sub_113_100_talk_10', 'msg_Ev_sub_113_100_talk_20',
                                      'msg_Ev_sub_113_100_talk_30'])
SETTER = '70009d0114'
WINDOW = (9500, 10900)            # <= 1400 frames: arrival + first KOs + T590; VH_PROFILE=a:b moves it (VQ73)


def extras(env):
    out = []
    for item in filter(None, env['VH_EXTRA'].split(';')):
        jp, _, variant = item.partition('|')
        doc = json.loads(Path(jp).read_bytes())
        rows = doc['variants'][variant] if variant else doc['files']
        root = Path(jp).parent / variant / 'romfs' if variant else Path(jp).parent / 'romfs'
        out.append((root, rows))
    return out


def effective(member, env):
    import W6C_build as b
    for root, rows in reversed(extras(env)):
        if member in rows:
            return (root / member).read_bytes(), f'extra {root}'
    if (OVERLAY / member).is_file():
        return (OVERLAY / member).read_bytes(), 'overlay vhn-g-84f11e411e'
    mods = json.loads(Path('D:/Games/Paldea/shared-build/current.json').read_bytes())['mods']
    for name in sorted(mods):                                   # VX: name order, first wins
        p = Path(mods[name]) / 'romfs' / member
        if p.is_file():
            return p.read_bytes(), f'shared {Path(mods[name]).name}'
    return b._za(member), 'stock'


def qa_rows():
    """Test-only rows on top of XA_barrage_rows2's test set: first KO starts the attempt; HUD markers per KO."""
    n = R.names(BASE)
    _, extra = R.rows(BASE, RING, 'XA_UNUSED_MENU', 0, test=TEST)
    marks = R.test_flags(BASE, TEST)
    hud = [{'code': 32, 'params': [MARK[0], label, 'TRUE', MARK[1], '3']} for label in MARK[2]]
    for r in extra:
        if r['kind'] != R.KIND_DEPLETION:
            continue
        for br in r['branches']:
            for k, mark in enumerate(marks[:TEST['quota']]):
                if any(c.get('params') == [mark, 'TRUE'] for c in br['cmds'][0]):
                    br['cmds'][0].append(hud[k])
        start = {'conds': [R._c('flag_condition', 2, [n['active']]), R._c('flag_condition', 2, [n['clear']])],
                 'cmds': [[R._set(n['active']), {'code': R.SET_WORK, 'params': [n['ko'], '1']},
                           {'code': R.TIMER, 'params': ['600', n['timer']]}, R._set(marks[0]), hud[0]]]}
        r['branches'].insert(0, start)
        # count 0 -> 1 is now the start branch; the at(0) branch can never match (KO is 1 after start) but is harmless
    return extra


def build():
    import W6C_trigger as trigger
    from unittest.mock import patch
    with patch.object(sys, 'argv', [sys.argv[0], '--stock', '--doubles', 'singles', '--tf7']):
        import W6T_trainers  # noqa: F401
    spec0 = json.loads((VH / f'{TWIN}-spec.json').read_bytes())
    plan0 = json.loads((SNAP / f'{TWIN}.json').read_bytes())
    env = spec0['env']
    if (LAYER).exists() or (SNAP / f'{LABEL}.json').exists() or (VH / f'{LABEL}-spec.json').exists():
        raise SystemExit('outputs exist (fresh label / layer only)')
    raw_t, src_t = effective(R.TRIGGER, env)
    raw_f, src_f = effective(R.SYSTEM_FLAG, env)
    raw_w, src_w = effective(R.TEMP_WORK, env)
    rows = qa_rows()
    old = trigger.rows(raw_t)
    if any(r['kind'] == R.KIND_DEPLETION and r['params'] and r['params'][0] in RING for r in old):
        raise ValueError('ring spawner already has a depletion row')
    trig = trigger.append(raw_t, rows)
    assert trigger.rows(trig)[-len(rows):] == rows
    n = R.names(BASE)
    flags, work = R.register(raw_f, raw_w, BASE, [n['active'], n['clear'], *R.test_flags(BASE, TEST)])
    files = {}
    for member, body in ((R.TRIGGER, trig), (R.SYSTEM_FLAG, flags), (R.TEMP_WORK, work)):
        p = LAYER / 'romfs' / member
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(body)
        files[member] = {'sha256': hashlib.sha256(body).hexdigest(), 'bytes': len(body)}
    doc = {'src': 'XA_barrage_qa.py', 'note': 'TEST ONLY. Star Barrage data path on the zoo ring (quota 3, first KO '
           'starts the 600 s clock). Stack after xr-zoo-02; never ship.', 'files': files,
           'based_on': {R.TRIGGER: src_t, R.SYSTEM_FLAG: src_f, R.TEMP_WORK: src_w}, 'rows_added': len(rows)}
    (LAYER / 'xa-barrage-qa-01.json').write_text(json.dumps(doc, indent=1), encoding='utf-8')
    from W9_fight_input import fight_block
    boot = plan0['input'].split(',')[:7]
    fight, caps, end = fight_block(9400, 19)
    plan = dict(plan0, label=LABEL, stop_frame=17200, input=','.join(boot + fight),
                capture_frames=sorted({9300, *caps[1::3][:16], 17100}), function_profile_var=[*WINDOW, SETTER],
                purpose=PURPOSE)
    spec = dict(spec0, label=LABEL, purpose=PURPOSE,
                command=[spec0['command'][0], '-B', str(SNAP / 'run2.py').replace('/', '\\'), str(SNAP / f'{LABEL}.json')],
                env=dict(env, VH_EXTRA=env['VH_EXTRA'] + ';' + (LAYER / 'xa-barrage-qa-01.json').as_posix()))
    (SNAP / f'{LABEL}.json').write_text(json.dumps(plan, indent=1), encoding='utf-8')
    (VH / f'{LABEL}-spec.json').write_text(json.dumps(spec, indent=1), encoding='utf-8')
    return {'layer': doc['based_on'], 'rows': len(rows), 'stop': 17200, 'captures': len(plan['capture_frames'])}


PURPOSE = ('XA Star Barrage data-path proof (TEST ONLY, quota 3) on za-mh-75, twin of vhn-104zd + xa-barrage-qa-01: '
           'the zoo ring at the court arrival is the yard. Pass: (1) each ring KO writes FEVT_XA_XAQA_TEST_KO_n once, '
           'in order, never without a KO in the captures (despawn/capture do not count); (2) cmd 108 600 s runs: '
           'FEVT_XA_XAQA_TEST_T590 is written ~600 frames after KO 1 and the "seconds left" HUD markers show; '
           '(3) rows in trigger_map_t2 fire in p1_wrlv; (4) registered flags/temp work hold: KO 3 writes CLEAR. '
           'Log: [var] f<frame> g 700610df00 ... hash <fnv> inside the profile window; set VH_PROFILE to move it.')


def readback(run):
    from W7S_beat1 import fnv
    n = R.names(BASE)
    want = R.test_flags(BASE, TEST) + [n['active'], n['clear'], n['timer']]
    log = (Path(run) / 'game.log').read_text(encoding='utf-8', errors='replace')
    seen = {f: [int(x) for x in re.findall(rf'^\[var\] f(\d+) g 700610df00 lr \S+ hash {fnv(f):016x}\b', log, re.M)]
            for f in want}
    ko = [seen[m] for m in R.test_flags(BASE, TEST)[:TEST['quota']]]
    order = all(a and b and a[0] < b[0] for a, b in zip(ko, ko[1:]) if a and b)
    return {'writes': seen, 'ko_once_each': all(len(k) <= 1 for k in ko), 'ko_in_order': order,
            'clock_notice_t590': bool(seen[f'FEVT_XA_{BASE.upper()}_TEST_T590']),
            'note': 'writes outside the profile window are not logged; judge the rest from captures'}


if __name__ == '__main__':
    if sys.argv[1:2] == ['build']:
        print(json.dumps(build()))
    elif sys.argv[1:2] == ['readback'] and len(sys.argv) == 3:
        print(json.dumps(readback(sys.argv[2]), indent=1))
    else:
        raise SystemExit(__doc__)
