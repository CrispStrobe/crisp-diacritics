"""Greek contextual matching across editorial variants and partial user input."""

import json
import sys
import unicodedata
import unittest
from pathlib import Path

import uharfbuzz as hb
from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from scripts.eval_greek_font import build_glyph_to_char, shape_to_polytonic  # noqa: E402


class GreekContextTest(unittest.TestCase):
    def test_review_vocabulary_matches_font(self):
        from scripts.build_greek_font import ENCLITICS
        js = (ROOT / "web/unicode.js").read_text(encoding="utf-8")
        self.assertIn('const enclitics = new Set("' + " ".join(ENCLITICS) + '"', js)

    @classmethod
    def setUpClass(cls):
        path = ROOT / "dist" / "PolytonicGentium.ttf"
        tt = TTFont(path)
        cls.order, cls.chars = tt.getGlyphOrder(), build_glyph_to_char(tt)
        cls.widths = {chr(cp): tt["hmtx"][g][0] for cp, g in tt.getBestCmap().items()}
        cls.font = hb.Font(hb.Face(hb.Blob(path.read_bytes())))

    def shape(self, text, **features):
        result = shape_to_polytonic(self.font, self.order, self.chars, text, features)
        return unicodedata.normalize("NFC", result)

    def test_editorial_context_is_local(self):
        for text in ("τὸ Η", "τῷ Ζ Η Θ Ι", "τῶν Ζ Η", "τὴν Η Γ", "Τὸ Ο", "ἕνεκά του", "δήλωμά του"):
            for form in ("NFC", "NFD"):
                self.assertEqual(self.shape(unicodedata.normalize(form, text), ss08=True), text)
        for text, expected in [
            ("περὶ του", "περὶ τοῦ"), ("ἕνεκά τουτου", "ἕνεκά τούτου"),
            ("τὸ Ηθος", "τὸ Ἦθος"), ("Η γυνη", "Ἡ γυνή"),
            ("αὐτοῦ Η", "αὐτοῦ Ἤ"), ("ἕνεκά, του", "ἕνεκά, τοῦ"),
        ]:
            self.assertEqual(self.shape(text, ss08=True), expected)

    def test_complete_bare_words_only(self):
        for word in ("ἁ", "ἀγαθος", "Ανθρωπῳ", "τιμῃ", "ῥημα", "ἀ" + "β" * 50, "βα" * 24 + "ᾳ"):
            with self.subTest(word=word):
                for form in ("NFC", "NFD"):
                    self.assertEqual(self.shape(unicodedata.normalize(form, word) + ", ανθρωπος", ss08=True),
                                     word + ", ἄνθρωπος")
        self.assertEqual(self.shape("ἀγαθος, καλος ανθρωπος", ss08=True, ss06=True),
                         "ἀγαθος, καλός ἄνθρωπος")
        self.assertEqual(self.shape("λόγος τινος", ss08=True), "λόγος τινος")
        self.assertEqual(self.shape("λόγος τιμη", ss08=True), "λόγος τιμῇ")
        self.assertEqual(self.shape("ἀγαθος"), "ἀγαθός")

    def test_elision_with_and_without_space(self):
        for apostrophe in "'’ʼ᾽᾿":
            for gap in ("", " ", "  ", "\u2009", "\u202f"):
                sep = apostrophe + gap
                with self.subTest(sep=sep):
                    self.assertEqual(self.shape("δι" + sep + "ου"), "δι" + sep + "οὗ")
                    self.assertEqual(self.shape("μεθ" + sep + "ων"), "μεθ" + sep + "ὧν")
        self.assertEqual(self.shape("αλλ’ουκ"), "ἀλλ’οὐκ")
        # A medial σ before an elision sign still belongs to the elided word.
        self.assertEqual(self.shape("ειπουσ’"), "εἰποῦσ’")

    def test_spaces_keep_their_width_and_context(self):
        for gap in ("\u00a0", "\u2009", "\u200a", "\u202f", "  ", "   ", " \u2009 "):
            with self.subTest(gap=gap):
                for bare, accented in (
                    ("καλος ανθρωπος", "καλὸς ἄνθρωπος"),
                    ("καλος, ανθρωπος", "καλός, ἄνθρωπος"),
                    ("ανθρωπος τις", "ἄνθρωπός τις"),
                    ("καλος εστιν", "καλός ἐστιν"),
                ):
                    self.assertEqual(self.shape(bare.replace(" ", gap)), accented.replace(" ", gap))
                buf = hb.Buffer()
                buf.add_str("καλος" + gap + "εστιν")
                buf.guess_segment_properties()
                hb.shape(self.font, buf)
                widths = [p.x_advance for g, p in zip(buf.glyph_infos, buf.glyph_positions)
                          if 5 <= g.cluster < 5 + len(gap)]
                self.assertEqual(widths, [self.widths[c] for c in gap])

    def test_complete_partial_words_and_keep_user_choices(self):
        for source, wanted in (
            ("ἀνθρωπος", "ἄνθρωπος"),
            ("Ἀνθρωπος", "Ἄνθρωπος"),
            ("ἁνθρωπος", "ἅνθρωπος"),  # The explicitly chosen rough breathing wins.
            ("ἀνθρωπος τις", "ἄνθρωπός τις"),
            ("αἰωνιος", "αἰώνιος"),
            ("ἀγαθος ἀνθρωπος", "ἀγαθὸς ἄνθρωπος"),
            ("ἐν ἀρχῃ", "ἐν ἀρχῇ"),
            ("εν ἀρχη ην ο λογος", "ἐν ἀρχῇ ἦν ὁ λόγος"),
            ("ᾡ", "ᾧ"),
            ("Μωϋσεως", "Μωϋσέως"),
            ("ἠσαϊας", "ἠσαΐας"),
            ("Ἰησους Χριστος", "Ἰησοῦς Χριστός"),
            ("ἄνθρωπός τις", "ἄνθρωπός τις"),
            ("ἀνθρώπου", "ἀνθρώπου"),
        ):
            for form in ("NFC", "NFD"):
                with self.subTest(source=source, form=form):
                    self.assertEqual(self.shape(unicodedata.normalize(form, source)), wanted)
        self.assertEqual(self.shape("ἀνθρωπος", ss02=True), "ἀνθρωπος")
        self.assertEqual(self.shape("ἀνθρωπος", ss03=True), "ανθρωπος")
        self.assertEqual(self.shape("ἀγαθος ἀνθρωπος", ss06=True), "ἀγαθός ἄνθρωπος")

    def test_explicit_proclitics_and_enclitics_remain_unaccented(self):
        for word in ("ἐν", "Εἰς", "εἰς", "οὐκ", "οὐχ", "ὡς", "εἰμι", "ἐστε", "ἐστιν", "εἰσιν"):
            with self.subTest(word=word):
                self.assertEqual(self.shape(word), word)
        self.assertEqual(self.shape("ἐν γραφη"), "ἐν γραφῇ")

    def test_pitch_on_breathed_short_words(self):
        for source, expected in (
            ("Ὠ ανδρες", "Ὦ ἄνδρες"),
            ("ὠ Σωκρατες", "ὦ Σώκρατες"),
            ("ἠ", "ἤ"),
            ("ἠ καλος", "ἢ καλός"),
            ("ἠ τις", "ἤ τις"),
            ("ἁ", "ἅ"),
            ("ἑν και", "ἓν καί"),
            ("Ἠν ο λογος", "Ἦν ὁ λόγος"),
            ("ἡν", "ἥν"),
            ("ᾐ", "ᾖ"),
            ("ᾑ", "ᾗ"),
            ("ᾩ", "ᾯ"),
            ("αὐ", "αὖ"),
            ("εὐ", "εὖ"),
            ("οὑ", "οὗ"),
            ("οὐκ ἐστιν", "οὐκ ἔστιν"),
        ):
            for form in ("NFC", "NFD"):
                with self.subTest(source=source, form=form):
                    self.assertEqual(self.shape(unicodedata.normalize(form, source)), expected)
        self.assertEqual(self.shape("ἠ καλος", ss06=True), "ἤ καλός")
        self.assertEqual(self.shape("Ὠ", ss02=True), "Ὠ")
        self.assertEqual(self.shape("Ὠ", ss03=True), "Ω")

    def test_short_word_guards(self):
        for source in ("οὐ", "εἰ", "οἱ", "αἱ", "ὁ", "ἡ", "ἦ", "ἤ", "ἠʹ", "Ὠ ΛΟΓΟΣ",
                       "καλός ἐστιν", "τὸ ἐν", "τὸ ἕν", "ἡ ψυχή", "ἤν", "Ὦ ἄνδρες"):
            with self.subTest(source=source):
                self.assertEqual(self.shape(source), source)

    def test_article_alternative_and_numeral(self):
        for source, expected in (
            ("το εν", "τὸ ἕν"),
            ("το εν, και", "τὸ ἕν, καί"),
            ("το εν τω κοσμω", "τὸ ἐν τῷ κόσμῳ"),
            ("η γαρ γνωσις", "ἡ γὰρ γνῶσις"),
            ("η δ’ ουσια", "ἡ δ’ οὐσία"),
            ("εστιν η ουκ εστιν", "ἐστιν ἢ οὐκ ἔστιν"),
            ("οὐκ ἐστιν", "οὐκ ἔστιν"),
        ):
            for gap in (" ", "  ", "\u202f"):
                with self.subTest(source=source, gap=gap):
                    self.assertEqual(self.shape(source.replace(" ", gap)), expected.replace(" ", gap))

    def test_sigma_spelling_is_retained(self):
        self.assertEqual(self.shape("καλοσ ανθρωποσ"), "καλὸσ ἄνθρωποσ")
        self.assertEqual(self.shape("ανθρωποσ τισ"), "ἄνθρωπόσ τισ")

    def test_stored_readings_survive_spacing_changes(self):
        # A consistency test against published readings, not a held-out corpus.
        fixtures = json.loads((ROOT / "dart/test/fixtures/shaped.json").read_text(encoding="utf-8"))
        for index, (text, expected) in enumerate(fixtures["greek"]):
            with self.subTest(row=index):
                self.assertEqual(self.shape(text), expected)
                self.assertEqual(self.shape(text.replace(" ", "  ")), expected.replace(" ", "  "))

    def test_ss08_preserves_context_and_grave_before_marked_words(self):
        cases = [
            ("καλος ἄνθρωπος", "καλὸς ἄνθρωπος"),
            ("καλος ἐστιν", "καλός ἐστιν"),
            ("Η γὰρ", "Ἢ γὰρ"),
            ("Η μὲν", "Ἡ μὲν"),
            ("Η χρεία", "Ἡ χρεία"),
            ("αυτος ἄνθρωπος", "αὐτὸς ἄνθρωπος"),
        ]
        for text, expected in cases:
            with self.subTest(text=text):
                self.assertEqual(self.shape(text, ss08=True), expected)

    def test_modal_an_eta_respects_learned_article_next_bigrams(self):
        cases = [
            ("ειη αν η ψυχη", "εἴη ἂν ἡ ψυχή"),
            ("ειη αν η σωφροσυνη", "εἴη ἂν ἡ σωφροσύνη"),
            ("εαν η", "ἐὰν ᾖ"),
            ("εως αν η", "ἕως ἂν ᾖ"),
        ]
        for text, expected in cases:
            with self.subTest(text=text):
                self.assertEqual(self.shape(text), expected)

    def test_partial_word_phonological_rules(self):
        cases = [
            ("οὐ,", "οὔ,"),
            ("οὐ.", "οὔ."),
            ("εἰ τις", "εἴ τις"),
            ("οὐ πω", "οὔ πω"),
            ("ὡς φησι", "ὥς φησι"),
            ("ὁ γε", "ὅ γε"),
            ("ἡ τε", "ἥ τε"),
            ("οἱ τε", "οἵ τε"),
            ("αἱ τε", "αἵ τε"),
            ("ἐν τινι", "ἔν τινι"),
            ("εἰς τι", "εἴς τι"),
            ("λογος ἐστιν ἀγαθος.", "λόγος ἐστὶν ἀγαθός."),
            ("λογος ἐστιν.", "λόγος ἐστίν."),
            ("λογοι εἰσιν ἀληθεις.", "λόγοι εἰσὶν ἀληθεῖς."),
            ("εἰ ἐστιν ὁ θεος.", "εἰ ἔστιν ὁ θεός."),
            ("ὡς ἐστιν ἀγαθον.", "ὡς ἔστιν ἀγαθόν."),
            ("οὐκ ἐστιν ἀγαθον.", "οὐκ ἔστιν ἀγαθόν."),
            ("ὡς νῦν γε", "ὡς νῦν γε"),
            ("εἰ ἔστιν ὁ θεός.", "εἰ ἔστιν ὁ θεός."),
            ("οὐκ ἔστιν ἀγαθόν.", "οὐκ ἔστιν ἀγαθόν."),
        ]
        for text, expected in cases:
            with self.subTest(text=text):
                self.assertEqual(self.shape(text), expected)
        self.assertEqual(self.shape("εἰ τις ὁ γε λογος ἐστιν", ss02=True), "εἰ τις ὁ γε λογος ἐστιν")
        self.assertEqual(self.shape("εἰ τις ὁ γε λογος ἐστιν", ss08=True), "εἰ τις ὁ γε λόγος ἐστιν")

    def test_gr_hq3_orthotone_esti_relative_and_grave(self):
        cases = [
            ("και ἐστιν ἀγαθον.", "καὶ ἔστιν ἀγαθόν."),
            ("και πως;", "καὶ πῶς;"),
            ("ἠ πως;", "ἢ πῶς;"),
            ("το νυν ειναι", "τὸ νῦν εἶναι"),
            ("δε νυν λεγω", "δὲ νῦν λέγω"),
            ("εἰ τις ἐστιν", "εἴ τίς ἐστιν"),
            ("Ἐστιν ἀγαθον.", "Ἔστιν ἀγαθόν."),
            ("λογος, ἐστιν ἀγαθον.", "λόγος, ἔστιν ἀγαθόν."),
            ("λογος· ἐστιν ἀγαθον.", "λόγος· ἔστιν ἀγαθόν."),
            ("ἀλλ’ ἐστιν ἀγαθον.", "ἀλλ’ ἔστιν ἀγαθόν."),
            ("οὐδ’ ἐστιν ἀγαθον.", "οὐδ’ ἔστιν ἀγαθόν."),
            ("οὐτ’ ἐστιν ἀγαθον.", "οὔτ’ ἔστιν ἀγαθόν."),
            ("(ἐστιν ἀγαθον)", "(ἔστιν ἀγαθόν)"),
            ("καθ’ ὁ λεγει", "καθ’ ὃ λέγει"),
            ("καθ’ ὁ τι", "καθ’ ὅ τι"),
            ("δι’ ὁ γινεται", "δι’ ὃ γίνεται"),
            ("προς ὁ βλεπει", "πρὸς ὃ βλέπει"),
            ("ἐς ὁ ἠλθεν", "ἐς ὃ ἦλθεν"),
            ("ἐφ’ ὁ φερεται", "ἐφ’ ὃ φέρεται"),
            ("παρ’ ὁ δει", "παρ’ ὃ δεῖ"),
            ("ὁ ἀν ᾐ", "ὃ ἂν ᾖ"),
            ("ὁ λεγω", "ὃ λέγω"),
            ("ὁ δει", "ὃ δεῖ"),
            ("ὁ βουλεται", "ὃ βούλεται"),
            ("ὁ συ", "ὃ σύ"),
            ("ὁ, φημι,", "ὅ, φημι,"),
            ("οἱ ἀν ὠσιν", "οἳ ἂν ὦσιν"),
            ("οἱ δη λεγουσιν", "οἳ δὴ λέγουσιν"),
            ("ὁ ἀνθρωπος", "ὁ ἄνθρωπος"),
            ("ἀνδρες ὁ λογος", "ἄνδρες ὁ λόγος"),
            ("ὁ δεινος", "ὁ δεινός"),
            ("ὁ συνδεσμος", "ὁ σύνδεσμος"),
        ]
        for text, expected in cases:
            with self.subTest(text=text):
                self.assertEqual(self.shape(text), expected)
        self.assertEqual(self.shape("καθ’ ὁ λεγει ὁ ἀν ᾐ οἱ δη", ss06=True), "καθ’ ὅ λέγει ὅ ἄν ᾖ οἵ δή")
        self.assertEqual(self.shape("καθ’ ὁ λεγει ὁ ἀν ᾐ οἱ δη", ss02=True), "καθ’ ὁ λεγει ὁ ἀν ᾐ οἱ δη")
        self.assertEqual(self.shape("καθ’ ὁ λογος ὁ ἀν ᾐ οἱ δη", ss08=True), "καθ’ ὁ λόγος ὁ ἀν ᾐ οἱ δή")

    def test_gr_hq4_iota_sub_retained_elision_and_interrogatives(self):
        cases = [
            ("ψυχῃ", "ψυχῇ"),
            ("ψυχῃ δε", "ψυχῇ δέ"),
            ("πολλῃ ἀρετῃ", "πολλῇ ἀρετῇ"),
            ("καλῃ βουλῃ", "καλῇ βουλῇ"),
            ("μιᾳ", "μιᾷ"),
            ("ὡν", "ὧν"),
            ("Ὡν", "Ὧν"),
            ("αὑτη", "αὕτη"),
            ("Αὑτη", "Αὕτη"),
            ("αὑτῃ", "αὑτῇ"),
            ("αὐτη", "αὐτή"),
            ("αὐτη δε", "αὐτὴ δέ"),
            ("αὐτῃ", "αὐτῇ"),
            ("ταὐτα", "ταὐτά"),
            ("ταὐτα δε", "ταὐτὰ δέ"),
            ("ἑξ", "ἕξ"),
            ("ἑξ ἡμερας", "ἓξ ἡμέρας"),
            ("ἡδε", "ἥδε"),
            ("αὐται", "αὐταί"),
            ("αὐται δε", "αὐταὶ δέ"),
            ("αὑται", "αὗται"),
            ("ἑκαστη", "ἑκάστη"),
            ("ἑκαστῃ", "ἑκάστῃ"),
            ("ὁρᾳ", "ὁρᾷ"),
            ("ὁρα", "ὅρα"),
            ("ἐᾳ", "ἐᾷ"),
            ("ἐα", "ἔα"),
            ("εἰ.", "εἶ."),
            ("εἰ;", "εἶ;"),
            ("εἰ·", "εἶ·"),
            ("εἰ,", "εἰ,"),
            ("εἰ...", "εἰ..."),
            ("Καὶ εἰ...", "Καὶ εἰ..."),
            ("ει.", "εἶ."),
            ("ει...", "εἰ..."),
            ("δ’ ἐστιν", "δ’ ἐστίν"),
            ("δ’ ἐστιν ὁ λογος", "δ’ ἐστὶν ὁ λόγος"),
            ("δ’ εἰσιν", "δ’ εἰσίν"),
            ("δ’ εἰσιν οἱ λογοι", "δ’ εἰσὶν οἱ λόγοι"),
            ("ταῦτ’ ἐστιν", "ταῦτ’ ἐστίν"),
            ("ἀλλ’ ἐστιν", "ἀλλ’ ἔστιν"),
            ("ἀλλ’ εἰσιν", "ἀλλ’ εἰσίν"),
            ("Τι", "Τί"),
            ("Τις", "Τίς"),
            ("Τινα", "Τίνα"),
            ("τι", "τι"),
            ("τις", "τις"),
            ("τινα", "τινα"),
        ]
        for text, expected in cases:
            with self.subTest(text=text):
                self.assertEqual(self.shape(text), expected)
        self.assertEqual(self.shape("δ’ ἐστιν ὁ λογος αὐτη δε", ss06=True), "δ’ ἐστίν ὁ λόγος αὐτή δέ")
        self.assertEqual(self.shape("ψυχῃ αὑτη εἰ. δ’ ἐστιν Τις", ss02=True), "ψυχῃ αὑτη εἰ. δ’ ἐστιν Τις")
        self.assertEqual(self.shape("ψυχῃ αὑτη εἰ. δ’ ἐστιν", ss08=True), "ψυχῃ αὑτη εἰ. δ’ ἐστιν")

    def test_gr_hq5_smyth_limitation_and_retained_marks(self):
        cases = [
            ("ἑτερᾳ", "ἑτέρᾳ"),
            ("ετερᾳ", "ἑτέρᾳ"),
            ("δευτερᾳ", "δευτέρᾳ"),
            ("προτερᾳ", "προτέρᾳ"),
            ("ἐνεργειᾳ", "ἐνεργείᾳ"),
            ("ἡμετερᾳ", "ἡμετέρᾳ"),
            ("ἑκατερᾳ", "ἑκατέρᾳ"),
            ("σφετερᾳ", "σφετέρᾳ"),
            ("ἀλλοτριᾳ", "ἀλλοτρίᾳ"),
            ("πολεμιᾳ", "πολεμίᾳ"),
            ("θαλασσᾳ", "θαλάσσᾳ"),
            ("μοιρᾳ", "μοίρᾳ"),
            ("θειᾳ", "θείᾳ"),
            ("οἰκειᾳ", "οἰκείᾳ"),
            ("οἱᾳ", "οἵᾳ"),
            ("οἱῳ", "οἵῳ"),
            ("Μενελεῳ", "Μενέλεῳ"),
            ("ἱλεῳ", "ἵλεῳ"),
            ("ἀξιοχρεῳ", "ἀξιόχρεῳ"),
            ("Ἁιδᾳ", "Ἅιδᾳ"),
            ("ὠν", "ὤν"),
            ("ὠν δε", "ὢν δέ"),
            ("δε ὠν", "δὲ ὤν"),
            ("ὠν τις", "ὤν τις"),
            ("ᾁ", "ᾇ"),
            ("οὐς", "οὖς"),
            ("οὑς", "οὕς"),
            ("ἡπερ", "ἥπερ"),
            ("ἠπερ", "ἤπερ"),
            ("οὐδεμιᾳ", "οὐδεμιᾷ"),
            ("μηδεμιᾳ", "μηδεμιᾷ"),
            ("παϊς", "πάϊς"),
            ("ἐρεις", "ἐρεῖς"),
            ("ἑην", "ἑήν"),
            ("ἑην δε", "ἑὴν δέ"),
            ("πρῳ", "πρῴ"),
            ("πρῳ δε", "πρῲ δέ"),
            ("εἰδῃ", "εἰδῇ"),
            ("παιδιᾳ", "παιδιᾷ"),
        ]
        for text, expected in cases:
            with self.subTest(text=text):
                self.assertEqual(self.shape(text), expected)
        self.assertEqual(self.shape("ὠν δε πρῳ δε", ss06=True), "ὤν δέ πρῴ δέ")
        self.assertEqual(self.shape("ἑτερᾳ μοιρᾳ οἱῳ ὠν πρῳ", ss02=True), "ἑτερᾳ μοιρᾳ οἱῳ ὠν πρῳ")
        self.assertEqual(self.shape("ἑτερᾳ μοιρᾳ οἱῳ ὠν πρῳ", ss08=True), "ἑτερᾳ μοιρᾳ οἱῳ ὠν πρῳ")

    def test_gr_hq6_bigram_hijack_and_paroxytone_enclitic(self):
        cases = [
            ("δε εἱς", "δὲ εἷς"),
            ("και εἱς", "καὶ εἷς"),
            ("εἱς δε", "εἷς δέ"),
            ("Εἱς δε", "Εἷς δέ"),
            ("αὐτῃ δε", "αὐτῇ δέ"),
            ("αὐτῃ μεν", "αὐτῇ μέν"),
            ("αὑτῃ δε", "αὑτῇ δέ"),
            ("και ἠδε", "καὶ ἠδέ"),
            ("ἠδε και", "ἠδὲ καί"),
            ("οἱδε δε", "οἵδε δέ"),
            ("το οὑς", "τὸ οὕς"),
            ("οὑς δε", "οὓς δέ"),
            ("αὑται δε", "αὗται δέ"),
            ("αὑται τε", "αὗταί τε"),
            ("οὐκ ἑνι", "οὐκ ἑνί"),
            ("ὡς ἑνι των", "ὡς ἑνὶ τῶν"),
            ("ἑτερᾳ τε", "ἑτέρᾳ τε"),
            ("μεν ἐνεργειᾳ ἐστιν", "μὲν ἐνεργείᾳ ἐστίν"),
            ("κᾀτ’", "κᾆτ’"),
            ("κᾀτα τε", "κᾆτά τε"),
            ("ἐρωτᾳ", "ἐρωτᾷ"),
            ("και ἐρωτᾳς ὠ", "καὶ ἐρωτᾷς ὦ"),
            ("ἀπαντᾳ", "ἀπαντᾷ"),
            ("ἑκτος", "ἕκτος"),
            ("ἐπαινῳ", "ἐπαίνῳ"),
            ("αἰρει", "αἴρει"),
            ("και αἱρει το", "καὶ αἱρεῖ τό"),
            ("αἱρειν", "αἱρεῖν"),
            ("αἱρουσιν", "αἱροῦσιν"),
            ("ἡδεις", "ἡδεῖς"),
            ("εὑρεθῃ", "εὑρεθῇ"),
            ("ἀπορῳ", "ἀπόρῳ"),
            ("ἀδικῳ", "ἀδίκῳ"),
            ("ὁρῳ", "ὅρῳ"),
            ("ὀκνῳ", "ὄκνῳ"),
            ("ἐᾳς", "ἐᾷς"),
            ("ἐᾳν", "ἐᾷν"),
            ("ἀφελῃς", "ἀφέλῃς"),
            ("ἀφελῃ", "ἀφέλῃ"),
            ("ἀξιῳ", "ἀξίῳ"),
            ("ἑῃ", "ἑῇ"),
            ("ἱστῳ", "ἱστῷ"),
            ("ἱκανῳ", "ἱκανῷ"),
            ("ἐϋ", "ἐΰ"),
            ("ἐυ", "ἐύ"),
            ("υἱεϊ", "υἱέϊ"),
            ("αἱδε", "αἵδε"),
            ("ὁδε", "ὅδε"),
            ("Πρῳ δε", "Πρῲ δέ"),
        ]
        for text, expected in cases:
            with self.subTest(text=text):
                self.assertEqual(self.shape(text), expected)
        self.assertEqual(self.shape("ἠδε και οὑς δε ὡς ἑνι των", ss06=True), "ἠδέ καί οὕς δέ ὡς ἑνί τῶν")
        self.assertEqual(self.shape("δε εἱς αὐτῃ δε ἑτερᾳ τε ἐρωτᾳ", ss02=True), "δε εἱς αὐτῃ δε ἑτερᾳ τε ἐρωτᾳ")
        self.assertEqual(self.shape("δε εἱς αὐτῃ δε ἑτερᾳ τε ἐρωτᾳ", ss08=True), "δὲ εἱς αὐτῃ δὲ ἑτερᾳ τε ἐρωτᾳ")

    def test_gr_hq7_disyllabic_enclitics_elided_and_he_formulas(self):
        cases = [
            ("λογῳ ἐστιν", "λόγῳ ἐστίν"),
            ("τουτῳ ἐστιν", "τούτῳ ἐστίν"),
            ("ἀλλῳ ἐστιν", "ἄλλῳ ἐστίν"),
            ("ἐνεργειᾳ ἐστιν", "ἐνεργείᾳ ἐστίν"),
            ("ἑτερᾳ ἐστιν", "ἑτέρᾳ ἐστίν"),
            ("λογος τινος", "λόγος τινός"),
            ("λογος τινος ἀγαθου", "λόγος τινὸς ἀγαθοῦ"),
            ("λογος τινι", "λόγος τινί"),
            ("λογος τινα", "λόγος τινά"),
            ("λογοι τινες", "λόγοι τινές"),
            ("λογων τινων", "λόγων τινῶν"),
            ("λογους τινας", "λόγους τινάς"),
            ("λογος ποτε", "λόγος ποτέ"),
            ("λογος φησιν", "λόγος φησίν"),
            ("λογος φασιν", "λόγος φασίν"),
            ("λογος, εἰσιν ἀγαθοι.", "λόγος, εἰσὶν ἀγαθοί."),
            ("λογος. Εἰσιν ἀγαθοι.", "λόγος. Εἰσὶν ἀγαθοί."),
            ("ὡς εἰσιν ἀγαθοι", "ὡς εἰσὶν ἀγαθοί"),
            ("ἠ δ’ ὁς", "ἦ δ’ ὅς"),
            ("Ἠ δ’ ὁς", "Ἦ δ’ ὅς"),
            ("ἠ μην", "ἦ μήν"),
            ("Ἠ μην", "Ἦ μήν"),
            ("ἠ μεν", "ἦ μέν"),
            ("ἠ ῥα", "ἦ ῥα"),
            ("ὁ γ’ ἀνηρ", "ὅ γ’ ἀνήρ"),
            ("ὁ τ’ ἀνηρ", "ὅ τ’ ἀνήρ"),
            ("οἱ τ’ ἀνδρες", "οἵ τ’ ἄνδρες"),
            ("οἱ γ’ ἀνδρες", "οἵ γ’ ἄνδρες"),
            ("αἱ τ’ ἀρεται", "αἵ τ’ ἀρεταί"),
            ("ἡ γ’ ἀρετη", "ἥ γ’ ἀρετή"),
            ("οἱον τ’ ἐστιν", "οἷόν τ’ ἐστίν"),
            ("καλος γ’ ἀνηρ", "καλός γ’ ἀνήρ"),
            ("τιμᾳς", "τιμᾷς"),
            ("χρῳς", "χρῷς"),
            ("ζῃν", "ζῇν"),
            ("ὁ οι", "ὃ οἱ"),
        ]
        for text, expected in cases:
            with self.subTest(text=text):
                self.assertEqual(self.shape(text), expected)
        self.assertEqual(self.shape("λογος τινος ἀγαθου ὡς εἰσιν ἀγαθοι", ss06=True), "λόγος τινός ἀγαθοῦ ὡς εἰσίν ἀγαθοί")
        self.assertEqual(self.shape("λογῳ ἐστιν ἠ δ’ ὁς ὁ γ’ ἀνηρ τιμᾳς", ss02=True), "λογῳ ἐστιν ἠ δ’ ὁς ὁ γ’ ἀνηρ τιμᾳς")
        self.assertEqual(self.shape("λογῳ ἐστιν ἠ δ’ ὁς ὁ γ’ ἀνηρ τιμᾳς", ss08=True), "λογῳ ἐστιν ἠ δ’ ὁς ὁ γ’ ἀνηρ τιμᾳς")

    def test_gr_hq8_proclitic_ek_enclitic_chains_anastrophe_and_syntactic_guards(self):
        cases = [
            # Scoped proclitic ἐκ -> ἔκ before τε/γε/τ’/θ’/γ’ (keeps ἐκ τινῶν orthotone)
            ("ἐκ τε", "ἔκ τε"),
            ("ἐκ γε", "ἔκ γε"),
            ("ἐκ θ’", "ἔκ θ’"),
            ("εκ τε", "ἔκ τε"),
            ("ἐκ τινων", "ἐκ τινων"),
            # Elided enclitics θ’, μ’, ῥ’ and Ionic enclitic μευ
            ("ἀνθρωπος θ’ ὁς", "ἄνθρωπός θ’ ὅς"),
            ("πραγματα θ’ ἁ", "πράγματά θ’ ἅ"),
            ("εἰ θ’", "εἴ θ’"),
            ("δωκε μ’", "δῶκέ μ’"),
            ("εἰ μ’", "εἴ μ’"),
            ("εἰ ῥ’", "εἴ ῥ’"),
            ("ἀνθρωπος μευ", "ἄνθρωπός μευ"),
            ("και μευ", "καί μευ"),
            # Pass 4C throwback across retained iota subscript
            ("Μενελεῳ τε", "Μενέλεῴ τε"),
            # Pass 4C-3 Smyth §185 enclitic chains (guarded against accented followers)
            ("εἰ τις γ’", "εἴ τίς γ’"),
            ("εἰ τις θ’", "εἴ τίς θ’"),
            ("εἰ τις εἰσιν", "εἴ τίς εἰσιν"),
            ("εἰ τινι τις", "εἴ τινί τις"),
            ("εἰ  τις  γ’", "εἴ  τίς  γ’"),
            ("η σαρξ μου εστιν", "ἡ σάρξ μου ἐστίν"),
            # Pass 4B-3 Smyth §175 preposition anastrophe before punctuation (guarded against ..)
            ("περι.", "πέρι."),
            ("περι,", "πέρι,"),
            ("περι;", "πέρι;"),
            ("περι...", "περί..."),
            ("παρα.", "πάρα."),
            ("μετα.", "μέτα."),
            ("ἀπο,", "ἄπο,"),
            ("απο,", "ἄπο,"),
            ("ὑπο.", "ὕπο."),
            ("υπο.", "ὕπο."),
            ("περι του", "περὶ τοῦ"),
            # High-purity syntactic triggers: Πῇ/πῇ, Ἆρ’, ἦ μάλα, ὅτι εἰσί(ν), οἶδ’ ὅ
            ("Πῃ", "Πῇ"),
            (". πῃ", ". πῇ"),
            (", πῃ", ", πῇ"),
            ("πῃ δε", "πῇ δέ"),
            ("πῃ δη", "πῇ δή"),
            ("Ἀρ’", "Ἆρ’"),
            ("ἠ μαλα", "ἦ μάλα"),
            ("ὁτι εἰσιν", "ὅτι εἰσίν"),
            ("οἰδ’ ὁ", "οἶδ’ ὅ"),
            ("οἰδ’ ὁ λεγω", "οἶδ’ ὃ λέγω"),
        ]
        for text, expected in cases:
            with self.subTest(text=text):
                self.assertEqual(self.shape(text), expected)
        self.assertEqual(self.shape("ἐκ τε περι. Πῃ ἠ μαλα", ss02=True), "ἐκ τε περι. Πῃ ἠ μαλα")
        self.assertEqual(self.shape("ἐκ τε πῃ δε ἠ μαλα", ss08=True), "ἐκ τε πῃ δὲ ἠ μάλα")


if __name__ == "__main__":
    unittest.main()
