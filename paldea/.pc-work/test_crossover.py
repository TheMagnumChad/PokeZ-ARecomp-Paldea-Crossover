"""Exercise the launcher routes without installing or running either game."""
from contextlib import nullcontext, redirect_stderr
import io
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import crossover


def write(path, payload='fixture'):
    path.parent.mkdir(parents=True, exist_ok=True)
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
        self.integration = write(self.temp / 'integration.lua')
        self.config = {'data_root': str(self.root), 'za_ucrt': str(self.karpur_bin),
                       'za_python_packages': str(self.temp / 'Python packages'),
                       'karpur_root': str(self.karpur), 'karpur_ucrt': str(self.karpur_bin),
                       'violet_integration_lua': str(self.integration)}

    def prepare_violet(self):
        for name in ('python/python.exe', 'game/extracted/update/exefs/main',
                     'game/extracted/update/exefs/main.npdm', 'game/romfs/romfs.bin',
                     'game/romfs/index.json', 'runtime/cpu.h', 'tools/build_game.py',
                     'recomp/gen.py', 'build/xlate/totk_xlate.exe'):
            write(self.karpur / name)
        for name in ('bin/clang.exe', 'bin/ninja.exe', 'include/vma/vk_mem_alloc.h'):
            write(self.karpur_bin / name)

    def prepare_both(self):
        self.prepare_violet()
        host = write(self.temp / 'lasrecomp.exe')
        write(host.with_name('lasrecomp.dll.a'))
        for name in ('exefs/main', 'exefs/sdk', 'romfs.bin'):
            write(self.root / 'za/extracted' / name)
        return host

    def test_za_build_then_play_use_native_host(self):
        host = write(self.temp / 'lasrecomp.exe')
        write(host.with_name('lasrecomp.dll.a'))
        write(self.karpur_bin / 'bin/clang.exe')
        game = self.root / 'za/extracted'
        with patch.object(crossover, 'HOST', host), patch.object(crossover, 'run', return_value=0) as run:
            with self.assertRaises(FileNotFoundError):
                crossover.za_action(self.config, self.root, 'build')
            run.assert_not_called()
            for name in ('exefs/main', 'exefs/sdk', 'romfs.bin'):
                write(game / name)
            self.assertEqual(crossover.za_action(self.config, self.root, 'build'), 0)
            args, _, env = run.call_args.args
            self.assertEqual(args, [host, '--build-game', game])
            self.assertEqual(env['LARECOMP_NO_UPDATE_CHECK'], '1')
            self.assertEqual(env['LARECOMP_DATA_ROOT'], str(game.parent))
            with self.assertRaises(FileNotFoundError):
                crossover.za_action(self.config, self.root, 'play')
            for name in ('lasgame.dll', 'lasgame.dll.id'):
                write(game / name)
            self.assertEqual(crossover.za_action(self.config, self.root, 'play'), 0)
            self.assertEqual(run.call_args.args[0], [host, '--play', game])

    def test_violet_rebuild_and_failed_build_preserve_playable_receipt(self):
        self.prepare_violet()
        calls = []

        def successful_run(argv, cwd, env):
            calls.append((argv, cwd, env))
            if argv[1] == self.karpur / 'tools/build_game.py':
                write(argv[argv.index('--out') + 1] / 'karpur.exe')
            return 0

        receipt = self.root / 'violet/active-build.json'
        with patch.object(crossover, 'run', side_effect=successful_run):
            self.assertEqual(crossover.violet_action(self.config, self.root, 'build'), 0)
            first = receipt.read_bytes()
            self.assertEqual(calls[0][0][1], self.karpur / 'recomp/gen.py')
            self.assertIn('--full-build', calls[1][0])
            self.assertNotIn('--modules', calls[0][0] + calls[1][0])
            self.assertEqual(crossover.violet_action(self.config, self.root, 'play'), 0)
            build = json.loads(first)['build']
            self.assertEqual(calls[2][0][0], self.root / 'violet' / build / 'build/karpur.exe')
            self.assertEqual(calls[2][2]['TOTK_LUA_MOD_FILE'], str(self.integration))
            write(self.integration, 'different integration')
            with self.assertRaisesRegex(ValueError, 'Build Violet again'):
                crossover.violet_action(self.config, self.root, 'play')
            self.assertEqual(len(calls), 3)
        with patch.object(crossover, 'run', side_effect=(0, 9)):
            self.assertEqual(crossover.violet_action(self.config, self.root, 'build'), 9)
        self.assertEqual(receipt.read_bytes(), first)

    def test_station_return_uses_only_verified_local_profile(self):
        temporary = tempfile.TemporaryDirectory(dir=Path(__file__).resolve().parent)
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve() / 'data'
        stock = self.prepare_both()
        data = self.root / 'za'
        game = data / 'extracted'
        library = write(game / 'lasgame.dll')
        write(game / 'lasgame.dll.id')
        host = write(data / 'station-return/lasrecomp.exe')
        assets = {name: crossover.file_hash(write(data / name)) for name in crossover.STATION_FILES}
        write(data / 'station-return/profile.json', json.dumps({
            'kind': 'station-return', 'host_sha256': crossover.file_hash(host),
            'library_sha256': crossover.file_hash(library), 'assets': assets,
        }))
        with patch.object(crossover, 'HOST', stock), patch.object(crossover, 'run', return_value=0) as run:
            self.assertEqual(crossover.za_action(self.config, self.root, 'play'), 0)
            self.assertEqual(run.call_args.args[0], [stock, '--play', game])
            self.assertNotIn('LARECOMP_STATION_RETURN', run.call_args.args[2])
            self.config['za_station_return'] = True
            self.assertEqual(crossover.za_action(self.config, self.root, 'play'), 0)
            self.assertEqual(run.call_args.args[0], [host, '--play', game])
            self.assertEqual(run.call_args.args[2]['LARECOMP_STATION_RETURN'], '1')
            write(data / crossover.STATION_FILES[-1], 'changed independent area registry')
            with self.assertRaisesRegex(ValueError, 'route files changed'):
                crossover.za_action(self.config, self.root, 'play')
            self.assertEqual(run.call_count, 2)

    def test_combined_build_checks_both_setups_before_compiling(self):
        host = self.prepare_both()
        (self.karpur / 'game/extracted/update/exefs/main').unlink()
        config = write(self.temp / 'config.json', json.dumps(self.config))
        with patch.object(crossover, 'HOST', host), patch.object(crossover, 'run') as run, \
                patch.object(crossover, 'owned_operation', return_value=nullcontext()) as lock, \
                redirect_stderr(io.StringIO()) as errors:
            self.assertEqual(crossover.main(['--config', str(config), 'build', 'all']), 1)
        lock.assert_called_once_with(self.root)
        run.assert_not_called()
        self.assertIn('Missing local file', errors.getvalue())
        self.assertFalse((self.root / 'violet').exists())

    def test_combined_build_runs_in_order_and_stops_at_each_failure(self):
        host = self.prepare_both()
        config = write(self.temp / 'config.json', json.dumps(self.config))
        receipt = self.root / 'violet/active-build.json'

        def successful_run(argv, cwd, env):
            if argv[1] == self.karpur / 'tools/build_game.py':
                write(argv[argv.index('--out') + 1] / 'karpur.exe')
            return 0

        with patch.object(crossover, 'HOST', host), \
                patch.object(crossover, 'owned_operation', return_value=nullcontext()) as lock, \
                patch.object(crossover, 'run', side_effect=successful_run) as run:
            self.assertEqual(crossover.main(['--config', str(config), 'build', 'all']), 0)
        lock.assert_called_once_with(self.root)
        commands = [call.args[0] for call in run.call_args_list]
        self.assertEqual(commands[0], [host, '--build-game', self.root / 'za/extracted'])
        self.assertEqual(commands[1][1], self.karpur / 'recomp/gen.py')
        self.assertEqual(commands[2][1], self.karpur / 'tools/build_game.py')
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
        self.prepare_violet()
        active = self.root / 'violet/active-build.json'
        for payload in ('{', '[]', 'null', '{}', '{"build": 3}', '{"build": "invalid"}',
                        '{"build": "00000000-0000-0000-0000-000000000000"}'):
            with self.subTest(payload=payload), patch.object(crossover, 'run') as run:
                write(active, payload)
                with self.assertRaisesRegex(ValueError, 'Build Violet again'):
                    crossover.violet_action(self.config, self.root, 'play')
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


if __name__ == '__main__':
    unittest.main()
