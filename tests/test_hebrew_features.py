"""Regression cases for Hebrew contextual substitutions and optional mark styles."""

import json
import re
import sys
import unicodedata
import unittest
from pathlib import Path

import uharfbuzz as hb
from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.eval_hebrew_font import build_glyph_to_niqqud, shape_to_vocalized  # noqa: E402


def nfc(text):
    return unicodedata.normalize("NFC", text)


class HebrewFeatureTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        path = ROOT / "dist/NiqqudNoto.ttf"
        tt = TTFont(path)
        cls.order, cls.marks = tt.getGlyphOrder(), build_glyph_to_niqqud(tt)
        cls.font = hb.Font(hb.Face(hb.Blob(path.read_bytes())))

    def shape(self, text, **features):
        return nfc(shape_to_vocalized(self.font, self.order, self.marks, text, features))

    def test_unicode_hyphens_retain_word_context(self):
        for ext in ("ttf", "woff2"):
            cmap = TTFont(ROOT / f"dist/NiqqudNoto.{ext}").getBestCmap()
            self.assertEqual(cmap[0x2011], cmap[0x2010])
        for gap in (" ", "\u00A0", "־", "-", "\u2010", "\u2011"):
            for text, expected in (
                ("על פני תהום", "עַל פְּנֵי תְהוֹם"),
                ("מאימתי קורין את שמע בערבין", "מֵאֵימָתַי קוֹרִין אֶת שְׁמַע בְּעַרְבִין"),
            ):
                with self.subTest(gap=gap, text=text):
                    self.assertEqual(self.shape(text.replace(" ", gap)), nfc(expected.replace(" ", gap)))

    def test_paired_apostrophes_in_abbreviations_and_quotations(self):
        for quote in ("''", "’’", "׳׳", "‘‘"):
            for abbreviation in ("רש״י", "רמב״ם", "חז״ל", "עכו״ם", "לפנה״ס"):
                text = abbreviation.replace("״", quote)
                with self.subTest(text=text):
                    self.assertEqual(self.shape(text), text)
        self.assertEqual(self.shape("ה''שלום''"), nfc("ה''שָׁלוֹם''"))
        self.assertEqual(self.shape("וכו'"), nfc("וְכוּ'"))

    def test_vav_dagesh_is_not_always_shuruq(self):
        for text, reduced, dots in (
            ("תצוה", "תְצַוֶה", "תּצוּה"),
            ("מְצַוֶּה", "מְצַוֶה", "מצוּה"),
            ("שוב", "שׁוּב", "שׁוב"),
        ):
            with self.subTest(text=text):
                self.assertEqual(self.shape(text, ss01=True), nfc(reduced))
                self.assertEqual(self.shape(text, ss05=True), nfc(dots))

    def test_known_words_only_with_manual_marks_and_long_words(self):
        for text in ("קליאטשקאָ", "חוואלסוןָ", "חוואלסוֹן", "קליאטשקא" * 6):
            with self.subTest(text=text):
                self.assertEqual(self.shape(text, ss03=True), nfc(text))
                self.assertNotEqual(self.shape(text), nfc(text))
        self.assertEqual(self.shape("מלךְ", ss03=True), nfc("מֶלֶךְ"))
        self.assertEqual(self.shape("ברוךְ", ss03=True), nfc("בָּרוּךְ"))
        self.assertEqual(self.shape("מלךָ", ss03=True), nfc("מֶלֶךָ"))

    def test_existing_shaping_fixtures(self):
        pairs = json.loads((ROOT / "dart/test/fixtures/shaped.json").read_text(encoding="utf-8"))["hebrew"]
        gaps = re.compile(r"(?<=[א-ת]) (?=[א-ת])")
        for text, expected in pairs:
            with self.subTest(text=text):
                self.assertEqual(self.shape(text), nfc(expected))
            # These are consistency checks, not new linguistic ground truth.
            # Keep mixed scripts, punctuation and manually pointed boundaries.
            if gaps.search(text):
                for hyphen in ("\u2010", "\u2011"):
                    with self.subTest(text=text, hyphen=hyphen):
                        actual = self.shape(gaps.sub(hyphen, text))
                        self.assertEqual(actual.count(hyphen), len(gaps.findall(text)))
                        self.assertEqual(actual.replace(hyphen, " "), nfc(expected))
