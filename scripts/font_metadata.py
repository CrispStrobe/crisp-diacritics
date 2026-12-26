"""Desktop-readable feature and palette names for the two Crisp font builds."""

from fontTools.colorLib.builder import ColorPaletteType
from fontTools.ttLib.tables.C_P_A_L_ import Color
from fontTools.ttLib.tables.otTables import FeatureParamsStylisticSet


VERSIONS = {"hebrew": "2.006", "greek": "6.104"}
FEATURES = {
    "hebrew": {
        "ss01": "Vowels and shin/sin dots",
        "ss02": "Hide all niqqud",
        "ss03": "Point known words only",
        "ss04": "Leave the divine name unpointed",
        "ss05": "Dagesh, mappiq and shin/sin dots only",
        "ss06": "Mishnah readings",
    },
    "greek": {
        "ss02": "Hide pitch accents",
        "ss03": "Hide all polytonic marks",
        "ss06": "Use acute instead of grave",
        "ss08": "Complete bare words only",
    },
}
LIGHT = ColorPaletteType.USABLE_WITH_LIGHT_BACKGROUND
DARK = ColorPaletteType.USABLE_WITH_DARK_BACKGROUND
PALETTES = [
    ("Writing-Aid Blue", LIGHT),
    ("Black Ink", LIGHT),
    ("White Ink", DARK),
    ("Amber", LIGHT | DARK),
    ("Emerald", LIGHT | DARK),
    ("Sky Blue", DARK),
]


def finalize_font(font, language):
    """Update an assembled TTFont in place before saving the TTF and exporting GSUB."""
    version = VERSIONS[language]
    names = font["name"]
    postscript = names.getDebugName(6)
    font["head"].fontRevision = float(version)
    for platform in [(3, 1, 0x409), (1, 0, 0)]:
        names.setName(f"{version};CRSP;{postscript}", 3, *platform)
        names.setName(f"Version {version}", 5, *platform)

    def label(text):
        # Reuse IDs in incremental builds and avoid standard name IDs.
        return names.addMultilingualName({"en": text}, minNameID=256)

    for record in font["GSUB"].table.FeatureList.FeatureRecord:
        title = FEATURES[language].get(record.FeatureTag)
        if title:
            params = FeatureParamsStylisticSet()
            params.Version = 0
            params.UINameID = label(title)
            # With lazy=True, a first read could otherwise overwrite our new value.
            record.Feature.ensureDecompiled()
            record.Feature.FeatureParams = params

    cpal = font["CPAL"]
    if cpal.numPaletteEntries != 1 or len(cpal.palettes) not in (5, 6):
        raise ValueError("Expected five or six single-color mark palettes")
    cpal.version = 1
    # Indices 0 through 4 are part of the published font API.
    cpal.palettes[5:] = [[Color.fromHex("#88B9FF")]]
    cpal.paletteTypes = [flags.value for _, flags in PALETTES]
    cpal.paletteLabels = [label(title) for title, _ in PALETTES]
    cpal.paletteEntryLabels = [label("Diacritics")]
