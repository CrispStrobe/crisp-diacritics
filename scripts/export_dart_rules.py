#!/usr/bin/env python3
"""Export the rules of the fonts in dist/ for the Dart package, and test texts with what HarfBuzz makes of them.

The Dart package runs the GSUB rules on text itself, so that an editor can write the points and accents into a
document where the font only shows them. A rules file is XZ-compressed and holds:

    "CDR1", length of the header (uint32, big endian), header (JSON), the GSUB table of the font

The header names the lookups to run in order, those that belong to an option of the Dart class, the glyph of each
character, the glyphs that are marks, and what the marker glyphs of the Greek font stand for.

The Arabic rules are those of Tashkeel Kitab by ieasybooks, see third_party/README.md.
"""

import argparse
import json
import lzma
import random
import struct
import sys
import unicodedata
from pathlib import Path

from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

# Everything else is one unknown character to the rules.
CHARACTERS = [(0x20, 0x17F), (0x2B0, 0x3FF), (0x590, 0x6FF), (0x1F00, 0x1FFF), (0x2000, 0x206F), (0x27E8, 0x27E9)]


TASHKEEL = "third_party/tashkeel-kitab/TashkeelKitab.ttf"

ARABIC = [
    "بسم الله الرحمن الرحيم", "الحمد لله رب العالمين", "قل هو الله أحد", "الله لا إله إلا هو الحي القيوم",
    "إنا أعطيناك الكوثر", "ذهب الولد إلى المدرسة في الصباح", "كتب الطالب الدرس على السبورة",
    "تقع مدينة دمشق في جنوب غرب سوريا", "أعلنت الحكومة عن خطة جديدة لتطوير التعليم", "قرأت كتابا مفيدا عن تاريخ العرب",
    "لم يذهب الرجل إلى عمله اليوم", "إن العلم نور والجهل ظلام", "في سنة 1999 زار الوفد القاهرة، ثم عاد.",
    "مرحبا بكم", "السلام عليكم ورحمة الله وبركاته", "هذا بيت كبير", "قال: من أنت؟", "",
]


def inner(lookup):
    return [s.ExtSubTable if s.LookupType == 7 else s for s in lookup.SubTable]


# The stylistic sets that the Dart package offers as options
OPTIONS = {
    "hebr": {"knownWordsOnly": "ss03", "divineNameBare": "ss04", "mishnah": "ss06"},
    "grek": {"acuteForGrave": "ss06", "bareWordsOnly": "ss08"},
    "arab": {},
}


def export(font_path: Path, script: str, out: Path):
    # Copy GSUB as bytes. Leave the large context rule sets packed.
    font = TTFont(font_path, lazy=True)
    raw = font.reader["GSUB"]
    gsub = font["GSUB"].table
    gmap = font.getReverseGlyphMap()
    cmap = font.getBestCmap()
    lookups = gsub.LookupList.Lookup
    ccmp = next(f for f in gsub.FeatureList.FeatureRecord if f.FeatureTag == "ccmp").Feature.LookupListIndex

    # Our lookups stand first. The one that turns the temporary glyphs back ends them; after it the Hebrew font
    # hides a second shin dot, and the Greek font composes the letters, which the Dart code does by itself.
    temporary = next(g for g in gmap if g.endswith(".DM"))
    end = next(
        n for n, i in enumerate(ccmp)
        if lookups[i].LookupType in (1, 7)
        and (lookups[i].LookupType == 1 or lookups[i].SubTable[0].ExtensionLookupType == 1)
        and temporary in inner(lookups[i])[0].mapping
    )
    marker_text = {}
    if script == "grek":
        chars = {g: chr(cp) for cp, g in cmap.items() if 0x370 <= cp <= 0x3FF or 0x1F00 <= cp <= 0x1FFF}
        for first, ligatures in inner(lookups[ccmp[end + 1]])[0].ligatures.items():
            for ligature in ligatures:
                marks = unicodedata.normalize("NFD", chars[ligature.LigGlyph])[1:]
                marker_text.setdefault(ligature.Component[0], marks)
                assert marker_text[ligature.Component[0]] == marks
        main = ccmp[: end + 1]
    elif script == "hebr":
        main = ccmp[: end + 2]
    else:
        main = ccmp[: end + 1]
    features = {f.FeatureTag: f.Feature.LookupListIndex for f in gsub.FeatureList.FeatureRecord}

    classes = font["GDEF"].table.GlyphClassDef.classDefs
    header = {
        "script": script,
        "glyphs": len(font.getGlyphOrder()),
        "lookups": main,
        "options": {name: features[tag] for name, tag in OPTIONS[script].items()},
        "characters": {cp: gmap[g] for cp, g in sorted(cmap.items()) if any(a <= cp <= b for a, b in CHARACTERS)},
        "marks": sorted(gmap[g] for g, c in classes.items() if c == 3),
        "markers": {gmap[g]: text for g, text in marker_text.items()},
        "blank": gmap[{"grek": "grk.blank", "hebr": "niqqud.blank", "arab": ".null"}[script]],
    }
    head = json.dumps(header, separators=(",", ":"), ensure_ascii=True).encode()
    data = b"CDR1" + struct.pack(">I", len(head)) + head + raw
    packed = lzma.compress(data, format=lzma.FORMAT_XZ, check=lzma.CHECK_CRC32, preset=9 | lzma.PRESET_EXTREME)
    out.write_bytes(packed)
    print(f"{out.name}: {len(main)} lookups, {len(data) / 1e6:.1f} MB, packed {len(packed) / 1e6:.2f} MB")


