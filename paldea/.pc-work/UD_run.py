"""Lead-only UD controls for the TT2 revision (TT2_bbq.c, TT2_build; TT_merge.md "## UD"): the SV Blueberry Quest list,
the League Club Support Board list and the BP total, with capture frames on each.

Both runs use the TT2 host (MH builder TT2_build, label assigned by the lead), the v2 table (private TT/bbq-02-compass),
the sealed HJ picnic layer and SJ's authenticated bag seed (TT_run / SJ_run boot). Readback:
  * lists: the quest page header ("BBQ: Available Quests", "3,500 BP"), one [bbq] ui row per slot whose name is a live
    row's SV text, the board header ("SUPPORT BOARD", BP) and exactly the rows the v2 rules list (model below);
  * buy: the Item Printer and the Coastal biome bought from the listed rows, the BP total re-rendered after each
    purchase, the sidecar balance, and the native FSYS_CLUB_ROOM_ENCOUNT_RELEASE_01 (Coastal; SV spawn data) saved
    while _00 (Savanna) stays unset.
TT2_LIST_PINNED is 0 in this revision, so the captures show the field only; they are the frames a pinned revision must
fill (lead: compare them after NY pins the DonutSelect page). Log evidence is the pass criterion here.

  UD_run.py --specs            write the two plans + specs (fresh labels) and D:/Games/Paldea/temp/ud-new-specs.txt
  UD_run.py --check <plan>     static plan checks only
  UD_run.py <plan>             run (lead slot only) and verify
"""
from argparse import ArgumentParser
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import TT_bbq_stage as st  # noqa: E402
import TT_run as tt  # noqa: E402

TEMP = Path('D:/Games/Paldea/temp')
PRIVATE = st.PRIVATE
LABELS = {'lists': 'ud-bbq-lists-a01', 'buy': 'ud-bbq-buy-a01'}
QA_BP = 3500
PRINTER, COASTAL = '06_00', '04_00'
COASTAL_FLAG, SAVANNA_FLAG = 'FSYS_CLUB_ROOM_ENCOUNT_RELEASE_01', 'FSYS_CLUB_ROOM_ENCOUNT_RELEASE_00'
VIEW_QUESTS, VIEW_BOARD = 1, 3       # TT2_bbq.c enum TtView


def require(ok, message):
    if not ok:
        raise ValueError(message)


def rows(compass=True):
    return json.loads((st.OUT2[compass] / 'rows.json').read_bytes())


# ---- board model (mirrors tt_board_state / tt2_listed in TT2_bbq.c) ----
def board_state(r, board, owned, gate_open):
    b = board[r]
    unlisted = lambda k: board[k]['title'] == ''                      # noqa: E731  view 3 (SV dummy title)
    held = lambda k: k in owned or (unlisted(k) and gate_open)          # noqa: E731
    if b['once'] and r in owned:
        return 'owned'
    if unlisted(r) and gate_open:
        return 'owned'
    kind = {0: 0, 1: 1, 2: 2, 3: 3, 4: 3, 5: 4}[b['rule']]
    if kind == 0:
        return 'open'
    if kind == 1:
        return 'open' if held(b['lock_row']) else 'locked'
    if kind == 2:
        return 'locked' if any(k != r and board[k]['club'] == b['club'] and board[k]['once'] and not held(k)
                               for k in range(len(board))) else 'open'
    if kind == 3:
        return 'open' if gate_open else 'locked'
    return 'locked'


def listed(board, owned, gate_open=True):
    out = []
    for r in sorted(range(len(board)), key=lambda k: board[k]['sort']):
        view = 'Unlisted' if board[r]['title'] == '' else board[r]['view']
        state = board_state(r, board, owned, gate_open)
        if view in ('None', 'LockIcon') or (view == 'Invisible' and state != 'locked'):
            out.append((r, state))
    return out


def row_of(board, suffix):
    return next(b['row'] for b in board if b['label'].endswith(suffix))


def moves(frm, to, n):
    """(button, presses) from cursor frm to to on a wrapping list of n rows, the shorter way."""
    down = (to - frm) % n
    return ('DOWN', down) if down <= n - down else ('UP', n - down)


