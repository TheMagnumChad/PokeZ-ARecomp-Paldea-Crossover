"""Read-only fixture against the player's masters and the two original sealed Poco area rows."""

import json
import unittest
from hashlib import sha256

import BC3_assets as bc3
import BC4_assets as bc4
from W9_archive import Game
import W4_area_mount


class PocoProfile(unittest.TestCase):
    def test_projection(self):
        violet = bc3.get_sources([bc3.MASTER])[bc3.MASTER][1]
        with Game('za') as game:
            stock = game.read(bc3.ZA_MASTER)
        original = bc3.project(violet, stock)
        self.assertEqual(sha256(original).hexdigest(), '1331e26316e5c1158120e3e0dbc2eae4341242e0f425c72263c9fd53454293b2')
        prior, donor = bc3.summary(original), bc3.summary(violet)
        result = bc3.summary(bc4.project(violet, stock))
        additions = {'dir_0.Intensity'} | {'Global.' + name for name in (
            'Gamma ContrastMid ContrastVol CbOffset CrOffset PfxTonemapMode PfxToeStrength PfxToeLength '
            'PfxShoulderStrength PfxShoulderLength PfxShoulderAngle PfxTonemapGamma PfxBloomIntensity').split()}
        self.assertEqual(set(result) - set(prior), additions)
        self.assertEqual(result, prior | {key: donor[key] for key in additions})
        self.assertEqual(result['Global.PfxTonemapMode']['base'], (2.0,))
        self.assertAlmostEqual(result['Global.PfxBloomIntensity']['base'][0], 0.06)
        self.assertIn((8.0, 6.5), result['dir_0.Intensity']['keys'][0])
        self.assertEqual(result['ProbeMain.DiffuseProbeIntensity']['base'], (0.5,))

    def test_private_selectors(self):
        for area in ('p1_vgb1', 'p1_vga1'):
            with self.subTest(area=area):
                root = W4_area_mount.STAGING / area / 'overlay'
                manifest = json.loads((root / 'overlay-manifest.json').read_bytes())
                reg = (root / manifest['registry_file']).read_bytes()
                patched = bc4.registry_with_light(reg, area)
                reader = bc3._Reader(memoryview(patched), bc3._Budget())
                rows = [reader.table(at).child(0, required=True) for at in reader.root.vector(0, 256)]
                target, = (row for row in rows if bc3.text_at(row, 0) == area)
                self.assertEqual((bc3.text_at(target, 17), bc3.text_at(target, 20)),
                                 ('env_bc_wrld4', 'weather_table_main'))
                with self.assertRaises(ValueError):
                    bc4.registry_with_light(patched, area)


if __name__ == '__main__':
    unittest.main()
