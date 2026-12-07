"""W25M controls and slot specs: Alfornada ESP and Cortondo Olive Roll natively on the combined ET stage, za-mh-14.

Positions come from the combined stage (ET/r1/effective/stock-qa-open actors) and the SV gate segments from the
W25O2 defines; inputs use W25_run's QA vocabulary (BOOT travel menu, talk = face + open + two A per page, DK save).
Facing: the player is placed RING_R south of the NPC and taps STICK_UP, the W25 QA-ring convention (camera offset 0).
Walking legs hold one STICK_<deg> direction (0 = +z, clockwise towards +x, as the QA rings).

  w25m-esp-a01    seed   ESP receptionist (TALKED), save                                 LARECOMP_W25T_ESP=1
  w25m-esp-a02    judge  from a01: Dendra rules -> round 1 runs on the stock timer with NO presses after the talk;
                         W25T2 judges every call; the saved flags must match the logged verdict (expected: fail at
                         -7 on call 7, data stops the timer and sets EX1_FAILED)                LARECOMP_W25T_ESP=1
  w25m-olive-a01  bind   staff intro (TALKED), walk into the olive; trace binds it by name   LARECOMP_W25O_OLIVE=trace
  w25m-olive-a02  push   from olive-a01: push the olive from the SV ball towards gate 1 (closed: Smoliv wall)
                                                                                         LARECOMP_W25O_OLIVE=push
  w25m-esp-b01    pass   (written by --pass-from after a02 ran): a02's inputs plus the right button 6 frames after
                         each logged call frame; expects R1_PASS + R1_PERFECT + EX1_DONE

usage: W25M_plans.py            write the four controls + specs (refuses to overwrite a used QA label)
       W25M_plans.py --pass-from w25m-esp-a02     write w25m-esp-b01 from a02's game.log call frames
"""
from argparse import ArgumentParser
from hashlib import sha256
import json
import math
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True

import W25T2_build as T  # noqa: E402
import W25O2_build as O  # noqa: E402

PY = 'C:/Users/sjbel/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe'
CWD = 'C:/Users/sjbel/OneDrive/Documents/ChatGPT/Pokemon Legends Paldea/.pc-work'
ET = T.PRIVATE / 'chatgpt/ET/r1'
PROFILE, GATE = 'stock', 'qa-open'
RING_R = 1.2
IDLE = 1600                 # frames left for ESP round 1 after the talk (23 s timer, >= 30 fps)
BUTTONS = {0x1: 'A', 0x2: 'B', 0x4: 'X', 0x8: 'Y'}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def sha(path):
    return sha256(Path(path).read_bytes()).hexdigest()


def actors():
    m = json.loads((ET / 'effective' / f'{PROFILE}-{GATE}' / 'manifest.json').read_bytes())
    return {a['name']: a['position'] for a in m['actors']}, m


def south_of(p):
    return [round(p[0], 3), round(p[1], 3), round(p[2] - RING_R, 3)]


def angle(a, b):
    """STICK_<deg> from a to b: 0 = +z, clockwise towards +x."""
    return round(math.degrees(math.atan2(b[0] - a[0], b[2] - a[2]))) % 360


def ingredient(label, travel):
    import W25_gym_tests as g
    dk = g.dk.STAGES / PROFILE / 'manifest.json'
    return dict(area='p1_wrld', travel_position=travel,
                w6t=json.loads(dk.read_bytes())['base_stage'], link_readonly_w4_assets=True, qa_label=label,
                league_profile=PROFILE, league_sha256=sha(dk), option=1, nemona_team='kusa', w25_gate=GATE,
                w25_layout='field', w25_sha256=sha(ET / f'{PROFILE}-{GATE}' / 'manifest.json'), et_combined=True,
                pg_sha256=sha(ET / 'pg' / f'{PROFILE}-{GATE}' / 'manifest.json'))


def events_to_input(ev):
    import W25_run as r
    return r.BOOT + ',' + ','.join(f'{t}:{b}:{n}' for t, b, n in sorted(ev))


def save_at(t):
    import W25_run as r
    return [(t + d, b, n) for d, b, n in r.SAVE], t + 560


