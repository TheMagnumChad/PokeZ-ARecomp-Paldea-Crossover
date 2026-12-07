"""NB: write the missing SV-picnic / recipe-picker / Meal Power native test specs (static; nothing is run).

  NB_specs.py write    write NB_<label>.json (plan) + NB_<label>-spec.json (slot spec) and the list file
  NB_specs.py check    list labels, confirm none is used under private/runs or unified-za-qa

Runner: NB_run.py (picnic = Poco route of HJ_poco-a01 with its own input; mp = module run of meal-power).
Every spec is hidden, muted, scripted input, private save copy, ordinary lock; judged from frames plus log lines.
"""
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True

PRIVATE = Path('D:/Games/Paldea/pc-agent-20261114/private')
USED = (PRIVATE / 'runs', PRIVATE / 'unified-za-qa')
LIST = Path('D:/Games/Paldea/temp/nb-new-specs.txt')
PY = 'C:/Users/sjbel/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe'
BOOT = '900:A:10,1850:PLUS:10,2080:Y:10,2280:DOWN:10,2380:DOWN:10,2680:A:10,3010:A:10'            # HJ_p1_scene.BOOT
TAPS = ('9200:STICK_LEFT:6,9224:A:8,9260:A:8,9320:STICK_UP:6,9344:A:8,9380:A:8,9440:STICK_RIGHT:6,9464:A:8,'
        '9500:A:8,9560:STICK_DOWN:6,9584:A:8,9620:A:8,9720:A:10,9780:A:10,9840:A:10,9900:A:10,9960:A:10')
OPEN = '10100:R:40,10120:MINUS:10'
LUM = ('900:A:10,1850:PLUS:10,2080:Y:10,2280:DOWN:10,2380:DOWN:10,2480:DOWN:10,2680:A:10,3010:A:10,'
       '3500:STICK_UP:120,3660:A:10,4050:STICK_UP:48,4300:STICK_DOWN:112,4450:A:10')              # AV route to the street
# NE 2026-12-01: LARECOMP_IF_QA_BAG never existed; the bags are private bag-edited QA seeds (NE_seed.py, receipts list
# the items): all = Peanut Butter 1848+2300, Marmalade 1856+2299, 1845 x1 (short, lists nothing); pm = PB + Marmalade;
# pb = PB. Recipe indices (IF table): Peanut Butter 15 / meal 35, Marmalade 23 / meal 43.
SEED_BAG_ALL, SEED_BAG_PM, SEED_BAG_PB = 'ne-pk-bag-all-01', 'ne-pk-bag-pm-01', 'ne-pk-bag-pb-01'
PICNIC_BASE = {'PYTHONIOENCODING': 'utf-8', 'FT_BC': 'on', 'W4T_IDX': 'keep', 'LARECOMP_QA_WALL_S': '1500',
               'LARECOMP_HJ_PICNIC': '1'}
SAVE_HJ = 'mh-smk-play-09'


def tokens(*parts):
    return ','.join(p for p in parts if p)


def caps(frames):
    return sorted(set(frames))


def picker_open(t0, rows_down=0, step=80):
    """Walk 20 frames toward the table and press A (list); then DOWN x rows_down."""
    out = [f'{t0}:STICK_UP:20', f'{t0 + 60}:A:10']
    out += [f'{t0 + 200 + step * i}:DOWN:10' for i in range(rows_down)]
    return ','.join(out)


SPECS = []


def picnic_spec(label, build, host, purpose, inp, frames, stop, env, seed=SAVE_HJ):
    import HJ_p1_scene as hj
    base = hj.control('host', hj.sealed()[1])                       # the pinned hj_ingredient block is shared
    SPECS.append({'kind': 'picnic', 'label': label, 'build': build, 'host': host, 'purpose': purpose,
                  'plan': {'label': label, 'stop_frame': stop, 'capture_frames': caps(frames), 'input': inp,
                           'trace_reads': True, 'qa_save_seed': seed, hj.LAYER: base[hj.LAYER]}, 'env': {**PICNIC_BASE, 'HJ_MH_HOST': host, **env}})


