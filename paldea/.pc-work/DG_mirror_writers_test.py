"""Read-only trigger and registration fixtures for DG."""

import unittest

import CL_raids as cl
import CV_raid_native as cv
from DD_progress_flags import AREA_ZERO_OPEN, CHAMPION, MIRRORS, STAR_BASES
from DG_mirror_writers import STAR_BOSSES, receipt, set_true
import W6C_trigger as trigger
import W6T_trainers as trainer
import W9_boss_build as boss
from W9_flat_write import encode_guess
from W7_sv_registration import rows as flag_rows


def boss_table(keys, chained=None):
    rows = [dict(s0=key, s13='boss_pld_star', **({'s14': 'next_phase'} if key == chained else {}))
            for key in keys]
    return encode_guess({'s0': {'_vector_of_tables': len(rows), 'items': rows}})


class MirrorWriters(unittest.TestCase):
    def test_registered_writers(self):
        self.assertEqual(set(STAR_BOSSES.values()), set(STAR_BASES.values()))
        self.assertEqual(set(STAR_BOSSES.values()) | {CHAMPION, AREA_ZERO_OPEN}, set(MIRRORS))
        self.assertEqual(receipt(STAR_BOSSES)['progression_mirror_sets'], STAR_BOSSES)
        with self.assertRaisesRegex(ValueError, 'outside'):
            receipt({'raid': 'CROSSOVER_CV_WON'})

    def test_stock_victory_commands_already_target_system_flags(self):
        _, system_flags = flag_rows((trigger.BIN / 'flag/system_flag.bin').read_bytes())
        for kind, path in ((12, 'trainer_battle/trigger_trainer_battle_global.bin'),
                           (20, 'boss_battle/trigger_boss_battle_global.bin')):
            rows = trigger.rows((trigger.BIN / 'trigger' / path).read_bytes())
            writes = {cmd['params'][0] for row in rows if row['kind'] == kind
                      for branch in row['branches'] for group in branch['cmds'] for cmd in group
                      if cmd['code'] == 8 and cmd['params'] and cmd['params'][-1] == 'TRUE'}
            self.assertTrue(writes.intersection(system_flags), path)

    def test_only_first_champion_trainer_victory_extends_existing_won_commands(self):
        entries = [{'sv_id': name, 'ids': trainer.ident(name)} for name in (
            'chairperson_01', 'chairperson_02', 'dan_aku_boss_01', 'gym_test', 'ordinary_trainer')]
        base = (trainer.ZA / 'ik_event/bin/trigger/trainer_battle/trigger_trainer_battle_global.bin').read_bytes()
        legacy = trigger.rows(trainer.build_result(base, entries))
        result = trigger.rows(trainer.build_result(base, entries, trainer.champion_sets(entries)))
        self.assertEqual([row['kind'] for row in result[-len(entries):]], [12] * len(entries))
        champion_index = len(legacy) - len(entries)
        self.assertEqual(result[:champion_index], legacy[:champion_index])
        self.assertEqual(result[champion_index + 1:], legacy[champion_index + 1:])
        commands = result[-len(entries)]['branches'][0]['cmds'][0]
        self.assertEqual(commands, [set_true(entries[0]['ids']['flag']), set_true(CHAMPION)])

    def test_only_terminal_star_boss_victories_write(self):
        base = (boss.ZA / boss.BOSS_RESULT).read_bytes()
        keys = [*STAR_BOSSES, 'spn_pld_titan_02', 'spn_pld_cv0001', 'spn_boss_0359_01']
        table = boss_table(keys)
        body = boss.build_mirror_results(base, table)
        rows = trigger.rows(body)
        self.assertEqual(rows[:-5], trigger.rows(base))
        for row in rows[-5:]:
            key, = row['params']
            flag = STAR_BOSSES[key]
            self.assertEqual(row['kind'], 20)
            self.assertEqual(row['branches'], [{
                'conds': [[{'name': 'flag_condition', 'op': 2, 'params': [flag]}]],
                'cmds': [[set_true(flag)]],
            }])
        with self.assertRaisesRegex(ValueError, 'terminal'):
            boss.build_mirror_results(base, boss_table(keys, chained=keys[0]))
        with self.assertRaisesRegex(ValueError, 'already has a trigger'):
            boss.build_mirror_results(body, table)

    def test_raid_victory_preserves_local_flag_and_inherited_boss_rows(self):
        active = [{'npc': 'npc_cv_dg_fixture', 'boss': 'spn_cv_dg_fixture',
                   'won': 'CROSSOVER_CV_DG_FIXTURE', 'payout': [('ITEM_FIXTURE', 2)]}]
        legacy = cv.triggers(active)
        self.assertEqual(cv.triggers(active, mirror_writers=True), legacy)
        stock = (boss.ZA / boss.BOSS_RESULT).read_bytes()
        star = boss.build_mirror_results(stock, boss_table(STAR_BOSSES))
        merged = trigger.rows(cv.triggers(active, mirror_writers=True, result_base=star)[cl.RESULT])
        self.assertEqual(merged[:-1], trigger.rows(star))
        self.assertEqual(merged[-1]['branches'][0]['cmds'][0], [
            {'code': 25, 'params': ['ITEM_FIXTURE', '2']}, set_true(active[0]['won']),
        ])
        with self.assertRaisesRegex(ValueError, 'raid-local'):
            cv.triggers([dict(active[0], won=CHAMPION)], mirror_writers=True)


if __name__ == '__main__':
    unittest.main()
