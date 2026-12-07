"""Unit tests for W6T_trainers pure functions (fixtures only: no dumps, no D: reads, no game).

  python -B W6T_trainers_test.py
"""
import math
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import W6T_trainers as T  # noqa: E402

DONOR_POKE = {'devId': 'DEV_YANTYAMU', 'formId': 0, 'sex': 'DEFAULT', 'item': 'ITEMID_NONE', 'level': 4,
              'ballId': 'MONSUTAABOORU', 'waza1': {'wazaId': 'WAZA_TAIATARI', 'isPlusWaza': False},
              'waza2': {'wazaId': 'WAZA_NULL', 'isPlusWaza': False}, 'waza3': {'wazaId': 'WAZA_NULL', 'isPlusWaza': False},
              'waza4': {'wazaId': 'WAZA_NULL', 'isPlusWaza': False}, 'seikaku': 'OTTORI', 'tokusei': 'RANDOM_12',
              'talentValue': {'hp': 0}, 'effortValue': {'hp': 0}, 'rareType': 'NO_RARE', 'scaleValue': 128,
              'isOybn': False}
EMPTY = dict(DONOR_POKE, devId='DEV_NULL', level=0)
DONOR = {'trid': 'Ev_m01_0070', 'trtype': 1, 'trtype2': 1, 'zaRank': 'NONE', 'moneyRate': 12, 'megEvolution': False,
         'lastHand': False, 'aiBasic': True, 'aiHigh': False, 'aiExpert': False, 'aiDouble': False, 'aiRaid': False,
         'aiWeak': False, 'aiItem': False, 'aiChange': False, 'viewRange': 17.0,
         'poke1': DONOR_POKE, **{f'poke{i}': EMPTY for i in range(2, 7)}}


def member(dev='DEV_KUMO1', form=0, level=5, moves=('WAZA_NULL',) * 4, item='ITEMID_NONE', **kw):
    m = {'devId': dev, 'formId': form, 'sex': 'MALE', 'item': item, 'level': level, 'ballId': 'MONSUTAABOORU',
         'seikaku': 'DEFAULT', 'tokusei': 'RANDOM_12', 'rareType': 'NO_RARE', 'talentType': 'VALUE',
         'talentValue': {'hp': 5}, 'effortValue': {'hp': 10}, 'scaleType': 'VALUE', 'scaleValue': 130,
         'gemType': 'DEFAULT'}
    m.update({f'waza{i}': {'wazaId': w, 'pointUp': 0} for i, w in enumerate(moves, 1)})
    m.update(kw)
    return m


def ctx():
    enums = {'SexType': {'DEFAULT', 'MALE', 'FEMALE'}, 'ItemID': {'ITEMID_NONE', 'ITEMID_KIZUGUSURI'},
             'BallID': {'MONSUTAABOORU'}, 'RareType': {'DEFAULT', 'NO_RARE', 'RARE'},
             'TokuseiType': {'RANDOM_12', 'SET_1'}, 'SeikakuType': {'DEFAULT', 'OTTORI'}}
    return {'sv_dev': {'DEV_KUMO1': 917, 'DEV_PIKATYUU': 25, 'DEV_NEWONE': 1011, 'DEV_GONE': 999},
            'za_dev': {'DEV_KUMO1': 917, 'DEV_PIKATYUU': 25},
            'species_keys': {'917': {'in_za_before': False, 'w12': {'ported': True}}, '25': {'in_za_before': True},
                             '1011': {'in_za_before': False, 'w12': {'ported': True}},
                             '999': {'in_za_before': False, 'w12': {'ported': False}}},
            'w12_remap': {'1011': 832}, 'enums': enums,
            'supported_moves': {'WAZA_TAIATARI': True, 'WAZA_HATAKU': True, 'WAZA_TERABAASUTO': False},
            'za_trtypes': {T.fnv1a64(l): l for l in ('MSG_TRTYPE_TANPAN', 'MSG_TRTYPE_STUDENT')},
            'sv_sex': {'tanpan': 'MALE', 'sch_girl': 'FEMALE'}, 'empty_poke': EMPTY}