def walk(seq, frame, frm, to, n):
    button, count = moves(frm, to, n)
    for _ in range(count):
        seq.append((frame, button, 10))
        frame += 60
    return frame


def plan_inputs(kind, r):
    boot = [t for t in tt.tokens(json.loads(tt.SJ_PLAN.read_bytes())['input']) if t[0] < 10000]
    seq = [(10100, 'L', 40), (10120, 'MINUS', 10)]
    shots = [10300]                                   # quest list + BP total
    frame = 10400
    for _ in range(3):
        seq.append((frame, 'DOWN', 10)); frame += 60
    shots.append(frame + 40)                          # quest cursor on slot 3
    frame += 120
    seq.append((frame, 'X', 10))                      # board
    shots.append(frame + 200)                         # board list + BP total
    frame += 300
    board = r['board']
    vis = listed(board, set())
    pos = {row: i for i, (row, _) in enumerate(vis)}
    printer, coastal = row_of(board, PRINTER), row_of(board, COASTAL)
    require(printer in pos and coastal in pos, 'Item Printer / Coastal not listed under GATE=open')
    if kind == 'lists':
        frame = walk(seq, frame, 0, pos[coastal], len(vis))
        shots.append(frame + 40)                      # board cursor on the Coastal request
        seq += [(frame + 120, 'B', 10)]
        shots.append(frame + 320)                     # closed
    else:
        frame = walk(seq, frame, 0, pos[printer], len(vis))
        seq += [(frame + 40, 'A', 10), (frame + 160, 'A', 10)]
        shots.append(frame + 330)                     # BP total after the printer
        frame += 400
        after = listed(board, {printer})
        pos2 = {row: i for i, (row, _) in enumerate(after)}
        frame = walk(seq, frame, pos2[printer], pos2[coastal], len(after))
        seq += [(frame + 40, 'A', 10), (frame + 160, 'A', 10)]
        shots.append(frame + 330)                     # BP total after the Coastal request
        frame += 400
        seq += [(frame, 'B', 10)]
        shots.append(frame + 200)
        frame += 200
    require(frame <= tt.SAVE_TAIL[0][0] - 200, 'menu overruns the save sequence')
    return tt.joined(boot + seq + tt.SAVE_TAIL), shots


def plans():
    sj = json.loads(tt.SJ_PLAN.read_bytes())
    r = rows(True)
    out = {}
    for kind, label in LABELS.items():
        inp, shots = plan_inputs(kind, r)
        out[kind] = dict(sj, label=label, input=inp, capture_frames=shots)
    return out


def env_for(compass):
    p = str(st.OUT2[compass] / 'host/bbq.bin')
    h = json.loads((st.OUT2[compass] / 'manifest.json').read_bytes())['table_fnv64']
    return {'LARECOMP_TT_BBQ': 'qa', 'LARECOMP_TT_BBQ_TABLE': p, 'LARECOMP_TT_BBQ_HASH': h,
            'LARECOMP_TT_BBQ_GATE': 'open', 'LARECOMP_TT_BBQ_SEED': '1', 'LARECOMP_TT_BBQ_QA_BP': str(QA_BP)}


def check_plan(path):
    plan = json.loads(path.read_bytes())
    kind = next((k for k, v in LABELS.items() if v == plan.get('label')), None)
    require(kind is not None and plan == plans()[kind], 'UD plan changed; regenerate with --specs')
    seq = tt.tokens(plan['input'])
    chords = [f for f, b, _ in seq if b == 'MINUS' and any(s <= f < s + h for s, k, h in seq if k == 'L')]
    require(chords == [10120], 'expected one L+Minus chord opening the BBQ page')
    compass = tt.profile()
    require(compass, 'UD specs use the Compass v2 table (TT_PROFILE=compass)')
    return kind, plan, compass


def ui_lines(log, tag):
    return re.findall(r'\[bbq\] ui ' + tag + r' (\d+) name="([^"]*)" value="([^"]*)" right="([^"]*)" state=(\S+)', log)


