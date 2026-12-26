#!/usr/bin/env python3
"""Recompile the frozen Greek model without downloading the training corpora.

    git show 6e77804:dist/PolytonicGentium.ttf > /tmp/previous.ttf
    python scripts/rebuild_greek_font.py /tmp/previous.ttf

The pinned version matters because the order of the passes and the class numbers
are private to this build. Recover only the learned rules. The normal builder
regenerates all contextual processing, features, colours and composition.
"""
import argparse
import hashlib
import unicodedata
from pathlib import Path

from fontTools.ttLib import TTFont

if __package__:
    from .build_greek_font import GREEK_LOW, LOCK_PREFIX, compile_font
else:
    from build_greek_font import GREEK_LOW, LOCK_PREFIX, compile_font

SOURCE_SHA256 = "b289a7c8a6d94ce68eeb872bf32dd7fc4fc6153e660f17ae27b2f18dca8ca8aa"


def frozen_model(source):
    if hashlib.sha256(source.read_bytes()).hexdigest() != SOURCE_SHA256:
        raise ValueError("Expected the PolytonicGentium.ttf from 6e77804")
    font = TTFont(source, lazy=True)
    lookups = font["GSUB"].table.LookupList.Lookup
    cmap = font.getBestCmap()
    chars = {g: chr(cp) for cp, g in cmap.items()}
    n = len(GREEK_LOW)

    def inner(st):
        return st.ExtSubTable if hasattr(st, "ExtSubTable") else st

    def rules(index):
        subtables = lookups[index].SubTable
        for i, subtable in enumerate(subtables):
            for first, group in enumerate(inner(subtable).ChainSubClassSet):
                if group:
                    for rule in group.ChainSubClassRule:
                        yield first, rule
            subtables[i] = None  # release the compiled form as we go

    def context(classes):
        # 1 is the space, 52 the apostrophe. Other classes are initial/final or medial.
        return tuple("".join(" " if c in (1, 52) else GREEK_LOW[(c - 2) % n] for c in classes).split())

    # The first eight nonempty markers are locked accents in exact NT readings.
    markers = {lig.Component[0]: unicodedata.normalize("NFD", chars[lig.LigGlyph])[1:]
               for group in inner(lookups[84].SubTable[0]).ligatures.values() for lig in group}
    diacs = [""] + [(LOCK_PREFIX if i <= 8 else "") + markers[f"grk.d.{i:02}"] for i in range(1, 36)]
    nt = {"g_long": [], "g_3w": [], "g_2w": [], "g_1w": {}}
    elided, prev, nxt, lex = [], [], [], {}
    for index in range(54, 62):
        for first, rule in rules(index):
            word = "".join(GREEK_LOW[(c - 1) % n] for c in [first, *rule.Input])
            edits = [(r.SequenceIndex, diacs[r.LookupListIndex]) for r in reversed(rule.SubstLookupRecord)]
            if index == 61:
                lex[word] = (None, edits)
                continue
            if not edits:  # boundary guards of the one-word tier
                continue
            marks = tuple(d for _, d in edits)
            before, after = context(reversed(rule.Backtrack)), context(rule.LookAhead)
            if index == 60:
                nt["g_1w"][word] = marks
            elif index == 59:
                nxt.append((word, after[0], marks))
            elif index in (57, 58):
                (elided if index == 57 else prev).append((before[0], word, marks))
            else:
                tier = ("g_long", "g_3w", "g_2w")[index - 54]
                nt[tier].append(((before, word, after), marks))

    tokens = [""] + [pattern.format(c) for pattern in ("{}", "^{}", "{}$", "^{}$") for c in GREEK_LOW]
    char_tables = {}
    for index, name in enumerate(("5C", "4R", "4L", "3C", "3R", "3L", "2R", "2L"), 62):
        table = char_tables[name] = {}
        for first, rule in rules(index):
            key = tuple(tokens[c] for c in [*reversed(rule.Backtrack), first, *rule.LookAhead])
            table[key] = diacs[rule.SubstLookupRecord[0].LookupListIndex]
    fallback = inner(lookups[70].SubTable[0]).mapping
    for k, suffix in enumerate(("", ".L2", ".E", ".L1")):
        for i, c in enumerate(GREEK_LOW):
            glyphs = fallback[cmap[ord(c)] + suffix]
            char_tables.setdefault("1", {})[(tokens[1 + k * n + i],)] = markers[glyphs[1]] if len(glyphs) > 1 else ""
    font.close()
    return dict(diac_classes=diacs, char_tables=char_tables, pruned_lex=lex, elided_bigrams=elided,
                prev_bigrams=prev, next_bigrams=nxt, sblgnt=nt)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("--out", type=Path, default=Path("dist"))
    args = parser.parse_args()
    compile_font(Path("base/GentiumPlus-Regular.ttf"), frozen_model(args.source),
                 args.out / "PolytonicGentium.ttf", args.out / "PolytonicGentium.woff2")
