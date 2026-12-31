import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import eval_greek_guards as guards


class GreekGuardsTest(unittest.TestCase):
    def test_boundary_classification_and_site_scanning(self):
        self.assertEqual(guards.classify_ar_boundary("Ἆρ’ οὐκ ἔστιν;", 0), "start")
        self.assertEqual(guards.classify_ar_boundary("«Ἆρ’ οὐκ ἔστιν;»", 1), "start")
        self.assertEqual(guards.classify_ar_boundary("ναί· ἆρ’ οὖν;", 5), "strong_stop")
        self.assertEqual(guards.classify_ar_boundary("λέγε, ἆρ’ οὖν;", 6), "comma")
        self.assertEqual(guards.classify_ar_boundary("οὐκ ἄρ’ ἔστιν.", 4), "word")

        ar_sites, an_sites = guards.scan_sentence_occurrences(
            "Ἆρ’ οὐκ εἴη ἂν ἡ ψυχὴ ἀθάνατος; καὶ ὃ ἂν ᾖ ἀγαθόν."
        )
        self.assertEqual(len(ar_sites), 1)
        self.assertEqual(ar_sites[0]["form"], "ἆρ")
        self.assertEqual(ar_sites[0]["boundary"], "start")
        self.assertEqual(ar_sites[0]["next_word"], "ουκ")

        self.assertEqual(len(an_sites), 2)
        self.assertEqual(an_sites[0]["trigger"], "αν")
        self.assertEqual(an_sites[0]["eta_form"], "ἡ")
        self.assertEqual(an_sites[0]["prev_word"], "ειη")
        self.assertEqual(an_sites[0]["after_word"], "ψυχη")
        self.assertEqual(an_sites[1]["eta_form"], "ᾖ")
        self.assertEqual(an_sites[1]["prev_word"], "ο")

    def test_published_report_structure_and_invariants(self):
        report_path = ROOT / "experiments/greek-guards/report.json"
        md_path = ROOT / "experiments/greek-guards/report.md"
        self.assertTrue(report_path.exists())
        self.assertTrue(md_path.exists())

        report = json.loads(report_path.read_text(encoding="utf-8"))
        self.assertEqual(report["method"], "scripts/eval_greek_guards.py")
        names = [g["name"] for g in report["groups"]]
        self.assertIn("defaults_dev", names)
        self.assertIn("greek_readers", names)
        self.assertIn("greek_works", names)

        for group in report["groups"]:
            ar = group["ar_elided"]
            total_from_boundaries = sum(
                sum(counts.values()) for counts in ar["by_boundary"].values()
            )
            self.assertEqual(total_from_boundaries, sum(ar["totals"].values()))
            for policy in ar["simulated_policies"].values():
                self.assertEqual(
                    policy["net"],
                    policy["gains_on_ar_acute"] - policy["losses_on_ar_circ"],
                )

        # Unseen Greek works must remain net-negative for restricting ἆρ’ to clause-initial.
        readers = next(g for g in report["groups"] if g["name"] == "greek_readers")
        self.assertLess(
            readers["ar_elided"]["simulated_policies"]["start_strong_stop_and_comma"]["net"],
            0,
        )


if __name__ == "__main__":
    unittest.main()
