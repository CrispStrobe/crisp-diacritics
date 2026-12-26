"""Offline checks for the five Greek Vetera Novis witnesses."""
import json
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import eval_greek_tei as tei  # noqa: E402


class TeiTest(unittest.TestCase):
    def test_only_edition_paragraphs_and_inline_text(self):
        raw = """<TEI xmlns="http://www.tei-c.org/ns/1.0"><text><body>
        <head>κεφαλή</head>
        <div type="translation" xml:lang="grc"><p>ὁ</p></div>
        <div type="edition" xml:lang="la"><p>ἦν</p></div>
        <div type="edition" xml:lang="grc">
        <p>ἐν <hi>ἀρ<lb break="no"/>χῇ</hi><note>τυφλός</note> ἦν<lb/>ὁ λόγος.</p>
        <p>τὸ <ref>ἕν</ref>.</p>
        </div></body></text></TEI>"""
        self.assertEqual(list(tei.sentences(raw)), ["ἐν ἀρχῇ ἦν ὁ λόγος.", "τὸ ἕν."])

    def test_hash_checked_on_cached_files(self):
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / 'sample.xml'
            f.write_bytes(b'changed')
            with self.assertRaises(ValueError):
                tei.source_bytes(f, "", "wrong", False)

    def test_published_comparison(self):
        report = json.loads((ROOT / "dist/benchmark_greek_tei.json").read_bytes())
        self.assertEqual(len(report["works"]), len(tei.WORKS))
        for row, (_, slug, digest) in zip(report["works"], tei.WORKS, strict=True):
            self.assertEqual((row["work"], row["sha256"]), (slug, digest))
            self.assertLessEqual(row["grave_acute_only"], row["words"] - row["bare_exact"])
            self.assertEqual(row["both_words"], row["baseline"]["both_words"])
            self.assertEqual(row["conflicts"], 0)
