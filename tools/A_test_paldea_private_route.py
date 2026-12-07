"""Test the proposed launcher patch without modifying the checkout or launching a game."""
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import A_paldea_private_route as route
import crossover


class PrivateRouteTest(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve()
        self.data = self.root / "za"
        self.config = {"za_ucrt": str(self.root / "ucrt")}
        self.stock = self.put(self.root / "stock.exe")
        self.base = self.data / "paldea-play"
        self.host = self.put(self.base / "lasrecomp.exe")
        self.game = self.data / "extracted"
        for file in ("exefs/main", "exefs/sdk", "romfs.bin", "lasgame.dll.id"):
            self.put(self.game / file)
        self.library = self.put(self.game / "lasgame.dll")
        self.info = {
            "contract": route.CONTRACT,
            "host_sha256": crossover.file_hash(self.host),
            "library_sha256": crossover.file_hash(self.library),
            "assets": {name: crossover.file_hash(self.put(self.base / name)) for name in route.REQUIRED},
        }
        self.seal()

    @staticmethod
    def put(path, value="fixture"):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(value, encoding="utf-8")
        return path

    def seal(self):
        self.put(self.base / "profile.json", json.dumps(self.info))

    def launch(self, config):
        with patch.object(crossover, "HOST", self.stock), patch.object(crossover, "run", return_value=0) as run:
            self.assertEqual(crossover.za_action(config, self.root, "play"), 0)
        run.assert_called_once()
        return run.call_args.args

    def test_default_ignores_inherited_flags_and_private_data(self):
        with patch.dict(os.environ, {"LARECOMP_QA_TAXI_RIDE": "1", "LARECOMP_NO_USER_INPUT": "1"}):
            argv, _, env = self.launch(self.config)
        self.assertEqual(argv, [self.stock, "--play", self.game])
        self.assertEqual(env["LARECOMP_DATA_ROOT"], str(self.data))
        self.assertNotIn("LARECOMP_QA_TAXI_RIDE", env)
        self.assertNotIn("LARECOMP_NO_USER_INPUT", env)

    def test_enabled_routes_to_sealed_interactive_host(self):
        with patch.dict(os.environ, {"LARECOMP_INPUT": "900:A:10", "LARECOMP_HIDDEN": "1"}):
            argv, _, env = self.launch(self.config | {"za_paldea_private": True})
        self.assertEqual(argv, [self.host, "--play", self.game])
        self.assertEqual(env["LARECOMP_DATA_ROOT"], str(self.base / "data"))
        self.assertEqual(env["LARECOMP_GAME_LIB"], str(self.library))
        self.assertEqual(env["LARECOMP_NO_UPDATE_CHECK"], "1")
        self.assertTrue(route.FLAGS.items() <= env.items())
        self.assertTrue(all(env[flag] == str(self.base / name) for flag, name in route.ATLASES.items()))
        for key in ("LARECOMP_INPUT", "LARECOMP_HIDDEN", "LARECOMP_NO_USER_INPUT", "LARECOMP_QA_TAXI_CHOICE"):
            self.assertNotIn(key, env)

    def test_invalid_config_never_starts_game(self):
        for selection in ({"za_paldea_private": 1}, {"za_paldea_private": True, "za_station_return": True}):
            with self.subTest(selection=selection), self.assertRaises(ValueError):
                self.launch(self.config | selection)

    def test_qa_receipt_and_changed_artifact_never_start_game(self):
        self.info["contract"] = "clerk-unpause-05"
        self.seal()
        with self.assertRaisesRegex(ValueError, "interactive"):
            self.launch(self.config | {"za_paldea_private": True})
        self.info["contract"] = route.CONTRACT
        self.seal()
        self.put(self.base / route.REQUIRED[0], "changed")
        with self.assertRaisesRegex(ValueError, "changed"):
            self.launch(self.config | {"za_paldea_private": True})


def patched_source(source, diff):
    """Apply the single-file unified hunk in memory for a real seam check."""
    lines = source.splitlines(keepends=True)
    result, index = [], 0
    for line in diff.splitlines(keepends=True):
        if line.startswith("--- a/"):
            if index:
                break
            continue
        if line.startswith("@@ "):
            start = int(line.split()[1][1:].split(",")[0]) - 1
            result.extend(lines[index:start])
            index = start
        elif line.startswith((" ", "-")):
            if lines[index] != line[1:]:
                raise AssertionError("The launcher patch no longer matches the checkout.")
            if line.startswith(" "):
                result.append(lines[index])
            index += 1
        elif line.startswith("+") and not line.startswith("+++ "):
            result.append(line[1:])
    return "".join(result + lines[index:])


if __name__ == "__main__":
    source = Path(crossover.__file__).read_text(encoding="utf-8")
    diff = (crossover.REPO / "A_launcher.diff").read_text(encoding="utf-8")
    exec(compile(patched_source(source, diff), crossover.__file__, "exec"), crossover.__dict__)
    unittest.main()