def fixtures(out: Path):
    """Texts and what the fonts make of them. Sources: the corpora in data/, see README.md."""
    import uharfbuzz as hb

    from scripts.eval_greek_font import build_glyph_to_char, shape_to_polytonic
    from scripts.eval_hebrew_font import build_glyph_to_niqqud, shape_to_vocalized

    def load(name):
        path = ROOT / "dist" / name
        font = TTFont(path)
        return font, hb.Font(hb.Face(hb.Blob(path.read_bytes())))

    def lines(name, count, column=-1):
        rows = [r.split("\t")[column] for r in (ROOT / "data" / name).read_text().splitlines() if r.strip()]
        return random.Random(7).sample(rows, count)

    def bare(text, keep=()):
        nfd = unicodedata.normalize("NFD", text)
        return unicodedata.normalize("NFC", "".join(c for c in nfd if unicodedata.category(c) != "Mn" or c in keep))

    def half(text):
        """Without the marks of every second word, as while one is writing."""
        return " ".join(bare(w) if i % 2 else w for i, w in enumerate(text.split(" ")))

    result = {}
    font, shaper = load("NiqqudNoto.ttf")
    glyphs, order = build_glyph_to_niqqud(font), font.getGlyphOrder()
    texts = ["רש״י אמר: ר׳ עקיבא", 'רש"י', "שׁלום שׂרה", "כ״ג", "וכו׳", "hello שלום 123", ""]
    texts += [bare(t) for t in lines("wlc_tanakh.tsv", 150, 1)]
    texts += [bare(t) for t in lines("hebrew_classical_test.txt", 60) + lines("hebrew_dicta_test.txt", 40)]
    texts += [half(t) for t in lines("wlc_tanakh.tsv", 40, 1)]
    result["hebrew"] = [
        [t, unicodedata.normalize("NFC", shape_to_vocalized(shaper, order, glyphs, t))] for t in texts
    ]
    font, shaper = load("PolytonicGentium.ttf")
    glyphs, order = build_glyph_to_char(font), font.getGlyphOrder()
    texts = ["ανθρωπος τις", "δωρον μου", "Α. ιβʹ ΚΑΤΑ ΙΩΑΝΝΗΝ", "ο λογος (ο ανθρωπος)", "ἐν αρχη ην ο λογος", ""]
    texts += [bare(t) for t in lines("sblgnt_verses.tsv", 150, 1)]
    texts += [bare(t)[:300] for t in lines("greek_perseus_test.txt", 100)]
    texts += [half(t) for t in lines("sblgnt_verses.tsv", 40, 1)]
    texts += [unicodedata.normalize("NFD", half(t)) for t in lines("sblgnt_verses.tsv", 10, 1)]
    result["greek"] = [
        [t, unicodedata.normalize("NFC", shape_to_polytonic(shaper, order, glyphs, t))] for t in texts
    ]
    # Tashkeel Kitab names its glyphs after their characters. Its own lookups run alone here: the font takes the
    # hamza off its letter afterwards.
    path = ROOT / TASHKEEL
    font, shaper = TTFont(path), hb.Font(hb.Face(hb.Blob(path.read_bytes())))
    order, cmap = font.getGlyphOrder(), {g: chr(cp) for cp, g in font.getBestCmap().items()}
    off = {t: False for t in ("init", "medi", "fina", "isol", "rlig", "liga", "calt", "mark", "mkmk", "curs", "kern")}

    def arabic(text):
        buffer = hb.Buffer()
        buffer.add_str(text)
        buffer.direction, buffer.script, buffer.language = "rtl", "Arab", "ar"
        hb.shape(shaper, buffer, off)
        return "".join(cmap[order[g.codepoint]] for g in reversed(buffer.glyph_infos))

    texts = ARABIC + [half(" ".join(t.split())) for t in map(arabic, ARABIC)]
    result["arabic"] = [[t, unicodedata.normalize("NFC", arabic(t))] for t in texts]
    out.write_text(json.dumps(result, ensure_ascii=False, indent=0) + "\n")
    print(f"{out.name}: {sum(map(len, result.values()))} texts")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--no-fixtures", action="store_true", help="only the rules; needs no corpora")
    parser.add_argument("--prose-output", type=Path, help="only export the trial prose font for the playground")
    args = parser.parse_args()
    if args.prose_output:
        desktop = ROOT / "dist" / "CrispTashkeelProse.ttf"
        web = desktop.with_suffix(".woff2")
        # Export the same shaping rules the browser actually previews.
        with TTFont(desktop, lazy=True) as a, TTFont(web, lazy=True) as b:
            for tag in ("GSUB", "GDEF", "cmap", "GPOS"):
                if a.getTableData(tag) != b.getTableData(tag):
                    raise ValueError(f"Prose TTF/WOFF2 mismatch in {tag}")
        export(desktop, "arab", args.prose_output)
        return
    assets = ROOT / "dart" / "lib" / "assets"
    assets.mkdir(parents=True, exist_ok=True)
    export(ROOT / "dist" / "NiqqudNoto.ttf", "hebr", assets / "hebrew.cdr")
    export(ROOT / "dist" / "PolytonicGentium.ttf", "grek", assets / "greek.cdr")
    export(ROOT / TASHKEEL, "arab", assets / "arabic.cdr")
    if not args.no_fixtures:
        fixtures(ROOT / "dart" / "test" / "fixtures" / "shaped.json")


if __name__ == "__main__":
    main()