def mp_spec(label, build, purpose, inp, frames, stop, env, seed_key='supplied_save_seed', seed='lumiose-open-01'):
    SPECS.append({'kind': 'mp', 'label': label, 'build': build, 'host': 'mh-21', 'purpose': purpose,
                  'plan': {'label': label, 'stop_frame': stop, 'capture_frames': caps(frames), 'input': inp,
                           'trace_reads': True, seed_key: seed,
                           'mp_host': {'module': 'meal-power', 'env': env, 'log_prefix': '[mp]'}},
                  'env': {'PYTHONIOENCODING': 'utf-8', 'NB_HOST': 'mh-21'}})


# ------------------------------------------------------------------------------------------ picnic input / table (mh-23)
picnic_spec(
    'nb-pic-open-a01', 'mh-23 (HJ1 picnic merged; no picker needed)', 'mh-23',
    'SV picnic on the mh-23 host at Poco: hold R + press Minus opens it in place, Minus is swallowed (no Pokedex), R send-out is '
    'cancelled, there is no sandwich minigame or sandwich/plate model, pack-up uses the same input. Tighter captures than '
    'HJ_poco-a01. Pass (frames): f10125-f10145 hold R+Minus shows no Pokedex page and no Pokemon sent out by R; by f10500 '
    'table, basket, lantern, chairs and party stand around the player, log has [hj1] open/snap ok/party n spawned; f11000-f12740 '
    'the table shows cloth/basket/lantern/cups only with no sandwich, plate or food model and no cooking or minigame window after '
    'the A presses at f10900/f10960; f13330-f13700 the same input removes the table, the field is restored, no Pokedex, [hj1] pack ok.',
    tokens(BOOT, TAPS, OPEN, '10900:A:10,10960:A:10', '11100:RSTICK_LEFT:60,11500:RSTICK_LEFT:60,11900:RSTICK_LEFT:60,12300:RSTICK_LEFT:60',
           '13300:R:40,13320:MINUS:10'),
    [10090, 10125, 10145, 10200, 10500, 11000, 11140, 11540, 11940, 12340, 12740, 13250, 13330, 13400, 13700], 14000, {})

picnic_spec(
    'nb-in-edges-a01', 'mh-23 (HJ1 picnic merged)', 'mh-23',
    'Input edge cases of the R+Minus rule on mh-23 (R deferred, Minus swallowed only inside an R hold, ZR+DOWN removed). Order: '
    'f10100 hold R 40 frames without Minus; f10500 R 20 frames then Minus 20 frames after release; f11200 Minus alone; f11900 ZR+DOWN; '
    'f12300 Minus first then R. Pass: no [hj1] open anywhere and no table ever; f10125 (R held) no Pokemon sent out yet and f10260 one '
    'send-out/recall happened after the release (deferred R, one tap); f10620 Pokedex open (Minus after R release is not swallowed), '
    'f11300 Pokedex open (lone Minus is stock); f12050 nothing happens (ZR+DOWN no longer opens a picnic); f12420 Minus-first: '
    'record what shows, fail only if a picnic opens; B closes each Pokedex and the final field is normal.',
    tokens(BOOT, TAPS, '10100:R:40', '10500:R:20,10540:MINUS:10', '10800:B:10,10900:B:10', '11200:MINUS:10', '11500:B:10,11600:B:10',
           '11900:ZR:40,11910:DOWN:10', '12300:MINUS:30,12310:R:10', '12600:B:10,12700:B:10'),
    [10090, 10125, 10260, 10620, 11000, 11300, 11700, 12050, 12420, 12800, 13000], 13200, {})

