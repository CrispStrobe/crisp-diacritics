import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import eval_greek_pitch_errors as pitch


class GreekPitchErrorsTest(unittest.TestCase):
    def test_error_classification_buckets(self):
        self.assertIsNone(pitch.classify_pitch_error(("\u0313\u0301", "", ""), ("\u0313\u0301", "", "")))
        self.assertEqual(
            pitch.classify_pitch_error(("", "\u0300"), ("", "\u0301")),
            "grave_acute_only",
        )
        self.assertEqual(
            pitch.classify_pitch_error(("\u0313\u0342", ""), ("\u0313\u0301", "")),
            "pitch_kind_only",
        )
        self.assertEqual(
            pitch.classify_pitch_error(("\u0313\u0301", "", "\u0301"), ("\u0313\u0301", "", "")),
            "enclitic_double_accent",
        )
        self.assertEqual(
            pitch.classify_pitch_error(("\u0301", ""), ("", "")),
            "missing_pitch",
        )
        self.assertEqual(
            pitch.classify_pitch_error(("", ""), ("\u0301", "")),
            "spurious_pitch",
        )
        self.assertEqual(
            pitch.classify_pitch_error(("\u0301", "", ""), ("", "", "\u0301")),
            "wrong_syllable",
        )
        self.assertEqual(
            pitch.classify_pitch_error(("\u0314", ""), ("\u0313\u0301", "")),
            "non_pitch_change",
        )

    def test_published_report_invariants(self):
        report_path = ROOT / "experiments/greek-pitch/report.json"
        md_path = ROOT / "experiments/greek-pitch/report.md"
        self.assertTrue(report_path.exists())
        self.assertTrue(md_path.exists())
        report = json.loads(report_path.read_text(encoding="utf-8"))
        self.assertEqual(report["method"], "scripts/eval_greek_pitch_errors.py")
        totals = report["totals"]
        self.assertEqual(totals["supplied_conflicts"], 0)
        self.assertEqual(sum(totals["categories"].values()), totals["pitch_errors"])
        self.assertEqual(totals["pitch_errors"], totals["words"] - totals["partial_exact"])
        for g in report["groups"]:
            self.assertEqual(g["supplied_conflicts"], 0)
            self.assertEqual(sum(g["categories"].values()), g["pitch_errors"])


if __name__ == "__main__":
    unittest.main()
