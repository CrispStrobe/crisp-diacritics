"""Offline checks for edition pinning and the denominators of the Hebrew work report."""
import json
import sys
import unittest
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import eval_hebrew_works as works  # noqa: E402


class HebrewWorksTest(unittest.TestCase):
    def test_pins_edition_language_license_and_bytes(self):
        book = {"title": "test", "versionTitle": "A", "language": "he", "license": "PD"}
        raw = json.dumps(book).encode()
        item = {"title": "test", "edition": "A", "license": "PD", "sha256": works.digest(raw)}
        self.assertEqual(works.verify(raw, item), book)
        with self.assertRaises(ValueError):
            works.verify(raw + b" ", item)
        for override in ({"language": "en"}, {"versionTitle": "B"}, {"license": "unknown"}):
            changed = json.dumps({**book, **override}).encode()
            with self.assertRaises(ValueError):
                works.verify(changed, {**item, "sha256": works.digest(changed)})

    def test_numbering_and_markup_never_enter_scores(self):
        doc = {"text": {"head": ["<small>א</small>\n<b>אֶת</b><br>שְׁמַע", "plain"]}}
        self.assertEqual(list(works.segments(doc)), ["אֶת שְׁמַע"])
        self.assertEqual([len(x.split()) for x in works.segments({"text": ["אב " * 97]})], [96, 1])

    def test_coverage_is_separate_from_correctness(self):
        data = [("אב", ("ָ", ""), ("ָ", "")), ("כל", ("ֹ", ""), ("ֹּ", "")),
                ("בא", ("ָ", ""), ("ַ", "")), ("לב", ("", ""), ("", "")), ("א", ("ָ",), ("ָ",))]
        errors = Counter()
        pointed = works.summary(works.score(data, False, set(), errors))
        self.assertEqual(errors[("בָא", "בַא")], 1)
        self.assertEqual(sum(errors.values()), 2)
        self.assertEqual(pointed["words"], 4)
        self.assertEqual(pointed["marked"], 3)
        self.assertEqual(pointed["exact_pct"], 33.333)
        self.assertEqual(pointed["without_conflict_pct"], 66.667)
        self.assertEqual(pointed["reduced_exact_pct"], 66.667)
        self.assertNotIn("pointed_by_ss03_pct", pointed)
        bare = works.summary(works.score(data, True, set()))
        self.assertEqual(bare["pointed_by_ss03_pct"], 75)
        self.assertNotIn("exact_pct", bare)

    def test_shared_runs_exclude_all_participating_positions(self):
        tokens = "אב גד הו זח טי כל מנ סע".split()
        index = {" ".join(tokens[1:6]), " ".join(tokens[2:7])}
        self.assertEqual(works.overlaps(tokens, index), [False, *([True] * 6), False])

    def test_published_totals_are_micro_averages(self):
        report = json.loads((ROOT / "dist/benchmark_hebrew_works.json").read_text(encoding="utf-8"))
        self.assertEqual(report["works"].keys(), report["sources"].keys())
        groups = defaultdict(Counter)
        for slug, source in report["sources"].items():
            counts = {k: v for k, v in report["works"][slug].items() if not k.endswith("_pct")}
            groups[source["group"]].update(counts)
        self.assertEqual({name: works.summary(c) for name, c in groups.items()}, report["groups"])


if __name__ == "__main__":
    unittest.main()
