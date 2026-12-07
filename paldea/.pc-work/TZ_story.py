"""SV script order and event rows for the lighthouse-to-academy opening."""

import EK5_stage as E
import W25C_menu as menu
from RN_open import LH
from TF_open_lua import HEAL

WORLD, CITY, HALL = 'p1_wrlv', 'p1_msc1', 'p1_acad'
CLASS, DORM, YARD, OFFICE = 'p1_eh01', 'p1_eh04', 'p1_eh09', 'p1_eh10'
NEMONA, CLAVELL, PENNY, JACQ = 4003, 4010, 4006, 4011
STAR_F, STAR_M = 'star_f', 'star_m'
LOCATIONS = {
    'lookout': (WORLD, (2591.582, 118.673, -929.170), 3.055, NEMONA),
    'platos': (WORLD, (2467.560, 59.500, -1122.040), .436, NEMONA),
    'gate': (WORLD, (2392.52, 99.10, -1387.0), 0, NEMONA),
    'city': (CITY, (2371.685, 119.049, -1537.456), 0, NEMONA),
    'penny': (CITY, (2393.0, 142.597, -1754.0), 1.396, PENNY),
    'star_a': (CITY, (2397.50, 142.597, -1753.0), -1.745, STAR_F),
    'star_b': (CITY, (2397.00, 142.582, -1752.0), -1.920, STAR_M),
    'stairs': (CITY, (2392.0, 159.102, -1789.007), 0, NEMONA),
    'hall': (HALL, (0.0, 0.0, -4.5), 0, NEMONA),
    'director': (HALL, (5.0, .007, -7.0), -.785, CLAVELL),
    'class': (CLASS, (0.0, 0.0, -3.5), 0, JACQ),
    'office': (OFFICE, (0.0, 0.0, -14.0), 0, CLAVELL),
    'dorm': (DORM, (-3.5, 0.0, 0.0), -1.571, NEMONA),
    'yard': (YARD, (0.0, 0.0, -7.0), 0, CLAVELL),
}
GATE_LANDING = (2392.460, 114.612, -1526.120)
POST_ASSEMBLY = (2392.332, 165.680, -1886.790)
ROUTE = ('area01_trainer_tanpan', 'area01_trainer_sch_infant_f', 'area01_trainer_sch_girl',
         'area01_trainer_tanpan_1', 'area01_trainer_deliverer')
SV_SCENES = ('0190', '0210', '0215', '0220', '0225', '0230', '0240', '0250', '0260',
             '0270', '0275', '0278', '0280', '0285', '0290')
FLAG_KEYS = ('lookout', 'platos', 'gate_done', 'gate_win', 'entered', 'city', 'penny', 'star_a', 'star_b',
             'stairs', 'hall', 'class', 'office', 'dorm', 'rest', 'hunt')
QA_SEEDS = {
    'lookout': ('lookout', ()),
    'route': ('route', ('lookout',)),
    'platos': ('platos', ('lookout',)),
    'gate': ('gate', ('lookout', 'platos')),
    'gatepost': ('gate', ('lookout', 'platos', 'gate_done', 'gate_win')),
    'city': ('city', ('entered',)),
    'penny': ('penny', ('city',)),
    'star_a': ('star_a', ('penny',)),
    'star_b': ('star_b', ('penny', 'star_a')),
    'stairs': ('stairs', ('star_b',)),
    'hall': ('hall', ('stairs',)),
    'class': ('class', ('hall',)),
    'office': ('office', ('class',)),
    'dorm': ('dorm', ('office',)),
    'hunt': ('yard', ('rest',)),
}


def flag(key):
    if key not in FLAG_KEYS:
        raise ValueError(f'Unknown TZ flag {key}')
    return 'PLD_TZ_' + key.upper()


def actor(key):
    return f'npc_pld_tz_{key}'


def move(area, point, yaw=180):
    return E.cmd(6, area, *(f'{v:.3f}' for v in point), '0.0', f'{yaw:.3f}', '0')