def verify(kind, run, compass):
    log = (run / 'game.log').read_text(encoding='utf-8', errors='replace')
    r = rows(compass)
    require(re.search(r'\[bbq\] installed 1 mode=qa hooks=4/4 missions=64 board=27 policy=compass gate=open .*'
                      r'table=v2 texts=\d+ rev=tt2', log), 'TT2 did not install with the v2 table')
    ui = r['ui_text']
    heads = ui_lines(log, 'header')
    quest_heads = [h for h in heads if int(h[0]) == VIEW_QUESTS]
    board_heads = [h for h in heads if int(h[0]) == VIEW_BOARD]
    require(quest_heads and quest_heads[0][1] == ui[0] and quest_heads[0][2] == f'{QA_BP:,} BP',
            f'quest page header / BP total: {quest_heads[:1]}')
    require(board_heads and board_heads[0][1] == ui[7] and board_heads[0][2] == f'{QA_BP:,} BP',
            f'board header / BP total: {board_heads[:1]}')
    live = {t for m in r['missions'] if m['live'] for t in [m['text']]}
    variants = {m['row']: m['variants'] for m in r['missions']}
    quest_rows = ui_lines(log, 'row')[:10]
    named = [q for q in quest_rows if q[1]]
    require(named and all(q[3].endswith(' BP') and '/' in q[2] for q in named), f'quest rows: {named[:3]}')
    require(any(q[1] in live for q in named), 'no quest row carries a live row SV text')
    board = r['board']
    vis = listed(board, set())
    board_rows = re.findall(r'\[bbq\] board (\d+) row=(\d+) club=\d+ price=(\d+) effect=\d+ state=(\S+)', log)
    first = board_rows[:len(vis)]
    require([(int(a), int(b), s) for a, b, _, s in first] == [(i, row, s) for i, (row, s) in enumerate(vis)],
            f'board list differs from the v2 model: {first[:4]}')
    if kind == 'lists':
        print(f'UD lists: quest header + {len(named)} named rows, board header + {len(vis)} listed rows, BP '
              f'{QA_BP:,} shown on both (variants checked: {sum(v > 1 for v in variants.values())} rows)')
        return 0
    printer, coastal = row_of(board, PRINTER), row_of(board, COASTAL)
    prices = {k: board[k]['price'] for k in (printer, coastal)}
    buys = re.findall(r'\[bbq\] buy board=(\d+) sort=\d+ club=\d+ price=(\d+) bp=(\d+)->(\d+) effect=(\d+) '
                      r'flag=(\S+) result=(\S+)', log)
    bp1, bp2 = QA_BP - prices[printer], QA_BP - prices[printer] - prices[coastal]
    require([(int(b[0]), int(b[3]), b[6]) for b in buys] == [(printer, bp1, 'ok'), (coastal, bp2, 'ok')],
            f'board purchases differ: {buys}')
    totals = [h[2] for h in board_heads]
    require(f'{bp1:,} BP' in totals and f'{bp2:,} BP' in totals, f'BP total not re-rendered: {totals}')
    side = tt.sidecar(run)
    require(side['bp'] == bp2 and side['board'] == (1 << printer) | (1 << coastal), f'sidecar readback {side}')
    from PG_progression import saved_state
    import SL_run as sl
    layout, authenticate = sl.save_codec()
    raw = (run / 'save/save_0/main').read_bytes()
    require(authenticate(raw[:-32]) == raw[-32:], 'final save authentication failed')
    flags = saved_state(raw, layout, dict(flags=[COASTAL_FLAG, SAVANNA_FLAG], works=[], items=[]))['flags']
    require(flags.get(COASTAL_FLAG) in (True, 1) and flags.get(SAVANNA_FLAG) in (False, 0, None),
            f'biome flags {flags}')
    print(f'UD buy: printer + Coastal, BP {QA_BP:,} -> {bp1:,} -> {bp2:,} shown, {COASTAL_FLAG} saved')
    return 0


def released_host():
    import MH_build as build
    labels = [label for label, spec in build.LINEAR.items() if getattr(spec, 'builder', None) == 'TT2_build']
    require(len(labels) == 1, 'Lead must assign and merge the TT2 host label first (TT_merge.md "## UD")')
    return labels[0]


