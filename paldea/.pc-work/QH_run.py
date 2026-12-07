"""Run the W22 rev-3 Paradox edge cases on the lead's pinned mh-26 host."""

from hashlib import sha256
import json
from pathlib import Path
import re
import struct
import sys

import JQ_run as JQ
import W20H_run3 as Field

R = JQ.R
HOST, JOB = JQ.HOST_DIR, JQ.HOST_JOB
require = R.require
CASES = {
    # species, form, held item, carried ability, moves, nickname
    'sun': (978, 0, 0, 281, (241, 424, 89, 370), 'Great Tusk'),
    'terrain': (989, 0, 0, 282, (604, 9, 89, 370), 'Iron Hands'),
    'keep': R.PARTIES['lead2-tusk-bundle'][1],
    'control': (6, 0, R.BOOSTER, 66, (241, 424, 53, 163), 'Charizard'),
    'highest': (882, 0, R.BOOSTER, 281, (89, 370, 438, 229), 'Gnawing Vines'),
}


def configure():
    Field.use_stage3()
    R.HOST_DIR, R.HOST_JOB = HOST, JOB
    R.PLANS = {f'qh-{case}-a01': f'QH_{case}-a01.json' for case in CASES}
    for case, row in CASES.items():
        R.PARTIES[f'qh-{case}'] = [None, row]
        if row[2]:
            R.NEEDS_ITEMS.add(f'qh-{case}')
    # Preserve the JQ switch-out and return route for the persistence case.
    R.PARTIES['qh-keep'].append(R.PARTIES['lead2-tusk-bundle'][2])


def held_slot(raw, *, authenticate=False):
    import BO_check as base

    if authenticate:
        with base.staged_main_path().open('rb') as source:
            ro_offset = struct.unpack_from('<I', source.read(256), 0x24)[0]
        with (R.PRIVATE / 'w9/za/main.rodata.bin').open('rb') as source:
            source.seek(base.SAVE_AUTH - ro_offset)
            key = source.read(128)
        require(len(key) == 128 and sha256(key[:64] + raw[:-32] + key[64:]).digest() == raw[-32:],
                'post-battle main must authenticate')
    block = base.party_block(raw, base.contract(), complete_slots=True)
    mon = base.pokemon_codec()[0](block[base.STRIDE:base.STRIDE + base.PREFIX])
    require(mon is not None, 'slot 2 failed to decode')
    return struct.unpack_from('<HH', mon, 8)


def check_plan(path):
    label, env = R.check_plan(path)
    case = label.split('-')[1]
    plan = json.loads(Path(path).read_bytes())
    party = f'qh-{case}'
    require(plan['w22_ingredient'] == f'{party}+wz1' and
            env == {R.SWITCH: 'on', R.W20H_SWITCH: 'on'}, 'expected W22, W20H and the slot-2 WZ1 route')
    require(not (R.PRIVATE / 'runs' / label).exists(), f'{label}: native run label already used')
    return label, case, env, R.battle_save(party)