def sv_row(**kw):
    r = {'trid': 'area01_trainer_tanpan_9', 'trainerType': 'tanpan', 'battleType': '_1vs1', 'moneyRate': 11,
         'aiBasic': True, 'aiHigh': True, 'trNameLabel': 'TRNAME_X', 'poke1': member(),
         **{f'poke{i}': {'devId': 'DEV_NULL'} for i in range(2, 7)}}
    r.update(kw)
    return r


class Pure(unittest.TestCase):
    def test_fnv_matches_stock_trtype(self):
        self.assertEqual(T.fnv1a64('MSG_TRTYPE_BACKPACKER_F'), 4542322475595477710)   # stock Ev_m01_0070.trtype
        self.assertNotEqual(T.fnv1a64('MSG_TRTYPE_TANPAN'), T.fnv1a64('MSG_TRTYPE_STUDENT'))

    def test_tile(self):
        self.assertEqual(T.tile_of(2750.0, -750.0), '05_01')
        self.assertEqual(T.tile_of(2447.5, -729.3), '04_01')
        self.assertEqual(T.tile_of(0.1, -0.1), '00_00')
        self.assertEqual(T.tile_of(4999.9, -4999.9), '09_09')

    def test_to_za_identity_and_ground(self):
        self.assertEqual(T.to_za((1.0, 2.0, -3.0)), [1.0, 2.0, -3.0])
        self.assertEqual(T.to_za((1.0, 2.0, -3.0), lambda x, z: 2.5), [1.0, 2.5, -3.0])
        self.assertEqual(T.to_za((1.0, 2.0, -3.0), lambda x, z: 9.0), [1.0, 2.0, -3.0])     # >2 off: keep source
        self.assertEqual(T.to_za((1.0, 2.0, -3.0), lambda x, z: None), [1.0, 2.0, -3.0])
        def boom(x, z):
            raise OSError('no tile')
        self.assertEqual(T.to_za((1.0, 2.0, -3.0), boom), [1.0, 2.0, -3.0])

    def test_yaw(self):
        self.assertEqual(T.yaw_only([1e-6, -2.2248, -1e-6]), [0.0, -2.2248, 0.0])
        self.assertEqual(T.yaw_only(None), [0.0, 0.0, 0.0])

    def test_ids(self):
        i = T.ident('area01_trainer_sch_girl')
        self.assertEqual(i['flag'], 'CROSSOVER_W6T_AREA01_TRAINER_SCH_GIRL_WON')
        self.assertEqual(i['btl'], 'btl_pld_w6t_area01_trainer_sch_girl')
        self.assertTrue(i['npc'].startswith('npc_pld_w6t_') and i['trid'].startswith('paldea_w6t_'))
        self.assertEqual(len(T.object_name(0)), 24)
        self.assertEqual(len(T.object_name(99999999)), 24)
        self.assertEqual(T.court_name(7), 'bae_pld_w6t_0007')

    def test_family_variants(self):
        rows = [{'id': 100, 'path': 'world/ik_obj_template/npc/x_/tr0041_00_fa00_ra00_boy_m.trsot'},
                {'id': 103, 'path': 'world/ik_obj_template/npc/x_/tr0041_00_fa00_ra03_boy_m.trsot'},
                {'id': 300, 'path': 'world/ik_obj_template/npc/x_/tr0078_00_bo00_ra00_fat_m.trsot'},
                {'id': 260, 'path': 'world/ik_obj_template/npc/x_/tr0073_00_bo00_ra01_old_a_f.trsot'},
                {'id': 83, 'path': 'world/ik_obj_template/npc/x_/tr0036_00_fa02_holo_collector_m.trsot'},
                {'id': 598, 'path': 'world/ik_obj_template/npc/x_/tr0034_00_fa00_ra00_pclady_f_battle.trsot'},
                {'id': 0, 'path': None}]
        f = T.family_variants(rows)
        self.assertEqual(f[('tr0041', 'boy_m')], [100, 103])
        self.assertEqual(f[('tr0078', 'fat_m')], [300])
        self.assertEqual(f[('tr0073', 'old_a_f')], [260])
        self.assertNotIn(('tr0036', 'collector_m'), f)
        self.assertFalse(any(k[0] == 'tr0034' for k in f))

    def test_pick_variant(self):
        a = T.pick_variant('area09_trainer_ol', [111, 108, 109, 110])
        self.assertIn(a, (108, 109, 110, 111))
        self.assertEqual(a, T.pick_variant('area09_trainer_ol', [108, 109, 110, 111]))
        with self.assertRaises(T.Skip):
            T.pick_variant('x', [])

    def test_class_map_complete_and_gendered(self):
        for sv, (label, tr, fam, battle, _) in T.CLASS_MAP.items():
            self.assertTrue(label.startswith('MSG_TRTYPE_') and tr.startswith('tr0') and fam[-2:] in ('_m', '_f'), sv)
        c = T.za_class('sch_girl', 'FEMALE')
        self.assertEqual((c['label'], c['family'], c['gender']), ('MSG_TRTYPE_STUDENT', ('tr0048', 'schoolkids_f'), 1))
        self.assertIn('differs', T.za_class('tanpan', 'FEMALE')['note'])
        self.assertEqual(T.za_class('tanpan', 'MALE')['family'], ('tr0047', 'schoolkids_m'))
        with self.assertRaises(T.Skip):
            T.za_class('gym_leader', 'MALE')

    def test_moves(self):
        sup = ctx()['supported_moves']
        mv, p = T.map_moves(member(moves=('WAZA_TAIATARI', 'WAZA_HATAKU', 'WAZA_NULL', 'WAZA_NULL')), sup)
        self.assertEqual([m['wazaId'] for m in mv], ['WAZA_TAIATARI', 'WAZA_HATAKU', 'WAZA_NULL', 'WAZA_NULL'])
        self.assertEqual(p, 'sv_explicit')
        mv, p = T.map_moves(member(moves=('WAZA_TAIATARI', 'WAZA_TERABAASUTO', 'WAZA_NULL', 'WAZA_NULL')), sup)
        self.assertEqual({m['wazaId'] for m in mv}, {'WAZA_NULL'})
        self.assertTrue(p.startswith('za_level_legal ('))
        self.assertEqual(T.map_moves(member(), sup)[1], 'za_level_legal')

    def test_species(self):
        c = ctx()
        self.assertEqual(T.map_species('DEV_PIKATYUU', c), ('DEV_PIKATYUU', 25, 'za_stock'))
        self.assertEqual(T.map_species('DEV_KUMO1', c), ('DEV_KUMO1', 917, 'w12'))
        self.assertEqual(T.map_species('DEV_NEWONE', c), (832, 1011, 'w12_remap'))
        for bad in ('DEV_GONE', 'DEV_UNKNOWN'):
            with self.assertRaises(T.Skip):
                T.map_species(bad, c)

    def test_member(self):
        c = ctx()
        p, info = T.project_member(member(item='ITEMID_SV_ONLY', gemType='GHOST'), DONOR_POKE, c)
        self.assertEqual((p['devId'], p['level'], p['item'], p['scaleValue'], p['isOybn']), ('DEV_KUMO1', 5, 'ITEMID_NONE', 130, False))
        self.assertEqual(p['talentValue'], {'hp': 5})
        self.assertEqual((info['item_dropped'], info['tera_dropped']), ('ITEMID_SV_ONLY', 'GHOST'))
        self.assertEqual(set(p), set(DONOR_POKE))
        with self.assertRaises(T.Skip):
            T.project_member(member(form=1), DONOR_POKE, c)
        with self.assertRaises(T.Skip):
            T.project_member(member(level=0), DONOR_POKE, c)

    def test_trainer(self):
        c = ctx()
        row, team, cls = T.project_trainer(sv_row(), DONOR, c)
        self.assertEqual(row['trid'], 'paldea_w6t_area01_trainer_tanpan_9')
        self.assertEqual(row['trtype'], T.fnv1a64('MSG_TRTYPE_TANPAN'))
        self.assertEqual((row['moneyRate'], row['aiHigh'], row['viewRange']), (11, True, 17.0))
        self.assertEqual(row['poke2'], EMPTY)
        self.assertEqual(len(team), 1)
        self.assertEqual(set(row), set(DONOR))
        for bad in (sv_row(battleType='_2vs2'), sv_row(poke1={'devId': 'DEV_NULL'}), sv_row(trainerType='karate')):
            with self.assertRaises(T.Skip):
                T.project_trainer(bad, DONOR, c)            # karate: label not in this fixture's Z-A trtype list

    def test_double_as_single(self):
        """W6D: doubles='singles' keeps the whole party in SV slot order on one single row, aiDouble off."""
        c = ctx()
        dbl = sv_row(battleType='_2vs2', aiDouble=True, moneyRate=20,
                     **{f'poke{i}': member(level=i + 4) for i in range(1, 7)})
        with self.assertRaisesRegex(T.Skip, 'double_battle'):
            T.project_trainer(dbl, DONOR, c)
        row, team, _ = T.project_trainer(dbl, DONOR, c, 'singles')
        self.assertEqual([p['level'] for p in team], [5, 6, 7, 8, 9, 10])
        self.assertEqual([row[f'poke{i}']['level'] for i in range(1, 7)], [5, 6, 7, 8, 9, 10])
        self.assertEqual((row['aiDouble'], row['moneyRate'], row['trid']),
                         (False, 20, 'paldea_w6t_area01_trainer_tanpan_9'))
        self.assertEqual(T.project_trainer(sv_row(), DONOR, c, 'singles')[0], T.project_trainer(sv_row(), DONOR, c)[0])

    def test_dlc_exact_form_admission(self):
        c = ctx()
        c['w12_admit'] = lambda dev, form: (832, form, None if (dev, form) == (1011, 2)
                                           else 'exact_form_model_unadmitted')
        c['za_catalog_forms'] = set()
        poke, info = T.project_member(member(dev='DEV_NEWONE', form=2), DONOR_POKE, c)
        self.assertEqual((poke['devId'], poke['formId'], info['source']), (832, 2, 'w12_02'))
        with self.assertRaisesRegex(T.Skip, 'exact_form_model_unadmitted:DEV_NEWONE:1'):
            T.project_member(member(dev='DEV_NEWONE', form=1), DONOR_POKE, c)

    def test_paldea_form_option_preserves_base_and_remaps_alternate(self):
        c = ctx()
        with self.assertRaisesRegex(T.Skip, 'form_review'):
            T.project_member(member(dev='DEV_NEWONE', form=2), DONOR_POKE, c)
        base = T.project_member(member(), DONOR_POKE, c)
        c.update(forms_only=True, w12_03b_models={(832, 7)}, za_catalog_forms=set(),
                 w12_admit=lambda dev, form: (832, 7, None) if (dev, form) == (1011, 2)
                 else (None, None, 'exact_form_model_unadmitted'))
        self.assertEqual(T.project_member(member(), DONOR_POKE, c), base)
        poke, info = T.project_member(member(dev='DEV_NEWONE', form=2), DONOR_POKE, c)
        self.assertEqual((poke['devId'], poke['formId'], info['source']), (832, 7, 'w12_03b'))
        with self.assertRaisesRegex(T.Skip, 'exact_form_model_unadmitted'):
            T.project_member(member(dev='DEV_NEWONE', form=1), DONOR_POKE, c)

    def test_nearest_and_cluster(self):
        pts = [('a', (0.0, 0.0)), ('b', (10.0, 0.0)), ('c', (0.0, 20.0)), ('far', (500.0, 500.0)),
               ('f2', (505.0, 500.0)), ('f3', (500.0, 507.0))]
        self.assertEqual([p[0] for p in T.nearest(pts, (1.0, 1.0), 2)], ['a', 'b'])
        anchor, trio = T.cluster_start(pts, [(480.0, 480.0)])
        self.assertEqual((anchor, sorted(trio)), ('far', ['f2', 'f3', 'far']))
        anchor, trio = T.cluster_start(pts, [(0.0, 0.0)])
        self.assertEqual(anchor, 'a')
        with self.assertRaises(ValueError):
            T.cluster_start(pts[:2], [(0.0, 0.0)])
        self.assertTrue(all(math.dist(dict(pts)[k], dict(pts)[anchor]) <= 60 for k in trio))


if __name__ == '__main__':
    unittest.main(verbosity=1)
