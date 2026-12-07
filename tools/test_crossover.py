"""Exercise the launcher routes without installing or running either game."""
from contextlib import nullcontext, redirect_stderr
import hashlib
import io
import json
import os
from pathlib import Path
import struct
import tempfile
import unittest
from unittest.mock import patch

import crossover
from crossover_game_paths import SV_CODE, SV_MERGE, SV_TITLES, ZA_BUILD, ZA_DLC, validate_pair, validate_sv, validate_za


ROMFS = struct.pack('<10Q', 0x50, 84, 4, 88, 24, 112, 4, 116, 32, 80) + bytes(68)


def write(path, payload='fixture'):
    path.parent.mkdir(parents=True, exist_ok=True)
    if isinstance(payload, bytes):
        path.write_bytes(payload)
    else:
        path.write_text(payload, encoding='utf-8')
    return path


class CrossoverTest(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.temp = Path(temporary.name).resolve()
        self.root = self.temp / 'Local Data'
        self.karpur = self.temp / 'KarPur'
        self.karpur_bin = self.temp / 'Compiler'
        self.za = self.temp / 'Owned ZA'
        self.sv = self.temp / 'Owned SV'
        self.integration = write(self.temp / 'integration.lua')
        self.config = {'data_root': str(self.root), 'za_ucrt': str(self.karpur_bin),
                       'za_python_packages': str(self.temp / 'Python packages'),
                       'karpur_root': str(self.karpur), 'karpur_ucrt': str(self.karpur_bin),
                       'za_game_folder': str(self.za), 'sv_game_folder': str(self.sv),
                       'violet_integration_lua': str(self.integration)}

    def prepare_sv(self, edition='violet', *, nested=False):
        for name in ('python/python.exe', 'runtime/cpu.h', 'tools/build_game.py', 'recomp/gen.py',
                     'recomp/patches-v400.txt', 'bin/ninja.exe', 'llvm/bin/clang.exe', 'runtime/libtotkrt.a',
                     'runtime/deps/include/vma/vk_mem_alloc.h', *(f'bin/{name}' for name in crossover.TERA_SIDECARS)):
            write(self.karpur / name)
        for game, (title, _, reference) in SV_TITLES.items():
            hashes = {name: hashlib.sha256((game if name == 'main' else name).encode()).hexdigest()
                      for name in SV_CODE}
            write(self.karpur / 'tools/data' / reference, json.dumps({
                'title_id': title, 'display_version': '4.0.0', 'exefs_sha256': hashes, 'romfs': None}))
        root = self.sv / 'extracted/v400' if nested else self.sv
        for name in SV_CODE:
            write(root / 'exefs' / name, edition if name == 'main' else name)
        write(root / 'exefs/main.npdm', 'a repacked NPDM')
        image = ROMFS
        write(root / 'romfs/romfs.bin', image)
        write(root / 'romfs/index.json', json.dumps({
            'status': 'pass', 'integrity': SV_MERGE,
            'romfs_size': len(image), 'romfs_sha256': hashlib.sha256(image).hexdigest(),
            'files': [{'path': 'sample'}]}))
        aoc = self.sv / ('extracted/aoc' if nested else 'aoc')
        write(aoc / SV_TITLES[edition][1] / 'keyfile.dat', 'fixture entitlement')
        return validate_sv(self.sv, self.karpur)

    def prepare_both(self):
        self.prepare_sv()
        host = write(self.temp / 'lasrecomp.exe')
        write(host.with_name('lasrecomp.dll.a'))
        write(self.karpur_bin / 'bin/clang.exe')
        write(self.za / 'exefs/main', b'NSO0' + bytes(0x3c) + ZA_BUILD + bytes(0x18))
        write(self.za / 'exefs/sdk')
        for name in ('romfs.bin', ZA_DLC):
            write(self.za / name, ROMFS)
        return host

    def test_za_build_then_play_use_native_host(self):
        host = self.prepare_both()
        za, sv = validate_pair(self.config, self.root, crossover.REPO)
        with patch.object(crossover, 'HOST', host), patch.object(crossover, 'run', return_value=0) as run:
            self.assertEqual(crossover.za_action(self.config, self.root, 'build', za, sv), 0)
            args, _, env = run.call_args.args
            game = args[-1]
            self.assertEqual(args, [host, '--build-game', game])
            self.assertEqual(game.parent, self.root / 'za/game-code')
            self.assertEqual((game / 'exefs/main').read_bytes(), (self.za / 'exefs/main').read_bytes())
            self.assertEqual((game / 'exefs/sdk').read_bytes(), (self.za / 'exefs/sdk').read_bytes())
            self.assertFalse((game / 'romfs.bin').exists())
            self.assertEqual(env['LARECOMP_NO_UPDATE_CHECK'], '1')
            self.assertEqual(env['LARECOMP_DATA_ROOT'], str(self.root / 'za'))
            with self.assertRaisesRegex(ValueError, 'Recompile Z-A'):
                crossover.za_action(self.config, self.root, 'play', za, sv)
            for name in ('lasgame.dll', 'lasgame.dll.id'):
                write(game / name)
            self.assertEqual(crossover.za_action(self.config, self.root, 'play', za, sv), 0)
            self.assertEqual(run.call_args.args[0], [host, '--play', self.za])
            self.assertEqual(run.call_args.args[2]['LARECOMP_GAME_LIB'], str(game / 'lasgame.dll'))
            self.assertFalse((self.za / 'lasgame.dll').exists())

    def fake_sv_build(self, argv):
        if self.karpur / 'tools/build_game.py' in argv:
            for filename in ('totk.exe', 'romfs-index.bin'):
                write(argv[argv.index('--out') + 1] / filename)
        return 0

    def test_violet_rebuild_and_failed_build_preserve_playable_receipt(self):
        sv = self.prepare_sv()
        calls = []

        def successful_run(argv, cwd, env):
            calls.append((argv, cwd, env))
            return self.fake_sv_build(argv)

        receipt = self.root / 'violet/active-build.json'
        with patch.object(crossover, 'run', side_effect=successful_run):
            self.assertEqual(crossover.sv_action(self.config, self.root, 'build', sv), 0)
            first = receipt.read_bytes()
            self.assertEqual(calls[0][0][2], self.karpur / 'recomp/gen.py')
            self.assertEqual(calls[0][0][calls[0][0].index('--exefs') + 1], self.sv / 'exefs')
            self.assertIn('--full-build', calls[1][0])
            self.assertNotIn('--modules', calls[0][0] + calls[1][0])
            self.assertEqual(crossover.sv_action(self.config, self.root, 'play', sv), 0)
            build = json.loads(first)['build']
            output = self.root / 'violet' / build / 'build'
            self.assertEqual(calls[2][0][0], output / 'totk.exe')
            self.assertEqual((output / 'aoc' / sv.dlc.parent.name / 'keyfile.dat').read_bytes(), sv.dlc.read_bytes())
            self.assertEqual(calls[2][2]['TOTK_LUA_MOD_FILE'], str(self.integration))
            write(self.integration, 'different integration')
            with self.assertRaisesRegex(ValueError, 'Build Violet again'):
                crossover.sv_action(self.config, self.root, 'play', sv)
            self.assertEqual(len(calls), 3)
        with patch.object(crossover, 'run', side_effect=(0, 9)):
            self.assertEqual(crossover.sv_action(self.config, self.root, 'build', sv), 9)
        self.assertEqual(receipt.read_bytes(), first)

    def test_combined_build_checks_both_setups_before_compiling(self):
        host = self.prepare_both()
        (self.sv / 'exefs/main').unlink()
        config = write(self.temp / 'config.json', json.dumps(self.config))
        with patch.object(crossover, 'HOST', host), patch.object(crossover, 'run') as run, \
                patch.object(crossover, 'owned_operation', return_value=nullcontext()) as lock, \
                redirect_stderr(io.StringIO()) as errors:
            self.assertEqual(crossover.main(['--config', str(config), 'build', 'all']), 1)
        lock.assert_called_once_with(self.root)
        run.assert_not_called()
        self.assertIn('SV ExeFS main is missing', errors.getvalue())
        self.assertFalse((self.root / 'violet').exists())

    def test_combined_build_checks_sv_tools_before_compiling_za(self):
        host = self.prepare_both()
        (self.karpur / 'bin/ninja.exe').unlink()
        config = write(self.temp / 'config.json', json.dumps(self.config))
        with patch.object(crossover, 'HOST', host), patch.object(crossover, 'run') as run, \
                patch.object(crossover, 'owned_operation', return_value=nullcontext()), \
                redirect_stderr(io.StringIO()) as errors:
            self.assertEqual(crossover.main(['--config', str(config), 'build', 'all']), 1)
        run.assert_not_called()
        self.assertIn('ninja.exe', errors.getvalue())
        self.assertFalse((self.root / 'za/game-code').exists())

    def test_folder_layouts_and_za_version_and_dlc(self):
        self.prepare_both()
        root = self.za / 'extracted'
        root.mkdir()
        for child in list(self.za.iterdir()):
            if child != root:
                child.rename(root / child.name)
        (root / 'romfs.bin').unlink()
        for name in ('data.trpfd', 'data.trpfs'):
            write(root / 'romfs/arc' / name)
        self.assertEqual(validate_za(self.za).romfs, root / 'romfs')
        write(root / ZA_DLC, b'not a RomFS')
        with self.assertRaisesRegex(ValueError, 'Invalid Z-A Mega Dimension'):
            validate_za(self.za)
        (root / ZA_DLC).unlink()
        write(root / 'aoc/0100f43008c45001.bin', ROMFS)
        with self.assertRaisesRegex(ValueError, 'Mega Dimension DLC is missing'):
            validate_za(self.za)
        write(root / 'exefs/main', b'NSO0' + bytes(0x5c))
        with self.assertRaisesRegex(ValueError, 'Z-A 2.0.2 is required'):
            validate_za(self.za)

    def test_scarlet_uses_its_own_title_profile_and_dlc(self):
        sv = self.prepare_sv('scarlet', nested=True)
        self.assertEqual(sv.edition, 'scarlet')
        self.assertEqual(sv.exefs, self.sv / 'extracted/v400/exefs')
        self.assertEqual(sv.romfs, self.sv / 'extracted/v400/romfs')
        with patch.object(crossover, 'run', side_effect=lambda argv, *_: self.fake_sv_build(argv)) as run:
            self.assertEqual(crossover.sv_action(self.config, self.root, 'build', sv), 0)
            arguments = run.call_args.args[0]
            self.assertEqual(arguments[arguments.index('--title') + 1], 'scarlet')
            self.assertEqual(arguments[arguments.index('--profile') + 1], self.root / 'scarlet/profile')
            with self.assertRaisesRegex(ValueError, 'scarlet_integration_lua'):
                crossover.sv_action(self.config, self.root, 'play', sv)
            self.config['scarlet_integration_lua'] = str(self.integration)
            self.assertEqual(crossover.sv_action(self.config, self.root, 'build', sv), 0)
            self.assertEqual(crossover.sv_action(self.config, self.root, 'play', sv), 0)
            self.assertFalse((self.root / 'violet').exists())
        sv.dlc.unlink()
        write(sv.dlc.parent.parent / SV_TITLES['violet'][1] / 'keyfile.dat', 'other edition')
        with self.assertRaisesRegex(ValueError, 'Scarlet DLC is missing'):
            validate_sv(self.sv, self.karpur)

    def test_sv_rejects_wrong_version_mixed_code_and_broken_index(self):
        sv = self.prepare_sv()
        write(sv.romfs / 'index.json', '[]')
        with self.assertRaisesRegex(ValueError, 'verified Tera'):
            validate_sv(self.sv, self.karpur)
        write(sv.exefs / 'sdk', 'mismatched')
        with self.assertRaisesRegex(ValueError, 'mismatched modules: sdk'):
            validate_sv(self.sv, self.karpur)
        write(sv.exefs / 'main', 'unknown update')
        with self.assertRaisesRegex(ValueError, '4.0.0 is required'):
            validate_sv(self.sv, self.karpur)

    def test_all_play_and_build_commands_require_both_folders(self):
        self.prepare_both()
        self.config['sv_game_folder'] = None
        config = write(self.temp / 'config.json', json.dumps(self.config))
        with patch.object(crossover, 'run') as run, patch.object(crossover, 'owned_operation',
                return_value=nullcontext()), redirect_stderr(io.StringIO()) as errors:
            for action in ('play', 'build'):
                for game in ('za', 'sv', 'scarlet', 'violet'):
                    self.assertEqual(crossover.main(['--config', str(config), action, game]), 1)
        run.assert_not_called()
        self.assertIn('Choose the Scarlet or Violet game folder in Settings (F1)', errors.getvalue())

    def test_folder_setting_validates_before_saving(self):
        self.prepare_both()
        self.config.update(za_game_folder=None, sv_game_folder=None)
        config = write(self.temp / 'config.json', json.dumps(self.config))
        with patch.object(crossover, 'run') as run, patch.object(crossover, 'owned_operation',
                return_value=nullcontext()), redirect_stderr(io.StringIO()) as errors:
            self.assertEqual(crossover.main(['--config', str(config), 'set-folder', 'za', str(self.za)]), 0)
            previous = config.read_bytes()
            self.assertEqual(crossover.main(['--config', str(config), 'set-folder', 'sv', str(self.za)]), 1)
            self.assertEqual(config.read_bytes(), previous)
            self.assertIn('separate Scarlet or Violet game folder', errors.getvalue())
            self.assertEqual(crossover.main(['--config', str(config), 'set-folder', 'sv', str(self.sv)]), 0)
            self.assertEqual(crossover.main(['--config', str(config), 'validate']), 0)
        run.assert_not_called()
        self.assertEqual(json.loads(config.read_bytes())['za_game_folder'], str(self.za))
        self.assertEqual(json.loads(config.read_bytes())['sv_game_folder'], str(self.sv))

    def test_station_return_requires_selected_sv_provenance(self):
        self.prepare_both()
        _, sv = validate_pair(self.config, self.root, crossover.REPO)
        data = self.root / 'za'
        library = write(data / 'lasgame.dll')
        host = write(data / 'station-return/lasrecomp.exe')
        info = {'kind': 'station-return', 'host_sha256': crossover.file_hash(host),
                'library_sha256': crossover.file_hash(library),
                'assets': {name: crossover.file_hash(write(data / name)) for name in crossover.STATION_FILES}}
        record = write(data / 'station-return/profile.json', json.dumps(info))
        with self.assertRaisesRegex(ValueError, 'from the selected SV folder'):
            crossover.station_return_host(data, library, sv)
        write(record, json.dumps({**info, 'sv_source': sv.identity()}))
        self.assertEqual(crossover.station_return_host(data, library, sv), host)

    def test_combined_build_runs_in_order_and_stops_at_each_failure(self):
        host = self.prepare_both()
        config = write(self.temp / 'config.json', json.dumps(self.config))
        receipt = self.root / 'violet/active-build.json'

        with patch.object(crossover, 'HOST', host), \
                patch.object(crossover, 'owned_operation', return_value=nullcontext()) as lock, \
                patch.object(crossover, 'run', side_effect=lambda argv, *_: self.fake_sv_build(argv)) as run:
            self.assertEqual(crossover.main(['--config', str(config), 'build', 'all']), 0)
        lock.assert_called_once_with(self.root)
        commands = [call.args[0] for call in run.call_args_list]
        self.assertEqual(commands[0][:2], [host, '--build-game'])
        self.assertEqual(commands[0][-1].parent, self.root / 'za/game-code')
        self.assertEqual(commands[1][2], self.karpur / 'recomp/gen.py')
        self.assertEqual(commands[2][2], self.karpur / 'tools/build_game.py')
        published = receipt.read_bytes()
        for results in ((7,), (0, 8), (0, 0, 9)):
            with self.subTest(results=results), patch.object(crossover, 'HOST', host), \
                    patch.object(crossover, 'owned_operation', return_value=nullcontext()) as lock, \
                    patch.object(crossover, 'run', side_effect=results) as run:
                self.assertEqual(crossover.main(['--config', str(config), 'build', 'all']), results[-1])
            lock.assert_called_once_with(self.root)
            self.assertEqual(run.call_count, len(results))
            self.assertEqual(receipt.read_bytes(), published)

    def test_invalid_configuration_reports_the_actual_file(self):
        config = self.temp / 'custom settings.json'
        for payload in (None, '{', '[]', 'null', 'true', '"paths"'):
            with self.subTest(payload=payload):
                if payload is not None:
                    write(config, payload)
                with redirect_stderr(io.StringIO()) as errors, \
                        patch.object(crossover, 'launch_host') as launch:
                    self.assertEqual(crossover.main(['--config', str(config), 'open']), 1)
                launch.assert_not_called()
                self.assertTrue(errors.getvalue().startswith('Crossover: '))
                self.assertIn(str(config), errors.getvalue())
                self.assertNotIn('Traceback', errors.getvalue())

    def test_corrupt_violet_record_never_starts_a_game(self):
        sv = self.prepare_sv()
        active = self.root / 'violet/active-build.json'
        for payload in ('{', '[]', 'null', '{}', '{"build": 3}', '{"build": "invalid"}',
                        '{"build": "00000000-0000-0000-0000-000000000000"}'):
            with self.subTest(payload=payload), patch.object(crossover, 'run') as run:
                write(active, payload)
                with self.assertRaisesRegex(ValueError, 'Build Violet again'):
                    crossover.sv_action(self.config, self.root, 'play', sv)
                run.assert_not_called()

    @unittest.skipUnless(os.name == 'nt', 'Windows launcher operation lock')
    def test_operation_lock_refuses_overlap_and_releases_after_failure(self):
        with self.assertRaisesRegex(ValueError, 'fixture failure'):
            with crossover.owned_operation(self.root):
                with self.assertRaisesRegex(RuntimeError, 'Another crossover'):
                    with crossover.owned_operation(self.root):
                        self.fail('Overlapping operation was admitted')
                raise ValueError('fixture failure')
        with crossover.owned_operation(self.root):
            pass

    def test_unsafe_data_root_is_refused(self):
        self.config['data_root'] = str(self.karpur / 'crossover')
        with self.assertRaisesRegex(ValueError, 'separate'):
            crossover.state_root(self.config)


class ReleaseSwitchesTest(unittest.TestCase):
    """JO: production Play applies the receipt's sealed launch_env (W21 host/launch-env.json)."""

    def test_launch_env_is_applied_and_checked(self):
        self.assertEqual(crossover.release_switches(None), {})
        self.assertEqual(crossover.release_switches({'LARECOMP_CV_SIDECAR': '1'}), {'LARECOMP_CV_SIDECAR': '1'})
        for bad in ({'PATH': 'x'}, {'LARECOMP_X': 1}, ['LARECOMP_X']):
            with self.assertRaises(ValueError):
                crossover.release_switches(bad)


if __name__ == '__main__':
    unittest.main()
