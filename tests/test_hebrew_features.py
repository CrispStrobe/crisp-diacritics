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

    def test_rabbinic_homographs_remain_local(self):
        for text, expected in (
            ("שמי", "שְׁמִי"),
            ("בית שמי", "בֵּית שַׁמַּי"),
            ("עד אומר", "עֵד אוֹמֵר"),
            ("עד מתי", "עַד מָתַי"),
            ("מטמין במגע", "מְטַמִּין בְּמַגָּע"),
            ("טמאה מפני", "טְמֵאָה מִפְּנֵי"),
            ("מקבל טמאה", "מְקַבֵּל טֻמְאָה"),
        ):
            with self.subTest(text=text):
                self.assertEqual(self.shape(text), nfc(expected))

    def test_holam_before_shin_and_commentary_collocations(self):
        for text, expected, opts in (
            ("משה", "מֹשֶׁה", {}),
            ("במשה", "בְּמֹשֶׁה", {}),
            ("שלש", "שָׁלֹשׁ", {}),
            ("בשלשה", "בִּשְׁלֹשָׁה", {}),
            ("לשלשה", "לִשְׁלֹשָׁה", {}),
            ("השלשים", "הַשְּׁלֹשִׁים", {}),
            ("לרכש", "לִרְכֹּשׁ", {}),
            ("יכבש", "יִכְבֹּשׁ", {}),
            ("מַשה", "מַשֶׁה", {}),
            ("משה", "מֹשֶׁה", {"ss01": True}),
            ("משה", "משה", {"ss02": True}),
            ("משה", "משׁה", {"ss05": True}),
            ("והוא אמרו", "וְהוּא אָמְרוֹ", {}),
            ("דרך אמרו", "דֶּרֶךְ אָמְרוֹ", {}),
            ("דרך אמרם", "דֶּרֶךְ אָמְרָם", {}),
            ("אמרם זכרונם", "אָמְרָם זִכְרוֹנָם", {}),
            ("למה הצרך", "לָמָּה הֻצְרַךְ", {}),
            ("הצרך לומר", "הֻצְרַךְ לוֹמַר", {}),
            ("הערב רב", "הָעֵרֶב רַב", {}),
            ("מאמר הכתוב", "מַאֲמַר הַכָּתוּב", {}),
            ("עון העגל", "עֲוֹן הָעֵגֶל", {}),
            ("הוה ליה", "הֲוָה לֵיהּ", {}),
            ("הדא הוא", "הֲדָא הוּא", {}),
            ("ועין מה", "וְעַיֵּן מַה", {}),
            ("לשון רבותינו", "לְשׁוֹן רַבּוֹתֵינוּ", {}),
            ("ויש מפרשים", "וְיֵשׁ מְפָרְשִׁים", {}),
            ("והנכון בעיני", "וְהַנָּכוֹן בְּעֵינַי", {}),
            ("קאי על", "קָאֵי עַל", {}),
            ("כמבאר למעלה", "כַּמְבֹאָר לְמַעְלָה", {}),
            ("פרש הכתוב", "פֵּרֵשׁ הַכָּתוּב", {}),
            ("דקדק לומר", "דִּקְדֵּק לוֹמַר", {}),
            ("ודקדק לומר", "וְדִקְדֵּק לוֹמַר", {}),
            ("ספר הכתוב", "סִפֵּר הַכָּתוּב", {}),
            ("משמע לן", "מַשְׁמַע לָן", {}),
            ("שכר העולם", "שְׂכַר הָעוֹלָם", {}),
            ("כפל לומר", "כָּפַל לוֹמַר", {}),
            ("היינו דכתיב", "הַיְינוּ דִּכְתִיב", {}),
            ("ויש דרש", "וְיֵשׁ דְּרָשׁ", {}),
            ("טעם אמרו", "טַעַם אָמְרוֹ", {}),
        ):
            with self.subTest(text=text, opts=opts):
                self.assertEqual(self.shape(text, **opts), nfc(expected))

    def test_mishnah_is_optional_and_resolves_context_before_lexicon(self):
        self.assertEqual(self.shape("רבי אינו הלל"), nfc("רַבִּי אֵינוֹ הִלֵּל"))
        for text, expected in (
            ("רבי אינו הלל", "רְבִּי אֵינוּ הֶלֵּל"),
            ("שנים", "שְׁנַיִם"),
            ("שנים עשר", "שְׁנֵים עָשָׂר"),
            ("שבע שנים", "שֶׁבַע שָׁנִים"),
            ("החבית טמאה", "הֶחָבִית טְמֵאָה"),
            ("מקבל טמאה", "מְקַבֵּל טֻמְאָה"),
        ):
            for gap in (" ", "\u00A0", "־", "-", "\u2010", "\u2011"):
                with self.subTest(text=text, gap=gap):
                    self.assertEqual(self.shape(text.replace(" ", gap), ss06=True), nfc(expected.replace(" ", gap)))

    def test_mishnah_respects_supplied_marks_and_other_options(self):
        for text, want, options in (
            ("רַבי", "רַבִּי", {}),
            ("רבִי", "רְבִי", {}),
            ("שׂמי", "שַׂמַּי", {}),
            ("רש״י", "רש״י", {}),
            ("רבי אינו", "רְבִי אֵינוּ", {"ss01": True}),
            ("רבי אינו", "רבי אינו", {"ss02": True}),
            ("רבי חוואלסון", "רְבִּי חוואלסון", {"ss03": True}),
            ("רבי יהוה", "רְבִּי יהוה", {"ss04": True}),
            ("רבי אינו", "רבּי אינו", {"ss05": True}),
        ):
            with self.subTest(text=text, options=options):
                self.assertEqual(self.shape(text, ss06=True, **options), nfc(want))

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
