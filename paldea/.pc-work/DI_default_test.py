"""Compare form-option-free encounter output with retained private fixture stages (Python 3.12, -B)."""
import json
import os
import sys
from contextlib import redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import AC_build_spawns as ac
import AO_build_spawns as ao
import W5D_build_spawns as dlc
from sv_source import fixture_or_selected


class Defaults(unittest.TestCase):
    def setUp(self):
        parent = ac.PRIVATE / 'chatgpt'
        temp = self.enterContext(TemporaryDirectory(dir=dlc.io_path(parent), prefix='di-'))
        self.scratch = parent / Path(temp).name
        self.enterContext(patch.dict(os.environ, {'BX_SV_FIXTURE': '1'}))
        self.enterContext(redirect_stdout(self.enterContext(open(os.devnull, 'w'))))

    def compare_tree(self, actual, expected):
        actual, expected = dlc.io_path(actual), dlc.io_path(expected)

        def files(root):
            return {p.relative_to(root) for p in root.rglob('*') if p.is_file()}

        self.assertTrue(expected.is_dir(), str(expected))
        rebuilt, retained = files(actual), files(expected)
        difference = sorted(rebuilt ^ retained)
        self.assertEqual(len(difference), 0, f'First differing path: {difference[:1]}')
        for name in sorted(retained):
            self.assertTrue((actual / name).read_bytes() == (expected / name).read_bytes(), str(name))

    def test_ac(self):
        # The archived plan preserves the terrain selection and input receipts from the original build.
        expected = ac.OUTPUT / 'ac-spawn-02'
        actual = self.scratch / expected.name
        ac.write_original_stage(actual, json.loads((expected / 'AC_spawn_plan.json').read_bytes()))
        self.compare_tree(actual, expected)

    def test_ao(self):
        expected = ao.OUTPUT / 'ao-spawn-05-violet'
        with patch.object(ao, 'OUTPUT', self.scratch):
            ao.stage('ao-spawn-05', 'violet', fixture_or_selected(), False)
        self.compare_tree(self.scratch / expected.name, expected)

    def test_w5d(self):
        expected = dlc.OUTPUT / 'w5d-spawn-02-violet'
        with patch.object(dlc, 'OUTPUT', self.scratch):
            dlc.stage('w5d-spawn-02', 'violet', fixture_or_selected(), list(dlc.REGIONS), 'stock')
        self.compare_tree(self.scratch / expected.name, expected)

    def test_cv(self):
        import CV_raids as cv

        for profile, name in [('stock', 'stock-violet-fc28b983bd-02'), ('compass', 'compass-violet-2c05b0d337-02')]:
            args = ['CV_raids.py', 'build', '--day', '2026-11-30', '--profile', profile,
                    '--badges', '8', '--story-clear', '--postgame', '--dlc', 'kitakami', 'terarium', '--swim', '--climb']
            with patch.object(cv, 'ROOT', self.scratch), patch.object(sys, 'argv', args):
                cv.main()
            self.compare_tree(self.scratch / name, cv.ROOT / name)


if __name__ == '__main__':
    unittest.main()
