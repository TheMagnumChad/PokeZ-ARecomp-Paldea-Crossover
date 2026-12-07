"""W25 lead replay: mount DK + the W25 gym-test stage on a private Lumiose copy, run, check the saved flags.

Layer 'w6t_ingredient' (run_unified_za_qa): DK_run.mount (W4 -> W12 -> W6T -> DK) then the W25 files over DK's
copies (each must still carry DK's digest), the w25_gym bank, and the W6C Fix 5 court-container link on every
patched p1_wrld root. Outcome: the authenticated private save must hold the expected flags.

  W25_run.py --stock --doubles skip --w12 03b --run <control.json>
  W25_run.py --stock --doubles skip --w12 03b --specs [--offset K]   (writes the four W25 controls + slot specs)
  W25_run.py --stock --doubles skip --w12 03b --dry-check <control.json>

Static here: nothing is launched by this file except through the lead's slot runner.
"""
import argparse
import json
import math
import os
import struct
from pathlib import Path

import DK_run
import W25_gym_tests as g
from DK_league import B, cl, w

HERE = Path(__file__).resolve().parent
PY = 'C:/Users/sjbel/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe'
EVENT_BLOCK, SYSTEM_BLOCK = 0x58505c5e, 0xed6f46e7


def stage_for(value):
    root = g.stage_root(value['league_profile'], value['w25_gate'], value['w25_layout'])
    if value.get('et_combined'):
        root = w.PRIVATE / ('chatgpt/ET/r1' + (w.TALK_SUFFIX if w.TF20 else '')) / (value['league_profile'] + '-' + value['w25_gate'])
    raw = g._long(root / 'manifest.json').read_bytes()
    if w.sha(raw) != value['w25_sha256']:
        raise ValueError('W25 stage identity changed')
    m = json.loads(raw)
    for k, e in m['files'].items():
        body = g._long(root / 'romfs' / k).read_bytes()
        if (len(body), w.sha(body)) != (e['bytes'], e['sha256']):
            raise ValueError(f'W25 staged file changed: {k}')
    return root, m


def mount(value, data):
    root, m = stage_for(value)
    dk_raw = (g.dk.STAGES / value['league_profile'] / 'manifest.json').read_bytes()
    if w.sha(dk_raw) != m['dk_manifest_sha256'] or value['league_sha256'] != m['dk_manifest_sha256']:
        raise ValueError('W25 was built on a different DK release')
    base = DK_run.mount(value, data)
    romfs = Path('\\\\?\\' + str(Path(data).resolve() / 'mods' / m['base_mod'] / 'romfs'))
    for k, e in m['files'].items():
        target = romfs / k
        composed = False
        if e['dk']:
            if w.sha(target.read_bytes()) != e['dk']:
                raise ValueError(f'Expected DK\'s copy before W25: {k}')
        elif w.TF20 and k.endswith('/event_ik.blua') and 'w25c' in m and target.exists():
            # IR: from -tf20 the W6T base mod ships event_ik (W6C menus); W25b composed those menus into the staged
            # copy, so it replaces exactly that base member (a private copy) and nothing else.
            lower = json.loads((w.OVERLAY / 'overlay-manifest.json').read_bytes())['files'][k]['sha256']
            if target.stat().st_nlink != 1 or w.sha(target.read_bytes()) != lower:
                raise ValueError(f'Expected the W6T base copy before W25: {k}')
            composed = True
        elif target.exists():
            if ('course' in m and (m['stage'].startswith('dz-glaseado-') or value.get('et_combined')) and k.startswith('field_graphic/')
                    and w.sha(target.read_bytes()) == e['sha256']):
                continue  # W4 may already mount this SV marker texture.
            raise ValueError(f'Unexpected existing file under W25: {k}')
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open('wb' if e['dk'] or composed else 'xb') as out:
            out.write(g._long(root / 'romfs' / k).read_bytes())
    import W4_scene_write as W
    roots = []
    for r in base['w6t']['roots_patched']:
        path = Path('\\\\?\\' + str(Path(data).resolve() / r['file']))
        s = W.parse(path.read_bytes())
        if B.COURT_CONTAINER_LINK not in s['deps']:
            s['objects'].append(W.subscene(B.COURT_CONTAINER_LINK))
            s['deps'].append(B.COURT_CONTAINER_LINK)
            body = W.write(s)
            if W.parse(body) != s:
                raise ValueError('root did not read back')
            path.write_bytes(body)
        roots.append(r['file'])
    return dict(mode='w25-gymtests', dk=base, stage=m['stage'], files=len(m['files']), court_container_roots=roots)


