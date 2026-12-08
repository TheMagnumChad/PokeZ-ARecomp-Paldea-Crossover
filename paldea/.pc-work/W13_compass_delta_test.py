"""W13 fixture self-tests: delta engine, revalidation coverage and the sv_source Compass edition policy.
Synthetic rows only; no game data, archive, compiler or lock."""

import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import W13_compass_delta as D
import sv_source


def trainer(tid, level, mon='A'):
    return {'trid': tid, 'level': level, 'poke1': {'devId': mon, 'level': level}}


FILL = [trainer(f'route_{n:02}', 10) for n in range(20)]          # same level everywhere: level is no key
BASE = {'values': [trainer('t1', 5), trainer('t2', 7), trainer('dup', 3), trainer('dup', 4), trainer('gone', 9), *FILL]}
TARGET = {'values': [trainer('t2', 30, 'B'), trainer('t1', 5), trainer('dup', 3), trainer('dup', 40),
                     trainer('new', 50, 'C'), *FILL]}


class Engine(unittest.TestCase):
    def test_keyed_round_trip_with_duplicates_order_add_remove(self):
        op = D.diff(BASE, TARGET)
        inner = op['dict']['values']
        self.assertEqual(inner['keyed'], 'trid')
        self.assertIn([['gone', 0]][0], inner['remove'])
        self.assertIn('order', inner)
        self.assertEqual(D.Applier().apply(BASE, op), TARGET)
        s = D.summarize(op)
        self.assertEqual((s['changed_rows'], s['added_rows'], s['removed_rows']), (2, 1, 1))

    def test_delta_holds_no_base_values(self):
        op = D.diff(BASE, TARGET)
        text = json.dumps(op)
        self.assertNotIn('"gone", 0], {"add"', text)
        self.assertNotIn('"level": 7', text)          # t2's base level appears only as a hash

    def test_unkeyed_sequence(self):
        base = [[1, 2], [3, 4], [5, 6], [7, 8]]
        target = [[1, 2], [9, 9], [5, 6], [7, 8], [0, 0]]
        op = D.diff(base, target)
        self.assertIn('seq', op)
        self.assertEqual(D.Applier().apply(base, op), target)

    def test_strict_mismatch_raises_and_revalidate_counts(self):
        op = D.diff(BASE, TARGET)
        other = {'values': [trainer('t1', 6), trainer('t2', 7), trainer('dup', 3), trainer('dup', 4), *FILL]}
        with self.assertRaises(D.Mismatch):
            D.Applier(strict=True).apply(other, op)
        ap = D.Applier(strict=False)
        out = ap.apply(other, op)
        self.assertGreater(ap.applied, 0)
        self.assertGreater(ap.skipped, 0)
        self.assertEqual(ap.reasons['remove_missing_key'], 1)
        self.assertEqual(next(r for r in out['values'] if r['trid'] == 't2')['level'], 30)
        self.assertEqual(next(r for r in out['values'] if r['trid'] == 't1')['level'], 6)   # differing base kept

    def test_identical_is_none_and_type_strict(self):
        self.assertIsNone(D.diff({'a': 1}, {'a': 1}))
        self.assertEqual(D.diff({'a': 1}, {'a': True})['dict']['a']['set'], True)

    def test_classify(self):
        self.assertTrue(D.classify('exefs/subsdk9').startswith('ExeFS'))
        self.assertTrue(D.classify('message/dat/English/common/x.dat').startswith('text'))
        self.assertTrue(D.classify('world/data/x/y.bfbs').startswith('reflection'))


class Layer(unittest.TestCase):
    def _stage(self, root, edition, partial):
        (root / 'romfs/world').mkdir(parents=True)
        (root / 'romfs/world/t.bin').write_bytes(b'rows')
        manifest = {'delta_revision': 'compass-delta-01', 'delta_sha256': 'd' * 64, 'edition': edition,
                    'sv_identity': None, 'partial': partial,
                    'coverage': {'ops_applied': 3, 'ops_total': 10},
                    'files': {'world/t.bin': {'bytes': 4, 'sha256': D.sha256(b'rows').hexdigest()}}}
        (root / 'manifest.json').write_text(json.dumps(manifest))

    def run_layer(self, edition, **kw):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            self._stage(tmp / 'applied' / f'{edition}-x', edition, edition != 'violet')
            (tmp / 'delta').mkdir()
            (tmp / 'delta/manifest.json').write_text(json.dumps({'delta_sha256': 'd' * 64}))
            source = sv_source.Source(edition, tmp / 'romfs.bin')
            with patch.object(D, 'APPLIED_BASE', tmp / 'applied'), patch.object(D, 'DELTA_DIR', tmp / 'delta'), \
                    patch.object(sv_source.Source, 'cache', lambda self, base, name: base / f'{self.edition}-x'):
                layer = sv_source.compass(source, **kw)
                return layer.read('world/t.bin'), layer.read('world/other.bin'), layer.partial

    def test_violet_layer_reads(self):
        self.assertEqual(self.run_layer('violet'), (b'rows', None, False))

    def test_scarlet_disabled_with_message_unless_partial(self):
        with self.assertRaisesRegex(sv_source.CompassUnavailable, 'Violet mod.*3 of 10'):
            self.run_layer('scarlet')
        self.assertEqual(self.run_layer('scarlet', allow_partial=True)[2], True)

    def test_missing_stage(self):
        with self.assertRaisesRegex(sv_source.CompassUnavailable, 'No Compass stage'):
            with patch.object(D, 'APPLIED_BASE', Path(tempfile.gettempdir()) / 'w13-none'):
                sv_source.compass(sv_source.Source('violet', Path('x')))


if __name__ == '__main__':
    unittest.main()