def control(label, travel, ev, end, caps, expect, host, w25m, purpose, seed=None):
    import W25_run as r
    stop = end + 300
    require(stop <= 15800, f'{label}: ends at {end}, over the -tf7 stop')
    caps = sorted({4220, 8900, *[c for c in caps if c < stop]})
    while len(caps) > 18:
        caps.pop(len(caps) // 2)
    module = host['module']
    plan = dict(label=label, stop_frame=stop, capture_frames=caps, input=events_to_input(ev), trace_reads=True,
                w6t_ingredient=ingredient(label, travel), w25_expect=expect, w25m=w25m,
                **{f'{module}_host': host}, w25_purpose=purpose)
    plan['qa_save_seed' if seed else 'supplied_save_seed'] = seed or 'lumiose-open-01'
    require(re.fullmatch(r'[a-z0-9-]{1,32}', label), 'QA label')
    path = HERE / f'W25M_{label}.json'
    path.write_text(json.dumps(plan, indent=1) + '\n', encoding='utf-8')
    spec = dict(label=f'paldea-unified-za-{label}', purpose=purpose, cwd=CWD, timeout_seconds=2400,
                command=[PY, '-B', f'{CWD}/W25M_run.py', f'{CWD}/W25M_{label}.json'],
                env={'PYTHONIOENCODING': 'utf-8', 'BX_SV_FIXTURE': '1'})
    spath = HERE / f'W25M_{label}-spec.json'
    spath.write_text(json.dumps(spec, indent=2) + '\n', encoding='utf-8')
    r.HERE  # noqa: B018  (W25_run imported: its stage helpers are the ones the run uses)
    return path, spath


def esp_host():
    return {'module': 'w25t2', 'env': {T.ENV: '1'}, 'log_prefix': '[w25t2]'}


def olive_host(mode):
    return {'module': 'w25o2', 'env': {O.ENV: mode}, 'log_prefix': '[w25o2]'}


def esp_meta(m):
    esp = m['esp']
    return {'calls': [esp['calls']['1'], esp['calls']['2']], 'fail_score': esp['fail_score'],
            'window_s': esp['window_s']}


def dendra_talk(t):
    import W25_run as r
    return r.talk(t, 0, 0, 8)        # rules: 8 messages (gym_esper_020_trainer 01,02,03,25,26,04,05,06)


def write_all():
    import W25_run as r
    pos, m = actors()
    out = []
    S = 'CROSSOVER_W25_'
    ev, end = r.talk(9200, 0, 0, 4)
    sv, end = save_at(end)
    out += control('w25m-esp-a01', south_of(pos['esper_reception']), ev + sv, end, [9240, end - 400, end - 40],
                   dict(before_clear=[S + 'ESPER_TALKED', S + 'ESPER_RULES'], after_set=[S + 'ESPER_TALKED'],
                        after_clear=[S + 'ESPER_RULES']), esp_host(), {'evidence': 'seed'},
                   'W25M Alfornada ESP leg 1 on the combined ET stage (za-mh-14, LARECOMP_W25T_ESP=1): talk to the '
                   'receptionist (sets ESPER_TALKED), save. Seeds w25m-esp-a02.')
    ev, t = dendra_talk(9200)
    sv, end = save_at(t + IDLE)
    out += control('w25m-esp-a02', south_of(pos['esper_dendra']), ev + sv, end,
                   [9240, t + 60, t + 400, t + 800, t + 1200, t + IDLE - 40, end - 40],
                   dict(before_set=[S + 'ESPER_TALKED'], before_clear=[S + 'ESPER_RULES'],
                        after_set=[S + 'ESPER_RULES', 'CROSSOVER_SV_GYMTEST_ESPER_R1_CALL_01']),
                   esp_host(), {'evidence': 'esp-judge', **esp_meta(m)},
                   'W25M Alfornada ESP judge from w25m-esp-a01\'s save (za-mh-14, LARECOMP_W25T_ESP=1): Dendra\'s '
                   'rules start round 1 on the stock athletic timer; no presses after the talk, so W25T2 should '
                   'fail the round at -7 (call 7) and data stops the timer (EX1_FAILED). W25M_run replays SV\'s '
                   'rule over the [w25t2] lines and checks the saved R1_* / EX1_* flags against the logged verdict.',
                   seed='w25m-esp-a01')
    staff, ball = pos['mushi_staff'], pos['mushi_olive']
    start = south_of(staff)
    ev, t = r.talk(9200, 0, 0, 5)                 # staff intro: gym_mushi_020_trainer 01..05, sets TALKED
    walk = angle(start, ball)
    ev += [(t, f'STICK_{walk}', 420)]
    sv, end = save_at(t + 480)
    out += control('w25m-olive-a01', start, ev + sv, end, [9240, t + 120, t + 300, t + 440, end - 40],
                   dict(before_clear=[S + 'MUSHI_TALKED'], after_set=[S + 'MUSHI_TALKED'],
                        after_clear=['CROSSOVER_SV_GYMTEST_MUSHI_OLIVE_GOAL']),
                   olive_host('trace'), {'evidence': 'olive-bind', 'olive': O.NAME},
                   f'W25M Cortondo Olive Roll bind/trace on the combined ET stage (za-mh-14, LARECOMP_W25O_OLIVE='
                   f'trace): staff intro (MUSHI_TALKED), then walk STICK_{walk} into the olive. W25O2 must bind '
                   f'{O.NAME} by name at the named factory and log the bound olive; it writes nothing. Seeds '
                   'w25m-olive-a02.')
    g1 = O.gates()[0]
    gate = ((g1[0] + g1[2]) / 2, 0.0, (g1[1] + g1[3]) / 2)
    d = math.dist((ball[0], ball[2]), (gate[0], gate[2]))
    behind = [round(ball[0] - 2.5 * (gate[0] - ball[0]) / d, 3), round(ball[1], 3),
              round(ball[2] - 2.5 * (gate[2] - ball[2]) / d, 3)]
    push = angle(behind, gate)
    ev = [(9200, f'STICK_{push}', 900)]
    sv, end = save_at(10160)
    out += control('w25m-olive-a02', behind, ev + sv, end, [9240, 9400, 9600, 9800, 10000, 10140, end - 40],
                   dict(before_set=[S + 'MUSHI_TALKED'], before_clear=['CROSSOVER_SV_GYMTEST_MUSHI_GATE1_OPEN'],
                        after_clear=['CROSSOVER_SV_GYMTEST_MUSHI_OLIVE_GOAL']),
                   olive_host('push'), {'evidence': 'olive-push', 'olive': O.NAME},
                   f'W25M Cortondo Olive Roll push from w25m-olive-a01\'s save (za-mh-14, LARECOMP_W25O_OLIVE=push): '
                   f'start 2.5 m behind the olive and walk STICK_{push} for 900 frames towards gate 1 (closed: the '
                   'Smoliv wall stops it). W25M_run needs a push line and > 3 m of olive travel; OLIVE_GOAL stays '
                   'clear. Check the captures for the olive rolling, not floating or sinking.',
                   seed='w25m-olive-a01')
    return out


def pass_from(label):
    """b01: a02's inputs plus the right button 6 frames after each logged round-1 call frame."""
    a02 = json.loads((HERE / 'W25M_w25m-esp-a02.json').read_bytes())
    log = (T.PRIVATE / 'unified-za-qa' / label / 'game.log').read_text(encoding='utf-8', errors='replace')
    calls = [(int(n), int(b, 16), int(f)) for n, b, f in
             re.findall(r'\[w25t2\] call r=1 n=(\d+) button=([0-9a-f]+) frame=(\d+)', log)]
    require(calls, f'{label}: no round-1 call lines')
    seq = [b for _, b, _ in calls]
    require([n for n, _, _ in calls] == list(range(1, len(calls) + 1)), 'calls out of order')
    press = [(f + 6, BUTTONS[b], 8) for _, b, f in calls]
    m = actors()[1]
    require(len(calls) == m['esp']['calls']['1'], f'a02 logged {len(calls)} calls, round 1 has '
                                                  f'{m["esp"]["calls"]["1"]}: the round ended early (re-run a02?)')
    ev = [tuple(x.split(':')) for x in a02['input'].split(',')[7:]]
    ev = [(int(t), b, int(n)) for t, b, n in ev] + press
    end = a02['stop_frame'] - 300
    path, spath = control('w25m-esp-b01', a02['w6t_ingredient']['travel_position'], ev, end,
                          a02['capture_frames'],
                          dict(before_set=['CROSSOVER_W25_ESPER_TALKED'], before_clear=['CROSSOVER_W25_ESPER_RULES'],
                               after_set=['CROSSOVER_W25_ESPER_RULES', 'CROSSOVER_W25_ESPER_EX1_DONE',
                                          'CROSSOVER_SV_GYMTEST_ESPER_R1_PASS', 'CROSSOVER_SV_GYMTEST_ESPER_R1_PERFECT'],
                               after_clear=['CROSSOVER_W25_ESPER_EX1_FAILED', 'CROSSOVER_SV_GYMTEST_ESPER_R1_FAIL']),
                          esp_host(), {'evidence': 'esp-judge', **esp_meta(m), 'calls_from': label,
                                       'buttons': ''.join(BUTTONS[b] for b in seq)},
                          f'W25M Alfornada ESP pass from w25m-esp-a01\'s save (za-mh-14): a02\'s inputs plus the right '
                          f'button 6 frames after each call frame {label} logged; expects a perfect round 1 '
                          '(R1_PASS, R1_PERFECT, EX1_DONE).', seed='w25m-esp-a01')
    return [path, spath]


if __name__ == '__main__':
    cli = ArgumentParser(description=__doc__)
    cli.add_argument('--pass-from')
    args = cli.parse_args()
    paths = pass_from(args.pass_from) if args.pass_from else write_all()
    for p in paths:
        print(Path(p).name)
