"""Static DV checks. Use BX_SV_FIXTURE=1 for the retained private SV image."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from contextlib import ExitStack
import unittest
from unittest.mock import patch

import DV_dex_forms as dv
import DV_dex_qa as qa


class RegionalForms(unittest.TestCase):
    def test_mapping_rejects_colliding_targets(self):
        with self.assertRaisesRegex(ValueError, 'Duplicate W12 target'):
            dv.slots({'2-1': {'target': [3, 1]}}, [{'sv': [4, 1], 'target': [3, 1], 'alias_form': 0}])

    def test_region_assignment(self):
        rows = [{'dev': 1011, 'slot': 832, 'kitakami': 200, 'blueberry': 15,
                 'numbered_forms': {'kitakami': [0, 1], 'blueberry': [2]}}]
        mapping = {(1011, 1): ((832, 1), None), (1011, 4): ((832, 4), 0)}
        personal = {(1011, f) for f in (0, 1, 2, 4)}
        self.assertEqual(dv.layout(mapping, personal, rows),
                         {(3, 200, 832): [0, 1, 4], (4, 15, 832): [2, 4]})

    def test_seal_gate(self):
        with patch.object(dv.w12, 'RECEIPT', Path(__file__).with_suffix('.absent')):
            with self.assertRaises(FileNotFoundError):
                dv.seal()

    def test_mount_on_synthetic_parent(self):
        out, _, _ = dv.source_inputs('compass')
        manifest = json.loads((out/'manifest.json').read_bytes())
        mapping = {(d, f): ((s,t), alias) for d,f,s,t,alias in manifest['forms']}
        present = {target: {'present': True} for target,_ in mapping.values()}
        personal = Path('synthetic-personal')
        def parent_mount(value, data, *, profile):
            self.assertEqual(('lumiose', 'compass'), (value, profile))
            self.assertEqual(dv.w12mount.SOURCE, dv.w12.DEST)
            mod = data/'mods'/dv.ct.MOD
            for lang in dv.dex.ZA_LANGS:
                (mod/'romfs/ik_message/dat'/lang/'common').mkdir(parents=True)
            return {'w17': {'personal_source': str(personal)}, 'habitat': {'revision': dv.ct.MOD}}
        with TemporaryDirectory(dir=dv.PRIVATE) as tmp, ExitStack() as mocks:
            root = Path(tmp)
            mocks.enter_context(patch.object(dv, 'seal', return_value=({}, {'manifest_sha256': 'fixture'}, mapping)))
            mocks.enter_context(patch.object(dv.ct, 'mount', side_effect=parent_mount))
            mocks.enter_context(patch.object(dv.dex, 'personal', return_value=present))
            state = dv.mount('lumiose', root)
            self.assertEqual(state['w17']['mod'], dv.MOD)
            self.assertEqual(state['habitat']['revision'], dv.ct.MOD)
            self.assertFalse((root/'mods'/dv.ct.MOD).exists())
            for rel, checksum in manifest['files'].items():
                if rel.startswith('romfs/'):
                    self.assertEqual(dv.w12.sha(root/'mods'/dv.MOD/rel), checksum)
            form_rows = (root/(dv.W17_mount.VIEWS_FILE+'.forms')).read_text().splitlines()
            self.assertTrue(all((int(line.split()[2]), int(line.split()[3])) in present for line in form_rows))

    def test_staged_profiles(self):
        # Independent readback of fixture and layering. All generated data stays on D:.
        for profile in ('stock', 'compass'):
            out, layer, parent = dv.source_inputs(profile)
            manifest = json.loads((out/'manifest.json').read_bytes())
            self.assertEqual(parent, {k: manifest[k] for k in parent})
            self.assertEqual(90, len(manifest['forms']))
            self.assertEqual(89, len(manifest['files']))
            for p, checksum in manifest['files'].items():
                self.assertEqual(dv.w12.sha(out/p), checksum)
            rows = {tuple(map(int, s.split())) for s in (out/'forms.txt').read_text().splitlines()}
            self.assertTrue(set(qa.TARGETS) <= rows)
            self.assertNotIn((3, 37, 37, 1), rows)
            self.assertIn((3, 200, 832, 7), rows)
            for lang, donor_lang in dv.dex.SV_LANG.items():
                for bank in dv.BANKS:
                    stem = f'ik_message/dat/{lang}/common/{bank}'
                    target = dv.Msg(*[(out/'romfs'/p).read_bytes() for p in dv.pair(stem)])
                    base = dv.Msg(*[(dv.dex.MOD_ROOT/p).read_bytes() for p in dv.pair(stem)])
                    source_name = dv.donor_name(bank)
                    src = []
                    for p in dv.pair(f'message/dat/{donor_lang}/common/{source_name}'):
                        override = layer.read(p) if layer else None
                        src.append(override if override is not None else (dv.dex.SV_FILES/p).read_bytes())
                    source = dv.Msg(*src)
                    prefix = dv.dex.FILES[bank][2]
                    sp = 'ZKN_COMMENT_B_' if source_name == 'zukan_comment_B' else prefix
                    for slot, f, dev, donor_form in ((128,1,128,1), (37,1,37,1), (934,1,934,1),
                                                     (832,4,1011,0), (832,7,1011,3)):
                        self.assertEqual(target.get(prefix+'%03d_%03d'%(slot,f)),
                                         source.get(sp+'%03d_%03d'%(dev,donor_form)))
                    self.assertEqual(target.get(prefix+'025_000'), base.get(prefix+'025_000'))


if __name__ == '__main__':
    unittest.main()
