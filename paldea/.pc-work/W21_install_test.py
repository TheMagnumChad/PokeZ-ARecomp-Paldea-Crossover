"""W21 synthetic tests: manifest integrity, ordering, edition/Compass policy, resume and rebuild-on-change.
No game data, generator, compiler or lock. Install runs against a temporary private root with a stub runner."""
import argparse
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import W21_install as W


def namespace(**kw):
    base = dict(config=None, launcher_root=None, fixture=True, compass=None, compass_partial=False, private_root=None,
                only=None, json=True, no_checks=True, jobs=1, deep=False, timeout=60, report=None, resume=True,
                progress_file=None, lead_slot=False, relocatable=True, lead_checks=False, command='plan', preview_edition=None)
    return argparse.Namespace(**{**base, **kw})


def inputs(edition='violet', compass=True, partial=False, fixture=True, private=None, sources=None):
    return W.Inputs(edition, fixture, compass, partial, [], sources, None, W.LAUNCHER, Path(private or W.PRIVATE))


class Manifest(unittest.TestCase):
    def test_real_manifest_orders_and_scripts_exist(self):
        _, steps = W.load_steps()
        order = W.topo_order(steps)
        self.assertEqual(order[0], 'ay-validate')
        self.assertEqual(order[-1], 'bh-handoff')
        seen = set()
        for sid in order:
            self.assertTrue(set(steps[sid]['depends']) <= seen, sid)
            seen.add(sid)
        for sid, step in steps.items():
            for name in W.source_files(step):
                self.assertTrue((W.HERE / name).is_file(), f'{sid}: {name}')
            for argv in W.commands(step.get('check'), inputs(), step):
                self.assertTrue((W.HERE / argv[0]).is_file(), f'{sid}: {argv[0]}')

    def test_release_launch_env_is_declared(self):
        import W21_launch   # JO: bh-handoff declares the release module switches; cv-sidecar on, FLAGS_EXT off
        env, off = W21_launch.declared(W.load_steps()[1])
        self.assertEqual(env['LARECOMP_CV_SIDECAR'], '1')
        self.assertIn('LARECOMP_FLAGS_EXT', off)
        self.assertEqual(env['LARECOMP_QA_BC_WRLD'], '1')
        self.assertEqual(env['LARECOMP_QA_BC_ROYALE'], '1')
        self.assertTrue({'LARECOMP_QA_BC_WEATHER', 'LARECOMP_QA_BC_LIGHT'} <= set(off))
        self.assertTrue({'LARECOMP_HM_SHOP_PRICE', 'LARECOMP_MP_MEAL', 'LARECOMP_HJ_PICNIC', 'LARECOMP_FOL',
                         'LARECOMP_JA_RIDE', 'LARECOMP_W25T3_ESP'} <= set(env))

    def test_map_switches_follow_host_support(self):
        import W21_launch   # TA: bb-map-travel switches only where the host plan declares them; SP_MAP only with sp-map
        plain = {'modules': [{'key': 'bb-map-travel'}], 'module_switches': {'bb-map-travel': list(W21_launch.MAP_SWITCHES)}}
        self.assertEqual(set(W21_launch.map_env(plain)), set(W21_launch.MAP_SWITCHES))
        self.assertEqual(W21_launch.map_env({'modules': [], 'module_switches': {}}), {})
        sp = {'modules': [{'key': 'sp-map'}], 'module_switches': dict(plain['module_switches'], **{'sp-map': ['LARECOMP_SP_MAP']})}
        self.assertEqual(W21_launch.map_env(sp)['LARECOMP_SP_MAP'], '1')
        self.assertNotIn('LARECOMP_SP_MAP', W21_launch.map_env(plain))
        W21_launch.check_map(W21_launch.host_manifest('mh-25'))   # real selected host: three switches, no sp-map

    def test_map_atlas_step_matches_host_loader(self):
        import TC_map_atlas as tc   # TC: step output = exactly what the host atlas loader accepts, sealed by W21_launch
        import W21_launch
        self.assertEqual(tc.host_constants(), (4096, 8_388_608))
        for blob in (b'', bytes(tc.BYTES - 1), bytes(tc.BYTES + 1)):   # size is checked before any hash
            with self.assertRaises(ValueError):
                tc.validate_atlas(blob, 'paldea')
        with self.assertRaises(ValueError):
            tc.validate_atlas(bytes(tc.BYTES), 'paldea')               # right size, wrong role hash
        step = W.load_steps()[1]['tc-map-atlas']
        self.assertIn('ay-validate', step['depends'])
        self.assertTrue(step['outputs'][0]['path'].endswith('map-atlas-01') and step['check'])
        with tempfile.TemporaryDirectory(dir='D:/Games/Paldea/temp') as temp:
            layer = Path(temp) / 'layer'
            (layer / 'host/map').mkdir(parents=True)
            for region in tc.EXPECTED:
                (layer / 'host/map' / f'{region}.bc1').write_bytes(region.encode())
            host = {'modules': [{'key': 'bb-map-travel'}],
                    'module_switches': {'bb-map-travel': list(W21_launch.MAP_SWITCHES)}}
            doc = W21_launch.write(layer, Path(temp) / 'rt', host_plan=host)
            self.assertEqual(sorted(k for k in doc['env'] if 'MAP_ATLAS' in k),
                             ['LARECOMP_QA_MAP_ATLAS_LUMIOSE', 'LARECOMP_QA_MAP_ATLAS_PALDEA'])   # DLC atlases only with sp-map
            self.assertEqual(set(doc['data']) >= {'host/map/lumiose.bc1', 'host/map/paldea.bc1'}, True)
            sp = dict(host, modules=host['modules'] + [{'key': 'sp-map'}],
                      module_switches=dict(host['module_switches'], **{'sp-map': ['LARECOMP_SP_MAP']}))
            self.assertEqual(sum('MAP_ATLAS' in k for k in W21_launch.write(layer, Path(temp) / 'rt', host_plan=sp)['env']), 4)
        if (tc.REFERENCE_OUT / 'manifest.json').is_file():           # the retained reference stage, when built
            self.assertEqual(tc.check(tc.REFERENCE_OUT), 4)

    def test_cycle_is_refused(self):
        steps = {'a': {'id': 'a', 'depends': ['b']}, 'b': {'id': 'b', 'depends': ['a']}}
        with self.assertRaises(ValueError):
            W.topo_order(steps)