# ---------------------------------------------------------------------- recipe picker (if-picker, provisional mh-34; MH34_merge.md)
PICKER_BUILD = 'mh-34 = mh-23 + if-picker (NE_picker.c, MH34_merge.md; provisional label, not built yet)'
PICKER_HOST = 'mh-34'
PK_ENV = {'LARECOMP_MP_MEAL': '1', 'LARECOMP_IF_PICKER': '1',
          'LARECOMP_IF_PICKER_TABLE': 'D:/Games/Paldea/pc-agent-20261114/private/IF/picker-02/host/recipes.bin',
          'LARECOMP_IF_PICKER_HASH': 'e6ec696bbd5f148d'}             # NE_picker_build.py env
UI_NOTE = (' UI: IFP_UI_PINNED 0 (DonutSelect not pinned, TR-NE-1), so the list is judged from the [if] lines; frames only '
           'show that no minigame window, sandwich or plate appears.')
picnic_spec(
    'nb-pk-start-a01', PICKER_BUILD, PICKER_HOST,
    'Recipe picker, first picnic, no ingredients (user rule: SV start grants only). Open the picnic, walk to the table, press A, scroll '
    'the list. Seed mh-smk-play-09 (no ingredients). Pass: [if] picnic open events=10, [if] list rows=5 known=5 new=5, the 5 rows are '
    'the start recipes (Ham & Butter, Jam, Pickle, Ham, Cheese = IF indices with unlock bit 0x10) all have=short; no Mom recipes; [if] '
    'cursor lines follow DOWN; B gives [if] back view=closed and the same input then packs up; no minigame window anywhere.' + UI_NOTE,
    tokens(BOOT, TAPS, OPEN, picker_open(10520, 5), '11500:B:10,11600:B:10', '11900:R:40,11920:MINUS:10'),
    [10500, 10680, 10880, 11080, 11300, 11560, 11960], 12200, PK_ENV)

picnic_spec(
    'nb-pk-unlock-a01', PICKER_BUILD, PICKER_HOST,
    'Recipe picker unlock rule: a recipe appears once ALL its ingredients are in the bag. Seed ne-pk-bag-all-01 (private, bag-edited): '
    'Peanut Butter (1848+2300) and Marmalade (1856+2299) complete, 1845 x1 completes nothing. Pass: [if] list rows=7 known=7 new=7; '
    'rows = the 5 start recipes (have=short) plus recipe=15 meal=35 and recipe=23 meal=43 (have=ok); no other row; nothing is consumed '
    'by opening (no [if] consume).' + UI_NOTE,
    tokens(BOOT, TAPS, OPEN, picker_open(10520, 6), '11500:B:10,11600:B:10', '11900:R:40,11920:MINUS:10'),
    [10500, 10680, 10880, 11080, 11300, 11560, 11960], 12200, PK_ENV, seed=SEED_BAG_ALL)

picnic_spec(
    'nb-pk-flow-a01', PICKER_BUILD, PICKER_HOST,
    'Recipe picker + Meal Power flow (TR-IF-4 without plates, TR-HT-1b timing). Seed ne-pk-bag-pm-01: Peanut Butter and Marmalade sets. f10520 list; pick '
    'Peanut Butter (DOWN x2, A, A); wait 600-frame steps; D-pad Right; reopen, press the now-short Peanut Butter row, then pick Marmalade. '
    'Pass: [if] confirm recipe=15 meal=35, [if] consume item=1848 x1 and item=2300 x1, [if] pick recipe=15 meal=35 result=ok and [mp] activate meal=35 ok=1; f11100 HUD shows 30:00 under the '
    'minimap, f11700 about 29:50 and f12300 about 29:40 (30 min active play); the table has no sandwich/plate/food model and no minigame '
    'window at f11100 and f13400; f12450 D-pad Right opens nothing and the HUD is unchanged; f12960 Peanut Butter is still listed but greyed '
    'and confirming is refused ([if] confirm refused recipe=15, no consume: learned stays); f13400 picking Marmalade replaces the powers '
    '([if] pick recipe=23 meal=43 result=ok, [mp] activate meal=43) and the HUD is back at 30:00, f14000 about 29:50; no overlap.' + UI_NOTE,
    tokens(BOOT, TAPS, OPEN, picker_open(10520, 2), '10860:A:10,10960:A:10,11050:B:10', '12400:RIGHT:10',
           '12600:A:10,12700:DOWN:10,12780:DOWN:10,12860:A:10', '12900:B:10', '13000:DOWN:10,13060:DOWN:10,13140:A:10,13240:A:10', '13330:B:10'),
    [10500, 10680, 10940, 11100, 11700, 12300, 12450, 12700, 12960, 13100, 13400, 14000], 14400,
    PK_ENV, seed=SEED_BAG_PM)

