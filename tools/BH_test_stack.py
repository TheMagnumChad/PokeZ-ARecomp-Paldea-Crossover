"""Static launcher tests using only files created by this test module."""

import hashlib
import json
import os
from pathlib import Path
import shutil
from types import SimpleNamespace
import tempfile
import unittest
from unittest.mock import patch

import BH_stack as stack
import crossover
from crossover_game_paths import file_hash


ITEM_BANK = 'romfs/ik_message/dat/English/common/itemname'
DEX_BANK = 'romfs/ik_message/dat/English/common/pokedex'
PERSONAL = 'romfs/avalon/data/personal_array.bin'


class StackTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory(prefix='bh-fixture-', dir=os.environ.get('BH_FIXTURE_ROOT'))
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name).resolve()
        self.data = self.root / 'data/za'
        self.stage = self.data / 'bh'
        self.runtime = self.stage / 'runtime'
        za = self.root / 'owned-za'
        self.za = SimpleNamespace(root=za, romfs=self.write(za / 'romfs.bin', 'fake base'),
                                  dlc=self.write(za / 'fake-dlc.bin', 'fake DLC'),
                                  exefs_hashes={'main': 'a' * 64, 'sdk': 'b' * 64})
        image = self.write(self.root / 'owned-sv/romfs/romfs.bin', 'fake SV')
        stamp = image.stat()
        self.sv = SimpleNamespace(identity=lambda: {'edition': 'scarlet', 'index': 'c' * 64}, romfs=image.parent,
                                  image_size=stamp.st_size, image_mtime_ns=stamp.st_mtime_ns)
        code_id = hashlib.sha256(''.join(self.za.exefs_hashes.values()).encode('ascii')).hexdigest()
        self.library = self.write(self.data / 'game-code' / code_id / 'lasgame.dll', 'fake game code')
        self.library_id = self.write(self.library.with_suffix('.dll.id'), 'fake game code ID')
        self.host = self.stage / 'hosts/mh-03/lasrecomp.exe'

    @staticmethod
    def write(path, text):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding='utf-8')
        return path

    def receipt(self, path, data):
        return file_hash(self.write(path, json.dumps({'schema': 1, **data})))

    def prepare(self, *, optional=(), trainer='w6', changed=None, changed_host=None,
                extra_requires=None, generators=None, inputs=None, host='mh-03'):
        pins = {}
        generator_pins = {}
        written = {}
        versions = {'w12': 'w12-sv-pokemon-02', 'w16': 'overlay-v2', 'w19': 'items-01', 'w20': 'moves-01',
                    'w4': 'p1_wrld', 'w4-dlc1': 'p1_dlc1', 'w4-dlc2': 'p1_dlc2', 'w13': 'fixed-gifts-01',
                    'w6c': 'w6c-paldea-trainers', 'w10': 'academy-uniform-05'}
        mounts = {'w12': 'w12-sv-pokemon', 'w16': 'w16-overworld-behavior', 'w20': 'bo20',
                  'w6c': 'w6c-paldea-trainers'}
        flag_owner = 'w6c' if trainer == 'w6c' else 'w7'
        for role, deps in stack.LAYERS.items():
            if role in stack.OPTIONAL and role not in (*optional, trainer):
                continue
            if role == 'w9' or (role == 'w7' and trainer == 'w6c'):
                deps += (trainer,)
            receipt = {'role': role, 'channel': 'production', 'mod': mounts.get(role, f'mod-{role}'),
                       'version': versions.get(role, 'v1'),
                       'sources': stack.source_identity(self.za, self.sv), 'requires': {dep: pins[dep] for dep in deps},
                       'romfs': 'romfs/' + stack.SYSTEM_FLAG if role == flag_owner else f'romfs/example/{role}.bin'}
            receipt.update((changed or {}).get(role, {}))
            name = receipt.pop('romfs')
            extra_files = receipt.pop('extra_romfs', ())
            receipt['requires'].update({dep: pins[dep] for dep in (extra_requires or {}).get(role, ())})
            receipt['files'] = {}
            if receipt['mod'] is not None:
                for path in (name, *extra_files):
                    receipt['files'][path] = file_hash(self.write(self.runtime / 'mods' / receipt['mod'] / path, role))
            elif role == 'w13':
                path = self.write(self.runtime / 'bh-inputs/w13/stock-projection.json', '{}')
                receipt['inputs'] = {path.name: file_hash(path)}
            if role == 'bb':
                receipt['inputs'] = {'test.data': file_hash(self.write(self.runtime / 'bh-inputs/bb/test.data', role))}
            if role in (generators or {}):
                name = 'manifest.json' if role == 'w19' else 'overlay-manifest.json'
                path = self.runtime / 'bh-inputs' / role / name
                manifest = generators[role](receipt, generator_pins)
                generator_pins[role] = file_hash(self.write(path, json.dumps(manifest)))
                receipt['inputs'] = {name: generator_pins[role]}
            for name, make in (inputs or {}).get(role, ()):
                text = make(receipt, written) if callable(make) else make
                path = self.write(self.runtime / 'bh-inputs' / role / name, text)
                written.setdefault(role, {})[name] = file_hash(path)
                receipt.setdefault('inputs', {})[name] = written[role][name]
            pins[role] = self.receipt(self.stage / 'layers' / f'{role}.json', receipt)
        files = {path.name: file_hash(path) for path in (self.library, self.library_id)}
        route = stack.HOST_ROUTES[host]
        hooks = dict.fromkeys(sorted(route['hooks']), 'd' * 64)
        hooks.update(route['pins'])
        self.host = self.stage / 'hosts' / host / 'lasrecomp.exe'
        host_receipt = {'kind': 'bh-merged-host', 'channel': 'production', 'version': host, 'layer_receipts': pins,
                        'hooks': hooks, 'game_code': files,
                        'files': {'lasrecomp.exe': file_hash(self.write(self.host, 'fake merged host'))}}
        if route['sources'] is not None:
            host_receipt['module_sources'] = {key: dict(pairs) for key, pairs in route['sources'].items()}
            host_receipt['hook_entries'] = {key: list(values) for key, values in route['entries'].items()}
        if route['switches'] is not None:
            host_receipt['module_switches'] = {key: list(values) for key, values in route['switches'].items()}
        host_receipt.update(changed_host or {})
        pin = self.receipt(self.host.parent / 'receipt.json', host_receipt)
        self.receipt(self.stage / 'stack.json', {'layers': dict(reversed(pins.items())), 'host': {host: pin}})
        return list(pins)

    def prepare_ca(self, *, moves='moves-02', join=True, pin_moves=True, changed=None, generator_changes=None):
        identity = self.sv.identity()
        edition = identity['edition']
        layers = {
            'w12': {'romfs': PERSONAL},
            'w17': {'version': 'w17-02', 'mod': 'w17-sv-pokedex', 'romfs': DEX_BANK + '.dat',
                    'extra_romfs': (DEX_BANK + '.tbl',)},
            'w18': {'version': 'w18-custom', 'mod': 'w18-custom'},
            'w19': {'version': 'items-02', 'mod': 'w19-sv-items', 'romfs': stack.ITEM_TABLE,
                    'extra_romfs': (ITEM_BANK + '.dat', ITEM_BANK + '.tbl')},
            'w20': {'version': moves, 'mod': 'bs20' if moves == 'moves-02' else 'bo20', 'romfs': stack.MOVE_TABLE},
        }
        for role, fields in (changed or {}).items():
            layers[role].update(fields)

        def generator(receipt, pins):
            role = receipt['role']
            manifest = {'mod': receipt['mod'], 'sv_identity': identity}
            if role == 'w12':
                manifest.update(mod=receipt['version'])
            elif role == 'w17':
                manifest.update(comment_source=edition, text_image=edition)
            elif role == 'w20':
                manifest.update(kind='w20-moves-02', reference_only=False, source_edition=edition,
                                moves=[{'move': move} for move in range(1, 124)],
                                files=[{'relative_file': f'mods/bs20/{path}', 'sha256': digest}
                                       for path, digest in receipt['files'].items()])
            else:
                manifest.update(kind='w19-items-02', reference_only=False, edition=edition,
                                game_inputs={'sv': identity},
                                w20_manifest_sha256=(pins.get('w20') or 'e' * 64) if join else None,
                                w20_join={'333': 2864} if join else {},
                                files={f'mods/w19-sv-items/{path}': {'sha256': digest}
                                       for path, digest in receipt['files'].items()})
            manifest.update((generator_changes or {}).get(role, {}))
            return manifest

        dependencies = ('w18', 'w20') if moves and pin_moves else ('w18',)
        generators = dict.fromkeys(('w12', 'w17', 'w19'), generator)
        if moves == 'moves-02':
            generators['w20'] = generator
        self.prepare(optional=('w20',) if moves else (), changed=layers,
                     extra_requires={'w19': dependencies}, generators=generators)

    def reset(self):
        shutil.rmtree(self.stage, ignore_errors=True)

    def prepare_mh07(self, *, profile='compass', stages=('w12', 'w16', 'w17', 'w20', 'w11', 'w5sv'),
                     host='mh-07', changed=None, manifests=None, lift_personal=True, carrier_bound=True,
                     join=False, moves='moves-03b'):
        """Prepare an mh-07 production stack with each new sealed stage the route accepts."""
        self.reset()
        identity = self.sv.identity()
        edition = identity['edition']
        compass = {'edition': edition, 'partial': False, 'delta_revision': 'compass-delta-01'}
        layers, inputs, optional = {}, {}, []
        layers['w4'] = {'extra_romfs': (stack.AREA_REGISTRY,)}
        inputs['w5'] = [('overlay-manifest.json', 'fake W5R carrier manifest')]
        extra = manifests or {}

        def manifest(role, data):
            data.update(extra.get(role, {}))
            return json.dumps(data)

        if 'w12' in stages:
            layers['w12'] = {'version': stack.W12_RELEASE_03, 'romfs': PERSONAL}
            inputs['w12'] = [('overlay-manifest.json', lambda receipt, written: manifest(
                'w12', {'mod': stack.W12_RELEASE_03, 'sv_identity': identity}))]
        if 'w16' in stages:
            layers['w16'] = {'version': 'overlay-v5-compass', 'romfs': 'romfs/param_chr/catalog/poke.bin'}
            inputs['w16'] = [('overlay-manifest.json', lambda receipt, written: manifest('w16', {
                'kind': 'w16_overworld_behavior_overlay', 'mod': receipt['mod'],
                'files': [{'relative_file': f'mods/{receipt["mod"]}/{path}', 'sha256': digest}
                          for path, digest in receipt['files'].items()]}))]
        if 'w17' in stages:
            layers['w17'] = {'version': 'w17-03', 'mod': 'w17-sv-pokedex', 'romfs': DEX_BANK + '.dat',
                             'extra_romfs': (DEX_BANK + '.tbl',)}
            inputs['w17'] = [(stack.W17_MAP, '{"cells": []}'), ('manifest.json', lambda receipt, written: manifest(
                'w17', {'name': 'w17-sv-pokedex-03', 'edition': edition, 'sv_identity': identity,
                        'profile': profile, 'map_sha256': written['w17'][stack.W17_MAP],
                        'files': {path[len('romfs/'):]: digest for path, digest in receipt['files'].items()}}))]
        if 'cw' in stages:
            optional.append('cw')
            layers['cw'] = {'version': stack.CW_RELEASE, 'mod': None}
            payload = [f'maps/{region}.bc1' for region in stack.CW_REGIONS]
            payload += [f'{kind}/{region}.cwh' for kind in ('stock', 'compass') for region in stack.CW_REGIONS]

            def habitat(receipt, written):
                ct = written.get('w17', {})
                return manifest('cw', {'stage': stack.CW_STAGE, 'edition': edition, 'sv_identity': identity,
                                       'profiles': {profile: {'ct_manifest_sha256': ct.get(stack.W17_MANIFEST),
                                                              'ct_masks_sha256': ct.get(stack.W17_MAP)}},
                                       'files': {name: {'bytes': len(name), 'sha256': written['cw'][name]}
                                                 for name in payload}})

            inputs['cw'] = [(name, name) for name in payload] + [(stack.W17_MANIFEST, habitat)]
        if 'w20' in stages:
            optional.append('w20')
            release, mount = moves, stack.RELEASE_MOUNTS[moves][1]
            layers['w20'] = {'version': release, 'mod': mount, 'romfs': stack.MOVE_TABLE}
            # W12 is the final personal provider that absorbs the moves-03b/03c composition.
            layers.setdefault('w12', {})['romfs'] = PERSONAL

            def moves(receipt, written):
                rows = [{'relative_file': f'mods/{mount}/{path}', 'sha256': digest}
                        for path, digest in receipt['files'].items()]
                if lift_personal:
                    rows.append({'relative_file': f'mods/{mount}/{PERSONAL}', 'sha256': 'a' * 64})
                return manifest('w20', {'kind': stack.MOVE_RELEASES[release], 'source_edition': edition,
                                        'reference_only': False,
                                        'counts': {'enabled': 123, 'held': 76}, 'w20h': {'aliases': {}},
                                        'moves': [{'move': move} for move in range(1, 290)],
                                        'compass': compass if profile == 'compass' else None, 'files': rows})
            inputs['w20'] = [('overlay-manifest.json', moves)]
        if 'w11' in stages:
            layers['w11'] = {'version': 'bc3', 'mod': 'w11-bc3-lighting', 'romfs': 'romfs/' + stack.BC3_PROFILE}
            inputs['w11'] = [(stack.BC3_MANIFEST, lambda receipt, written: manifest('w11', {
                'kind': 'w11_bc3_streamed_world', 'light': {
                    'selector': 'env_bc_wrld3', 'path': stack.BC3_PROFILE,
                    'bc3_light_sha256': receipt['files'].get('romfs/' + stack.BC3_PROFILE)}}))]
        if 'w5sv' in stages:
            optional.append('w5sv')
            layers['w5sv'] = {'version': 'w5sv-04', 'mod': None}

            def tables(receipt, written):
                carrier = written['w5']['overlay-manifest.json'] if carrier_bound else 'f' * 64
                return manifest('w5sv', {'kind': 'w5sv_v4_runtime_tables', 'format': 'W5SVTAB4', 'tables': {
                    name: {'sha256': written['w5sv'][name], 'binding': {'w5r_manifest_sha256': carrier}}
                    for name in stack.W5SV_TABLES.values()}})
            inputs['w5sv'] = [(name, f'W5SVTAB4 {kind}') for kind, name in stack.W5SV_TABLES.items()]
            inputs['w5sv'].append((stack.W5SV_MANIFEST, tables))
        if join:
            layers['w18'] = {'version': 'w18-custom', 'mod': 'w18-custom'}
            layers['w19'] = {'version': 'items-02', 'mod': 'w19-sv-items', 'romfs': stack.ITEM_TABLE}
            inputs['w19'] = [('manifest.json', lambda receipt, written: manifest('w19', {
                'kind': 'w19-items-02', 'reference_only': False, 'edition': edition, 'game_inputs': {'sv': identity},
                'w20_manifest_sha256': written['w20']['overlay-manifest.json'], 'w20_join': {'333': 2864},
                'files': {f'mods/w19-sv-items/{path}': {'sha256': digest}
                          for path, digest in receipt['files'].items()}}))]
        for role, fields in (changed or {}).items():
            layers.setdefault(role, {}).update(fields)
        return self.prepare(optional=optional, changed=layers, inputs=inputs, host=host,
                            extra_requires={'w19': ('w18', 'w20')} if join else None)

    def compose(self, **options):
        return stack.compose(self.data, self.za, self.sv, self.library, **options)

    def violet(self):
        self.sv.identity = lambda: {'edition': 'violet', 'index': 'c' * 64}

    def play(self):
        config = {'za_ucrt': str(self.root / 'unused-toolchain'), 'za_unified_stack': True}
        return crossover.za_action(config, self.data.parent, 'play', self.za, self.sv)

    def test_play_selects_merged_host_and_writes_ordered_receipts(self):
        expected = self.prepare(optional=('w4-dlc1', 'w4-dlc2'))
        with patch.object(crossover, 'run', return_value=0) as run:
            self.assertEqual(self.play(), 0)
        argv, cwd, env = run.call_args.args
        self.assertEqual(argv, [self.host, '--play', self.za.root])
        self.assertEqual(cwd, self.host.parent)
        self.assertEqual(env['LARECOMP_DATA_ROOT'], str(self.runtime))
        self.assertEqual(env['LARECOMP_SAVE_DIR'], str(self.runtime / 'save'))
        self.assertEqual(env['LARECOMP_GAME_LIB'], str(self.library))
        manifest_path = Path(env['LARECOMP_BH_STACK_MANIFEST'])
        manifest = json.loads(manifest_path.read_bytes())
        self.assertEqual([layer['role'] for layer in manifest['layers']], expected)
        self.assertEqual(manifest['layers'][0]['version'], stack.W12_RELEASE)
        self.assertEqual(manifest['host']['sha256'], file_hash(self.host))
        order = '|'.join(layer['mod'] for layer in manifest['layers'])
        settings = Path(env['LARECOMP_SETTINGS'])
        self.assertTrue(settings.read_text().startswith(f'mods_order = {order}\n'))
        self.write(settings, 'aspect = original\nmods_order = foreign\nrando_seed = foreign\n')
        self.compose()
        self.assertIn('aspect = original\n', settings.read_text())
        self.assertIn(f'mods_order = {order}\n', settings.read_text())
        self.assertNotIn('foreign', settings.read_text())
        self.assertEqual(json.loads(manifest_path.read_bytes()), manifest)
        self.assertFalse((self.runtime / 'save').exists())

    def test_absent_optional_regions_and_changed_source(self):
        expected = self.prepare()
        self.assertTrue({'w4-dlc1', 'w4-dlc2', 'w20', 'w6c'}.isdisjoint(expected))
        self.assertTrue({'w6', 'w7', 'w13', 'w19'} <= set(expected))
        self.compose()
        self.sv.identity = lambda: {'edition': 'violet'}
        with self.assertRaisesRegex(ValueError, 'different game inputs'):
            self.compose()

    def test_duplicate_flag_providers_even_with_different_paths(self):
        self.prepare(changed={'w17': {'romfs': 'romfs/alt/system_flag.bin'},
                              'w7': {'romfs': 'romfs/working/SYSTEM_FLAG.BIN'}})
        with self.assertRaisesRegex(ValueError, 'Conflicting providers'):
            self.compose()

    def test_missing_w7_flag_table_is_refused(self):
        self.prepare(changed={'w7': {'romfs': 'romfs/example/not-a-flag.bin'}})
        with self.assertRaisesRegex(ValueError, 'system_flag.bin from the w7 layer'):
            self.compose()

    def test_sv_file_changed_since_ay_validation_is_refused(self):
        self.prepare()
        self.write(self.sv.romfs / 'romfs.bin', 'changed after validation')
        with self.assertRaisesRegex(ValueError, 'SV RomFS changed after validation'):
            self.compose()

    def test_composed_regions_and_new_release_options(self):
        self.prepare(optional=('w4-dlc1', 'w4-dlc2', 'w20'),
                     changed={'w4': {'version': 'p1_wrlv'}, 'w4-dlc1': {'version': 'p1_dlv1'},
                              'w4-dlc2': {'version': 'p1_dlv2'}, 'w19': {'version': 'items-02'},
                              'w10': {'version': 'academy-uniform-06'}, 'w13': {'mod': None}})
        _, env = self.compose()
        layers = json.loads(Path(env['LARECOMP_BH_STACK_MANIFEST']).read_bytes())['layers']
        versions = {row['version'] for row in layers}
        self.assertTrue({'p1_wrlv', 'p1_dlv1', 'p1_dlv2', 'overlay-v2', 'items-02', 'moves-01',
                         'fixed-gifts-01', 'academy-uniform-06'} <= versions)
        self.assertTrue({'p1_wrld', 'p1_dlc1', 'p1_dlc2'}.isdisjoint(versions))
        order = Path(env['LARECOMP_SETTINGS']).read_text().splitlines()[0].split(' = ')[1].split('|')
        self.assertEqual(order, [row['mod'] for row in layers if row['role'] != 'w13'])
        self.write(self.runtime / 'bh-inputs/w13/stock-projection.json', 'changed')
        with self.assertRaisesRegex(ValueError, 'hash changed'):
            self.compose()

    def test_ca_scarlet_moves_and_items_stack_order(self):
        self.prepare_ca()
        with patch.object(crossover, 'run', return_value=0) as run:
            self.assertEqual(self.play(), 0)
        env = run.call_args.args[2]
        manifest = json.loads(Path(env['LARECOMP_BH_STACK_MANIFEST']).read_bytes())
        self.assertEqual(manifest['source_edition'], 'scarlet')
        self.assertEqual(manifest['sources']['sv']['edition'], 'scarlet')
        self.assertEqual([(row['version'], row['mod']) for row in manifest['layers'][:6]], [
            ('w12-sv-pokemon-02', 'w12-sv-pokemon'), ('overlay-v2', 'w16-overworld-behavior'),
            ('w17-02', 'w17-sv-pokedex'), ('w18-custom', 'w18-custom'),
            ('moves-02', 'bs20'), ('items-02', 'w19-sv-items'),
        ])
        self.assertIn('mods_order = w12-sv-pokemon|w16-overworld-behavior|w17-sv-pokedex|w18-custom|bs20|w19-sv-items|',
                      Path(env['LARECOMP_SETTINGS']).read_text())

    def test_ca_violet_items_without_moves(self):
        self.sv.identity = lambda: {'edition': 'violet', 'index': 'c' * 64}
        self.prepare_ca(moves=None, join=False)
        self.compose()
        manifest = json.loads((self.runtime / 'bh-stack.json').read_bytes())
        self.assertEqual(manifest['source_edition'], 'violet')
        self.assertNotIn('w20', [row['role'] for row in manifest['layers']])

    def test_ca_join_requires_moves_02(self):
        self.prepare_ca(moves='moves-01')
        with self.assertRaisesRegex(ValueError, 'TM joins require the exact moves-02'):
            self.compose()

    def test_ca_join_without_moves(self):
        self.prepare_ca(moves=None)
        with self.assertRaisesRegex(ValueError, 'TM joins require the exact moves-02'):
            self.compose()

    def test_ca_join_requires_both_pins(self):
        self.prepare_ca(pin_moves=False)
        with self.assertRaisesRegex(ValueError, 'TM joins require the exact moves-02'):
            self.compose()
        self.prepare_ca(generator_changes={'w19': {'w20_manifest_sha256': 'f' * 64}})
        with self.assertRaisesRegex(ValueError, 'TM joins require the exact moves-02'):
            self.compose()

    def test_ca_moves_02_requires_its_own_mount_and_only_one_moves_mod(self):
        self.prepare_ca(changed={'w20': {'mod': 'bo20'}})
        with self.assertRaisesRegex(ValueError, 'moves-02 mounted as bs20'):
            self.compose()
        self.prepare_ca()
        with self.assertRaisesRegex(ValueError, 'extra or missing mods'):
            self.compose()

    def test_ca_moves_02_rejects_wrong_edition_reference_and_count(self):
        for change in ({'source_edition': 'violet'}, {'reference_only': True}, {'moves': []}):
            with self.subTest(change=change):
                self.prepare_ca(generator_changes={'w20': change})
                with self.assertRaisesRegex(ValueError, 'selected edition and the cumulative 123-move release'):
                    self.compose()

    def test_ca_moves_02_generator_inventory_must_match_mount(self):
        self.prepare_ca(generator_changes={'w20': {'files': []}})
        with self.assertRaisesRegex(ValueError, 'files differ from the move generator manifest'):
            self.compose()

    def test_ca_items_reject_wrong_edition(self):
        self.prepare_ca(generator_changes={'w19': {'edition': 'violet'}})
        with self.assertRaisesRegex(ValueError, 'item table built for the selected SV inputs'):
            self.compose()

    def test_ca_items_require_canonical_table(self):
        self.prepare_ca(changed={'w19': {'romfs': 'romfs/example/non-item.bin'}})
        with self.assertRaisesRegex(ValueError, 'item table built for the selected SV inputs'):
            self.compose()

    def test_ca_items_pin_custom_item_inputs(self):
        self.prepare(changed={'w19': {'version': 'items-02', 'mod': 'w19-sv-items'}})
        with self.assertRaisesRegex(ValueError, 'w19 has missing, stale, or out-of-order dependencies'):
            self.compose()

    def test_ca_items_and_custom_cannot_both_supply_item_table(self):
        self.prepare_ca(changed={'w18': {'romfs': stack.ITEM_TABLE.upper().replace('ROMFS/', 'romfs/')}})
        with self.assertRaisesRegex(ValueError, 'Conflicting providers.*w18 and w19'):
            self.compose()

    def test_ca_split_message_pair_is_refused(self):
        self.prepare_ca(changed={'w18': {'romfs': ITEM_BANK + '.dat'},
                                 'w19': {'extra_romfs': (ITEM_BANK + '.tbl',)}})
        with self.assertRaisesRegex(ValueError, 'one provider for both message files'):
            self.compose()

    def test_ca_duplicate_message_pair_is_refused(self):
        self.prepare_ca(changed={'w18': {'romfs': ITEM_BANK + '.dat', 'extra_romfs': (ITEM_BANK + '.tbl',)}})
        with self.assertRaisesRegex(ValueError, 'Conflicting providers.*w18 and w19'):
            self.compose()

    def test_ca_message_dat_without_tbl_is_refused(self):
        self.prepare_ca(changed={'w19': {'extra_romfs': (ITEM_BANK + '.dat',)}})
        with self.assertRaisesRegex(ValueError, 'one provider for both message files'):
            self.compose()

    def test_ca_w12_02_source_and_second_mount(self):
        self.prepare_ca(generator_changes={'w12': {'sv_identity': {'edition': 'violet'}}})
        with self.assertRaisesRegex(ValueError, 'W12 -02 source manifest for the selected SV inputs'):
            self.compose()
        self.prepare_ca()
        self.write(self.runtime / 'mods/w12-sv-pokemon-02/romfs/example/second.bin', 'second W12 folder')
        with self.assertRaisesRegex(ValueError, 'extra or missing mods'):
            self.compose()

    def test_ca_pinned_w12_manifest_is_violet_only(self):
        for edition in ('violet', 'scarlet'):
            with self.subTest(edition=edition):
                self.sv.identity = lambda: {'edition': edition, 'index': 'c' * 64}
                self.prepare_ca(generator_changes={'w12': {'sv_identity': None}})
                pin = file_hash(self.runtime / 'bh-inputs/w12/overlay-manifest.json')
                with patch.object(stack, 'W12_REFERENCE_MANIFEST', pin):
                    if edition == 'violet':
                        self.compose()
                    else:
                        with self.assertRaisesRegex(ValueError, 'W12 -02 source manifest for the selected SV inputs'):
                            self.compose()

    def test_ca_w17_02_source_and_w18_qa_mount(self):
        self.prepare_ca(generator_changes={'w17': {'text_image': 'violet'}})
        with self.assertRaisesRegex(ValueError, 'W17 -02 source manifest for the selected SV inputs'):
            self.compose()
        self.prepare_ca(changed={'w18': {'mod': 'w18-custom-probe'}})
        with self.assertRaisesRegex(ValueError, 'production layer receipt for w18'):
            self.compose()

    def test_ca_w17_02_needs_w12_source_manifest(self):
        self.prepare(changed={'w17': {'version': 'w17-02', 'mod': 'w17-sv-pokedex'}})
        with self.assertRaisesRegex(ValueError, 'W17 -02 requires a sealed W12 -02 source manifest'):
            self.compose()

    def test_w6c_provides_trainers_and_flags(self):
        self.prepare(trainer='w6c')
        self.compose()
        self.prepare(trainer='w6c', changed={'w7': {'romfs': 'romfs/other/system_flag.bin'}})
        with self.assertRaisesRegex(ValueError, 'Conflicting providers'):
            self.compose()

    def test_w6c_refuses_legacy_providers_even_with_disjoint_files(self):
        for legacy in ('w6-opening-rosters', 'w7-sv-flags'):
            with self.subTest(legacy=legacy):
                self.prepare(trainer='w6c', changed={'w7': {'mod': legacy}})
                with self.assertRaisesRegex(ValueError, 'W6C already supplies'):
                    self.compose()

    def test_w6c_needs_its_authored_world_root(self):
        self.prepare(trainer='w6c', changed={'w4': {'version': 'p1_wrlv'}})
        with self.assertRaisesRegex(ValueError, 'requires the p1_wrld root'):
            self.compose()

    def test_trainer_provider_exclusive(self):
        self.prepare(optional=('w6c',))
        with self.assertRaisesRegex(ValueError, 'exactly one trainer provider'):
            self.compose()

    def test_plan_requires_trainers_items_and_fixed_gifts(self):
        self.prepare()
        path = self.stage / 'stack.json'
        plan = json.loads(path.read_bytes())
        for role in ('w6', 'w19', 'w13'):
            with self.subTest(role=role):
                self.receipt(path, {**plan, 'layers': {k: v for k, v in plan['layers'].items() if k != role}})
                with self.assertRaisesRegex(ValueError, 'trainer provider|required layer'):
                    self.compose()

    def test_fixed_and_wild_encounters_cannot_shadow_each_other(self):
        self.prepare(changed={'w13': {'romfs': 'romfs/example/w5.bin'}})
        with self.assertRaisesRegex(ValueError, 'Conflicting providers'):
            self.compose()

    def test_previous_host_label_is_refused(self):
        self.prepare()
        path = self.stage / 'stack.json'
        plan = json.loads(path.read_bytes())
        self.receipt(path, {**plan, 'host': {'mh-02': plan['host']['mh-03']}})
        with self.assertRaisesRegex(ValueError, 'requires the mh-03'):
            self.compose()

    def test_releases_cannot_mount_as_another_revision_or_role(self):
        for role, mod in [('w4', 'p1_wrlv'), ('w4-dlc1', 'p1_dlv1'), ('w4-dlc2', 'p1_dlv2'),
                          ('w10', 'academy-uniform-06'), ('w17', 'items-02')]:
            with self.subTest(role=role):
                self.prepare(optional=('w4-dlc1', 'w4-dlc2'), changed={role: {'mod': mod}})
                with self.assertRaisesRegex(ValueError, 'Conflicting unified Play release'):
                    self.compose()

    def test_w12_mount_requires_alias(self):
        self.prepare(changed={'w12': {'mod': 'w12-sv-pokemon-02'}})
        with self.assertRaisesRegex(ValueError, 'mounted as w12-sv-pokemon'):
            self.compose()

    def test_qa_releases_cannot_be_promoted_by_a_receipt(self):
        for key, name in [('version', 'academy-uniform-06-qa'), ('mod', 'outfit-probe'), ('mod', 'outfit-fixture'),
                          ('version', 'items-fixture02'), ('mod', 'spring-control'), ('channel', 'qa')]:
            with self.subTest(key=key, name=name):
                self.prepare(changed={'w10': {key: name}})
                with self.assertRaisesRegex(ValueError, 'production layer receipt'):
                    self.compose()

    def test_old_layer_and_w9t_host_pins_are_refused(self):
        self.prepare(changed={'w16': {'version': 'overlay'}})
        with self.assertRaisesRegex(ValueError, 'Unsupported unified Play release for w16'):
            self.compose()
        hooks = dict.fromkeys(stack.HOOKS - {'w9t'}, 'd' * 64)
        for values in (hooks, {**hooks, 'w9t': 'e' * 64}):
            with self.subTest(w9t=values.get('w9t')):
                self.prepare(changed_host={'hooks': values})
                with patch.object(crossover, 'run') as run:
                    with self.assertRaisesRegex(ValueError, 'lacks the required hooks'):
                        self.play()
                    run.assert_not_called()

    def test_duplicate_w12_versions(self):
        self.prepare(changed={'w16': {'mod': 'w12-sv-pokemon-01'}})
        with self.assertRaisesRegex(ValueError, 'Conflicting unified Play mod'):
            self.compose()

    def test_w9_qa_overlay_is_refused(self):
        self.prepare(changed={'w9': {'mod': 'bosses-qa-02'}})
        with self.assertRaisesRegex(ValueError, 'production layer receipt for w9'):
            self.compose()

    def test_stale_dependency_is_refused(self):
        self.prepare(changed={'w17': {'requires': {'w12': 'e' * 64}}})
        with self.assertRaisesRegex(ValueError, 'stale'):
            self.compose()

    def test_extra_mounted_file_is_refused(self):
        self.prepare()
        self.write(self.runtime / 'mods/mod-w7/romfs/unlisted.bin', 'extra')
        with self.assertRaisesRegex(ValueError, 'file inventory differs'):
            self.compose()

    def test_bad_host_or_library_cannot_start_stock_play(self):
        self.prepare(changed_host={'hooks': {'driver': 'd' * 64}})
        with patch.object(crossover, 'run') as run:
            with self.assertRaisesRegex(ValueError, 'lacks the required hooks'):
                self.play()
            run.assert_not_called()
        self.assertFalse((self.runtime / 'bh-stack.json').exists())
        self.prepare()
        self.write(self.library_id, 'new game code ID')
        with self.assertRaisesRegex(ValueError, 'different Z-A game code'):
            self.compose()

    def test_tampered_payload_and_receipt_are_refused(self):
        self.prepare()
        self.write(self.host, 'altered host')
        with self.assertRaisesRegex(ValueError, 'file hash changed'):
            self.compose()
        self.write(self.stage / 'layers/w12.json', '{}')
        with self.assertRaisesRegex(ValueError, 'receipt hash changed'):
            self.compose()

    # mh-07 production route (CX).

    def test_mh07_play_composes_every_new_stage_with_the_compass_table(self):
        self.violet()
        expected = self.prepare_mh07()
        with patch.object(crossover, 'run', return_value=0) as run:
            self.assertEqual(self.play(), 0)
        argv, cwd, env = run.call_args.args
        self.assertEqual(argv, [self.host, '--play', self.za.root])
        self.assertEqual(self.host.parent.name, 'mh-07')
        self.assertEqual(env[stack.W5SV_TABLE_ENV],
                         str(self.runtime / 'bh-inputs/w5sv' / stack.W5SV_TABLES['compass']))
        self.assertNotIn('LARECOMP_W5SV', env)
        self.assertNotIn('LARECOMP_W20H_MOVES', env)
        manifest = json.loads(Path(env['LARECOMP_BH_STACK_MANIFEST']).read_bytes())
        self.assertEqual(manifest['compass_profile'], 'compass')
        self.assertEqual(manifest['host']['version'], 'mh-07')
        self.assertEqual(manifest['host']['hooks']['w20h'], stack.MH07_SOURCE_HASHES['w20h'])
        self.assertEqual(manifest['host']['hooks']['w5sv'], stack.MH07_SOURCE_HASHES['w5sv'])
        self.assertEqual([row['role'] for row in manifest['layers']], expected)
        versions = {row['role']: (row['version'], row['mod']) for row in manifest['layers']}
        self.assertEqual(versions['w12'], ('w12-sv-pokemon-03', 'w12-sv-pokemon'))
        self.assertEqual(versions['w16'], ('overlay-v5-compass', 'w16-overworld-behavior'))
        self.assertEqual(versions['w17'], ('w17-03', 'w17-sv-pokedex'))
        self.assertEqual(versions['w20'], ('moves-03b', 'w20m3b'))
        self.assertEqual(versions['w11'], ('bc3', 'w11-bc3-lighting'))
        self.assertEqual(versions['w5sv'], ('w5sv-04', None))
        self.assertNotIn('None', Path(env['LARECOMP_SETTINGS']).read_text())

    def test_mh07_compass_toggle_selects_the_stock_table(self):
        self.violet()
        self.prepare_mh07(profile='stock', stages=('w12', 'w17', 'w20', 'w11', 'w5sv'))
        _, env = self.compose(compass=False)
        self.assertEqual(env[stack.W5SV_TABLE_ENV], str(self.runtime / 'bh-inputs/w5sv' / stack.W5SV_TABLES['stock']))
        self.assertEqual(json.loads((self.runtime / 'bh-stack.json').read_bytes())['compass_profile'], 'stock')
        with self.assertRaisesRegex(ValueError, 'habitat manifest for the selected SV inputs and profile'):
            self.compose()  # Violet defaults to Compass; the W17 -03 stock layer no longer matches.
        config = {'za_ucrt': str(self.root / 'unused-toolchain'), 'za_unified_stack': True, 'compass_profile': False}
        with patch.object(crossover, 'run', return_value=0) as run:
            self.assertEqual(crossover.za_action(config, self.data.parent, 'play', self.za, self.sv), 0)
        self.assertTrue(run.call_args.args[2][stack.W5SV_TABLE_ENV].endswith(stack.W5SV_TABLES['stock']))

    def test_mh07_scarlet_defaults_to_stock_and_refuses_compass(self):
        self.prepare_mh07(profile='stock', stages=('w5sv',))
        _, env = self.compose()
        self.assertTrue(env[stack.W5SV_TABLE_ENV].endswith(stack.W5SV_TABLES['stock']))
        with self.assertRaisesRegex(ValueError, 'Compass 2.1.1.1 is a Violet mod'):
            self.compose(compass=True)
        config = {'za_ucrt': str(self.root / 'unused-toolchain'), 'za_unified_stack': True, 'compass_profile': 'on'}
        with patch.object(crossover, 'run') as run:
            with self.assertRaisesRegex(ValueError, 'compass_profile to true or false'):
                crossover.za_action(config, self.data.parent, 'play', self.za, self.sv)
            run.assert_not_called()

    def test_mh07_w16_v5_needs_the_compass_profile_and_its_inventory(self):
        self.violet()
        self.prepare_mh07(stages=('w16',))
        self.compose()
        with self.assertRaisesRegex(ValueError, 'overlay-v5-compass needs the Compass profile'):
            self.compose(compass=False)
        self.prepare_mh07(stages=('w16',), manifests={'w16': {'files': []}})
        with self.assertRaisesRegex(ValueError, 'files differ from the W16 generator manifest'):
            self.compose()

    def test_mh07_host_pins_sources_and_entries(self):
        hooks = {**dict.fromkeys(stack.HOST_ROUTES['mh-07']['hooks'], 'd' * 64), **stack.MH07_SOURCE_HASHES}
        sources = {key: dict(pairs) for key, pairs in stack.MH07_MODULE_SOURCES.items()}
        entries = {key: list(values) for key, values in stack.MH07_HOOK_ENTRIES.items()}
        reordered = {**sources, 'w9t': dict(reversed(list(sources['w9t'].items())))}
        cases = {
            'w20h pin': ({'hooks': {**hooks, 'w20h': 'e' * 64}}, 'lacks the required hooks'),
            'w9t stage 2': ({'hooks': {**hooks, 'w9t': stack.W9T_SOURCE_HASHES['mh-05']}}, 'lacks the required hooks'),
            'w5sv v2 delta': ({'hooks': {**hooks, 'w5sv': 'f' * 64}}, 'lacks the required hooks'),
            'w11 bc2': ({'hooks': {**hooks, 'w11-bc': 'f' * 64}}, 'lacks the required hooks'),
            'no w20h key': ({'hooks': {k: v for k, v in hooks.items() if k != 'w20h'}}, 'lacks the required hooks'),
            'w22 key': ({'hooks': {**hooks, 'w22': 'd' * 64}}, 'lacks the required hooks'),
            'source order': ({'module_sources': reordered}, 'different module sources'),
            'source missing': ({'module_sources': {k: v for k, v in sources.items() if k != 'w5sv'}},
                               'different module sources'),
            'entry missing': ({'hook_entries': {**entries, 'w20h': entries['w20h'][:2]}}, 'exclusive W20H'),
            'entry moved': ({'hook_entries': {'w9t': entries['w9t'] + ['0x5ddd48'], 'w20h': entries['w20h'][:2]}},
                            'exclusive W20H'),
            'entry shared': ({'hook_entries': {**entries, 'w20h': entries['w20h'] + ['0x5ddd48']}}, 'exclusive W20H'),
            'no entries': ({'hook_entries': None}, 'exclusive W20H'),
        }
        for label, (change, message) in cases.items():
            with self.subTest(label=label):
                self.reset()
                self.prepare(host='mh-07', changed_host=change)
                with self.assertRaisesRegex(ValueError, message):
                    self.compose()

    def test_mh03_receipt_format_still_composes_and_refuses_mh07_keys(self):
        self.prepare()
        self.compose()
        self.assertEqual(json.loads((self.runtime / 'bh-stack.json').read_bytes())['host']['version'], 'mh-03')
        hooks = {**dict.fromkeys(stack.HOOKS, 'd' * 64), 'w9t': stack.W9T_SOURCE_HASH, 'w20h': 'd' * 64}
        self.reset()
        self.prepare(changed_host={'hooks': hooks})
        with self.assertRaisesRegex(ValueError, 'lacks the required hooks'):
            self.compose()
        self.reset()
        self.prepare(host='mh-07', changed_host={'version': 'mh-03'})
        with self.assertRaisesRegex(ValueError, 'lacks the required hooks'):
            self.compose()

    def test_mh07_data_stages_need_the_mh07_host(self):
        self.violet()
        for stage, label in (('w5sv', 'w5sv w5sv-04'), ('w20', 'w20 moves-03b'), ('w11', 'w11 bc3')):
            with self.subTest(stage=stage):
                self.prepare_mh07(stages=(stage,), host='mh-03')
                with self.assertRaisesRegex(ValueError, f'{label} needs the mh-07 merged host'):
                    self.compose()

    def test_mh07_without_new_stages_keeps_older_layers(self):
        self.prepare(host='mh-07')
        _, env = self.compose()
        self.assertNotIn(stack.W5SV_TABLE_ENV, env)

    def test_w5sv_tables_are_sealed_and_bound_to_the_carrier_layer(self):
        self.violet()
        self.prepare_mh07(stages=('w5sv',), manifests={'w5sv': {'tables': {}}})
        with self.assertRaisesRegex(ValueError, 'table differs from its manifest'):
            self.compose()
        self.prepare_mh07(stages=('w5sv',), manifests={'w5sv': {'format': 'W5SVTAB3'}})
        with self.assertRaisesRegex(ValueError, 'v4 runtime table manifest'):
            self.compose()
        self.prepare_mh07(stages=('w5sv',), carrier_bound=False)
        with self.assertRaisesRegex(ValueError, 'bound to a different W5 carrier layer'):
            self.compose()
        self.prepare_mh07(stages=('w5sv',))
        (self.runtime / 'bh-inputs/w5sv' / stack.W5SV_TABLES['compass']).write_text('edited', encoding='utf-8')
        with self.assertRaisesRegex(ValueError, 'file hash changed'):
            self.compose()
        self.prepare_mh07(stages=('w5sv',), changed={'w5sv': {'mod': 'w5sv-tables'}})
        with self.assertRaisesRegex(ValueError, 'seals only runtime tables'):
            self.compose()

    def test_w5sv_needs_the_selected_table(self):
        self.violet()
        self.prepare_mh07(stages=('w5sv',))
        path = self.stage / 'layers/w5sv.json'
        receipt = json.loads(path.read_bytes())
        (self.runtime / 'bh-inputs/w5sv' / stack.W5SV_TABLES['compass']).unlink()
        del receipt['inputs'][stack.W5SV_TABLES['compass']]
        self.repin('w5sv', receipt)
        with self.assertRaisesRegex(ValueError, 'needs the compass table'):
            self.compose()
        self.compose(compass=False)

    def repin(self, role, receipt):
        """Rewrite one layer receipt and re-pin it in the plan and the host receipt."""
        pin = self.receipt(self.stage / 'layers' / f'{role}.json', {k: v for k, v in receipt.items() if k != 'schema'})
        plan = json.loads((self.stage / 'stack.json').read_bytes())
        plan['layers'][role] = pin
        (name, _), = plan['host'].items()
        host = json.loads((self.stage / 'hosts' / name / 'receipt.json').read_bytes())
        host['layer_receipts'][role] = pin
        plan['host'][name] = self.receipt(self.stage / 'hosts' / name / 'receipt.json',
                                          {k: v for k, v in host.items() if k != 'schema'})
        self.receipt(self.stage / 'stack.json', {k: v for k, v in plan.items() if k != 'schema'})

    def test_moves_03b_release_contract(self):
        self.violet()
        cases = [({'counts': {'enabled': 122}}, '123-move release'), ({'reference_only': True}, '123-move release'),
                 ({'source_edition': 'scarlet'}, '123-move release'), ({'kind': 'w20-moves-02'}, '123-move release'),
                 ({'w20h': None}, '123-move release'), ({'moves': [{'move': 1}, {'move': 1}]}, '123-move release'),
                 ({'compass': None}, 'not built for the Compass profile'),
                 ({'files': []}, 'files differ from the move generator manifest')]
        for change, message in cases:
            with self.subTest(change=change):
                self.prepare_mh07(stages=('w20',), manifests={'w20': change})
                with self.assertRaisesRegex(ValueError, message):
                    self.compose()
        self.prepare_mh07(profile='stock', stages=('w20',), manifests={'w20': {'compass': {'edition': 'violet'}}})
        with self.assertRaisesRegex(ValueError, 'built for Compass, but the stock profile'):
            self.compose(compass=False)

    def test_moves_03b_personal_lift_needs_an_earlier_provider(self):
        self.violet()
        self.prepare_mh07(stages=('w20',), changed={'w12': {'romfs': 'romfs/example/w12.bin'}})
        with self.assertRaisesRegex(ValueError, 'files differ from the move generator manifest'):
            self.compose()
        self.prepare_mh07(stages=('w20',), lift_personal=False)
        self.compose()
        self.prepare_mh07(stages=('w20',), changed={'w20': {'extra_romfs': (PERSONAL,)}})
        with self.assertRaisesRegex(ValueError, 'Conflicting providers.*w12 and w20'):
            self.compose()

    def test_moves_03b_feeds_the_w19_tm_join(self):
        self.violet()
        self.prepare_mh07(stages=('w20',), join=True)
        _, env = self.compose()
        layers = json.loads(Path(env['LARECOMP_BH_STACK_MANIFEST']).read_bytes())['layers']
        self.assertEqual([row['role'] for row in layers if row['role'] in ('w20', 'w19')], ['w20', 'w19'])
        self.prepare_mh07(stages=('w20',), join=True, manifests={'w19': {'w20_manifest_sha256': 'e' * 64}})
        with self.assertRaisesRegex(ValueError, 'TM joins require the exact moves-02 or moves-03b'):
            self.compose()

    def test_bc3_lighting_profile_and_registry(self):
        self.violet()
        self.prepare_mh07(stages=('w11',), manifests={'w11': {'light': {'selector': 'env_bc_wrld2'}}})
        with self.assertRaisesRegex(ValueError, 'sealed env_bc_wrld3 lighting profile'):
            self.compose()
        self.prepare_mh07(stages=('w11',), changed={'w11': {'romfs': 'romfs/light/env/other.trlgt'}})
        with self.assertRaisesRegex(ValueError, 'sealed env_bc_wrld3 lighting profile'):
            self.compose()
        self.prepare_mh07(stages=('w11',), changed={'w4': {'extra_romfs': ()}})
        with self.assertRaisesRegex(ValueError, 'W4 area registry that selects env_bc_wrld3'):
            self.compose()
        self.prepare_mh07(stages=('w11',), changed={'w11': {'mod': 'w11-bc-lighting'}})
        with self.assertRaisesRegex(ValueError, 'bc3 mounted as w11-bc3-lighting'):
            self.compose()

    def test_w17_03_habitat_contract(self):
        self.violet()
        cases = [({'profile': 'stock'}, 'habitat manifest'), ({'sv_identity': None}, 'habitat manifest'),
                 ({'map_sha256': 'e' * 64}, 'habitat manifest'), ({'files': {}}, 'habitat manifest'),
                 ({'name': 'w17-sv-pokedex-02'}, 'habitat manifest')]
        for change, message in cases:
            with self.subTest(change=change):
                self.prepare_mh07(stages=('w12', 'w17'), manifests={'w17': change})
                with self.assertRaisesRegex(ValueError, message):
                    self.compose()
        self.prepare_mh07(stages=('w17',))
        with self.assertRaisesRegex(ValueError, 'W17 -03 requires a sealed W12 source manifest'):
            self.compose()
        self.prepare_mh07(stages=('w12', 'w17'), changed={'w17': {'mod': 'w17-sv-pokedex-03'}})
        with self.assertRaisesRegex(ValueError, 'w17-03 mounted as w17-sv-pokedex'):
            self.compose()

    def test_w12_03_seal_is_optional_but_exact(self):
        self.violet()
        self.prepare_mh07(stages=('w12',))
        self.compose()
        self.prepare_mh07(stages=('w12',), manifests={'w12': {'mod': stack.W12_RELEASE}})
        with self.assertRaisesRegex(ValueError, 'W12 -03 source manifest for the selected SV inputs'):
            self.compose()
        self.prepare_mh07(stages=('w12',), manifests={'w12': {'sv_identity': None}})
        with patch.object(stack, 'W12_REFERENCE_MANIFEST',
                          file_hash(self.runtime / 'bh-inputs/w12/overlay-manifest.json')):
            with self.assertRaisesRegex(ValueError, 'W12 -03 source manifest'):
                self.compose()
        self.reset()
        self.prepare(host='mh-07', changed={'w12': {'version': stack.W12_RELEASE_03}})
        with self.assertRaisesRegex(ValueError, 'W12 -03 requires its sealed build-03 source manifest'):
            self.compose()

    def test_cw_seals_the_selected_profile_without_enabling_a_renderer(self):
        self.violet()
        for profile in ('stock', 'compass'):
            with self.subTest(profile=profile):
                self.prepare_mh07(profile=profile, stages=('w12', 'w17', 'cw'))
                _, env = self.compose(compass=profile == 'compass')
                published = json.loads(Path(env['LARECOMP_BH_STACK_MANIFEST']).read_bytes())
                self.assertEqual(published['compass_profile'], profile)
                layers = {layer['role']: layer for layer in published['layers']}
                self.assertEqual(layers['cw']['version'], 'w17-03b')
                self.assertIsNone(layers['cw']['mod'])
                self.assertNotIn('LARECOMP_W17_HABITAT_OVERLAY', env)
                self.assertNotIn('LARECOMP_W17_HABITAT_PROFILE', env)

    def test_cw_refuses_missing_ct_seals_or_mismatched_payloads(self):
        self.violet()
        stages = ('w12', 'w17', 'cw')
        cases = [
            ({'profiles': {'stock': {}}}, 'sealed compass'),
            ({'profiles': {'compass': {'ct_manifest_sha256': 'a' * 64, 'ct_masks_sha256': 'b' * 64}}},
             'sealed compass'),
            ({'sv_identity': None}, 'selected SV inputs'),
            ({'files': {}}, 'payload differs'),
        ]
        for fields, error in cases:
            with self.subTest(fields=fields):
                self.prepare_mh07(stages=stages, manifests={'cw': fields})
                with self.assertRaisesRegex(ValueError, error):
                    self.compose()
        self.prepare_mh07(stages=('w12', 'cw'))
        with self.assertRaisesRegex(ValueError, 'CW requires sealed W12 and W17 -03'):
            self.compose()
        self.prepare_mh07(stages=('w17', 'cw'))
        with self.assertRaisesRegex(ValueError, 'W17 -03 requires a sealed W12'):
            self.compose()
        self.prepare_mh07(stages=stages, changed={'cw': {'requires': {}}})
        with self.assertRaisesRegex(ValueError, 'cw has missing, stale, or out-of-order dependencies'):
            self.compose()
        self.prepare_mh07(stages=stages)
        self.write(self.runtime / 'bh-inputs/cw/stock/paldea.cwh', 'tampered')
        with self.assertRaisesRegex(ValueError, r'file hash changed: .*stock[/\\]paldea\.cwh'):
            self.compose()

    def test_cw_habitat_host_is_a_disabled_stub(self):
        self.prepare(host='mh-07')
        path = self.stage / 'stack.json'
        plan = json.loads(path.read_bytes())
        self.receipt(path, {**plan, 'host': {'w17-habitat': plan['host']['mh-07']}})
        with self.assertRaisesRegex(ValueError, 'CW renderer and CT Habitat hooks require a future merged MH host'):
            self.compose()
        self.prepare(host='mh-07', changed_host={'module_switches': {
            'w17-habitat': ['LARECOMP_W17_HABITAT_OVERLAY', 'LARECOMP_W17_HABITAT_PROFILE'],
        }})
        with self.assertRaisesRegex(ValueError, 'CW renderer and CT Habitat hooks require a future merged MH host'):
            self.compose()

    def test_w22_passives_are_a_disabled_stub(self):
        self.prepare(host='mh-07')
        path = self.stage / 'stack.json'
        plan = json.loads(path.read_bytes())
        self.receipt(path, {**plan, 'layers': {**plan['layers'], 'w22': 'd' * 64}})
        with self.assertRaisesRegex(ValueError, 'W22 passive abilities are disabled'):
            self.compose()
        self.receipt(path, {**plan, 'host': {'w22': plan['host']['mh-07']}})
        with self.assertRaisesRegex(ValueError, 'requires the mh-03 or mh-07'):
            self.compose()
        self.assertIn('w22', stack.DISABLED_LAYERS)
        self.assertNotIn('w22', stack.LAYERS)

    # mh-08 route: W9T stage 4 + W22 + W20H stage 2 (MH_mh-08-manifest.json).

    def test_mh08_play_composes_the_mh07_stages_with_w22_pinned_and_off(self):
        self.violet()
        expected = self.prepare_mh07(host='mh-08')
        with patch.object(crossover, 'run', return_value=0) as run:
            self.assertEqual(self.play(), 0)
        argv, _, env = run.call_args.args
        self.assertEqual(argv, [self.host, '--play', self.za.root])
        self.assertEqual(self.host.parent.name, 'mh-08')
        for switch in ('LARECOMP_W22_PASSIVES', 'LARECOMP_W20H_MOVES', 'LARECOMP_W9T_TERA', 'LARECOMP_W5SV'):
            self.assertNotIn(switch, env)    # the composer never enables a module switch
        self.assertTrue(env[stack.W5SV_TABLE_ENV].endswith(stack.W5SV_TABLES['compass']))
        manifest = json.loads(Path(env['LARECOMP_BH_STACK_MANIFEST']).read_bytes())
        self.assertEqual(manifest['host']['version'], 'mh-08')
        for key in ('w9t', 'w20h', 'w22', 'w5sv', 'w11-bc'):
            self.assertEqual(manifest['host']['hooks'][key], stack.MH08_SOURCE_HASHES[key])
        self.assertEqual([row['role'] for row in manifest['layers']], expected)

    def test_mh08_source_pins_are_the_concatenated_files(self):
        self.assertEqual(stack.HOST_ROUTES['mh-08']['hooks'], frozenset(stack.HOOKS | {'w20h', 'w22'}))
        self.assertEqual([name for name, _ in stack.MH08_MODULE_SOURCES['w9t']],
                         ['W9T_build4.py', 'W9T_tera4.c', 'W9T_build3.py', 'W9T_build2.py', 'W9T_build.py'])
        self.assertEqual([name for name, _ in stack.MH08_MODULE_SOURCES['w20h']],
                         ['W20H_build2.py', 'W20H_moves2.c', 'W20H_build.py'])
        self.assertEqual([name for name, _ in stack.MH08_MODULE_SOURCES['w22']],
                         ['W22_build.py', 'W22_passives.c', 'W22_ledger.json'])
        self.assertEqual(stack.MH08_MODULE_SOURCES['w5sv'], stack.MH07_MODULE_SOURCES['w5sv'])
        self.assertEqual(stack.MH08_MODULE_SOURCES['w11-bc'], stack.MH07_MODULE_SOURCES['w11-bc'])
        self.assertNotEqual(stack.MH08_SOURCE_HASHES['w9t'], stack.MH07_SOURCE_HASHES['w9t'])
        self.assertNotEqual(stack.MH08_SOURCE_HASHES['w20h'], stack.MH07_SOURCE_HASHES['w20h'])
        self.assertEqual(len(stack.W22_ENTRIES), 6)
        every = [entry for values in stack.MH08_HOOK_ENTRIES.values() for entry in values]
        self.assertEqual(len(every), len(set(every)))   # W9T, W20H and W22 entries are exclusive
        self.assertEqual(stack.MH08_SWITCHES['w22'], ('LARECOMP_W22_PASSIVES',))
        # When the authored sources are present (the private workspace), every per-file pin and joined hash matches.
        root = Path(os.environ.get('BH_MH_SOURCES', r'C:\Users\sjbel\OneDrive\Documents\ChatGPT\Pokemon Legends Paldea'
                                                    r'\.pc-work'))
        if not root.is_dir():
            self.skipTest('MH authored sources are not on this machine')
        for key, pairs in stack.MH08_MODULE_SOURCES.items():
            joined = hashlib.sha256()
            for name, pin in pairs:
                data = (root / name).read_bytes()
                self.assertEqual(hashlib.sha256(data).hexdigest(), pin, name)
                joined.update(data)
            self.assertEqual(joined.hexdigest(), stack.MH08_SOURCE_HASHES[key], key)

    def test_mh08_host_pins_w22_sources_entries_and_switches(self):
        hooks = {**dict.fromkeys(stack.HOST_ROUTES['mh-08']['hooks'], 'd' * 64), **stack.MH08_SOURCE_HASHES}
        sources = {key: dict(pairs) for key, pairs in stack.MH08_MODULE_SOURCES.items()}
        entries = {key: list(values) for key, values in stack.MH08_HOOK_ENTRIES.items()}
        switches = {key: list(values) for key, values in stack.MH08_SWITCHES.items()}
        cases = {
            'w22 pin': ({'hooks': {**hooks, 'w22': 'e' * 64}}, 'lacks the required hooks'),
            'no w22 key': ({'hooks': {k: v for k, v in hooks.items() if k != 'w22'}}, 'lacks the required hooks'),
            'w9t stage 3': ({'hooks': {**hooks, 'w9t': stack.MH07_SOURCE_HASHES['w9t']}}, 'lacks the required hooks'),
            'w20h stage 1': ({'hooks': {**hooks, 'w20h': stack.MH07_SOURCE_HASHES['w20h']}},
                             'lacks the required hooks'),
            'mh-07 sources': ({'module_sources': {key: dict(pairs) for key, pairs in
                                                  stack.MH07_MODULE_SOURCES.items()}}, 'different module sources'),
            'w22 source missing': ({'module_sources': {k: v for k, v in sources.items() if k != 'w22'}},
                                   'different module sources'),
            'w22 entry missing': ({'hook_entries': {**entries, 'w22': entries['w22'][:5]}}, 'exclusive W20H, W22'),
            'w22 entry shared': ({'hook_entries': {**entries, 'w22': entries['w22'] + ['0x858d94']}},
                                 'exclusive W20H, W22'),
            'mh-07 entries': ({'hook_entries': {k: v for k, v in entries.items() if k != 'w22'}}, 'exclusive W20H'),
            'no switches': ({'module_switches': None}, 'module switches'),
            'w22 switch': ({'module_switches': {**switches, 'w22': ['LARECOMP_W22']}}, 'module switches'),
            'w22 switch missing': ({'module_switches': {k: v for k, v in switches.items() if k != 'w22'}},
                                   'module switches'),
            'labelled mh-07': ({'version': 'mh-07'}, 'lacks the required hooks'),
        }
        for label, (change, message) in cases.items():
            with self.subTest(label=label):
                self.reset()
                self.prepare(host='mh-08', changed_host=change)
                with self.assertRaisesRegex(ValueError, message):
                    self.compose()

    def test_mh07_receipt_is_not_an_mh08_host(self):
        self.prepare(host='mh-07')
        path = self.stage / 'stack.json'
        plan = json.loads(path.read_bytes())
        receipt = self.stage / 'hosts/mh-07/receipt.json'
        target = self.stage / 'hosts/mh-08'
        shutil.copytree(receipt.parent, target)
        self.receipt(path, {**plan, 'host': {'mh-08': plan['host']['mh-07']}})
        with self.assertRaisesRegex(ValueError, 'lacks the required hooks'):
            self.compose()

    def test_mh08_runs_the_mh07_data_stages_and_mh03_does_not(self):
        self.violet()
        for stage in ('w5sv', 'w20', 'w11'):
            with self.subTest(stage=stage):
                self.prepare_mh07(stages=(stage,), host='mh-08')
                self.compose()
                self.prepare_mh07(stages=(stage,), host='mh-03')
                with self.assertRaisesRegex(ValueError, 'needs the mh-07 merged host or its mh-08 successor'):
                    self.compose()

    def test_w22_stays_refused_as_a_layer_on_mh08(self):
        self.prepare(host='mh-08')
        self.compose()
        path = self.stage / 'stack.json'
        plan = json.loads(path.read_bytes())
        self.receipt(path, {**plan, 'layers': {**plan['layers'], 'w22': 'd' * 64}})
        with self.assertRaisesRegex(ValueError, 'compiled into the mh-08 merged host'):
            self.compose()
        self.receipt(path, {**plan, 'host': {'w22': plan['host']['mh-08']}})
        with self.assertRaisesRegex(ValueError, 'or its mh-08 successor with W22'):
            self.compose()

    # mh-09 route: mh-08 with W22 rev 2 and W20H stage 3 (MH_mh-09-manifest.json); moves-03c data stage.

    def test_mh09_play_composes_moves_03c_with_the_stage3_host_and_switches_off(self):
        self.violet()
        expected = self.prepare_mh07(host='mh-09', moves='moves-03c')
        with patch.object(crossover, 'run', return_value=0) as run:
            self.assertEqual(self.play(), 0)
        _, _, env = run.call_args.args
        self.assertEqual(self.host.parent.name, 'mh-09')
        for switch in ('LARECOMP_W22_PASSIVES', 'LARECOMP_W20H_MOVES', 'LARECOMP_W9T_TERA', 'LARECOMP_W5SV'):
            self.assertNotIn(switch, env)    # the composer never enables a module switch
        manifest = json.loads(Path(env['LARECOMP_BH_STACK_MANIFEST']).read_bytes())
        self.assertEqual(manifest['host']['version'], 'mh-09')
        for key in ('w9t', 'w20h', 'w22', 'w5sv', 'w11-bc'):
            self.assertEqual(manifest['host']['hooks'][key], stack.MH09_SOURCE_HASHES[key])
        self.assertEqual([row['role'] for row in manifest['layers']], expected)
        versions = {row['role']: (row['version'], row['mod']) for row in manifest['layers']}
        self.assertEqual(versions['w20'], ('moves-03c', 'w20m3c'))

    def test_mh09_source_pins_are_the_concatenated_files(self):
        self.assertEqual(stack.HOST_ROUTES['mh-09']['hooks'], frozenset(stack.HOOKS | {'w20h', 'w22'}))
        self.assertEqual([name for name, _ in stack.MH09_MODULE_SOURCES['w20h']],
                         ['W20H_build3.py', 'W20H_moves3.c', 'W20H_build2.py', 'W20H_build.py'])
        self.assertEqual([name for name, _ in stack.MH09_MODULE_SOURCES['w22']],
                         ['W22_build2.py', 'W22_passives2.c', 'W22_build.py', 'W22_ledger.json'])
        for key in ('w9t', 'w5sv', 'w11-bc'):
            self.assertEqual(stack.MH09_MODULE_SOURCES[key], stack.MH08_MODULE_SOURCES[key])
            self.assertEqual(stack.MH09_SOURCE_HASHES[key], stack.MH08_SOURCE_HASHES[key])
        for key in ('w20h', 'w22'):
            self.assertNotEqual(stack.MH09_SOURCE_HASHES[key], stack.MH08_SOURCE_HASHES[key])
        self.assertEqual(len(stack.W20H3_ENTRIES), 6)
        self.assertTrue(set(stack.W20H_ENTRIES) < set(stack.W20H3_ENTRIES))
        every = [entry for values in stack.MH09_HOOK_ENTRIES.values() for entry in values]
        self.assertEqual(len(every), len(set(every)))   # W9T 22, W20H 6 and W22 6 entries are exclusive
        self.assertEqual(stack.HOST_ROUTES['mh-09']['switches'], stack.MH08_SWITCHES)
        root = Path(os.environ.get('BH_MH_SOURCES', r'C:\Users\sjbel\OneDrive\Documents\ChatGPT\Pokemon Legends Paldea'
                                                    r'\.pc-work'))
        if not root.is_dir():
            self.skipTest('MH authored sources are not on this machine')
        # The modules mh-09 changes (w20h, w22); w9t/w5sv/w11-bc are the mh-08 pins, re-hashed by the mh-08 test.
        for key in ('w20h', 'w22'):
            joined = hashlib.sha256()
            for name, pin in stack.MH09_MODULE_SOURCES[key]:
                data = (root / name).read_bytes()
                self.assertEqual(hashlib.sha256(data).hexdigest(), pin, name)
                joined.update(data)
            self.assertEqual(joined.hexdigest(), stack.MH09_SOURCE_HASHES[key], key)

    def test_mh09_host_pins_stage3_entries_and_rev2_sources(self):
        hooks = {**dict.fromkeys(stack.HOST_ROUTES['mh-09']['hooks'], 'd' * 64), **stack.MH09_SOURCE_HASHES}
        sources = {key: dict(pairs) for key, pairs in stack.MH09_MODULE_SOURCES.items()}
        entries = {key: list(values) for key, values in stack.MH09_HOOK_ENTRIES.items()}
        cases = {
            'w20h stage 2': ({'hooks': {**hooks, 'w20h': stack.MH08_SOURCE_HASHES['w20h']}}, 'lacks the required hooks'),
            'w22 rev 1': ({'hooks': {**hooks, 'w22': stack.MH08_SOURCE_HASHES['w22']}}, 'lacks the required hooks'),
            'mh-08 sources': ({'module_sources': {key: dict(pairs) for key, pairs in
                                                  stack.MH08_MODULE_SOURCES.items()}}, 'different module sources'),
            'rev-1 w22 file': ({'module_sources': {**sources, 'w22': dict(stack.MH08_MODULE_SOURCES['w22'])}},
                               'different module sources'),
            'stage-2 entries': ({'hook_entries': {**entries, 'w20h': list(stack.W20H_ENTRIES)}}, 'exclusive W20H'),
            'shared field entry': ({'hook_entries': {**entries, 'w22': entries['w22'] + ['0x31867c']}},
                                   'exclusive W20H'),
            'no switches': ({'module_switches': None}, 'module switches'),
            'labelled mh-08': ({'version': 'mh-08'}, 'lacks the required hooks'),
        }
        for label, (change, message) in cases.items():
            with self.subTest(label=label):
                self.reset()
                self.prepare(host='mh-09', changed_host=change)
                with self.assertRaisesRegex(ValueError, message):
                    self.compose()
        self.reset()
        self.prepare(host='mh-09')
        self.compose()

    def test_mh08_receipt_is_not_an_mh09_host(self):
        self.prepare(host='mh-08')
        path = self.stage / 'stack.json'
        plan = json.loads(path.read_bytes())
        shutil.copytree(self.stage / 'hosts/mh-08', self.stage / 'hosts/mh-09')
        self.receipt(path, {**plan, 'host': {'mh-09': plan['host']['mh-08']}})
        with self.assertRaisesRegex(ValueError, 'lacks the required hooks'):
            self.compose()

    def test_moves_03c_needs_the_mh09_host_and_mh09_runs_the_mh07_stages(self):
        self.violet()
        for host in ('mh-03', 'mh-07', 'mh-08'):
            with self.subTest(host=host):
                self.prepare_mh07(stages=('w20',), host=host, moves='moves-03c')
                with self.assertRaisesRegex(ValueError, 'w20 moves-03c needs the mh-09 merged host'):
                    self.compose()
        self.prepare_mh07(stages=('w20',), host='mh-09', moves='moves-03c')
        self.compose()
        for stage in ('w5sv', 'w20', 'w11'):
            with self.subTest(stage=stage):
                self.prepare_mh07(stages=(stage,), host='mh-09')     # moves-03b, w5sv-04 and bc3 stay valid
                self.compose()

    def test_moves_03c_release_contract(self):
        self.violet()
        self.assertEqual(stack.RELEASE_MOUNTS['moves-03c'], ('w20', 'w20m3c'))
        cases = [({'kind': 'w20-moves-03b'}, '123-move release'), ({'counts': {'enabled': 122}}, '123-move release'),
                 ({'files': []}, 'files differ from the move generator manifest')]
        for change, message in cases:
            with self.subTest(change=change):
                self.prepare_mh07(stages=('w20',), host='mh-09', moves='moves-03c', manifests={'w20': change})
                with self.assertRaisesRegex(ValueError, message):
                    self.compose()
        self.prepare_mh07(stages=('w20',), host='mh-09', moves='moves-03c', changed={'w20': {'mod': 'w20m3b'}})
        with self.assertRaisesRegex(ValueError, 'requires moves-03c mounted as w20m3c'):
            self.compose()

    # mh-10 route: mh-09 with W9T stage 5 (on-field form refresh) and W22 rev 3 (MH_mh-10-manifest.json).

    def test_mh10_play_composes_moves_03c_with_the_stage5_host_and_switches_off(self):
        self.violet()
        expected = self.prepare_mh07(host='mh-10', moves='moves-03c')
        with patch.object(crossover, 'run', return_value=0) as run:
            self.assertEqual(self.play(), 0)
        _, _, env = run.call_args.args
        self.assertEqual(self.host.parent.name, 'mh-10')
        for switch in ('LARECOMP_W22_PASSIVES', 'LARECOMP_W20H_MOVES', 'LARECOMP_W9T_TERA', 'LARECOMP_W5SV'):
            self.assertNotIn(switch, env)    # the composer never enables a module switch
        manifest = json.loads(Path(env['LARECOMP_BH_STACK_MANIFEST']).read_bytes())
        self.assertEqual(manifest['host']['version'], 'mh-10')
        for key in ('w9t', 'w20h', 'w22', 'w5sv', 'w11-bc'):
            self.assertEqual(manifest['host']['hooks'][key], stack.MH10_SOURCE_HASHES[key])
        self.assertEqual([row['role'] for row in manifest['layers']], expected)

    def test_mh10_source_pins_are_the_concatenated_files(self):
        self.assertEqual(stack.HOST_ROUTES['mh-10']['hooks'], frozenset(stack.HOOKS | {'w20h', 'w22'}))
        self.assertEqual([name for name, _ in stack.MH10_MODULE_SOURCES['w9t']],
                         ['W9T_build5.py', 'W9T_tera5.c', 'W9T_build4.py', 'W9T_tera4.c', 'W9T_build3.py',
                          'W9T_build2.py', 'W9T_build.py'])
        self.assertEqual([name for name, _ in stack.MH10_MODULE_SOURCES['w22']],
                         ['W22_build3.py', 'W22_passives3.c', 'W22_build2.py', 'W22_passives2.c', 'W22_build.py',
                          'W22_ledger.json'])
        for key in ('w20h', 'w5sv', 'w11-bc'):
            self.assertEqual(stack.MH10_MODULE_SOURCES[key], stack.MH09_MODULE_SOURCES[key])
            self.assertEqual(stack.MH10_SOURCE_HASHES[key], stack.MH09_SOURCE_HASHES[key])
        for key in ('w9t', 'w22'):
            self.assertNotEqual(stack.MH10_SOURCE_HASHES[key], stack.MH09_SOURCE_HASHES[key])
        self.assertEqual(len(stack.W9T5_ENTRIES), 24)
        self.assertTrue(set(stack.W9T3_ENTRIES) < set(stack.W9T5_ENTRIES))
        every = [entry for values in stack.MH10_HOOK_ENTRIES.values() for entry in values]
        self.assertEqual(len(every), len(set(every)))   # W9T 24, W20H 6 and W22 6 entries are exclusive
        self.assertEqual(stack.HOST_ROUTES['mh-10']['switches'], stack.MH08_SWITCHES)
        root = Path(os.environ.get('BH_MH_SOURCES', r'C:\Users\sjbel\OneDrive\Documents\ChatGPT\Pokemon Legends Paldea'
                                                    r'\.pc-work'))
        if not root.is_dir():
            self.skipTest('MH authored sources are not on this machine')
        # The modules mh-10 changes (w9t, w22); w20h is mh-09's, w5sv/w11-bc mh-08's, re-hashed by their tests.
        for key in ('w9t', 'w22'):
            joined = hashlib.sha256()
            for name, pin in stack.MH10_MODULE_SOURCES[key]:
                data = (root / name).read_bytes()
                self.assertEqual(hashlib.sha256(data).hexdigest(), pin, name)
                joined.update(data)
            self.assertEqual(joined.hexdigest(), stack.MH10_SOURCE_HASHES[key], key)

    def test_mh10_host_pins_stage5_entries_and_rev3_sources(self):
        hooks = {**dict.fromkeys(stack.HOST_ROUTES['mh-10']['hooks'], 'd' * 64), **stack.MH10_SOURCE_HASHES}
        sources = {key: dict(pairs) for key, pairs in stack.MH10_MODULE_SOURCES.items()}
        entries = {key: list(values) for key, values in stack.MH10_HOOK_ENTRIES.items()}
        cases = {
            'w9t stage 4': ({'hooks': {**hooks, 'w9t': stack.MH09_SOURCE_HASHES['w9t']}}, 'lacks the required hooks'),
            'w22 rev 2': ({'hooks': {**hooks, 'w22': stack.MH09_SOURCE_HASHES['w22']}}, 'lacks the required hooks'),
            'mh-09 sources': ({'module_sources': {key: dict(pairs) for key, pairs in
                                                  stack.MH09_MODULE_SOURCES.items()}}, 'different module sources'),
            'rev-2 w22 file': ({'module_sources': {**sources, 'w22': dict(stack.MH09_MODULE_SOURCES['w22'])}},
                               'different module sources'),
            'stage-4 entries': ({'hook_entries': {**entries, 'w9t': list(stack.W9T3_ENTRIES)}}, 'exclusive W20H'),
            'shared refresh entry': ({'hook_entries': {**entries, 'w22': entries['w22'] + ['0x12ee60']}},
                                     'exclusive W20H'),
            'no switches': ({'module_switches': None}, 'module switches'),
            'labelled mh-09': ({'version': 'mh-09'}, 'lacks the required hooks'),
        }
        for label, (change, message) in cases.items():
            with self.subTest(label=label):
                self.reset()
                self.prepare(host='mh-10', changed_host=change)
                with self.assertRaisesRegex(ValueError, message):
                    self.compose()
        self.reset()
        self.prepare(host='mh-10')
        self.compose()

    def test_mh09_receipt_is_not_an_mh10_host(self):
        self.prepare(host='mh-09')
        path = self.stage / 'stack.json'
        plan = json.loads(path.read_bytes())
        shutil.copytree(self.stage / 'hosts/mh-09', self.stage / 'hosts/mh-10')
        self.receipt(path, {**plan, 'host': {'mh-10': plan['host']['mh-09']}})
        with self.assertRaisesRegex(ValueError, 'lacks the required hooks'):
            self.compose()

    def test_mh10_runs_moves_03c_and_the_mh07_stages(self):
        self.violet()
        self.prepare_mh07(stages=('w20',), host='mh-10', moves='moves-03c')
        self.compose()
        for stage in ('w5sv', 'w20', 'w11'):
            with self.subTest(stage=stage):
                self.prepare_mh07(stages=(stage,), host='mh-10')     # moves-03b, w5sv-04 and bc3 stay valid
                self.compose()
        for layer in ('w22',):
            with self.subTest(layer=layer):
                self.prepare(host='mh-10')
                path = self.stage / 'stack.json'
                plan = json.loads(path.read_bytes())
                self.receipt(path, {**plan, 'host': {layer: plan['host']['mh-10']}})
                with self.assertRaises(ValueError):
                    self.compose()

    # mh-11 route: mh-10 with W9T stage 6 and the observe-only trace module w9t6t (MH_mh-11-manifest.json).

    def test_mh11_play_composes_moves_03c_with_the_stage6_host_and_switches_off(self):
        self.violet()
        expected = self.prepare_mh07(host='mh-11', moves='moves-03c')
        with patch.object(crossover, 'run', return_value=0) as run:
            self.assertEqual(self.play(), 0)
        _, _, env = run.call_args.args
        self.assertEqual(self.host.parent.name, 'mh-11')
        for switch in ('LARECOMP_W9T6_TRACE', 'LARECOMP_W22_PASSIVES', 'LARECOMP_W20H_MOVES', 'LARECOMP_W9T_TERA',
                       'LARECOMP_W5SV'):
            self.assertNotIn(switch, env)    # the composer never enables a module switch, the trace included
        manifest = json.loads(Path(env['LARECOMP_BH_STACK_MANIFEST']).read_bytes())
        self.assertEqual(manifest['host']['version'], 'mh-11')
        self.assertNotIn('w9t6t', manifest['host']['hooks'])     # no BH hook key of its own
        for key in ('w9t', 'w20h', 'w22', 'w5sv', 'w11-bc'):
            self.assertEqual(manifest['host']['hooks'][key], stack.MH11_SOURCE_HASHES[key])
        self.assertEqual([row['role'] for row in manifest['layers']], expected)

    def test_mh11_source_pins_are_the_concatenated_files(self):
        self.assertEqual(stack.HOST_ROUTES['mh-11']['hooks'], frozenset(stack.HOOKS | {'w20h', 'w22'}))
        self.assertEqual([name for name, _ in stack.MH11_MODULE_SOURCES['w9t']],
                         ['W9T_build6.py', 'W9T_tera6.c', 'W9T_build5.py', 'W9T_tera5.c', 'W9T_build4.py',
                          'W9T_tera4.c', 'W9T_build3.py', 'W9T_build2.py', 'W9T_build.py'])
        self.assertEqual([name for name, _ in stack.MH11_MODULE_SOURCES['w9t6t']],
                         ['W9T_trace6_build.py', 'W9T_trace6.c'])
        for key in ('w20h', 'w22', 'w5sv', 'w11-bc'):
            self.assertEqual(stack.MH11_MODULE_SOURCES[key], stack.MH10_MODULE_SOURCES[key])
            self.assertEqual(stack.MH11_SOURCE_HASHES[key], stack.MH10_SOURCE_HASHES[key])
        self.assertNotEqual(stack.MH11_SOURCE_HASHES['w9t'], stack.MH10_SOURCE_HASHES['w9t'])
        self.assertNotIn('w9t6t', stack.MH11_SOURCE_HASHES)
        self.assertEqual(stack.MH11_HOOK_ENTRIES['w9t'], stack.W9T5_ENTRIES)    # stage 6 adds no entry
        self.assertEqual(len(stack.W9T6T_ENTRIES), 18)
        every = [entry for values in stack.MH11_HOOK_ENTRIES.values() for entry in values]
        self.assertEqual(len(every), len(set(every)))   # W9T 24, w9t6t 18, W20H 6 and W22 6 entries are exclusive
        self.assertEqual(stack.HOST_ROUTES['mh-11']['switches'],
                         {**stack.MH08_SWITCHES, 'w9t6t': ('LARECOMP_W9T6_TRACE',)})
        root = Path(os.environ.get('BH_MH_SOURCES', r'C:\Users\sjbel\OneDrive\Documents\ChatGPT\Pokemon Legends Paldea'
                                                    r'\.pc-work'))
        if not root.is_dir():
            self.skipTest('MH authored sources are not on this machine')
        # The modules mh-11 changes (w9t) or adds (w9t6t); the rest are mh-10's, re-hashed by their tests.
        for key, total in (('w9t', stack.MH11_SOURCE_HASHES['w9t']), ('w9t6t', stack.MH11_W9T6T_SOURCE_HASH)):
            joined = hashlib.sha256()
            for name, pin in stack.MH11_MODULE_SOURCES[key]:
                data = (root / name).read_bytes()
                self.assertEqual(hashlib.sha256(data).hexdigest(), pin, name)
                joined.update(data)
            self.assertEqual(joined.hexdigest(), total, key)

    def test_mh11_host_pins_stage6_trace_entries_sources_and_switches(self):
        hooks = {**dict.fromkeys(stack.HOST_ROUTES['mh-11']['hooks'], 'd' * 64), **stack.MH11_SOURCE_HASHES}
        sources = {key: dict(pairs) for key, pairs in stack.MH11_MODULE_SOURCES.items()}
        entries = {key: list(values) for key, values in stack.MH11_HOOK_ENTRIES.items()}
        switches = {key: list(values) for key, values in stack.MH11_SWITCHES.items()}
        cases = {
            'w9t stage 5': ({'hooks': {**hooks, 'w9t': stack.MH10_SOURCE_HASHES['w9t']}}, 'lacks the required hooks'),
            'w9t6t as a hook key': ({'hooks': {**hooks, 'w9t6t': stack.MH11_W9T6T_SOURCE_HASH}},
                                    'lacks the required hooks'),
            'mh-10 sources': ({'module_sources': {key: dict(pairs) for key, pairs in
                                                  stack.MH10_MODULE_SOURCES.items()}}, 'different module sources'),
            'no trace files': ({'module_sources': {k: v for k, v in sources.items() if k != 'w9t6t'}},
                               'different module sources'),
            'changed trace file': ({'module_sources': {**sources, 'w9t6t': {**sources['w9t6t'],
                                                                             'W9T_trace6.c': 'e' * 64}}},
                                   'different module sources'),
            'mh-10 entries': ({'hook_entries': {k: v for k, v in entries.items() if k != 'w9t6t'}}, 'exclusive W20H'),
            'trace entry missing': ({'hook_entries': {**entries, 'w9t6t': entries['w9t6t'][:17]}}, 'exclusive W20H'),
            'trace entry in w9t': ({'hook_entries': {**entries, 'w9t': entries['w9t'] + ['0x95b578']}},
                                   'exclusive W20H'),
            'no trace switch': ({'module_switches': {k: v for k, v in switches.items() if k != 'w9t6t'}},
                                'module switches'),
            'trace switch renamed': ({'module_switches': {**switches, 'w9t6t': ['LARECOMP_W9T6']}}, 'module switches'),
            'labelled mh-10': ({'version': 'mh-10'}, 'lacks the required hooks'),
        }
        for label, (change, message) in cases.items():
            with self.subTest(label=label):
                self.reset()
                self.prepare(host='mh-11', changed_host=change)
                with self.assertRaisesRegex(ValueError, message):
                    self.compose()
        self.reset()
        self.prepare(host='mh-11')
        self.compose()

    def test_mh10_receipt_is_not_an_mh11_host(self):
        self.prepare(host='mh-10')
        path = self.stage / 'stack.json'
        plan = json.loads(path.read_bytes())
        shutil.copytree(self.stage / 'hosts/mh-10', self.stage / 'hosts/mh-11')
        self.receipt(path, {**plan, 'host': {'mh-11': plan['host']['mh-10']}})
        with self.assertRaisesRegex(ValueError, 'lacks the required hooks'):
            self.compose()

    def test_mh11_runs_moves_03c_and_the_mh07_stages(self):
        self.violet()
        self.prepare_mh07(stages=('w20',), host='mh-11', moves='moves-03c')
        self.compose()
        for stage in ('w5sv', 'w20', 'w11'):
            with self.subTest(stage=stage):
                self.prepare_mh07(stages=(stage,), host='mh-11')     # moves-03b, w5sv-04 and bc3 stay valid
                self.compose()
        for layer in ('w22', 'w9t6t'):
            with self.subTest(layer=layer):
                self.prepare(host='mh-11')
                path = self.stage / 'stack.json'
                plan = json.loads(path.read_bytes())
                self.receipt(path, {**plan, 'host': {layer: plan['host']['mh-11']}})
                with self.assertRaises(ValueError):
                    self.compose()


if __name__ == '__main__':
    unittest.main()