class Policy(unittest.TestCase):
    def test_violet_defaults_to_compass(self):
        inp = W.resolve_inputs(namespace())
        self.assertTrue(inp.compass)
        self.assertFalse(inp.partial)

    def test_violet_partial_is_ignored(self):
        inp = W.resolve_inputs(namespace(compass_partial=True))
        self.assertFalse(inp.partial)
        self.assertTrue(any('only applies to Scarlet' in n for n in inp.notices))

    def test_compass_only_steps_skip_when_off(self):
        _, steps = W.load_steps()
        stock = inputs(compass=False)
        self.assertEqual(W.active(steps['w13-compass-apply'], stock), 'Compass profile off')
        self.assertIsNone(W.active(steps['w13-compass-apply'], inputs()))

    def test_scarlet_expansions(self):
        _, steps = W.load_steps()
        sc = inputs('scarlet', compass=True, partial=True, fixture=False,
                    sources={'za': {}, 'sv': {'version': '4.0.0', 'edition': 'scarlet'}})
        sc.config = Path('C:/private/crossover.local.json')
        ao = W.commands(steps['w5-ao']['build'], sc, steps['w5-ao'])[0]
        self.assertEqual(ao[-3:], [str(sc.config), '--compass', '--compass-partial'])
        self.assertIn('--config', ao)
        uni = W.commands(steps['w10-uniforms']['build'], sc, steps['w10-uniforms'])[0]
        self.assertEqual(uni[-1], 'naranja')
        w5d = W.commands(steps['w5d-dlc-spawns']['build'], sc, steps['w5d-dlc-spawns'])[0]
        self.assertIn('--compass-partial', w5d)
        out = W.outputs(steps['w13-compass-apply'], sc)[0]['path']
        self.assertEqual(out.name, f'scarlet-{sc.id24()}')
        stock = inputs('scarlet', compass=False, fixture=False, sources=sc.sources)
        bag_step = steps['w10-school-bags']
        violet = inputs()
        self.assertEqual(W.active(bag_step, violet), 'optional (pass --sv-school-bags)')
        violet.sv_school_bags = stock.sv_school_bags = True
        self.assertIsNone(W.active(bag_step, violet))
        self.assertEqual(W.active(bag_step, stock), 'Unavailable for scarlet')
        for category, flag in W.SV_WARDROBE.items():
            step = steps[f'w10-sv-{category}']
            self.assertEqual(W.active(step, violet), f'optional (pass --sv-{flag})')
            violet.sv_wardrobe = stock.sv_wardrobe = (category,)
            self.assertIsNone(W.active(step, violet))
            self.assertEqual(W.active(step, stock), 'Unavailable for scarlet')
        violet.sv_wardrobe = tuple(W.SV_WARDROBE)
        self.assertEqual((W.wardrobe_tag(violet), W.wardrobe_tag(stock)), ('c3f', ''))
        step = steps['w5-wrlv']
        for inp in (sc, stock, inputs()):
            build, = W.commands(step['build'], inp, step)
            self.assertEqual(Path(build[build.index('--ao') + 1]), W.outputs(steps['w5-ao'], inp)[0]['path'])
            gifts = Path(build[build.index('--w13') + 1])
            self.assertEqual(gifts, W.outputs(steps['w13-gifts'], inp)[0]['path'] / f'{inp.profile}-world')
            self.assertEqual(Path(build[build.index('--out') + 1]), W.outputs(step, inp)[0]['path'])
            self.assertEqual('--compass' in build, inp.compass)
            self.assertEqual('--w5r' in build, not inp.compass)
            self.assertEqual(bool(W.active(steps['w5r-registration'], inp)), inp.compass)
        self.assertIn('--stock', W.commands(steps['w6t-trainers']['build'], stock, steps['w6t-trainers'])[0])
        self.assertEqual([o['path'].name for o in W.outputs(steps['w10-uniforms'], stock)], ['academy-uniform-15'])