def flags_in(raw, layout):
    import za_native_hotel_save_location_token as records

    def payload(key):
        _, headers = records.headers(raw, (*layout[:2], key), include_party=True, minimum_party_width=0x8000)
        h = headers[key]
        return records.small_payload(raw, key, h, layout[0])
    on = set()
    for key in (EVENT_BLOCK, SYSTEM_BLOCK):
        on |= {h for h, v in struct.iter_unpack('<QB7x', payload(key)) if v == 1}
    return on


def run(path):
    from hashlib import sha256
    import run_unified_za_qa as qa
    from AS_run_w18_mega import QA, SAVE_MAIN, read_source
    from BO_check import SAVE_AUTH, contract, staged_main_path

    plan = json.loads(Path(path).read_bytes())
    # W6F: a W24 -sv control wraps this ingredient; the saved-flag outcome check is unchanged.
    sv = plan.get('w24_sv_ingredient')
    value = sv['base'] if sv else plan['w6t_ingredient']
    if sv and (sv['base_key'], sv['base_layer']) != ('w6t_ingredient', 'W25_run'):
        raise ValueError('Expected a W24 -sv wrapper of the W25 layer')
    if value['qa_label'] != plan['label']:
        raise ValueError('control label and QA label differ')
    stage_for(value)
    seed = plan.get('qa_save_seed')
    original = (QA / seed / SAVE_MAIN).read_bytes() if seed else read_source()
    if not seed and plan.get('supplied_save_seed') != 'lumiose-open-01':
        raise ValueError('Expected the Lumiose private seed')
    layout = contract()
    with staged_main_path().open('rb') as exe:
        ro_start = struct.unpack_from('<I', exe.read(256), 0x24)[0]
    with (w.PRIVATE / 'w9/za/main.rodata.bin').open('rb') as ro:
        ro.seek(SAVE_AUTH - ro_start)
        salt = ro.read(128)

    def authentic(raw):
        return len(salt) == 128 and sha256(salt[:64] + raw[:-32] + salt[64:]).digest() == raw[-32:]
    if not authentic(original):
        raise ValueError('Seed save authentication failed')
    expect = plan['w25_expect']
    names = lambda key: {n: w.fnv1a64(n) for n in expect.get(key, [])}          # noqa: E731
    before = flags_in(original, layout)
    bad = [n for n, h in names('before_set').items() if h not in before] + [
        n for n, h in names('before_clear').items() if h in before]
    if bad:
        raise ValueError(f'Seed save is not in the expected pre-state: {bad[:4]}')
    qa.LAYERS['w6t_ingredient'] = 'W25_run'
    if sv:
        qa.LAYERS['w24_sv_ingredient'] = 'W24_sv_layer'
    result = qa.main(path)
    if result:
        return result
    saved = (QA / plan['label'] / SAVE_MAIN).read_bytes()
    if not authentic(saved):
        raise ValueError('Post-run private save authentication failed')
    after = flags_in(saved, layout)
    got = {n: h in after for n, h in {**names('after_set'), **names('after_clear')}.items()}
    ok = all(got[n] for n in expect.get('after_set', [])) and not any(got[n] for n in expect.get('after_clear', []))
    (QA / plan['label'] / 'W25-outcome.json').write_bytes(cl.json_bytes(dict(flags=got, ok=ok,
                                                                              save_sha256=w.sha(saved))))
    return int(not ok)


def dry_check(path):
    plan = json.loads(Path(path).read_bytes())
    value = plan['w6t_ingredient']
    _, m = stage_for(value)
    DK_run.verify(value['league_profile'], value['league_sha256'])
    import za_w4_area_layer
    za_w4_area_layer.route(value['area'], value['travel_position'])
    frames = [int(s.split(':')[0]) for s in plan['input'].split(',')]
    assert max(frames) < plan['stop_frame'] <= plan.get('stop_limit', 16200) and len(plan['capture_frames']) <= 18   # JF: per-plan limit
    print(json.dumps({'ok': True, 'stage': m['stage'], 'last_input': max(frames), 'stop': plan['stop_frame']}))


