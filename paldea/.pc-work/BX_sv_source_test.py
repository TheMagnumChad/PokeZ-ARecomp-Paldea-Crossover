"""Exercise BX against the launcher's existing synthetic input fixtures."""

import json
import os
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

from sv_source import FIXTURE_ROMFS, LAUNCHER, VERSION_KEY, selected

sys.path.insert(0, str(LAUNCHER / 'tools'))
import test_crossover as fixtures


class SourceTest(unittest.TestCase):
    def test_both_editions_and_layouts(self):
        pair = fixtures.CrossoverTest()
        pair.setUp()
        self.addCleanup(pair.doCleanups)
        self.enterContext(patch.dict(os.environ))
        os.environ.pop('BX_SV_FIXTURE', None)
        pair.prepare_both()
        violet_config = fixtures.write(pair.temp / 'violet.json', json.dumps(pair.config))
        violet = selected(violet_config, LAUNCHER, expected='violet')
        self.assertEqual(violet.romfs, pair.sv / 'romfs/romfs.bin')
        self.assertEqual(violet.identity()['title_id'], fixtures.SV_TITLES['violet'][0])

        pair.sv = pair.temp / 'Owned Scarlet'
        pair.config['sv_game_folder'] = str(pair.sv)
        pair.prepare_sv('scarlet', nested=True)
        scarlet_config = fixtures.write(pair.temp / 'scarlet.json', json.dumps(pair.config))
        scarlet = selected(scarlet_config, LAUNCHER, expected='scarlet')
        self.assertEqual(scarlet.romfs, pair.sv / 'extracted/v400/romfs/romfs.bin')
        self.assertEqual(scarlet.identity()['title_id'], fixtures.SV_TITLES['scarlet'][0])
        from W9T6_assets import sequence_index
        for source in (scarlet, violet):
            self.assertEqual(sequence_index(source).name, f"W9-{source.edition}-tera-files-01.json")
        self.assertNotEqual(sequence_index(scarlet).parent, sequence_index(violet).parent)
        from world_source_args import world_args
        for edition, config in [('scarlet', scarlet_config), ('violet', violet_config)]:
            with patch.dict(os.environ, AY_CONFIG=str(config), BX_SV_FIXTURE='0'):
                for switches in ([], ['--compass']):
                    self.assertEqual(world_args(['--check', '--edition', edition, *switches]), ['--check'])
        self.assertEqual((VERSION_KEY[scarlet.edition], VERSION_KEY[violet.edition]), ('A', 'B'))
        self.assertNotEqual(scarlet.cache(pair.root, 'violet'), violet.cache(pair.root, 'violet'))
        with self.assertRaisesRegex(ValueError, 'Expected violet'):
            selected(scarlet_config, LAUNCHER, expected='violet')
        with self.assertRaisesRegex(ValueError, 'separately'):
            selected(scarlet_config, LAUNCHER, fixture=True)

    def test_fixture_has_no_owned_source_identity(self):
        with patch.dict(os.environ):
            os.environ.pop('AY_CONFIG', None)
            fixture = selected(fixture=True)
        self.assertEqual(fixture.romfs, FIXTURE_ROMFS)
        self.assertIsNone(fixture.identity())
        self.assertEqual(fixture.workspace(Path('test-stage')), Path('test-stage'))


if __name__ == '__main__':
    unittest.main()