picnic_spec(
    'nb-pk-save-a01', PICKER_BUILD, PICKER_HOST,
    'Learned recipes persist (save leg). Seed ne-pk-bag-pb-01: Peanut Butter set. Open the picnic, pick Peanut Butter (consumes the set, so the bag no '
    'longer holds it), pack up, manual Save (X, R, A: unverified menu position, check the capture). Pass: [if] pick recipe=15 result=ok, [if] staged and [if] save bound, '
    'save confirmation visible at f12400, <qa>/save/save_0/main.ifx exists with a newest generation whose learned bit for Peanut Butter is '
    'set (and main.mpx holds the active meal).',
    tokens(BOOT, TAPS, OPEN, picker_open(10520, 2), '10860:A:10,10960:A:10,11050:B:10', '11300:R:40,11320:MINUS:10',
           '12000:X:10,12150:R:10,12300:A:10,12600:A:10'),
    [10500, 10680, 10940, 11100, 11500, 12200, 12400, 12800], 13000, PK_ENV, seed=SEED_BAG_PB)

picnic_spec(
    'nb-pk-cont-a01', PICKER_BUILD + ' (after a passed nb-pk-save-a01)', PICKER_HOST,
    'Learned recipes persist (Continue leg of nb-pk-save-a01). Open the picnic, press A at the table. Pass: [if] load ... bound=<n> (not -1) '
    'known=6 events=10; [if] list rows=6 with recipe=15 have=short; A on it gives [if] confirm refused recipe=15; no recipe=23 row; '
    'no sandwich window.' + UI_NOTE,
    tokens(BOOT, TAPS, OPEN, picker_open(10520, 2), '10860:A:10', '11000:B:10,11100:B:10', '11300:R:40,11320:MINUS:10'),
    [10500, 10680, 10880, 10960, 11200, 11600], 11900, PK_ENV, seed='nb-pk-save-a01')

# ---------------------------------------------------------------------------------------------- Meal Powers HUD (mh-21, Lumiose)
MP_QA = {'LARECOMP_MP_MEAL': 'qa', 'LARECOMP_MP_QA_MEAL': '0', 'LARECOMP_MP_QA_SECONDS': '900', 'LARECOMP_MP_HUD': 'write'}
mp_spec(
    'nb-mp-hud-a01', 'mh-21 (Meal Powers HUD, TR-HT-3)',
    'Meal Powers HUD on mh-21 in qa mode (meal 0 = Paella, 900 s). Pass: [mp] hud visible=1 found=1 and text lines each minute; f4440 shows '
    'the SV meal icon and mm:ss centred under the minimap disc in the area-name font (about 14:5x), f4900/5500/6100 count down about 10 s '
    'per 600 frames; f6480 after D-pad Right nothing opens and the HUD is unchanged (no D-pad Right); f7000 with the X menu open the HUD '
    'is hidden or at least does not glitch, f7500 after B it is back. Native look is judged against the area-name text; "appears" is not a pass.',
    f'{LUM},6400:RIGHT:10,6900:X:10,7300:B:10', [4440, 4900, 5500, 6100, 6480, 7000, 7500], 8000, MP_QA)