# --------------------------------------------------------------------------------------------- specs
BOOT = '900:A:10,1850:PLUS:10,2080:Y:10,2280:DOWN:10,2380:DOWN:10,2680:A:10,3010:A:10'   # as DK/W6C
DIRS = ['STICK_UP', 'STICK_45', 'STICK_RIGHT', 'STICK_135', 'STICK_DOWN', 'STICK_225', 'STICK_LEFT', 'STICK_315']
SAVE = [(0, 'X', 10), (120, 'R', 10), (260, 'A', 10), (400, 'A', 10)]       # DK's menu save (+1 confirm)


def tap_slot(slot, offset):
    return DIRS[(slot - offset) % 8]


def talk(t, slot, offset, pages):
    """Face ring slot, open talk, then advance `pages` pages (two A per page)."""
    ev = [(t, tap_slot(slot, offset), 6), (t + 24, 'A', 8), (t + 60, 'A', 8)]
    for i in range(2 * pages):
        ev.append((t + 96 + 30 * i, 'A', 8))
    return ev, t + 96 + 30 * 2 * pages + 20


def battle(t, length):
    """DK's battle block: hold ZL and cycle Y/X/A/B, then close the result text."""
    ev = [(t, 'ZL', length - 400)]
    for i, b in enumerate(range(t + 50, t + length - 450, 85)):
        ev.append((b, 'YXAB'[i % 4], 10))
    for i in range(8):
        ev.append((t + length - 380 + 45 * i, 'A', 10))
    return ev, t + length