def verdict(case, log):
    species = CASES[case][0]
    events = [(module, kind, int(frame), rest) for module, kind, frame, rest in Field.LINE.findall(log)]

    def rows(module, kind, *tokens):
        return [(f, r) for m, k, f, r in events if (m, k) == (module, kind) and all(t in r for t in tokens)]

    def subject(kind, *tokens):
        return rows('w22', kind, f'species={species} ', *tokens)

    def stat_write(source):
        return subject('stat', 'stat=atk ', f'boost=atk/{source} wrote') + subject(
            'raw', 'stat=atk ', f'boost=atk/{source} wrote')

    def field_order(setter, source, move):
        settings = rows('w20h', 'field', setter)
        boosts = subject('boost', f'stat=atk x13/10 source={source} applied')
        writes = stat_write(source)
        hits = rows('w20h', 'damage', f'move={move} ', 'wrote')
        for set_f, set_row in settings:
            until = int(re.search(r'\buntil=(\d+)', set_row)[1])
            for boost_f, boost in boosts:
                fighter = re.search(r'\bfighter=[0-9a-f]+\b', boost)[0]
                if any(set_f <= boost_f <= write_f < until and f'{fighter} ' in row for write_f, row in writes
                       ) and any(boost_f <= hit_f < until for hit_f, _ in hits):
                    return True
        return False

    no_consume = not re.search(r'^\[w22\] booster .*\bconsumed\b', log, re.M)
    if case == 'sun':
        return {'sun_before_attack_boost': field_order('set weather=sun move=241 ', 'sun', 424),
                'clear_sunny': bool(rows('w20h', 'sky', 'drive ', 'queue=9 ', 'wrote')),
                'no_booster': not subject('booster')}
    if case == 'terrain':
        return {'terrain_before_attack_boost': field_order('set terrain=electric move=604 ', 'terrain', 9),
                'electric_damage': bool(rows('w20h', 'damage', 'move=9 ', 'terrain=electric ', 'rate=1.3 ')),
                'no_booster': not subject('booster')}
    if case == 'control':
        return {'fight_witness': bool(rows('w20h', 'damage', 'move=424 ', 'weather=sun ', 'rate=1.5 ')),
                'no_subject_passive': not any(subject(kind) for kind in ('bind', 'boost', 'booster')),
                'no_consume': no_consume}
    active = subject('booster', 'item=2850 active held')
    boosts = subject('boost', 'stat=atk x13/10 source=booster applied')
    if case == 'keep':
        ends = subject('end', 'reason=battle-result item=2850')
        sky = rows('w20h', 'sky', 'commit id=')
        field = rows('w20h', 'field', 'set ')
        neutral = []
        for frame, row in active:
            # W20H reports committed overworld weather separately from move-set fields.
            committed = [weather for sky_f, weather in sky if sky_f <= frame]
            if committed and 'commit id=9 ' not in committed[-1] and not any(f <= frame for f, _ in field):
                neutral.append((frame, re.search(r'\bcore=[0-9a-f]+\b', row)[0]))
        return {'booster_in_neutral_field': any(
                    f == boost_f for f, _ in neutral for boost_f, _ in boosts),
                'held_at_result': any(start_f < end_f < 10100 and f'{core} ' in end
                                      for start_f, core in neutral for end_f, end in ends),
                'no_consume': no_consume}
    # The first bind logs the five live stats in Atk/Def/SpA/SpD/Spe order, before applying the item.
    binds = subject('bind', 'passive=protosynthesis ')
    fighter = re.search(r'\bfighter=([0-9a-f]+)', binds[0][1])[1] if binds else None
    stats = tuple(map(int, re.search(r'\bstats=([\d/]+)', binds[0][1])[1].split('/'))) if binds else ()
    scaled = False
    for _, row in stat_write('booster'):
        was, now = map(int, re.search(r'\bwas=(\d+) now=(\d+)', row).groups())
        scaled |= f'fighter={fighter} ' in row and now == min(65535, (was * 13 + 5) // 10) and now > was
    return {'unique_highest_attack': len(stats) == 5 and stats[0] > max(stats[1:]),
            'boost_picks_attack_on_entry': bool(binds) and any(
                f == binds[0][0] and f'fighter={fighter} ' in row for f, row in boosts),
            'correct_attack_write': scaled, 'no_consume': no_consume}


def run_plan(path):
    import MH_build as mh
    import MH_module_run as runner

    label, case, env, seeded = check_plan(path)
    runner.HOST_DIR, runner.HOST_JOB = HOST, JOB
    modules = {m.key: m.sources for m in mh.modules_for(JOB)}
    require('W22_passives3.c' in modules.get('w22', ()) and 'W20H_moves3.c' in modules.get('w20h', ()),
            'requires W22 rev 3 and W20H stage 3')
    require(runner.host_pin() is not None, f'Build and smoke {JOB} first')
    scope = runner.runner(env)
    scope['LAYERS']['w22_ingredient'] = 'W22_run'
    status = scope['main'](path)
    if status:
        return status
    out = runner.QA / label
    log = (out / 'game.log').read_text(encoding='utf-8', errors='replace')
    gate = re.findall(rf'\[mh-gate\] {JOB} merged host, (\d+) module switches set', log)
    w22 = JQ.R2.INSTALL.search(log)
    w20h = Field.INSTALL.search(log)
    require(gate and set(gate) == {'2'} and JQ.REV3.search(log) and w22
            and w22.group(1, 4, 5, 7) == ('on', '2850', '1', 'serial')
            and w20h and w20h.group(1, 4, 5, 6, 7) == ('on', '1', '1', '1', '1'),
            'expected the pinned host and both module installs with linked field and battle serial')
    checks = verdict(case, log)
    if case == 'keep':
        saved = (out / 'save/save_0/main').read_bytes()
        checks['fresh_signed_save_holds_booster'] = (
            saved != seeded and held_slot(saved, authenticate=True) == (978, R.BOOSTER))
    passed = all(checks.values())
    result = {'label': label, 'host': HOST, 'checks': checks, 'log_passed': passed, 'visual_review': 'pending'}
    (out / 'qh-run.json').write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(result))
    return int(not passed)


if __name__ == '__main__':
    configure()
    raise SystemExit(run_plan(Path(sys.argv[1])))
