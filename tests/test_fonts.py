"""Shapes short texts through the fonts in dist/ with HarfBuzz. Needs no corpora."""

import sys
import unicodedata
import unittest
from pathlib import Path

import uharfbuzz as hb
from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from scripts.eval_greek_font import build_glyph_to_char, shape_to_polytonic  # noqa: E402
from scripts.eval_hebrew_font import build_glyph_to_niqqud, shape_to_vocalized  # noqa: E402


def load(name):
    path = ROOT / "dist" / name
    return TTFont(path), hb.Font(hb.Face(hb.Blob(path.read_bytes())))


class HebrewTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tt, cls.font = load("NiqqudNoto.ttf")
        cls.order, cls.names = tt.getGlyphOrder(), build_glyph_to_niqqud(tt)

    def check(self, *pairs):
        for text, want in pairs:
            with self.subTest(text=text):
                got = shape_to_vocalized(self.font, self.order, self.names, text)
                self.assertEqual(unicodedata.normalize("NFC", got), unicodedata.normalize("NFC", want))

    def unchanged(self, *texts):
        self.check(*((t, t) for t in texts))

    def test_verses(self):
        self.check(
            ("בראשית ברא אלהים את השמים ואת הארץ", "בְּרֵאשִׁית בָּרָא אֱלֹהִים אֵת הַשָּׁמַיִם וְאֵת הָאָרֶץ"),
            ("על פני תהום", "עַל פְּנֵי תְהוֹם"),
        )

    def test_rabbinic(self):
        self.check(
            ("מאימתי קורין את שמע בערבין", "מֵאֵימָתַי קוֹרִין אֵת שְׁמַע בְּעַרְבִין"),
            ("תנו רבנן", "תָּנוּ רַבָּנָן"),
        )

    def test_typed_marks_stay(self):
        self.check(("בַראשית ברא אלהים", "בַרֵאשִׁית בָּרָא אֱלֹהִים"), ("שלוֹם", "שָׁלוֹם"))

    def test_typed_shin_dot_leaves_room_for_the_vowel(self):
        self.check(("שׁלום", "שָׁלוֹם"), ("שׂרה", "שָׂרָה"))

    def test_pointed_and_accented_text_is_unchanged(self):
        self.unchanged("שָׁמַיִם", "בְּרֵאשִׁ֖ית בָּרָ֣א")

    def test_abbreviations_and_numerals_stay_bare(self):
        self.unchanged("רש״י", 'רש"י', "רמב״ם", "כ״ג", "ר׳", "יי׳")


class GreekTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tt, cls.font = load("PolytonicGentium.ttf")
        cls.order, cls.chars = tt.getGlyphOrder(), build_glyph_to_char(tt)

    def shape(self, text):
        return unicodedata.normalize("NFC", shape_to_polytonic(self.font, self.order, self.chars, text))

    def check(self, *pairs):
        for text, want in pairs:
            with self.subTest(text=text):
                self.assertEqual(self.shape(text), unicodedata.normalize("NFC", want))

    def unchanged(self, *texts):
        for form in ("NFC", "NFD"):
            self.check(*((unicodedata.normalize(form, t), t) for t in texts))

    def test_sentences(self):
        self.check(
            (
                "Εν αρχη ην ο λογος, και ο λογος ην προς τον θεον, και θεος ην ο λογος.",
                "Ἐν ἀρχῇ ἦν ὁ λόγος, καὶ ὁ λόγος ἦν πρὸς τὸν θεόν, καὶ θεὸς ἦν ὁ λόγος.",
            ),
            ("Μηνιν αειδε θεα", "Μῆνιν ἄειδε θεά"),
        )

    def test_grave(self):
        self.check(
            ("καλος", "καλός"),
            ("καλος ανθρωπος", "καλὸς ἄνθρωπος"),
            ("καλος, και αγαθος", "καλός, καὶ ἀγαθός"),
            ("τις ει;", "τίς εἶ;"),
        )

    def test_enclitics(self):
        self.check(
            ("καλος εστιν", "καλός ἐστιν"),
            ("ανθρωπος τις", "ἄνθρωπός τις"),
            ("δωρον μου", "δῶρόν μου"),
            ("ο κυριος μου", "ὁ κύριός μου"),
        )

    def test_no_extra_accent_where_the_edition_has_none(self):
        # Exact rules of the New Testament, 2 Cor 2:16 and 2 Tim 4:6
        self.check(
            ("και προς ταυτα τις ικανος;", "καὶ πρὸς ταῦτα τίς ἱκανός;"),
            ("και ο καιρος της αναλυσεως μου εφεστηκεν", "καὶ ὁ καιρὸς τῆς ἀναλύσεώς μου ἐφέστηκεν"),
        )

    def test_accented_text_is_unchanged(self):
        self.unchanged(
            "Ἐν ἀρχῇ ἦν ὁ λόγος, καὶ ὁ λόγος ἦν πρὸς τὸν θεόν",
            "ἄνθρωπός τις",
            "ἀλλὰ καὶ οἱ ἄλλοι",
            "Ἀβραὰμ ἐγέννησεν τὸν Ἰσαάκ",
            "πραΰς",
        )

    def test_partly_accented_text_is_completed(self):
        self.check(("ανθρώπου", "ἀνθρώπου"), ("ἐν αρχη ην ο λογος", "ἐν ἀρχῇ ἦν ὁ λόγος"))

    def test_capitals_labels_and_numerals(self):
        self.unchanged("ΚΑΤΑ ΙΩΑΝΝΗΝ", "Ο ΛΟΓΟΣ", "Α.", "ιβʹ")
        self.check(("Ο λογος", "Ὁ λόγος"))


class PackageTest(unittest.TestCase):
    def test_woff2_holds_the_same_rules(self):
        for name in ("NiqqudNoto", "PolytonicGentium"):
            with self.subTest(font=name):
                ttf, woff = (TTFont(ROOT / "dist" / f"{name}.{ext}") for ext in ("ttf", "woff2"))
                self.assertEqual(ttf.getGlyphOrder(), woff.getGlyphOrder())
                self.assertEqual(ttf.reader["GSUB"], woff.reader["GSUB"])


if __name__ == "__main__":
    unittest.main()
