"""JI: run spec for Mom's first recipe gift on the ek5-mom-tf21 stage (JE_mom_stage.py).

  JI_mom_run.py --stage                write the QA-profile talk table once (private/JI/mom-qa3-01)
  JI_mom_run.py --check                static: rebuild the QA table, walk every branch of Mom's row, replay the run
  JI_mom_run.py --specs                write JI_mom-a01{,-spec}.json and D:/Games/Paldea/temp/ji-ready.txt
  JI_mom_run.py <control.json>         run (lead slot only: hidden, muted, private save copy)

QA profile 'qa3' (data only, no host switch): one extra branch ahead of Mom's ordinary line. While the three badges
are unset, the first talk says her ordinary line eight times and sets MIZU, MUSHI and NORMAL (the last of the 56
trios, so the gift is the 58th branch). The second talk must give the recipes, the third her ordinary line again.
The grant is FEVT_MOTHER_NORMAL_RECIPE_ADD_END (what the picker reads); it is checked in the saved private save.
"""
from hashlib import sha256
import json
import struct
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True

import JE_mom_stage as J  # noqa: E402  (sets W6_TALK=tf21 before EK5_stage loads)
import W6C_trigger as T  # noqa: E402
from W6C_run import BOOT, PY, SEED, talk_close  # noqa: E402

ek = J.ek
J.use()

LABEL = 'ji-mom-a01'
STAGE_NAME = 'ek5-mom-tf21'
QA_DIR = ek.w.PRIVATE / 'JI/mom-qa3-01'
QA_TABLE = QA_DIR / 'trigger_map_t2.bin'
QA_BADGES = J.BADGES[-J.NEEDED:]
ARRIVAL = (-1.0, 0.05, 0.6)                     # 1 u +x of downstairs Mom (-2, 0, 0.6): the proven talk distance
ORDINARY = 'msg_pld_ek_common_0060_mama_07'
SAYS = 8                                        # more windows than talk_close has A presses
STOP = 13000
CAPTURES = [4220, 8900, 9600, 10640, *range(10845, 11400, 75), 12060, 12500, 12820]
EXPECT_SET = (J.NORMAL, *QA_BADGES)
EXPECT_CLEAR = (J.MASTER, J.CLEAR, *(b for b in J.BADGES if b not in QA_BADGES))


def require(ok, message):
    if not ok:
        raise ValueError(message)


def qa_branch():
    say = ek.cmd(3, ek.MOM, J.TALK_BANK, ORDINARY, '1')
    return ek.branch([ek.off(f) for f in QA_BADGES], *([say] * SAYS), *(ek.setflag(f) for f in QA_BADGES))


def qa_build():
    """The staged build with the QA branch; every other member must equal the production stage."""
    stock_rows = ek.map_rows

    def rows(bank, sv_gate):
        talk, results = stock_rows(bank, sv_gate)
        mom, = (r for r in talk if r['params'] == [ek.MOM])
        mom['branches'].insert(len(mom['branches']) - 1, qa_branch())
        return talk, results

    ek.map_rows = rows
    try:
        files = ek.build()[0]
    finally:
        ek.map_rows = stock_rows
    staged = ek.verify()['files']
    changed = [k for k, v in files.items() if ek.w._sha(v) != staged[k]['sha256']]
    require(changed == [ek.w.MAP_TRIGGER] and set(files) == set(staged), f'QA profile changed {changed[:4]}')
    return files


def mom_row(table):
    row, = (r for r in T.rows(table) if r['kind'] == 1 and r['params'] == [ek.MOM])
    return row['branches']


def staged(rel):
    return ek.long_path(ek.ROMFS / rel).read_bytes()


