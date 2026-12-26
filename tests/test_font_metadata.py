"""Check the metadata visible to font menus in the published files."""

import sys
import unittest
from pathlib import Path

from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.font_metadata import FEATURES, PALETTES, VERSIONS, finalize_font  # noqa: E402

FONTS = [
    ("hebrew", "NiqqudNoto", "NotoSerifHebrew.ttf"),
    ("greek", "PolytonicGentium", "GentiumPlus-Regular.ttf"),
]


def stylistic_sets(font):
    return {
        r.FeatureTag: r.Feature.FeatureParams
        for r in font["GSUB"].table.FeatureList.FeatureRecord
        if r.FeatureTag.startswith("ss")
    }


class FontMetadataTest(unittest.TestCase):
    def assert_label(self, names, name_id, expected):
        self.assertTrue(256 <= name_id < 32768)
        for platform in ((1, 0, 0), (3, 1, 0x409)):
            self.assertEqual(names.getName(name_id, *platform).toUnicode(), expected)

    def test_published_names_and_palettes(self):
        for language, family, original in FONTS:
            with TTFont(ROOT / "base" / original, lazy=True) as base:
                for ext in ("ttf", "woff2"):
                    with self.subTest(font=family, ext=ext), TTFont(
                        ROOT / "dist" / f"{family}.{ext}", lazy=True
                    ) as font:
                        self.check_metadata(font, base, language)

    def check_metadata(self, font, base, language):
        names = font["name"]
        for name_id in (0, 8, 9, 13, 14):  # Copyright, manufacturer, designer, license and URL.
            self.assertEqual(names.getDebugName(name_id), base["name"].getDebugName(name_id))
        version = VERSIONS[language]
        self.assertGreater(font["head"].fontRevision, base["head"].fontRevision)
        self.assertEqual(f'{font["head"].fontRevision:.3f}', version)
        for platform in ((1, 0, 0), (3, 1, 0x409)):
            postscript = names.getName(6, *platform).toUnicode()
            self.assertEqual(names.getName(3, *platform).toUnicode(), f"{version};CRSP;{postscript}")
            self.assertEqual(names.getName(5, *platform).toUnicode(), f"Version {version}")

        features = stylistic_sets(font)
        for tag, title in FEATURES[language].items():
            self.assertEqual(features[tag].Version, 0)
            self.assert_label(names, features[tag].UINameID, title)
        for tag, params in stylistic_sets(base).items():
            self.assertEqual(params.UINameID, features[tag].UINameID)
            self.assertEqual(names.getDebugName(params.UINameID), base["name"].getDebugName(params.UINameID))

        cpal = font["CPAL"]
        self.assertEqual(cpal.version, 1)
        self.assertEqual(cpal.numPaletteEntries, 1)
        self.assertEqual([palette[0].hex() for palette in cpal.palettes], [
            "#2563EBFF", "#111827FF", "#F3F4F6FF", "#D97706FF", "#059669FF", "#88B9FFFF",
        ])
        self.assertEqual(cpal.paletteTypes, [1, 1, 2, 3, 3, 2])
        for i, (title, _) in enumerate(PALETTES):
            self.assert_label(names, cpal.paletteLabels[i], title)
        self.assert_label(names, cpal.paletteEntryLabels[0], "Diacritics")

    def test_repeated_builds_do_not_accumulate_names_or_palettes(self):
        for language, family, _ in FONTS:
            with self.subTest(font=family), TTFont(ROOT / "dist" / f"{family}.ttf", lazy=True) as font:
                before = [font.getTableData(tag) for tag in ("CPAL", "name")]
                finalize_font(font, language)
                self.assertEqual([font.getTableData(tag) for tag in ("CPAL", "name")], before)


if __name__ == "__main__":
    unittest.main()
