"""Static synthetic fixtures and readback of the sealed Violet W17 -03 candidates."""

import json
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest.mock import patch

import CT_dex_distribution as ct
from W17_msg import Msg, write_dat, write_tbl


def record(dev, form, x, y, a=True, b=True):
    return dict(devNo=dev, formNo=form, versionA=a, versionB=b, gridParam=dict(x=x, y=y))


def cells(row):
    return {(x, y) for y, bits in enumerate(row['mask']) for x in range(ct.GRID_SIZE) if bits & (1 << x)}


class HabitatTests(unittest.TestCase):
    def test_world_frames(self):
        self.assertEqual(ct.cell_bounds('paldea', 19, 19), [4750, -750, 5000, -500])
        self.assertEqual(ct.cell_bounds('kitakami', 0, 0), [0, -2000, 100, -1900])
        self.assertEqual(ct.cell_bounds('blueberry', 19, 0), [1900, -2000, 2000, -1900])
        with self.assertRaises(ValueError):
            ct.cell_bounds('paldea', 20, 0)

    def test_profile_masks_and_exact_form_blacklist(self):
        rows = [{'distribution_data_list': [record(100, 0, 1, 1), record(100, 0, 1, 1),
                                            record(100, 0, 19, 19, b=False), record(100, 1, 1, 1),
                                            record(101, 0, 0, 0, a=False)]}]
        blacklist = [{'DevNo': 100, 'FormNo': 1}]
        markers = {'north': (150, -1850), 'south': (1950, -50)}
        scarlet, _ = ct.project('kitakami', rows, blacklist, 'A', markers)
        violet, catalog = ct.project('kitakami', rows, blacklist, 'B', markers)
        self.assertEqual({k: cells(v) for k, v in scarlet.items()}, {(100, 0): {(1, 1), (19, 19)}})
        self.assertEqual({k: cells(v) for k, v in violet.items()}, {(100, 0): {(1, 1)}, (101, 0): {(0, 0)}})
        self.assertEqual(catalog['1,1'], {'xz_bounds': [100, -1900, 200, -1800], 'near': 'north'})
        self.assertEqual(scarlet[100, 0]['places'], [('north', 1), ('south', 1)])
        self.assertEqual(ct.project('blueberry', [], [], 'B', markers), ({}, {}))
        paldea, edge = ct.project('paldea', rows, blacklist, 'B', markers)
        self.assertEqual(cells(paldea[100, 0]), {(1, 1)})
        self.assertEqual(paldea[100, 0]['places'], [])
        self.assertIsNone(edge['1,1']['near'])

    def test_native_alias_and_message_roundtrip(self):
        self.assertEqual([ct.alias(r, 1010) for r in ct.REGIONS], [3058, 5106, 7154])
        with self.assertRaises(ValueError):
            ct.alias('paldea', 2048)
        stock = ((0x10, 2, 0x1234, 1, 0), 8)
        dat = write_dat([stock])
        tbl = write_tbl(['msg_pokedex_01', 'msg_pokedex_max'])
        selected = {(ct.alias('paldea', 1), 0): {'target': 'ct_label', 'places': ['test', 'other']}}
        updated = Msg(*ct.add_lines(dat, tbl, 'English', selected, {'test': 'Test', 'other': 'Other'}))
        self.assertEqual(updated.lines[0], stock)
        self.assertEqual(updated.text('ct_label'), 'Near Test, Other')

    def test_sealed_violet_candidates(self):
        from W17_dex import MOD, OVERLAY, SV_LANG, SV_SOURCE, ZA_FILES
        from W17_flat import root
        from W17_habitat import TABLE, digest, table_key
        from W17_mount import verify
        from W17_w12_02 import checked_manifest

        base, plan = verify()
        _, w12_digest = checked_manifest()
        self.assertTrue(w12_digest)
        old_raw = (ZA_FILES / TABLE).read_bytes()
        old_rows = root(old_raw).vector_tables(0)
        layer = ct.compass(SV_SOURCE)
        for profile, selected_layer in [('stock', None), ('compass', layer)]:
            with self.subTest(profile=profile):
                src = ct.revision(SV_SOURCE, profile)
                manifest = json.loads((src / 'manifest.json').read_bytes())
                self.assertEqual(manifest['sv_identity'], SV_SOURCE.identity())
                self.assertEqual(manifest['compass'], selected_layer.identity() if selected_layer else None)
                self.assertEqual(manifest['base_sha256'], digest((OVERLAY / 'overlay-manifest.json').read_bytes()))
                table_bytes = (src / 'romfs' / TABLE).read_bytes()
                rows = root(table_bytes).vector_tables(0)
                original_start = rows[0].pos - old_rows[0].pos
                self.assertEqual(table_bytes[original_start:original_start + len(old_raw)], old_raw)
                decoded, names, owners = ct.source_data(selected_layer, SV_LANG)
                selected, projected = ct.stage_data(decoded, names, plan, 'B')
                raw_map = (src / 'map-distribution.json').read_bytes()
                self.assertEqual(digest(raw_map), manifest['map_sha256'])
                self.assertEqual(json.loads(raw_map), json.loads(json.dumps({'regions': projected, 'owners': owners})))
                self.assertEqual({table_key(row): row.string(6) for row in rows[len(old_rows):]},
                                 {key: row['target'] for key, row in selected.items()})
                self.assertEqual(len(manifest['files']), 23)
                for lang in SV_LANG:
                    stem = f'ik_message/dat/{lang}/common/pokedex'
                    paths = [stem + '.dat', stem + '.tbl']
                    old = [(OVERLAY / 'mods' / MOD / 'romfs' / p).read_bytes() for p in paths]
                    new = [(src / 'romfs' / p).read_bytes() for p in paths]
                    self.assertEqual([digest(b) for b in new], [manifest['files'][p] for p in paths])
                    self.assertEqual(tuple(new), ct.add_lines(*old, lang, selected, names[lang]))
                if profile == 'compass' and not SV_SOURCE.game:
                    self.check_w13_delta(decoded)
                self.assertEqual(base['comment_source'], manifest['edition'])

    def check_w13_delta(self, decoded):
        from W13_compass_consumers import grid

        data = json.loads((ct.PRIVATE / 'w13/compass-consumers-01/dex-distribution.json').read_bytes())
        for region, report in data['regions'].items():
            actual = grid(decoded[ct.POKEDEX + ct.DEX[region]])
            self.assertEqual(len(actual), report['compass_keys'])
            for row in report['rows']:
                self.assertEqual(list(map(list, actual.get(row['key'], []))), row['compass_grid'])

    def test_mount_sealed_inputs_into_synthetic_qa_directory(self):
        import W17_w12_02
        from W17_dex import MOD, OVERLAY, SV_SOURCE

        def mount_base(value, data):
            self.assertEqual(value, 'lumiose')
            shutil.copytree(OVERLAY / 'mods' / MOD, Path(data) / 'mods' / MOD)
            return {'w17': {'mod': MOD}}

        with tempfile.TemporaryDirectory(prefix='fixture-', dir=ct.ROOT) as data:
            with patch.object(W17_w12_02, 'mount', mount_base):
                state = ct.mount('lumiose', data)
            target = Path(data) / 'mods' / ct.MOD / 'romfs'
            src = ct.revision(SV_SOURCE, 'compass')
            manifest = json.loads((src / 'manifest.json').read_bytes())
            self.assertEqual(state['w17']['mod'], ct.MOD)
            for path in manifest['files']:
                self.assertEqual((target / path).read_bytes(), (src / 'romfs' / path).read_bytes())


if __name__ == '__main__':
    unittest.main()