def walk(branches):
    """Every condition flag, speaker, message (every language) and set flag of every branch exists in the stage."""
    from W7_sv_registration import rows as flag_rows
    from W17_msg import Msg
    flags = set(flag_rows(staged(ek.w.L['flags']))[1])
    talkers = staged(ek.w.NPC_TALK)
    labels = {lang: set(Msg(*(staged(f'ik_message/dat/{lang}/script/{J.TALK_BANK}.{e}')
                              for e in ('dat', 'tbl'))).labels) for lang in ek.LANGS}
    count = {'branches': len(branches), 'conditions': 0, 'says': 0, 'sets': 0, 'languages': len(labels)}
    for i, branch in enumerate(branches):
        for group in branch['conds']:
            for cond in group:
                if cond['name'] != 'force_condition':
                    require(cond['name'] == 'flag_condition' and cond['params'][0] in flags, f'branch {i}: {cond}')
                    count['conditions'] += 1
        commands, = branch['cmds']
        require(commands and commands[0]['code'] == 3, f'branch {i}: no line')
        for c in commands:
            if c['code'] == 3:
                npc, bank, key, _ = c['params']
                require(npc == ek.MOM and npc.encode() in talkers and bank == J.TALK_BANK, f'branch {i}: speaker')
                missing = [lang for lang, names in labels.items() if key not in names]
                require(not missing, f'branch {i}: {key} missing in {missing}')
                count['says'] += 1
            else:
                require(c['code'] == 8 and c['params'][0] in flags and c['params'][1] == 'TRUE', f'branch {i}: {c}')
                count['sets'] += 1
    return count


def first(branches, state):
    return next(i for i, b in enumerate(branches) if J.runs(b, state))


def reachable(branches):
    """Branches that win for at least one badge/clear/gift state."""
    won = set()
    for mask in range(256):
        held = {f for i, f in enumerate(J.BADGES) if mask >> i & 1}
        for bits in range(8):
            extra = {f for i, f in enumerate((J.CLEAR, J.NORMAL, J.MASTER)) if bits >> i & 1}
            won.add(first(branches, held | extra))
    return won


def replay(branches):
    """The three talks of the run from a save with every one of these flags clear."""
    state, seen = set(), []
    for _ in range(3):
        i = first(branches, state)
        commands, = branches[i]['cmds']
        seen.append((i, commands[0]['params'][2]))
        state |= {c['params'][0] for c in commands if c['code'] == 8}
    require([k for _, k in seen] == [ORDINARY, 'msg_pld_ek_a_t01_i02_mama_01_01__p3', ORDINARY], f'replay {seen}')
    require(state == set(EXPECT_SET), f'replay flags {sorted(state)}')
    return [i for i, _ in seen]


def check():
    J.static()
    ek.check()
    table = qa_build()[ek.w.MAP_TRIGGER]
    require(QA_TABLE.read_bytes() == table, 'QA table differs from a rebuild; stage it under a fresh folder')
    variant = ek.long_path(ek.OVERLAY / ek.verify()['variant_sv']['file']).read_bytes()
    out = {}
    for name, body in (('production', staged(ek.w.MAP_TRIGGER)), ('sv', variant), ('qa3', table)):
        branches = mom_row(body)
        out[name] = walk(branches)
        require(reachable(branches) == set(range(len(branches))) or name == 'qa3', f'{name}: unreachable branch')
    require(out['production']['branches'] == out['sv']['branches'] == 59, 'production branch count')
    require(out['qa3']['branches'] == 60, 'QA branch count')
    out['replay_branches'] = replay(mom_row(table))
    return out


def control():
    keys = [BOOT, *talk_close(9200),                                  # talk 1: QA badges
            *(f'{t}:B:8' for t in range(9700, 10400, 90)),
            '10700:A:8',                                              # talk 2: the gift
            *(f'{10850 + 75 * k}:B:8' for k in range(14)),
            '12000:A:8', '12100:B:8', '12190:B:8',                    # talk 3: ordinary line
            '12300:X:10', '12420:R:10', '12560:A:10', '12700:A:10']   # menu save
    require(len(CAPTURES) <= 18 and CAPTURES == sorted(set(CAPTURES)) and max(CAPTURES) < STOP - 1, 'captures')
    return {'label': LABEL, 'stop_frame': STOP, 'capture_frames': CAPTURES, 'input': ','.join(keys),
            'trace_reads': True, 'supplied_save_seed': SEED,
            'w6c_ingredient': {'travel_position': list(ARRIVAL), 'w6c': STAGE_NAME, 'trainers': 'stand-in',
                               'qa_profile': 'qa3', 'qa_table_sha256': sha256(QA_TABLE.read_bytes()).hexdigest()}}


PURPOSE = ("JI: Mom's first recipe gift (ek5-mom-tf21). Taxi boot into p1_ekhm 1 u from downstairs Mom. Talk 1 (QA "
           "profile qa3) says her ordinary line and sets 3 badges (MIZU, MUSHI, NORMAL). f10700 talk 2: SV's gift "
           "(f10845-11370), including 'You learned how to make Vegetable Sandwiches'. f12060 talk 3: ordinary line "
           'only. Menu save. Pass: saved FEVT_MOTHER_NORMAL_RECIPE_ADD_END and the 3 badges set, MASTER clear '
           '(JI-outcome.json), and the gift lines on screen. Hidden, muted, private save copy; stock host.')


