"""Offline checks for the training split and the optional Mishnah rule layer."""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import derive_mishnah as model  # noqa: E402
from build_hebrew_font import TETRAGRAMMATON, mishnah_rules  # noqa: E402
from pby import words  # noqa: E402


def sample(text):
    return text, [(word, marks, ("",) * len(word)) for word, marks in words(text)]


class MishnahRulesTest(unittest.TestCase):
    def test_partition_covers_only_the_pinned_kaufmann_edition(self):
        manifest = json.loads((ROOT / model.works.REPORT).read_text(encoding="utf-8"))
        sources = {slug for slug, item in manifest["sources"].items()
                   if item["group"] == "mishnah" and "Kaufmann" in item["edition"] and item["license"] == "PD"}
        train, test = set(model.DEVELOPMENT), set(model.HELD_OUT)
        self.assertEqual((len(train), len(test)), (43, 18))
        self.assertFalse(train & test)
        self.assertEqual(sources, {"mishnah-" + name for name in train | test})

    def test_repeated_passage_and_weak_plurality_are_insufficient(self):
        same = sample("רְבִּי מאיר")
        self.assertFalse(list(model.derive([same, same])))
        self.assertFalse(list(model.derive(map(sample, ["עֵד זה", "עַד שם", "עֵד אחר", "עַד כאן"]))))

    def test_context_can_override_a_majority_but_never_cross_punctuation(self):
        frequent = ["מקום עַד", "שם עַד", "כאן עַד", "היה עַד"]
        special = ["א עֵד אומר", "ב עֵד אומר"]
        lookup = list(model.derive(map(sample, frequent + special)))
        self.assertEqual(lookup, [("", "עד", "אומר", ("ֵ", "")), ("", "עד", "", ("ַ", ""))])
        separated = [text.replace(" אומר", ", אומר") for text in special]
        self.assertEqual(list(model.derive(map(sample, frequent + separated))), lookup[1:])

    def test_compiled_inputs_are_unique_and_specific_readings_first(self):
        seen = set()
        for key, marks in mishnah_rules():
            left, word, right = key
            self.assertNotIn(key, seen)
            self.assertNotIn(((), word, ()), seen)
            self.assertLessEqual(len(left) + len(right), 1)
            self.assertGreaterEqual(len(word), 2)
            self.assertNotIn(word, TETRAGRAMMATON)
            self.assertTrue(any(marks))
            self.assertEqual(len(word), len(marks))
            seen.add(key)
        self.assertTrue(seen)

    def test_comparison_has_matching_edition_and_denominators(self):
        default = json.loads((ROOT / model.works.REPORT).read_bytes())
        selected = json.loads((ROOT / "dist/benchmark_mishnah.json").read_bytes())
        self.assertEqual(selected["features"], ["ss06"])
        self.assertEqual(selected["font_sha256"], default["font_sha256"])
        self.assertEqual(selected["font_sha256"], model.works.digest((ROOT / "dist/NiqqudNoto.ttf").read_bytes()))
        self.assertEqual(set(selected["works"]), {"mishnah-" + s for s in model.HELD_OUT})
        for slug, row in selected["works"].items():
            self.assertEqual(default["sources"][slug], selected["sources"][slug])
            for key in ("marked", "words", "screened_words"):
                self.assertEqual(row[key], default["works"][slug][key])
        for key in ("exact", "marked", "screened_exact", "screened_words"):
            self.assertEqual(sum(r[key] for r in selected["works"].values()), selected["groups"]["mishnah"][key])
