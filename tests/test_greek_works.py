"""Offline regression tests for the by-work evaluator and release report."""
import hashlib
import json
import sys
import tempfile
import unicodedata
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import eval_greek_works as works  # noqa: E402
import eval_greek_readers as readers  # noqa: E402


class WorkScoringTest(unittest.TestCase):
    def test_denominators_and_supplied_mark_conflicts(self):
        def read_back(text, words):
            return [d for _, d in works.G.extract_greek_words(text)]

        # Identity shaping makes missing pitch accents deterministic errors.
        scores = works.evaluate(["ἄνθρωπος ὁ λόγος τις ΑΒ", "α\u0323."], read_back)
        self.assertEqual(scores["words"], 4)
        self.assertEqual(scores["marked_words"], 3)
        self.assertEqual(scores["bare_exact"], 1)
        self.assertEqual(scores["partial_exact"], 2)
        self.assertEqual(scores["both_words"], 1)
        self.assertEqual(scores["both_exact"], 0)
        self.assertEqual(scores["supplied_words"], 2)
        self.assertEqual(scores["conflicts"], 0)
        self.assertEqual(scores["excluded_sentences"], 1)
        self.assertEqual(scores["excluded_tokens"], 1)

        def drop_marks(text, words):
            return [("",) * len(w) for w, _ in words]

        dropped = works.evaluate(["ἁ ὁ"], drop_marks)
        self.assertEqual(dropped["conflicts"], 2)
        self.assertIsNone(dropped["both_pct"])

    def test_source_extraction_preserves_context(self):
        xml = '<TEI xmlns="http://www.tei-c.org/ns/1.0"><text><body><p>ἀν-\n<lb/>θρώ<note>τις</note>που.</p></body></text></TEI>'
        self.assertEqual(works.split_sentences(works.kroll_body(xml)), ["ἀνθρώπου."])
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "reader.json"
            text = unicodedata.normalize("NFD", "ἄνθρωπος")
            path.write_text(json.dumps([{"text": text}, {"text": "τις. ἄλλος."}]), encoding="utf-8")
            self.assertEqual(works.read_sentences(path), ["ἄνθρωπος τις.", "ἄλλος."])
            verse = Path(d) / "book.txt"
            verse.write_text("1.1.1 ὁ\n1.1.1 λόγος\n1.1.2 καί\n", encoding="utf-8")
            self.assertEqual(works.read_sentences(verse), ["ὁ λόγος", "καί"])
            with self.assertRaisesRegex(ValueError, "Checksum"):
                works.checked_source(Path(d), "book", "book.txt", "wrong", False)

    def test_additional_readers_are_separate_and_use_matching_fonts(self):
        new = json.loads(readers.REPORT.read_bytes())
        prior = json.loads((ROOT / "dist/benchmark_greek_works.json").read_bytes())
        self.assertEqual(len(new["sources"]), 20)
        self.assertEqual(new["revision"], readers.REVISION)
        self.assertEqual(new["sources"].keys(), new["works"].keys())
        self.assertEqual(new["font_sha256"], prior["font_sha256"])
        self.assertEqual(new["baseline_sha256"], prior["baseline_sha256"])
        hashes = {x["sha256"] for x in new["sources"].values()}
        self.assertEqual(len(hashes), 20)
        self.assertFalse(hashes.intersection(x["sha256"] for x in prior["works"].values()))
        for row in new["works"].values():
            self.assertEqual(row["conflicts"], 0)
            for x in (row, row["baseline"]):
                self.assertEqual(x["both_pct"], round(100 * x["both_exact"] / row["both_words"], 3))

    def test_preservation_and_masked_controls(self):
        report = json.loads((ROOT / "dist/benchmark_greek_intact.json").read_bytes())
        self.assertEqual(report["font_sha256"], json.loads(readers.REPORT.read_bytes())["font_sha256"])
        self.assertEqual(report["fresh_sources"].keys(), report["fresh"].keys())
        self.assertEqual(len({r["sha256"] for group in (report["fresh_sources"], report["evaluation_sources"],
                              json.loads(readers.REPORT.read_bytes())["sources"]) for r in group.values()}), 40)
        for key in ("works", "evaluation", "fresh"):
            for row in report[key].values():
                self.assertEqual(row["marked_changes"] + row["lost_marks"] + row["regressed"], 0)
                self.assertEqual(row["guarded_changes"] + row["improved"], row["previous_changes"])
        rows = list(report["fresh"].values())
        self.assertEqual(sum(r["words"] for r in rows), 241871)
        self.assertEqual(sum(r["guarded_changes"] for r in rows), 31)
        for key, n in (("article", 3249), ("capital", 60)):
            self.assertEqual(sum(r.get(key, 0) for r in rows), n)
            for row in rows:
                self.assertGreaterEqual(row.get(key + "_after", 0), row.get(key + "_before", 0))

    def test_release_report_sources_and_denominators(self):
        report = json.loads((ROOT / "dist/benchmark_greek_works.json").read_text(encoding="utf-8"))
        self.assertEqual(report["font_sha256"], hashlib.sha256((ROOT / "dist/PolytonicGentium.ttf").read_bytes()).hexdigest())
        rows = report["works"]
        self.assertEqual(set(rows), {s[0] for s in works.sources()})
        for key, _, _, exposure, url, digest in works.sources():
            row = rows[key]
            self.assertEqual((row["url"], row["sha256"], row["exposure"]), (url, digest, exposure))
            self.assertLessEqual(row["both_words"], row["supplied_words"])
            self.assertLessEqual(row["conflicts"], row["supplied_words"])
            self.assertLessEqual(row["supplied_words"], row["marked_words"])
            self.assertLessEqual(row["marked_words"], row["words"])
            for mode in ("bare", "partial", "both"):
                n = row["both_words" if mode == "both" else "words"]
                self.assertEqual(row[mode + "_pct"], round(row[mode + "_exact"] * 100 / n, 3))


if __name__ == "__main__":
    unittest.main()