def specs():
    path, spec = HERE / 'JI_mom-a01.json', HERE / 'JI_mom-a01-spec.json'
    path.write_text(json.dumps(control(), indent=2) + '\n')
    spec.write_text(json.dumps({
        'label': f'paldea-{LABEL}', 'purpose': PURPOSE, 'cwd': HERE.as_posix(), 'timeout_seconds': 2400,
        'command': [PY, '-B', (HERE / 'JI_mom_run.py').as_posix(), path.as_posix()],
        'env': {'PYTHONIOENCODING': 'utf-8', 'W6_TALK': 'tf21'}}, indent=2) + '\n')
    Path('D:/Games/Paldea/temp/ji-ready.txt').write_text(
        f"JI (Mom's first recipe gift), static only; nothing run.\n1. {spec.as_posix()}  [UNRUN]\n")
    return [path.name, spec.name]


def mount(value, data):
    import EK5_run
    require(value.get('w6c') == STAGE_NAME and value.get('qa_profile') == 'qa3', 'Expected the JI control')
    table = QA_TABLE.read_bytes()
    require(sha256(table).hexdigest() == value['qa_table_sha256'], 'JI QA table changed')
    out = EK5_run.mount(dict(value, w6c='ek5'), data)
    target = ek.long_path(Path(data) / 'mods' / ek.MOD / 'romfs' / ek.w.MAP_TRIGGER)
    require(target.stat().st_nlink == 1, 'expected a private copy of the talk table')
    target.write_bytes(table)
    return dict(out, qa_profile='qa3', branches=len(mom_row(table)))


def saved_flags(path):
    """Names of the watched flags that are on in an authenticated private save."""
    import W25_run
    from BO_check import SAVE_AUTH, contract, staged_main_path
    raw = path.read_bytes()
    with staged_main_path().open('rb') as exe:
        ro_start = struct.unpack_from('<I', exe.read(256), 0x24)[0]
    with (ek.w.PRIVATE / 'w9/za/main.rodata.bin').open('rb') as ro:
        ro.seek(SAVE_AUTH - ro_start)
        salt = ro.read(128)
    require(len(salt) == 128 and sha256(salt[:64] + raw[:-32] + salt[64:]).digest() == raw[-32:],
            f'save authentication failed: {path}')
    on = W25_run.flags_in(raw, contract())
    return {n for n in (*EXPECT_SET, *EXPECT_CLEAR) if W25_run.w.fnv1a64(n) in on}


def run(path):
    import run_unified_za_qa as qa
    from AS_run_w18_mega import QA, SAVE_MAIN
    plan = json.loads(Path(path).read_bytes())
    seed = QA / '_supplied-saves' / plan['supplied_save_seed'] / 'save/save_0/main'
    require(not saved_flags(seed), 'seed save already holds a watched flag')
    qa.LAYERS['w6c_ingredient'] = 'JI_mom_run'
    result = qa.main(Path(path))
    if result:
        return result
    saved = QA / plan['label'] / SAVE_MAIN
    require(saved.read_bytes() != seed.read_bytes(), 'the run did not save')
    got = saved_flags(saved)
    ok = got == set(EXPECT_SET)
    (QA / plan['label'] / 'JI-outcome.json').write_text(json.dumps({'ok': ok, 'on': sorted(got)}, indent=1) + '\n')
    return 0 if ok else 1


if __name__ == '__main__':
    argv = sys.argv[1:]
    if argv == ['--stage']:
        body = qa_build()[ek.w.MAP_TRIGGER]
        QA_DIR.mkdir(parents=True)
        with QA_TABLE.open('xb') as stream:
            stream.write(body)
        print(json.dumps({'qa_table': str(QA_TABLE), 'bytes': len(body)}))
    elif argv == ['--check']:
        print(json.dumps(check()))
    elif argv == ['--specs']:
        print(json.dumps(specs()))
    elif len(argv) == 1 and argv[0].endswith('.json'):
        raise SystemExit(run(argv[0]))
    else:
        raise SystemExit(__doc__)
