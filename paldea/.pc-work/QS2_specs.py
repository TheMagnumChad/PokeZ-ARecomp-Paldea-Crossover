"""QS2: native specs for the SV picnic egg-basket step on za-mh-24 (static; nothing is run).

  QS2_specs.py write    write QS2_<label>.json (plan) + QS2_<label>-spec.json (slot spec) and D:/Games/Paldea/temp/qs2-new-specs.txt
  QS2_specs.py check    lint: labels unused under private/runs and unified-za-qa, seeds staged, plan + env rules (QS2_run.py)

Route: the NB nb-pic-open-a01bc route (HJ BOOT + TAPS to the Poco field, hold R + press Minus opens the picnic in place),
then walk toward the table (the basket sits on it, 1.8 m ahead of the open pose, talk radius 1.2 m), press A at the
basket (an early press before the first 20 s roll is the negative control), press A again 70 frames later (the SV
"take them?" confirm if mh-24 shows one), and pack up. The basket timer is wall clock (GetTickCount64, 20 s, 250 ms
tick cap); LARECOMP_HJ_EGG=qa does NOT shorten it, it only pins the parents (pair 0 Bulbasaur + Ditto) and seeds the roll
generator (rolls 27, 75, 20, 44 against 80 -> an egg on each of the first three rolls). Judged from frames plus [hj3] lines.
"""
import json
import os
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True

PRIVATE = Path('D:/Games/Paldea/pc-agent-20261114/private')
USED = (PRIVATE / 'runs', PRIVATE / 'unified-za-qa')
LIST = Path('D:/Games/Paldea/temp/qs2-new-specs.txt')
PY = 'C:/Users/sjbel/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe'
BOOT = '900:A:10,1850:PLUS:10,2080:Y:10,2280:DOWN:10,2380:DOWN:10,2680:A:10,3010:A:10'            # HJ_p1_scene.BOOT
TAPS = ('9200:STICK_LEFT:6,9224:A:8,9260:A:8,9320:STICK_UP:6,9344:A:8,9380:A:8,9440:STICK_RIGHT:6,9464:A:8,'
        '9500:A:8,9560:STICK_DOWN:6,9584:A:8,9620:A:8,9720:A:10,9780:A:10,9840:A:10,9900:A:10,9960:A:10')
OPEN = '10100:R:40,10120:MINUS:10'
WALK = '10600:STICK_UP:20'                       # toward the table/basket (NB picker_open's approach)
EARLY = 10900                                    # negative control: A before the first 20 s roll (at 60 fps)
TAKES = (11900, 12900, 13900)                    # A at the basket, then A +70 for a confirm
PACK = '14600:R:40,14620:MINUS:10'               # same pack-up input as nb-pic-open-a01bc
STOP = 15200
BASE = {'PYTHONIOENCODING': 'utf-8', 'FT_BC': 'on', 'W4T_IDX': 'keep', 'LARECOMP_QA_WALL_S': '1500',
        'LARECOMP_HJ_PICNIC': '1', 'HJ_MH_HOST': 'mh-24'}
NEEDS = ('mh-24 with the HJ3 party write: native party insertion of the egg at the basket take (JP_eggs.md PL plan; '
         'HJ3_egg.c as read still stages the egg in the main.hjx sidecar), the "take them?" prompt, [hj3] take lines')


def inputs():
    parts = [BOOT, TAPS, OPEN, WALK, f'{EARLY}:A:10']
    for t in TAKES:
        parts += [f'{t}:A:10', f'{t + 70}:A:10']
    parts.append(PACK)
    return ','.join(parts)


def frames():
    out = [10090, 10500, EARLY + 30]
    for t in TAKES:
        out += [t - 20, t + 40, t + 150]
    out += [14400, 14900]
    return sorted(set(out))


