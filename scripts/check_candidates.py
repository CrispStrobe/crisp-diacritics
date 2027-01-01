"""Check both desktop and web variants before publishing release files."""
from pathlib import Path
import unicodedata

from fontTools.ttLib import TTFont
import uharfbuzz as hb

import eval_hebrew_font as H
import eval_greek_font as G
from compare_arabic import load, meter


def check(family):
    path = Path('dist') / (family + '.ttf')
    tt = TTFont(path, lazy=True)
    web = TTFont(path.with_suffix('.woff2'), lazy=True)
    if tt.reader['GSUB'] != web.reader['GSUB']:
        raise ValueError(family + ' desktop and web GSUB differ')
    font = hb.Font(hb.Face(hb.Blob(path.read_bytes())))
    if family == 'NiqqudNoto':
        samples = [('לשון', 'לָשׁוֹן'), ('לשון הכתוב', 'לְשׁוֹן הַכָּתוּב'),
                   ('על מנת', 'עַל מְנָת'), ('ענין זה', 'עִנְיָן זֶה'),
                   ('בענין זה', 'בְּעִנְיָן זֶה'), ('ענין הדבר', 'עִנְיַן הַדָּבָר'),
                   ('משה', 'מֹשֶׁה'), ('שלש', 'שָׁלֹשׁ'),
                   ('והוא אמרו', 'וְהוּא אָמְרוֹ'), ('הצרך לומר', 'הֻצְרַךְ לוֹמַר'),
                   ('ויש מפרשים', 'וְיֵשׁ מְפָרְשִׁים'), ('משמע לן', 'מַשְׁמַע לָן'),
                   ('ספר הכתוב', 'סִפֵּר הַכָּתוּב'), ('והנכון בעיני', 'וְהַנָּכוֹן בְּעֵינַי')]
        shape, mapping = H.shape_to_vocalized, H.build_glyph_to_niqqud(tt)
    elif family == 'PolytonicGentium':
        samples = [('ου,', 'οὔ,'), ('αρ’ ου', 'ἆρ’ οὐ'), ('εαν η', 'ἐὰν ᾖ'),
                   ('ειη αν η ψυχη', 'εἴη ἂν ἡ ψυχή'), ('ου λογος', 'οὐ λόγος'),
                   ('ψυχῃ', 'ψυχῇ'), ('αὑτη', 'αὕτη'), ('δ’ ἐστιν', 'δ’ ἐστίν'),
                   ('εἰ.', 'εἶ.'), ('εἰ...', 'εἰ...'), ('Τις', 'Τίς'),
                   ('ἑτερᾳ', 'ἑτέρᾳ'), ('μοιρᾳ', 'μοίρᾳ'), ('οἱῳ', 'οἵῳ'),
                   ('ὠν δε', 'ὢν δέ'), ('πρῳ', 'πρῴ'),
                   ('δε εἱς', 'δὲ εἷς'), ('αὐτῃ δε', 'αὐτῇ δέ'), ('ἑτερᾳ τε', 'ἑτέρᾳ τε'),
                   ('ἐρωτᾳ', 'ἐρωτᾷ'), ('ὁρῳ', 'ὅρῳ'),
                   ('λογῳ ἐστιν', 'λόγῳ ἐστίν'), ('λογος τινος', 'λόγος τινός'),
                   ('λογος, εἰσιν ἀγαθοι.', 'λόγος, εἰσὶν ἀγαθοί.'),
                   ('ἠ δ’ ὁς', 'ἦ δ’ ὅς'), ('ὁ γ’ ἀνηρ', 'ὅ γ’ ἀνήρ'),
                   ('οἱον τ’ ἐστιν', 'οἷόν τ’ ἐστίν'), ('τιμᾳς', 'τιμᾷς')]
        shape, mapping = G.shape_to_polytonic, G.build_glyph_to_char(tt)
    else:
        new = load(path)
        old = load(Path('third_party/poetry-kitab/PoetryKitab.ttf'))
        halves = ['قِفَا نَبْكِ مِنْ ذِكْرَى حَبِيبٍ وَمَنْزِلِ', 'بِسِقْطِ اللِّوَى بَيْنَ الدَّخُولِ فَحَوْمَلِ']
        standard = '   '.join(halves)
        if meter(new, ' # '.join(halves)) != meter(old, standard):
            raise ValueError('Metre changed across equivalent separators')
        return
    for text, expected in samples:
        result = shape(font, tt.getGlyphOrder(), mapping, text, {})
        if unicodedata.normalize('NFC', result) != unicodedata.normalize('NFC', expected):
            raise ValueError((text, expected, result))


if __name__ == '__main__':
    for family in ['PolytonicGentium', 'NiqqudNoto', 'CrispArud']:
        check(family)