mp_spec(
    'nb-mp-exp-a01', 'mh-21 (Meal Powers expiry, TR-HT-3)',
    'Meal Power expiry in qa mode with a 60 s meal (one meal active play counts frames, 3600). Pass: HUD visible and counting down at '
    'f4440 and f5600 (0:5x then 0:0x or similar), [mp] expire/visible=0 logged, and by f8100 the HUD icon and time are gone with no '
    'leftover pane; later frames stay clean.',
    LUM, [4440, 5600, 6800, 8100, 8700, 9300], 9600,
    {**MP_QA, 'LARECOMP_MP_QA_SECONDS': '60'})

mp_spec(
    'nb-mp-save-a01', 'mh-21 (Meal Powers save, TR-HT-2)',
    'Meal Power persists through Save (play leg; the Continue leg is nb-mp-cont-a01). qa meal 900 s, wait about 25 s, manual Save '
    '(X, R, A, A: menu position unverified, check the capture). Pass: save confirmation visible at f5600, <qa>/save/save_0/main.mpx '
    'written with a new generation, HUD about 14:3x at f5400.',
    f'{LUM},5200:X:10,5350:R:10,5500:A:10,5800:A:10', [4440, 5000, 5400, 5600, 6000], 6400, MP_QA)

mp_spec(
    'nb-mp-cont-a01', 'mh-21 (Meal Powers load, TR-HT-2; after a passed nb-mp-save-a01)',
    'Fresh Continue from nb-mp-save-a01 with the qa switch but NO qa meal: the saved meal must come back. Pass: [mp] load ... bound=<g> '
    'with remaining ms near the saved value, no qa-activate line, HUD at f3400 shows about the saved time (not 30:00 or 15:00 reset) and '
    'keeps counting down f3700-f5500. If a qa-activate line appears the qa mode ignores the missing meal: report it.',
    '900:A:10', [3400, 3700, 4300, 4900, 5500], 5800,
    {'LARECOMP_MP_MEAL': 'qa', 'LARECOMP_MP_HUD': 'write'}, seed_key='qa_save_seed', seed='nb-mp-save-a01')


def paths(spec):
    stem = 'NB_' + spec['label']
    return HERE / f'{stem}.json', HERE / f'{stem}-spec.json'


def jbytes(value):
    return (json.dumps(value, indent=1) + '\n').encode('utf-8')


def used(label):
    return [str(root / label) for root in USED if (root / label).exists()]


def write():
    lines = ['NB new native specs for the SV picnic port (static only; not run). One job at a time under the lead slot, hidden, muted,',
             'private save copy, scripted input. Runner NB_run.py; all pass criteria judged from frames + the log lines named.', '']
    for spec in SPECS:
        if used(spec['label']):
            raise SystemExit(f'label used: {spec["label"]}')
        plan, specfile = paths(spec)
        plan.write_bytes(jbytes(spec['plan']))
        mode = 'picnic' if spec['kind'] == 'picnic' else 'mp'
        specfile.write_bytes(jbytes({
            'label': f'paldea-unified-za-{spec["label"]}', 'purpose': spec['purpose'], 'cwd': HERE.as_posix(),
            'timeout_seconds': 2400, 'command': [PY, '-B', (HERE / 'NB_run.py').as_posix(), mode, plan.as_posix()],
            'env': spec['env']}))
        lines += [f'{spec["label"]}  needs {spec["build"]}', f'  spec: {specfile.as_posix()}',
                  f'  pass: {spec["purpose"].split("Pass")[-1].strip(": ")[:400]}']
    LIST.write_text('\n'.join(lines) + '\n', encoding='ascii', errors='replace')
    print(json.dumps({'specs': len(SPECS), 'list': str(LIST)}))


def check():
    for spec in SPECS:
        print(spec['label'], 'USED' if used(spec['label']) else 'free', len(spec['plan']['capture_frames']))


if __name__ == '__main__':
    {'write': write, 'check': check}[sys.argv[1]]()