def build_specs():
    import HJ_p1_scene as hj
    base = hj.control('host', hj.sealed()[1])
    common = ('SV picnic on the mh-24 host at Poco (nb-pic-open-a01bc route and input to the open): ')
    rows = [
        ('qs2-egg-free-a01', 'free', {'LARECOMP_HJ_EGG': '1'},
         common + 'party Ditto + Lucario + Mewtwo + Xerneas + Zygarde with ONE free slot (qs2-seed-free-a01 seed), real party '
         'breeding (LARECOMP_HJ_EGG=1; random rolls, Bad tier 50/100 per 20 s roll). Pass: log [hj3] installed 1 mode=on, '
         '[hj3] party source=save ... slots=5 bad=0 and [hj3] roll pair=0,1 (Ditto + Lucario) lines about every 20 s of the '
         'picnic; the early A at f10900 takes nothing; after the first [hj3] egg line the next A at the basket shows the '
         'basket prompt (f+40 capture; or takes at once on a build without it) and a [hj3] take line with party+1; the party '
         'bar/HUD shows a sixth member (an Egg, hidden stats) after the take (f+150 vs f-20); the basket does not duplicate '
         'it on the confirm A; pack-up logs [hj3] lost basket=<surplus>. A party that stays at five after party+1, a '
         'duplicate, or the stock "received a Pokemon" report/dex entry fails.'),
        ('qs2-egg-qa-a01', 'free', {'LARECOMP_HJ_EGG': 'qa', 'LARECOMP_HJ3_QA_PAIR': '0'},
         common + 'party with one free slot (qs2-seed-free-a01 seed) but the pinned QA pair 0 (Bulbasaur + Ditto, Normal) '
         'and seeded rolls (LARECOMP_HJ_EGG=qa: rolls 27/75/20/44 vs 80, so each of the first three 20 s rolls makes an '
         'egg; JP_egg_rules.expected() lists the egg fields). Pass: [hj3] installed 1 mode=qa, [hj3] party qa pair=0, three '
         '[hj3] egg lines matching expected()[0], exactly as many eggs taken as there are free party slots (one: party '
         'bar 5 -> 6) with the surplus staying in the basket (take ... left=N) and lost at pack-up; the early A takes '
         'nothing; repeated A presses never add a second party egg or duplicate the first.'),
        ('qs2-egg-full-a01', 'full', {'LARECOMP_HJ_EGG': '1'},
         common + 'FULL party (six members, Ditto first; qs2-seed-full-a01 seed), real party breeding (LARECOMP_HJ_EGG=1). '
         'Pass: [hj3] party source=save slots=6, [hj3] roll lines make an egg in the basket, A at the basket takes nothing '
         '(take ... party+0, left>0) and the party bar stays at six unchanged with no Pokemon lost, replaced or '
         'duplicated, the prompt (if any) says the party is full, and pack-up logs [hj3] lost basket=<count>.'),
    ]
    specs = []
    for label, seed, env, purpose in rows:
        plan = {'label': label, 'stop_frame': STOP, 'capture_frames': frames(), 'input': inputs(),
                'trace_reads': True, 'qa_save_seed': f'qs2-seed-{seed}-a01', hj.LAYER: base[hj.LAYER]}
        specs.append({'label': label, 'purpose': purpose, 'plan': plan, 'env': {**BASE, **env}})
    return specs


def paths(label):
    stem = 'QS2_' + label
    return HERE / f'{stem}.json', HERE / f'{stem}-spec.json'


def jbytes(value):
    return (json.dumps(value, indent=1) + '\n').encode('utf-8')


def used(label):
    return [str(root / label) for root in USED if (root / label).exists()]


def write():
    lines = ['QS2 native specs: SV picnic egg basket on za-mh-24 (static only; not run). One job at a time under the lead slot,',
             'hidden, muted, private save copy, scripted input. Runner QS2_run.py; seeds QS2_seed.py (staged under unified-za-qa).',
             f'Host dependency: {NEEDS}.',
             'Basket timer is wall clock 20 s (qa does not shorten it); eggs may appear earlier/later than the frame guesses,',
             'so judge from the [hj3] lines (roll/egg/take) against the captures.', '']
    for spec in build_specs():
        if used(spec['label']):
            raise SystemExit(f'label used: {spec["label"]}')
        plan, specfile = paths(spec['label'])
        plan.write_bytes(jbytes(spec['plan']))
        specfile.write_bytes(jbytes({
            'label': f'paldea-unified-za-{spec["label"]}', 'purpose': spec['purpose'], 'cwd': HERE.as_posix(),
            'timeout_seconds': 2400, 'command': [PY, '-B', (HERE / 'QS2_run.py').as_posix(), 'picnic', plan.as_posix()],
            'env': spec['env']}))
        env = ' '.join(f'{k}={v}' for k, v in spec['env'].items() if k.startswith('LARECOMP_HJ') and k != 'LARECOMP_HJ_PICNIC')
        lines += [f'{spec["label"]}  needs {NEEDS.split(":")[0]}  seed {spec["plan"]["qa_save_seed"]}  {env}',
                  f'  spec: {specfile.as_posix()}', f'  pass: {spec["purpose"].split("Pass:")[-1].strip()[:420]}']
    LIST.write_text('\n'.join(lines) + '\n', encoding='ascii', errors='replace')
    print(json.dumps({'specs': 3, 'list': str(LIST)}))


def check():
    import QS2_run as run
    for spec in build_specs():
        plan, specfile = paths(spec['label'])
        assert not used(spec['label']), f'label used: {spec["label"]}'
        if plan.exists():
            assert json.loads(plan.read_text(encoding='utf-8')) == spec['plan'], 'plan differs from the generator'
            data = json.loads(specfile.read_text(encoding='utf-8'))
            assert data['env'] == spec['env'] and len(str(plan)) < 200, 'spec differs from the generator'
            old = {k: os.environ.get(k) for k in spec['env']}
            os.environ.update(spec['env'])
            try:
                run.picnic(str(plan), True)
            finally:
                for k, v in old.items():
                    os.environ.pop(k, None) if v is None else os.environ.__setitem__(k, v)
        print(spec['label'], 'free', len(spec['plan']['capture_frames']), 'captures', 'written' if plan.exists() else 'not written')


if __name__ == '__main__':
    {'write': write, 'check': check}[sys.argv[1]]()
