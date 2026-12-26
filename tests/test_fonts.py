"""Shapes short texts through the fonts in dist/ with HarfBuzz. Needs no corpora."""

import sys
import unicodedata
import unittest
from pathlib import Path

import uharfbuzz as hb
from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from scripts.eval_greek_font import build_glyph_to_char, shape_to_polytonic, strip_diacritics  # noqa: E402
from scripts.eval_hebrew_font import build_glyph_to_niqqud, shape_to_vocalized  # noqa: E402


def load(name):
    path = ROOT / "dist" / name
    return TTFont(path), hb.Font(hb.Face(hb.Blob(path.read_bytes())))


class HebrewTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tt, cls.font = load("NiqqudNoto.ttf")
        cls.order, cls.names = tt.getGlyphOrder(), build_glyph_to_niqqud(tt)

    def check(self, *pairs, **features):
        for text, want in pairs:
            with self.subTest(text=text):
                got = shape_to_vocalized(self.font, self.order, self.names, text, features)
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
            ("מאימתי קורין את שמע בערבין", "מֵאֵימָתַי קוֹרִין אֶת שְׁמַע בְּעַרְבִין"),
            ("תנו רבנן", "תָּנוּ רַבָּנָן"),
        )

    def test_common_rabbinic_words_have_their_usual_form(self):
        self.check(
            ("אין לו אלא מה שיש", "אֵין לוֹ אֶלָּא מַה שֶׁיֵּשׁ"),
            ("מי שאין לו", "מִי שֶׁאֵין לוֹ"),
            ("שאינו חייב", "שֶׁאֵינוֹ חַיָּיב"),
            ("כמה שנאמר", "כְּמָה שֶׁנֶּאֱמַר"),
        )

    def test_full_spellings(self):
        self.check(
            ("רבי יוסה אומר", "רַבִּי יוֹסֵה אוֹמֵר"),
            ("בית שמיי אומרים", "בֵּית שַׁמַּיי אוֹמְרִים"),
            ("נתן לחבירו", "נָתַן לַחֲבִירוֹ"),
            ("הרי זו מקודשת", "הֲרֵי זוֹ מְקוּדֶּשֶׁת"),
            ("חייבין", "חַיָּיבִין"),
            ("שיתחייב", "שֶׁיִּתְחַיֵּיב"),
        )

    def test_typed_marks_stay(self):
        self.check(("בַראשית ברא אלהים", "בַרֵאשִׁית בָּרָא אֱלֹהִים"), ("שלוֹם", "שָׁלוֹם"))

    def test_typed_shin_dot_leaves_room_for_the_vowel(self):
        self.check(("שׁלום", "שָׁלוֹם"), ("שׂרה", "שָׂרָה"))

    def test_pointed_and_accented_text_is_unchanged(self):
        self.unchanged("שָׁמַיִם", "בְּרֵאשִׁ֖ית בָּרָ֣א")

    def test_abbreviations_and_numerals_stay_bare(self):
        self.unchanged("רש״י", 'רש"י', "רמב״ם", "כ״ג", "ר׳", "יי׳")
        self.unchanged('ש"ץ', 'לפנה"ס', 'רמב"ם', 'תנ"ך', "א״ב", 'ז"ל', 'ע"י', 'בס"ד', 'ח"י', "ר'")
        self.check(("וכו'", "וְכוּ'"))

    def test_single_letters_stay_bare(self):
        self.unchanged("ג", "א ב ג ד ה ו")

    def test_modern_words(self):
        self.check(
            ("מחשב", "מַחְשֵׁב"),  # not מְחַשֵּׁב
            ("טלפון", "טֵלֵפוֹן"),
            ("אוניברסיטה", "אוּנִיבֶרְסִיטָה"),
            ("תודה רבה", "תּוֹדָה רַבָּה"),
        )

    def test_known_words_only(self):
        # Yiddish and German names, which are in no Hebrew lexicon
        for name in ("סעראדאריו", "חוואלסון", "קליאטשקא"):
            self.assertNotEqual(shape_to_vocalized(self.font, self.order, self.names, name), name)
            self.check((name, name), ss03=True)
        self.check(("בראשית ברא אלהים", "בְּרֵאשִׁית בָּרָא אֱלֹהִים"), ("תנו רבנן", "תָּנוּ רַבָּנָן"), ss03=True)

    def test_tetragrammaton_bare(self):
        self.check(("יהוה", "יְהוָה"))
        self.check(("יהוה", "יהוה"), ("ליהוה", "ליהוה"), ("אלהים", "אֱלֹהִים"), ss04=True)

    def test_only_dagesh_and_shin_dots(self):
        self.check(("הדברים האלה", "הדּברים האלּה"), ("שמע ישראל", "שׁמע ישׂראל"), ss05=True)


class GreekTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tt, cls.font = load("PolytonicGentium.ttf")
        cls.order, cls.chars = tt.getGlyphOrder(), build_glyph_to_char(tt)

    def shape(self, text, features=None):
        return unicodedata.normalize("NFC", shape_to_polytonic(self.font, self.order, self.chars, text, features))

    def check(self, *pairs, **features):
        for text, want in pairs:
            with self.subTest(text=text):
                self.assertEqual(self.shape(text, features), unicodedata.normalize("NFC", want))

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

    def test_no_grave_without_punctuation(self):
        self.check(("αυτον και θεον ειδεν", "αὐτόν καί θεόν εἶδεν"), ("καλος ανθρωπος", "καλός ἄνθρωπος"), ss06=True)

    def test_relatives_after_an_elided_preposition(self):
        self.check(
            ("δι’ ου εσωθην", "δι’ οὗ ἐσώθην"),
            ("μεθ’ ων", "μεθ’ ὧν"),
            ("αφ᾽ ου", "ἀφ᾽ οὗ"),
            ("καθʼ ην ημεραν", "καθʼ ἣν ἡμέραν"),
            ("αλλ’ ουκ", "ἀλλ’ οὐκ"),
            ("εφʼ ελπιδι", "ἐφʼ ἑλπίδι"),
            ("επʼ ελπιδι", "ἐπʼ ἐλπίδι"),
        )

    def test_elided_words_without_apostrophe(self):
        self.check(("δι ου", "δι οὗ"), ("παρ αυτου", "παρ αὐτοῦ"), ("αλλ ουκ", "ἀλλ οὐκ"))

    def test_byzantine_text(self):
        # Verses that differ from the SBL edition in words or accents: Acts 21:15, 4:27 (end), 1 Cor 9:6
        for verse in (
            "Μετὰ δὲ τὰς ἡμέρας ταύτας ἐπισκευασάμενοι ἀνεβαίνομεν εἰς Ἱερουσαλήμ.",
            "Ἡρῴδης τε καὶ Πόντιος Πιλάτος, σὺν ἔθνεσιν καὶ λαοῖς Ἰσραήλ,",
            "Ἢ μόνος ἐγὼ καὶ Βαρνάβας οὐκ ἔχομεν ἐξουσίαν τοῦ μὴ ἐργάζεσθαι;",
        ):
            self.check((strip_diacritics(verse), verse))
        self.check(("εις Καπερναουμ", "εἰς Καπερναούμ"))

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

    def test_hebrew_colr_excludes_maqqef_and_punctuation(self):
        for ext in ("ttf", "woff2"):
            with self.subTest(ext=ext):
                tt = TTFont(ROOT / "dist" / f"NiqqudNoto.{ext}")
                layers = tt["COLR"].ColorLayers
                for punct in ("uni05BD", "uni05BE", "uni05BF"):
                    self.assertNotIn(punct, layers)
                self.assertEqual(len(tt["CPAL"].palettes), 6)

    def test_greek_colr_composite_layers_align_lsb_to_xmin(self):
        for ext in ("ttf", "woff2"):
            with self.subTest(ext=ext):
                tt = TTFont(ROOT / "dist" / f"PolytonicGentium.{ext}")
                glyf = tt["glyf"]
                hmtx = tt["hmtx"]
                checked = 0
                for gn in tt.getGlyphOrder():
                    if gn.endswith((".cbase", ".cmark")):
                        gl = glyf[gn]
                        gl.recalcBounds(glyf)
                        self.assertEqual(hmtx[gn][1], gl.xMin, f"{gn} LSB {hmtx[gn][1]} != xMin {gl.xMin}")
                        checked += 1
                self.assertGreater(checked, 400)


if __name__ == "__main__":
    unittest.main()
