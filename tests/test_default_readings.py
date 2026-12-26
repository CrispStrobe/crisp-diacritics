"""Regression cases for the released desktop, web and paired benchmark data."""
import hashlib
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from check_candidates import check
from compare_defaults import compare


class DefaultReadingTests(unittest.TestCase):
    def test_default_shapes(self):
        for family in ('NiqqudNoto', 'PolytonicGentium', 'CrispArud'):
            with self.subTest(family=family):
                check(family)

    def test_paired_works(self):
        data = json.loads((ROOT / 'dist/benchmark_defaults.json').read_bytes())
        for lang, name, size in [('greek', 'PolytonicGentium', 10), ('hebrew', 'NiqqudNoto', 8)]:
            report = data[lang]
            self.assertEqual(len(report['works']), size)
            digest = hashlib.sha256((ROOT / 'dist' / (name + '.ttf')).read_bytes()).hexdigest()
            self.assertEqual(report['font_sha256'], digest)
            self.assertNotEqual(report['baseline_sha256'], digest)
            for source, row in report['works'].items():
                self.assertRegex(source, '^[0-9a-f]{64}$')
                self.assertRegex(row['url'], '/resolve/[0-9a-f]{40}/')
                c = row['counts']
                self.assertEqual(c['before'] + c['gains'], c['after'] + c['losses'])
                self.assertLessEqual(c['before'] + c['gains'], c['words'])
                self.assertLessEqual(c['losses'], c['before'])

    def test_changed_errors_are_neither_gains_nor_losses(self):
        result = compare([('a', 'b', 'c'), ('a', 'a', 'b'), ('a', 'b', 'a')])
        self.assertEqual(result, dict(words=3, before=1, after=1, gains=1, losses=1))