def specs():
    import MH_module_run as mh
    paths = []
    for kind, plan in plans().items():
        label = LABELS[kind]
        slot = 'paldea-unified-za-' + label
        require(not (mh.QA / label).exists() and not (PRIVATE / 'runs' / slot).exists(), f'{slot} is already used')
        plan_path, spec_path = HERE / f'UD_{label}.json', HERE / f'UD_{label}-spec.json'
        purpose = ('TT2 lists: hold L + Minus opens the BBQ quest page (SV names, progress, BP reward, BP total), DOWN x3, '
                   'X to the Support Board (SV titles, BP cost, locked/available by the v2 rules, BP total), cursor to '
                   'the Coastal request, B. Captures on both lists and the BP total.'
                   if kind == 'lists' else
                   'TT2 buy: from a QA balance of 3,500 buy the Item Printer and the Coastal biome on the listed Support '
                   'Board; the BP total re-renders after each purchase; readback of main.bpx and the native '
                   'FSYS_CLUB_ROOM_ENCOUNT_RELEASE_01 (Coastal per SV spawn data).')
        body = dict(label=slot, purpose=purpose + ' TT2_LIST_PINNED 0: log evidence; frames are for the pinned '
                    'revision. Needs the lead-assigned TT2 host label; static author, unverified.',
                    cwd=HERE.as_posix(), timeout_seconds=2400,
                    command=[Path(sys.executable).as_posix(), '-B', Path(__file__).as_posix(), plan_path.as_posix()],
                    env={'PYTHONIOENCODING': 'utf-8', 'FT_BC': 'on', 'W4T_IDX': 'keep', 'LARECOMP_QA_WALL_S': '1500',
                         'TT_PROFILE': 'compass'})
        plan_path.write_text(json.dumps(plan, indent=2) + '\n', encoding='utf-8')
        spec_path.write_text(json.dumps(body, indent=2) + '\n', encoding='utf-8')
        paths.append(spec_path.as_posix())
    (TEMP / 'ud-new-specs.txt').write_text('\n'.join(paths) + '\n', encoding='utf-8')
    return paths


def main():
    cli = ArgumentParser(description=__doc__)
    cli.add_argument('--specs', action='store_true')
    cli.add_argument('--check', action='store_true')
    cli.add_argument('plan', type=Path, nargs='?')
    args = cli.parse_args()
    if args.specs:
        print('\n'.join(specs()))
        return 0
    kind, plan, compass = check_plan(args.plan)
    if args.check:
        print(f'UD {kind} plan passed static checks (compass v2 table).')
        return 0
    import HJ_p1_scene as hj
    import MH_module_run as mh
    require(not (mh.QA / plan['label']).exists(), 'Choose a fresh UD run label')
    mh.HOST_JOB = released_host()
    mh.HOST_DIR = f'za-{mh.HOST_JOB}'
    require(mh.host_pin(), 'Build and release the TT2 host before running')
    hj.LABELS = {**hj.LABELS, 'host': plan['label']}
    import SJ_stage
    manifest = json.loads((SJ_stage.ROOT / 'manifest.json').read_bytes())
    env = {**hj.HOST_ENV, 'LARECOMP_HJ_PICNIC': '1', 'LARECOMP_IF_PICKER': '1',
           'LARECOMP_MP_MEAL': 'qa', 'LARECOMP_MP_QA_MEAL': '0', 'LARECOMP_MP_QA_SECONDS': '1',
           'LARECOMP_IF_PICKER_TABLE': str(SJ_stage.ROOT / 'host/recipes.bin'),
           'LARECOMP_IF_PICKER_HASH': manifest['recipe_hash'], **env_for(compass)}
    scope = mh.runner(env)
    scope['LAYERS'][hj.LAYER] = 'SJ_run'
    result = scope['main'](args.plan)
    return verify(kind, mh.QA / plan['label'], compass) if result == 0 else result


if __name__ == '__main__':
    raise SystemExit(main())