def schedule(steps, offset, start=9200):
    ev, caps, t = [], [], start
    for kind, *arg in steps:
        if kind == 'talk':
            slot, pages = arg
            e, t2 = talk(t, slot, offset, pages)
            caps.append(t + 40)
        elif kind == 'leader':          # Katy-style approach: 1 unit +x of the DK leader, four facing taps
            e, t2 = [], t
            for i, d in enumerate(('STICK_LEFT', 'STICK_UP', 'STICK_RIGHT', 'STICK_DOWN')):
                e += [(t + 120 * i, d, 6), (t + 120 * i + 24, 'A', 8), (t + 120 * i + 60, 'A', 8)]
            caps.append(t + 300)
            t2 = t + 520
        elif kind == 'battle':
            e, t2 = battle(t, arg[0])
            caps += [t + 400, t + arg[0] // 2, t + arg[0] - 300]
        elif kind == 'save':
            e = [(t + d, b, n) for d, b, n in SAVE]
            caps += [t + 200, t + 520]
            t2 = t + 560
        ev += e
        t = t2
    return ev, caps, t


def control(label, gate, layout, profile, steps, offset, travel, expect, purpose, seed=None):
    root = g.stage_root(profile, gate, layout)
    sha = w.sha(g._long(root / 'manifest.json').read_bytes())
    dk_sha = w.sha((g.dk.STAGES / profile / 'manifest.json').read_bytes())
    ev, caps, end = schedule(steps, offset)
    limit = 15800 if w.TF7 else 16200       # W6H: -tf7 stops at 15800 (process freezes seen at ~f16017 / f16657)
    stop = min(limit, end + 300)
    if end + 100 > limit:
        raise ValueError(f'{label}: schedule ends at {end}, over the {limit} stop')
    caps = sorted(set([4220, 8900] + caps))
    while len(caps) > 18:                   # keep the first, the post-tap ones and the last
        caps.pop(len(caps) // 2)
    caps = [c for c in caps if c < stop]
    plan = dict(label=label, stop_frame=stop, capture_frames=caps,
                input=BOOT + ',' + ','.join(f'{t}:{b}:{n}' for t, b, n in sorted(ev)), trace_reads=True,
                w6t_ingredient=dict(area='p1_wrld', travel_position=[round(v, 3) for v in travel],
                                    w6t=json.loads((g.dk.STAGES / profile / 'manifest.json').read_bytes())['base_stage'],
                                    link_readonly_w4_assets=True, qa_label=label, league_profile=profile,
                                    league_sha256=dk_sha, option=1, nemona_team='kusa', w25_gate=gate,
                                    w25_layout=layout, w25_sha256=sha, camera_offset=offset),
                w25_expect=expect, w25_steps=[list(s) for s in steps], w25_purpose=purpose)
    plan['supplied_save_seed' if not seed else 'qa_save_seed'] = seed or 'lumiose-open-01'
    cpath = HERE / f'W25_{label}.json'
    cpath.write_text(json.dumps(plan, indent=1) + '\n', encoding='utf-8')
    spec = dict(label=f'paldea-unified-za-{label}', purpose=purpose,
                cwd='C:/Users/sjbel/OneDrive/Documents/ChatGPT/Pokemon Legends Paldea/.pc-work',
                timeout_seconds=2400,
                command=[PY, '-B', 'C:/Users/sjbel/OneDrive/Documents/ChatGPT/Pokemon Legends Paldea/.pc-work/W25_run.py',
                         f'--{profile}', '--doubles', 'skip' if profile == 'stock' else 'singles', '--w12', '03b',
                         '--run', f'C:/Users/sjbel/OneDrive/Documents/ChatGPT/Pokemon Legends Paldea/.pc-work/W25_{label}.json'],
                env={'PYTHONIOENCODING': 'utf-8', 'BX_SV_FIXTURE': '1'})
    spath = HERE / f'W25_{label}-spec.json'
    spath.write_text(json.dumps(spec, indent=2) + '\n', encoding='utf-8')
    return spath, plan


def ring_slot(m, name):
    return m['qa_ring'].index(name)


def specs(offset=0):
    out = []
    P, S = g.passed, g.step
    gate = 'production'
    # W6F: -tf6 controls take fresh labels (suffix -tf6) and are released by the W6C Fix 6 run.
    sfx = w.TFX     # W6H: -tf7 labels, released by the W6C Fix 7 run
    release = 'w6c-yng1-a10' if w.TF7 else 'w6c-yng1-a09' if w.TF6 else 'w6c-yng1-a08'
    # --- Medali, one run: test -> PASSED -> Larry -> save
    m = json.loads(g._long(g.stage_root('stock', gate, 'qa-normal') / 'manifest.json').read_bytes())
    sl = lambda n: ring_slot(m, n)                                       # noqa: E731
    larry = sl('@leader')
    steps = [('talk', sl('normal_reception'), 9), ('talk', sl('normal_taxi'), 4), ('talk', sl('normal_darkspot'), 1),
             ('talk', sl('normal_icecream'), 1), ('talk', larry, 3), ('talk', sl('normal_waiter'), 9),
             ('talk', larry, 2), ('battle', 3200), ('save',)]
    won = 'CROSSOVER_W6T_DK_GYM_NORMAL_LEADER_01_WON'
    out.append(control(
        'w25-medali-a01' + sfx, gate, 'qa-normal', 'stock', steps, offset, m['qa_ring_centre'],
        dict(before_clear=[P('normal'), won], after_set=[S('normal', 'TALKED'), S('normal', 'CLUE_MEDIUM'),
             S('normal', 'CLUE_FIREBLAST'), S('normal', 'CLUE_RICEBALL'), S('normal', 'CLUE_LEMON'), P('normal'),
             won, 'FSYS_YMAP_SCENARIO_GYM_CLEAR_NORMAL']),
        'W25 Medali secret-menu test end to end on the qa-normal ring (production gate; QA-only: Larry\'s '
        'prior-badge count dropped). Talk receptionist, Squawkabilly driver, dark-spot note, ice cream vendor, '
        'Larry (lemon clue; no battle before the test), waiter (order -> PASSED), then Larry battles; win and '
        'save. Every tap is followed by a capture: if the wrong NPC answers, re-run --specs --offset K. Hold '
        f'until {release} shows a battle and the W4Town stage is sealed.'))
    # --- Alfornada, three chained runs
    m = json.loads(g._long(g.stage_root('stock', gate, 'qa-esper') / 'manifest.json').read_bytes())
    sl = lambda n: ring_slot(m, n)                                       # noqa: E731
    centre = m['qa_ring_centre']
    a = [('talk', sl('esper_reception'), 4), ('talk', sl('esper_dendra'), 9), ('talk', sl('esper_fan_joy'), 2),
         ('talk', sl('esper_fan_anger'), 2), ('talk', sl('esper_fan_surprise'), 1), ('talk', sl('gym_esper_01'), 1),
         ('battle', 2800), ('save',)]
    out.append(control(
        'w25-esp-a01' + sfx, gate, 'qa-esper', 'stock', a, offset, centre,
        dict(before_clear=[P('esper'), 'CROSSOVER_W6T_DK_GYM_ESPER_01_WON'],
             after_set=[S('esper', 'TALKED'), S('esper', 'RULES'), S('esper', 'R1P3_DONE'),
                        'CROSSOVER_W6T_DK_GYM_ESPER_01_WON'], after_clear=[S('esper', 'MISS'), P('esper')]),
        'W25 Alfornada ESP part 1 on the qa-esper ring: receptionist, Dendra (rules + first call), Joy, Anger, '
        'Surprise supporters, first workout battle (Lv43 pair: needs a party that can win), save. Hold as '
        f'w25-medali-a01{sfx}.'))
    b = [('talk', sl('esper_dendra'), 3), ('talk', sl('esper_fan_joy'), 2), ('talk', sl('esper_fan_surprise'), 2),
         ('talk', sl('esper_fan_excite'), 1), ('talk', sl('gym_esper_02'), 1), ('battle', 2800),
         ('talk', sl('esper_reception'), 3), ('save',)]
    out.append(control(
        'w25-esp-b01' + sfx, gate, 'qa-esper', 'stock', b, offset, centre,
        dict(before_set=['CROSSOVER_W6T_DK_GYM_ESPER_01_WON'], before_clear=[P('esper')],
             after_set=[S('esper', 'R2P3_DONE'), 'CROSSOVER_W6T_DK_GYM_ESPER_02_WON', S('esper', 'DONE'),
                        P('esper')]),
        f'W25 Alfornada ESP part 2 from w25-esp-a01{sfx}\'s save: second-half calls (Joy, Surprise, Excitement), '
        'second workout battle, report to the receptionist -> PASSED, save.', seed='w25-esp-a01' + sfx))
    tulip, = [x for x in json.loads((g.dk.STAGES / 'stock' / 'manifest.json').read_bytes())['actors']
              if x['role'] == 'gym_esper_leader_01']
    tp = tulip['position']
    out.append(control(
        'w25-tulip-c01' + sfx, gate, 'qa-esper', 'stock', [('leader',), ('battle', 3400), ('leader',), ('save',)], offset,
        [tp[0] + 1.0, tp[1], tp[2]],
        dict(before_set=[P('esper')], before_clear=['CROSSOVER_W6T_DK_GYM_ESPER_LEADER_01_WON'],
             after_set=['CROSSOVER_W6T_DK_GYM_ESPER_LEADER_01_WON', 'FSYS_YMAP_SCENARIO_GYM_CLEAR_ESPER']),
        f'W25 Tulip unlocks after the test: from w25-esp-b01{sfx}\'s save, approach Tulip at the Alfornada gym door '
        '(Katy route), battle, talk again (no rematch), save; badge and win must be set.', seed='w25-esp-b01' + sfx))
    return out


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    for f in ('--stock', '--compass'):
        p.add_argument(f, action='store_true')
    p.add_argument('--doubles', choices=('skip', 'singles'))
    p.add_argument('--w12', choices=('03b',))
    p.add_argument('--tf6', action='store_true')
    p.add_argument('--tf7', action='store_true')
    p.add_argument('--tf20', action='store_true')
    p.add_argument('--tf21', action='store_true')
    p.add_argument('--tf22', action='store_true')
    p.add_argument('--run', type=Path)
    p.add_argument('--dry-check', type=Path)
    p.add_argument('--specs', action='store_true')
    p.add_argument('--offset', type=int, default=0)
    a = p.parse_args()
    if a.run:
        raise SystemExit(run(a.run))
    if a.dry_check:
        dry_check(a.dry_check)
    if a.specs:
        for spath, plan in specs(a.offset):
            print(spath.name, plan['stop_frame'], len(plan['capture_frames']), plan.get('qa_save_seed', '-'))