class Install(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.steps = {
            'ay-validate': {'id': 'ay-validate', 'workstream': 'AY', 'title': 'v', 'builtin': 'validate', 'depends': []},
            'a': {'id': 'a', 'workstream': 'X', 'title': 'a', 'depends': ['ay-validate'], 'build': ['gen_a.py'],
                  'outputs': [{'path': 'a', 'manifest': 'manifest.json'}], 'est_seconds': 2},
            'b': {'id': 'b', 'workstream': 'X', 'title': 'b', 'depends': ['a'], 'build': ['gen_b.py'],
                  'outputs': [{'path': 'b', 'manifest': None}], 'est_seconds': 1},
        }
        self.order = W.topo_order(self.steps)
        self.calls = []

    def tearDown(self):
        self.tmp.cleanup()

    def test_ogerpon_install_texture_hashes_match(self):
        import UC_og_textures as UC
        from sv_source import Source

        _, steps = W.load_steps()
        step = steps['w12-ogerpon-textures']
        order = W.topo_order(steps)
        self.assertLess(order.index('w12-pokemon'), order.index(step['id']))
        self.assertLess(order.index(step['id']), order.index('bh-handoff'))
        identity = {'title': 'owned Violet test copy'}
        fixture = Source('violet', self.root / 'reference.bin')
        owned = Source('violet', self.root / 'owned.bin', argparse.Namespace(identity=lambda: identity))
        hashes = []
        for source in (fixture, owned):
            inp = inputs(private=self.root, fixture=source is fixture,
                         sources={'sv': identity} if source.game else None)
            output, = W.outputs(step, inp)
            argv, = W.commands(step['build'], inp, step)
            with patch.object(UC, 'fixture_or_selected', return_value=source), \
                 patch.object(UC, 'Game') as archive, patch('sys.argv', argv):
                game = archive.return_value.__enter__.return_value
                game.owners.side_effect = lambda paths: {path: ['pack'] for path in paths}
                game.read.side_effect = lambda path, pack: b'BNTX' + path.encode()
                UC.main()
                archive.assert_called_once_with('sv', source=source)
                self.assertEqual(game.read.call_count, 12)
            hashes.append(UC.check(output['path']))
        self.assertEqual(len(hashes[0]), 12)
        self.assertEqual(hashes[0], hashes[1])

    def runner(self, argv, inp):
        self.calls.append(argv[0])
        name = 'a' if argv[0] == 'gen_a.py' else 'b'
        out = inp.private / name
        out.mkdir(exist_ok=True)
        (out / 'x.bin').write_bytes(b'xyz')
        if name == 'a':
            (out / 'manifest.json').write_text(json.dumps({'files': {'x.bin': {'bytes': 3}}}))
        return 0, 'ok'

    def install(self, inp):
        return W.cmd_install(namespace(), self.steps, self.order, inp, runner=self.runner)

    def test_resume_then_rebuild_on_source_change(self):
        inp = inputs(private=self.root)
        self.assertEqual(self.install(inp), 0)
        self.assertEqual(self.calls, ['gen_a.py', 'gen_b.py'])
        self.calls.clear()
        self.assertEqual(self.install(inp), 0)
        self.assertEqual(self.calls, [])                      # resumed: both current
        (self.root / 'a' / 'x.bin').write_bytes(b'xy')         # damaged output fails verification -> rebuild a only
        self.assertEqual(self.install(inp), 0)
        self.assertEqual(self.calls, ['gen_a.py'])
        self.calls.clear()
        changed = inputs(private=self.root, compass=False)    # profile change: new state dir, full rebuild
        self.assertEqual(self.install(changed), 0)
        self.assertEqual(self.calls, ['gen_a.py', 'gen_b.py'])

    def test_upstream_change_marks_dependents_stale(self):
        inp = inputs(private=self.root)
        self.install(inp)
        self.steps['a']['build'] = ['gen_a.py', '--new-flag']
        table, _ = W.statuses(self.steps, self.order, inp)
        self.assertEqual(table['a'][0], 'stale')
        self.assertEqual(table['b'][0], 'stale')

    def test_failed_generator_stops(self):
        inp = inputs(private=self.root)
        code = W.cmd_install(namespace(), self.steps, self.order, inp, runner=lambda argv, i: (3, 'boom'))
        self.assertEqual(code, 1)
        self.assertIsNone(W.read_receipt(inp, 'a'))

    def test_step_env_reaches_builds_and_fingerprint(self):
        # HB: the W4 world steps carry the st02 options as step env; they must reach the generator and the receipt.
        seen = []

        def runner(argv, inp, step_vars=None):
            seen.append(step_vars)
            return self.runner(argv, inp)
        inp = inputs(private=self.root)
        self.steps['a']['env'] = {'W4T_IDX': 'keep'}
        self.assertEqual(W.cmd_install(namespace(), self.steps, self.order, inp, runner=runner), 0)
        self.assertEqual(seen, [{'W4T_IDX': 'keep'}, None])
        self.steps['a']['env'] = {'W4T_IDX': 'drop'}
        table, _ = W.statuses(self.steps, self.order, inp)
        self.assertEqual((table['a'][0], table['b'][0]), ('stale', 'stale'))
        self.steps['a']['env'] = {'W4T_IDX': 1}
        with self.assertRaises(ValueError):
            W.step_env(self.steps['a'])

    def test_world_steps_match_the_st02_test_world(self):
        _, steps = W.load_steps()
        spec = json.loads((Path(W.__file__).parent / 'gr-st-spec.json').read_text(encoding='utf-8'))
        compose = [argv for argv in steps['w4town-towns']['build'] if argv[:2] == ['W4V_layers.py', '--compose']]
        # LB: the release compose adds the HY course layer (hyc) after the st02 layers; hyc is not in the st02 test world
        want = [spec['command'][-2:-1] + [spec['command'][-1] + ',hyc']]
        self.assertEqual([argv[2:] for argv in compose], want)
        st02 = {k: v for k, v in spec['env'].items() if k != 'PYTHONIOENCODING'}
        self.assertEqual(steps['w4town-towns']['env'], st02)
        for key in ('W4T_IDX', 'W4T_CLIFF_LOD', 'W4T_CLIFF_FADE', 'W4T_CLOD_SHADOW', 'W4_SRT_VERSION', 'W4C_COL_BANDS'):
            self.assertEqual(steps['w4t-terrain']['env'][key], st02[key])
        self.assertIn('w11-sky-bc5', steps['bh-handoff']['depends'])

    def test_slot_steps_need_the_lead_slot_in_this_workspace(self):
        step = {**self.steps['a'], 'slot': True, 'depends': []}
        inp = inputs(private=W.PRIVATE)                       # blocked before any write or runner call
        code = W.cmd_install(namespace(lead_slot=False), {'a': step}, ['a'], inp, runner=lambda *a: self.fail('ran'))
        self.assertEqual(code, 2)


class Layers(unittest.TestCase):
    """LB: KS/LB release layers, their gating and the overlap table."""

    def test_reference_only_and_opt_in_steps_are_gated(self):
        import os
        _, steps = W.load_steps()
        fixture, owned = inputs(), inputs(fixture=False)
        self.assertIsNone(W.active(steps['hm-shops'], fixture))
        self.assertIn('reference-only', W.active(steps['hm-shops'], owned))
        saved = os.environ.pop('W21_W24_FULL_CAST', None)
        try:
            self.assertIn('optional', W.active(steps['w24-full-cast'], fixture))
            os.environ['W21_W24_FULL_CAST'] = '1'
            self.assertIsNone(W.active(steps['w24-full-cast'], fixture))
        finally:
            os.environ.pop('W21_W24_FULL_CAST', None)
            if saved is not None:
                os.environ['W21_W24_FULL_CAST'] = saved

        titan = steps['un-titans']
        with patch.dict(os.environ, {'W21_UN_TITANS': '0'}):
            self.assertIn('optional', W.active(titan, fixture))
        with patch.dict(os.environ, {'W21_UN_TITANS': '1'}):
            self.assertIsNone(W.active(titan, fixture))
            self.assertIn('reference-only', W.active(titan, owned))
            self.assertEqual(W.active(titan, inputs('scarlet')), 'Unavailable for scarlet')
            self.assertEqual(W.outputs(titan, fixture)[0]['path'],
                             fixture.private / 'un/titans-06-compass')

    def test_penny_and_blueberry_mount_the_same_stages_from_both_violet_sources(self):
        import W21_layers as layers

        _, steps = W.load_steps()
        owned = inputs(fixture=False, sources={'sv': {'title_id': 'violet-test'}})
        roots = []
        for inp in (inputs(), owned):
            stages = {key: [out['path'] for out in selected]
                      for key, selected in W.runtime_outputs(steps, inp).items()}
            battles, trials = layers.blueberry_battles(stages)
            roots.append((*battles, trials))
        self.assertEqual(tuple(p.name for p in roots[0]), layers.BLUEBERRY_STAGES)
        self.assertEqual(tuple(p.name for p in roots[1]), layers.BLUEBERRY_STAGES)
        self.assertNotEqual(roots[0][0].parent, roots[1][0].parent)

    def test_owned_and_reference_mount_identical_first_clear_tm_rows(self):
        import SE_tm_rewards as se
        from W19_items import MOD
        from W21_layers import ancestors
        from W6C_trigger import emit_row, rows
        from W9_flat_write import Builder

        _, steps = W.load_steps()
        step = steps['se-tm-rewards']
        self.assertNotIn('ij-tms', ancestors(steps, step['id']))
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            patched = []
            for fixture in (True, False):
                inp = inputs(fixture=fixture, private=root, sources={'sv': {'title_id': 'violet-test'}})
                stage, = W.runtime_outputs(steps, inp)[step['id']]
                argv, = W.commands(step['build'], inp, step)
                w19 = Path(argv[argv.index('--w19') + 1])
                out = Path(argv[argv.index('--output') + 1])
                self.assertEqual(out, stage['path'])
                self.assertEqual('sv-sources' in out.parts, not fixture)

                item_rel = f'mods/{MOD}/romfs/{se.items.ZA_ITEMS}'
                builder = Builder()
                entries = [builder.table(12, [(0, 'i', item), (2, 'offset', builder.string(operand.removeprefix('ITEMID_'))),
                                              (5, 'i', 6), (6, 'i', 1), (11, 'i', move if fixture else 0)])
                           for item, move, operand in sorted(se.INSTALL_TMS.values())]
                raw = builder.finish(builder.table(1, [(0, 'offset', builder.vector_of_offsets(entries))]))
                item_path = w19 / item_rel
                item_path.parent.mkdir(parents=True)
                item_path.write_bytes(raw)
                (w19 / 'manifest.json').write_text(json.dumps({
                    'edition': 'violet', 'files': {item_rel: {'sha256': se.ij.digest(raw)}},
                }))
                with patch('sys.argv', argv):
                    se.main()
                rules = json.loads((out / 'manifest.json').read_bytes())['rewards']

                packaged = root / f'install-{fixture}'
                result = packaged / 'mods/test/romfs' / se.RESULT
                result.parent.mkdir(parents=True)
                builder = Builder()
                entries = [emit_row(builder, {'kind': 12, 'params': [key], 'branches': [
                    {'conds': [[{'name': 'force_condition', 'op': None, 'params': None}]],
                     'cmds': [[{'code': 8, 'params': [v['flag'], 'TRUE']}]]},
                ]}) for key, v in rules.items()]
                result.write_bytes(builder.finish(builder.table(1, [(0, 'offset', builder.vector_of_offsets(entries))])))
                (packaged / item_rel).parent.mkdir(parents=True)
                (packaged / item_rel).write_bytes(raw)
                se.mount(packaged, out)
                patched.append((result.read_bytes(), (packaged / item_rel).read_bytes()))
                self.assertEqual([next(cmd['params'][0] for cmd in r['branches'][0]['cmds'][0] if cmd['code'] == 25)
                                  for r in rows(result.read_bytes())],
                                 ['ITEMID_WAZAMASIN58', 'SV_VIOLET_2286', 'SV_VIOLET_2287',
                                  'SV_VIOLET_2285', 'SV_VIOLET_2267'])
            self.assertEqual(patched[0], patched[1])

    def test_layer_overlap_table_matches_the_graph(self):
        import W21_layers as L
        import W21_runtime as R
        _, steps = W.load_steps()
        pairs, conflicts, blocked = L.check(steps, R.PACKAGED_MODS)
        self.assertEqual((pairs, conflicts, blocked), (21, 0, []))   # MA: every KS overlap has a merge rule
        R.check_coverage(steps)   # every graph step is mapped, staged-only or an input
        # a synthetic open conflict still blocks mounting its layers
        saved = L.PAIRS[6]
        try:
            L.PAIRS[6] = dict(saved, how='conflict', fix='test fix. Owner: test')
            with self.assertRaises(ValueError):
                L.check(steps, (*R.PACKAGED_MODS, 'ij-tms'))
        finally:
            L.PAIRS[6] = saved

    def test_merge_rules_name_composed_steps(self):
        import W21_layers as L
        _, steps = W.load_steps()
        merges = L.merges()
        self.assertEqual(sorted(merges), ['if-picker-ij', 'ma-compose', 'ma-house'])
        self.assertEqual(sum(len(v) for v in merges.values()), 6)   # HM/IJ, HM/JY, IJ/JY, KB-02/HM, IF/IJ, JY/KA
        for by in merges:
            self.assertTrue(steps[by]['reference_only'] and steps[by]['outputs'], by)
            self.assertIn(by, steps['bh-handoff']['depends'])
        for a, b, _ in merges['ma-compose']:
            self.assertTrue({a, b} <= L.ancestors(steps, 'ma-compose') | {a, b})
        L.check_staged()   # staged manifests (if present) replace something of every layer they serve

    def test_newest_revisions_are_the_graph_outputs(self):
        _, steps = W.load_steps()
        want = {'w20-moves-07': 'w20/moves-07', 'ij-tms': 'chatgpt/IJ/tm-04', 'kn-rooms': 'kn-03',
                'ka-house': 'ka-01', 'kb-raid-02': 'chatgpt/JW/raid-fidelity-02'}
        for sid, path in want.items():
            self.assertIn(path, [o['path'] for o in steps[sid]['outputs']], sid)
        self.assertEqual({o['path'] for o in steps['ij-tms']['outputs']},
                         {'chatgpt/IJ/tm-04', 'chatgpt/IJ/price-05', 'chatgpt/IJ/tm-text-03'})

class Verify(unittest.TestCase):
    def test_inventory_shapes(self):
        self.assertEqual(W.manifest_inventory({'files': [{'relative_file': 'r/x', 'size': 1, 'sha256': 'a' * 64}]}),
                         [('r/x', 1, 'a' * 64)])
        self.assertEqual(W.manifest_inventory({'files': {'y': {'bytes': 2, 'sha256': 'b' * 64}}}), [('y', 2, 'b' * 64)])
        self.assertEqual(W.manifest_inventory({'parts': {}}), [])

    def test_receipt_layer_errors_are_warnings(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'summary.json').write_text(json.dumps({'lod': {'files': 3}, 'water': {'error': 'Traceback\nValueError: x'}}))
            res = W.verify_output({'path': root, 'receipt': 'summary.json'})
            self.assertTrue(res['ok'])
            self.assertEqual(res['warnings'], ['water: ValueError: x'])

    def test_preview_edition_is_plan_only(self):
        inp = W.resolve_inputs(namespace(command='plan', preview_edition='scarlet', compass=None))
        self.assertEqual((inp.edition, inp.compass), ('scarlet', False))
        with self.assertRaises(SystemExit):
            W.resolve_inputs(namespace(command='dry-run', preview_edition='scarlet'))

    def test_romfs_base_is_found(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            f = root / 'mods' / 'm' / 'romfs' / 'a' / 'b.bin'
            f.parent.mkdir(parents=True)
            f.write_bytes(b'12')
            (root / 'manifest.json').write_text(json.dumps({'files': {'a/b.bin': {'bytes': 2}}}))
            res = W.verify_output({'path': root, 'manifest': 'manifest.json'}, deep=False)
            self.assertTrue(res['ok'], res)


class HostSelectionTests(unittest.TestCase):
    def setUp(self):
        import MH_build
        import MH_smoke
        import W21_host

        self.smoke = MH_smoke
        self.select = W21_host.select_host
        temp = self.enterContext(tempfile.TemporaryDirectory())
        self.private = Path(temp)
        self.qa = self.private / 'qa'
        self.enterContext(patch.multiple(MH_smoke.av, PRIVATE=self.private, QA=self.qa))
        self.enterContext(patch.object(MH_smoke, 'SMOKE_RUNS', {'mh-9': '10', 'mh-100': '101'}))
        self.enterContext(patch.object(MH_build, 'prepared', return_value=({}, {}, {})))
        self.enterContext(patch('W21_launch.host_manifest', return_value={
            'modules': [{'key': 'w11-bc', 'sources_sha256': {'BC6_gate.py': 'fixture'}}]}))
        self.enterContext(patch.object(MH_smoke, 'stamp_of', side_effect=lambda cases: (
            'fixture-host', cases['stack']['host']['receipt_sha256'] + cases['play']['label'])))
        self.build('mh-9')
        self.smokes('mh-9', '10')
        self.regress('mh-9')

    @staticmethod
    def write(path, body):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(body), encoding='utf-8')

    def profile(self, label, passed=True):
        self.write(self.private / 'runs' / label / 'profile.json', {
            'label': label, 'status': 'passed' if passed else 'failed', 'exit_code': int(not passed),
            'all_children_exited': True, 'lease_released': True})

    def build_path(self, job):
        return self.private / f'za-{job}' / 'receipt.json'

    def build(self, job, passed=True):
        self.write(self.build_path(job), {
            'kind': self.smoke.HOST_KIND, 'build': job, 'passed': passed, 'merged_unit_sha256': {}})
        self.profile(job)

    def smokes(self, job, revision, continue_save='save'):
        play = f'mh-smk-play-{revision}'
        resume = f'mh-smk-cont-{revision}'
        stamp = self.smoke.av.digest(self.build_path(job)) + play
        for label, fields in (
                (play, {'leg': 'play', 'output_main_sha256': 'save'}),
                (resume, {'leg': 'continue', 'input_main_sha256': continue_save})):
            path = self.qa / label
            self.write(path / 'AV_receipt.json', dict(fields, stack_stamp=stamp, mount_stamp='mount'))
            (path / 'game.log').write_text(
                f'[mh-gate] {job} merged host, 0 module switches set, stack fixture', encoding='utf-8')
            self.profile(label)

    def regress(self, job, suffix='', save='save', result_ok=True):
        """Synthetic TB Lumiose regression pair (play + continue receipts, profiles and TB_result.json)."""
        import TB_lumiose_regress as tb
        labels = tb.labels(job, suffix)
        base = self.smoke.cases(self.smoke.host_pin(job), job, labels)
        cases = tb.build_cases(base, job, labels)
        stamp = self.smoke.stamp_of(cases)[1]
        for leg, label in labels.items():
            path = self.qa / label
            fields = {'leg': leg, 'output_main_sha256': 'save'} if leg == 'play' else {
                'leg': leg, 'input_main_sha256': save}
            self.write(path / 'AV_receipt.json', dict(fields, stack_stamp=stamp, mount_stamp='mount'))
            self.profile(label)
            if result_ok:
                self.write(self.private / 'runs' / label / 'TB_result.json', {
                    'build': job, 'leg': leg, 'label': label, 'route_sha256': tb.route_sha(cases),
                    'stack_stamp': stamp, 'gate_lines': 1, 'module_lines': 0})

    def test_newest_numeric_host_can_qualify_on_exact_retry(self):
        self.build('mh-100')
        self.smokes('mh-100', '101')
        self.profile('mh-smk-play-101', passed=False)
        self.smokes('mh-100', '101b')
        self.regress('mh-100')
        messages = []
        self.assertEqual(self.select(report=messages.append)['job'], 'mh-100')
        self.assertIn('mh-smk-play-101b and mh-smk-cont-101b', messages[0])
        self.assertIn('mh-lum-play-100 and mh-lum-cont-100', messages[0])

    def test_failed_or_missing_build_proof_falls_back(self):
        self.build('mh-100', passed=False)
        self.smokes('mh-100', '101')
        self.assertEqual(self.select()['job'], 'mh-9')
        self.build('mh-100')
        self.smokes('mh-100', '101')
        self.profile('mh-100', passed=False)
        self.assertEqual(self.select()['job'], 'mh-9')
        self.build_path('mh-100').unlink()
        self.assertEqual(self.select()['job'], 'mh-9')

    def test_failed_or_missing_exact_smoke_profile_falls_back(self):
        self.build('mh-100')
        self.smokes('mh-100', '101')
        self.profile('mh-smk-cont-101', passed=False)
        self.profile('mh-smk-cont-101b')
        self.assertEqual(self.select()['job'], 'mh-9')
        (self.private / 'runs' / 'mh-smk-cont-101' / 'profile.json').unlink()
        self.assertEqual(self.select()['job'], 'mh-9')

    def test_mismatched_smoke_receipts_fall_back(self):
        self.build('mh-100')
        self.smokes('mh-100', '101', continue_save='other-save')
        self.assertEqual(self.select()['job'], 'mh-9')

    def test_smoke_pair_without_lumiose_regression_is_not_promotable(self):
        self.build('mh-100')
        self.smokes('mh-100', '101')
        self.assertEqual(self.select()['job'], 'mh-9')
        self.regress('mh-100')
        self.assertEqual(self.select()['job'], 'mh-100')

    def test_failed_or_unresulted_lumiose_regression_falls_back(self):
        self.build('mh-100')
        self.smokes('mh-100', '101')
        self.regress('mh-100', result_ok=False)
        self.assertEqual(self.select()['job'], 'mh-9')
        self.profile('mh-lum-cont-100', passed=False)
        self.assertEqual(self.select()['job'], 'mh-9')

    def test_lumiose_regression_save_chain_and_retry(self):
        self.build('mh-100')
        self.smokes('mh-100', '101')
        self.regress('mh-100', save='other-save')
        self.assertEqual(self.select()['job'], 'mh-9')
        self.regress('mh-100', suffix='b')
        self.assertEqual(self.select()['job'], 'mh-100')

    def test_regression_result_must_match_route_and_leg(self):
        self.build('mh-100')
        self.smokes('mh-100', '101')
        self.regress('mh-100')
        path = self.private / 'runs' / 'mh-lum-cont-100' / 'TB_result.json'
        body = json.loads(path.read_text())
        self.write(path, dict(body, route_sha256='stale'))
        self.assertEqual(self.select()['job'], 'mh-9')

    def test_missing_regression_for_every_host_is_refused(self):
        import shutil
        shutil.rmtree(self.qa / 'mh-lum-play-9')
        with self.assertRaises(ValueError):
            self.select()


if __name__ == '__main__':
    unittest.main()