def rows(bank, battles, links):
    talk, choices, menus = [], [], {}
    heal = E.cmd(22, 'DemoPlay', HEAL)

    def say(who, n, *labels):
        return E.cmd(3, actor(who), bank.name, bank.msg(*(f'common_{n}_{s}' for s in labels)), '1')

    def done(key):
        return E.setflag(flag(key))

    def on(key):
        return E.on(flag(key))

    def row(who, before, after, *commands):
        conds = [E.on(LH) if before == LH else on(before), E.off(flag(after))]
        talk.append(E.row(1, [actor(who)], E.branch(conds, *commands)))

    def choice(who, n, prompt, options, arms):
        name = menu.key('tz_' + n + '_' + prompt)
        base = 29400 + 10 * len(menus)
        menus[name] = {'prompt': bank.msg(f'common_{n}_{prompt}'),
                       'options': [bank.msg(f'common_{n}_{s}') for s in options],
                       'bank': bank.name, 'speaker': None, 'base': base, 'cancel': False}
        for i, body in enumerate(arms):
            branches = body if isinstance(body[0], dict) and 'conds' in body[0] else [E.branch([E.always()], *body)]
            choices.append(E.row(10, [menu.HOST, str(base + i)], *branches))
        return E.cmd(22, menu.HOST, name)

    def lookout(answer):
        return [say('lookout', '0190', 'rival_05' + answer, 'rival_01', 'rival_08', 'rival_09',
                    'rival_10', 'rival_06', 'rival_07', 'rival_11'), done('lookout')]

    row('lookout', LH, 'lookout',
        say('lookout', '0190', 'rival_02', 'rival_03'),
        choice('lookout', '0190', 'rival_04', ('select_01', 'select_02'), [lookout('a'), lookout('b')]))
    row('platos', 'lookout', 'platos',
        say('platos', '0210', 'rival_01', 'rival_02', 'rival_03', 'rival_04'),
        say('nurse', '0210', 'pokecen_01', 'pokecen_02', 'pokecen_06'), say('mart', '0210', 'shop_01'),
        say('nurse', '0210', 'pokecen_03', 'pokecen_04', 'pokecen_05'),
        say('platos', '0210', 'rival_10', 'rival_11'), say('platos', '0210', 'system_01'),
        say('nurse', '0210', 'pokecen_07', 'pokecen_08'),
        say('platos', '0210', 'rival_05', 'rival_06', 'rival_08', 'rival_09'), done('platos'))

    def gate_fight(reply):
        lead = [say('gate', '0215', reply, 'rival_07')]
        return [E.branch([E.work(E.CHOICES[key][0])], *lead, E.cmd(23, value))
                for key, value in battles['gate'].items()]

    def gate_exit(*labels):
        return [say('gate', '0215', *labels), E.cmd(25, 'ITEMID_GENKINOKAKERA', '3'),
                say('gate', '0215', 'rival_09', 'rival_10'),
                done('entered'), move(CITY, GATE_LANDING)]

    gate = choice('gate', '0215', 'rival_05', ('select_01', 'select_02'),
                  [gate_fight('rival_06a'), gate_fight('rival_06b')])
    talk.append(E.row(1, [actor('gate')],
                      E.branch([on('gate_done'), on('gate_win'), E.off(flag('entered'))],
                               *gate_exit('rival_08a', 'rival_12', 'rival_13')),
                      E.branch([on('gate_done'), E.off(flag('entered'))], *gate_exit('rival_08b', 'rival_14')),
                      E.branch([on('platos'), E.off(flag('gate_done'))],
                               say('gate', '0215', 'rival_02', 'rival_04'), heal, gate)))

    def city(reply):
        return [say('city', '0220', reply, 'rival_06', 'rival_07', 'rival_08', 'rival_09',
                    'rival_12', 'rival_13', 'rival_10', 'rival_11'), done('city')]

    row('city', 'entered', 'city', say('city', '0220', 'rival_00', 'rival_01', 'rival_02', 'rival_03'),
        choice('city', '0220', 'rival_04', ('select_01', 'select_02'), [city('rival_05a'), city('rival_05b')]))
    row('penny', 'city', 'penny', say('star_a', '0225', 'sitappa_a_01'), say('penny', '0225', 'botan_01'),
        say('star_b', '0225', 'sitappa_b_01'), say('penny', '0225', 'botan_02'),
        say('star_a', '0225', 'sitappa_a_02'), done('penny'))
    row('star_a', 'penny', 'star_a', say('star_b', '0225', 'sitappa_b_02', 'sitappa_b_03'),
        say('star_a', '0225', 'sitappa_a_03', 'sitappa_a_04', 'sitappa_a_05'),
        say('star_b', '0225', 'sitappa_b_04'), say('star_a', '0225', 'sitappa_a_06', 'sitappa_a_07'),
        heal, E.cmd(23, battles['star_a']))
    row('star_b', 'star_a', 'star_b', say('star_a', '0225', 'sitappa_a_08'),
        say('star_b', '0225', 'sitappa_b_05', 'sitappa_b_06'), say('stairs', '0225', 'rival_01'),
        say('star_a', '0225', 'sitappa_a_09'), say('star_b', '0225', 'sitappa_b_07'),
        say('stairs', '0225', 'rival_02', 'rival_03', 'rival_04', 'rival_05'),
        say('star_b', '0225', 'sitappa_b_08'),
        say('stairs', '0225', 'rival_06', 'rival_07', 'rival_19', 'rival_20', 'rival_08', 'rival_09'),
        say('star_b', '0225', 'sitappa_b_09'), say('stairs', '0225', 'rival_10'),
        say('star_b', '0225', 'sitappa_b_10'), say('stairs', '0225', 'rival_11'),
        heal, E.cmd(23, battles['star_b']))
    row('stairs', 'star_b', 'stairs',
        say('stairs', '0225', 'rival_22', 'rival_23', 'rival_24', 'rival_25'),
        say('star_b', '0225', 'sitappa_b_11'), say('star_a', '0225', 'sitappa_a_10'),
        say('stairs', '0225', 'rival_14', 'rival_15'), say('penny', '0225', 'botan_03', 'botan_04', 'botan_05'),
        say('stairs', '0225', 'rival_16', 'rival_17', 'rival_18'), done('stairs'), links['hall'])

    def welcome(reply):
        return [say('director', '0230', reply, 'head_teacher_03'), say('hall', '0230', 'rival_04', 'rival_09'),
                say('director', '0230', 'head_teacher_07'), say('hall', '0230', 'rival_10'),
                say('director', '0230', 'head_teacher_08'), say('hall', '0230', 'rival_11'),
                say('director', '0230', 'head_teacher_09', 'head_teacher_10', 'head_teacher_11'),
                say('hall', '0230', 'rival_12'), say('director', '0230', 'head_teacher_12', 'head_teacher_04'),
                say('hall', '0230', 'rival_05'), say('director', '0230', 'head_teacher_05'),
                say('hall', '0230', 'rival_06'), done('hall'), links['class']]

    row('hall', 'stairs', 'hall', say('hall', '0230', 'rival_00b', 'rival_01', 'rival_02', 'rival_03'),
        say('director', '0230', 'head_teacher_01'),
        choice('director', '0230', 'head_teacher_02', ('select_01', 'select_02'),
               [welcome('head_teacher_02a'), welcome('head_teacher_02b')]))
    row('class', 'hall', 'class',
        say('class', '0240', 'teacher_00', 'teacher_01', 'teacher_02', 'teacher_03',
            'teacher_05', 'teacher_06', 'teacher_07', 'teacher_08', 'teacher_09', 'teacher_10'),
        say('class', '0240', 'system_01'), say('class', '0250', 'system_01', 'system_02', 'system_03'),
        say('class', '0260', 'system_01'), say('class', '0260', 'head_teacher_01', 'head_teacher_02', 'head_teacher_03'),
        say('class', '0260', 'system_02'), done('class'), links['office'])
    row('office', 'class', 'office',
        say('office', '0270', 'head_teacher_01', 'head_teacher_02b', 'head_teacher_03', 'head_teacher_05',
            'head_teacher_06', 'head_teacher_07'),
        say('office', '0270', 'hakase_01b', 'hakase_02b', 'hakase_03b', 'hakase_04b', 'hakase_05b',
            'hakase_07b', 'hakase_08b', 'hakase_09b', 'hakase_19b', 'hakase_10b', 'hakase_11b',
            'hakase_12b', 'hakase_14b', 'hakase_15b', 'hakase_16b', 'hakase_17b', 'hakase_18b'),
        say('office', '0270', 'head_teacher_09', 'head_teacher_10', 'head_teacher_11', 'head_teacher_12'),
        say('office', '0275', 'rival_00', 'rival_01', 'rival_02', 'rival_03', 'rival_04'), done('office'), links['dorm'])
    row('dorm', 'office', 'dorm',
        say('dorm', '0278', 'rival_01', 'rival_02', 'rival_a', 'rival_b', 'rival_c', 'rival_03'),
        say('dorm', '0280', 'system_02'), heal, say('dorm', '0280', 'system_00b', 'system_01'),
        say('dorm', '0285', 'system_01', 'announcement_01', 'announcement_02', 'system_02'),
        say('dorm', '0285', 'rival_01', 'rival_02'), done('dorm'), done('rest'), links['yard'])
    row('yard', 'rest', 'hunt',
        say('yard', '0290', *(f'head_teacher_{i:02}' for i in range(1, 19))),
        done('hunt'), move(CITY, POST_ASSEMBLY))
    return E.w.wrap_prebattle(talk), E.w.wrap_prebattle(choices), menu.mark_prebattle(menus, choices)
