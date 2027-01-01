import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import eval_hebrew_errors as he


class HebrewErrorsTest(unittest.TestCase):
    def test_classify_hebrew_error_buckets(self):
        # Exact match -> None
        self.assertIsNone(he.classify_hebrew_error("דבר", ("\u05bc\u05b8", "\u05b8", ""), ("\u05bc\u05b8", "\u05b8", "")))
        # Missing niqqud
        self.assertEqual(he.classify_hebrew_error("דבר", ("\u05bc\u05b8", "\u05b8", ""), ("", "", "")), "missing_niqqud")
        # Dagesh only (begadkefat)
        self.assertEqual(
            he.classify_hebrew_error("דבר", ("\u05bc\u05b8", "\u05b8", ""), ("\u05b8", "\u05b8", "")),
            "dagesh_only",
        )
        # Shin/sin dot only
        self.assertEqual(
            he.classify_hebrew_error("שם", ("\u05c1\u05b8", ""), ("\u05c2\u05b8", "")),
            "shin_sin_only",
        )
        # Kamatz vs patach only
        self.assertEqual(
            he.classify_hebrew_error("דבר", ("\u05b0", "\u05b7", ""), ("\u05b0", "\u05b8", "")),
            "kamatz_patach_only",
        )
        # Tzere vs segol only
        self.assertEqual(
            he.classify_hebrew_error("את", ("\u05b5", ""), ("\u05b6", "")),
            "tzere_segol_only",
        )
        # Proclitic prefix only (len >= 3, initial ב/כ/ל/מ/ה/ו/ש)
        self.assertEqual(
            he.classify_hebrew_error("בדבר", ("\u05bc\u05b7", "\u05bc\u05b8", "\u05b8", ""), ("\u05bc\u05b0", "\u05bc\u05b8", "\u05b8", "")),
            "prefix_only",
        )
        # Final suffix only
        self.assertEqual(
            he.classify_hebrew_error("דברו", ("\u05bc\u05b0", "\u05b8", "\u05b8", "\u05bc"), ("\u05bc\u05b0", "\u05b8", "\u05b8", "\u05b9")),
            "suffix_only",
        )
        # Stem / homograph difference
        self.assertEqual(
            he.classify_hebrew_error("דבר", ("\u05bc\u05b8", "\u05b8", ""), ("\u05bc\u05b4", "\u05bc\u05b5", "")),
            "stem_or_homograph",
        )

    def test_published_report_invariants(self):
        report_path = ROOT / "experiments/hebrew-errors/report.json"
        if not report_path.exists():
            self.skipTest("experiments/hebrew-errors/report.json not generated yet")
        report = json.loads(report_path.read_text(encoding="utf-8"))
        tot = report["total"]
        self.assertGreater(tot["marked"], 400_000)
        self.assertEqual(tot["invocab_words"] + tot["oov_words"], tot["marked"])
        self.assertEqual(tot["invocab_exact"] + tot["oov_exact"], tot["exact"])
        cat_sum = sum(v["count"] for v in report["categories"].values())
        self.assertEqual(cat_sum, tot["mismatches"])
        for k, v in report["categories"].items():
            self.assertEqual(v["invocab"] + v["oov"], v["count"], f"in/oov mismatch for {k}")
        self.assertEqual(
            report["flags"]["invocab_ss03"]["count"] + report["flags"]["oov_ss03"]["count"],
            tot["mismatches"],
        )


if __name__ == "__main__":
    unittest.main()
