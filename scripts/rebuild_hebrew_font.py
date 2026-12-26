#!/usr/bin/env python3
"""Recompile the frozen Hebrew model from 6e77804 without downloading any training data.

    git show 6e77804:dist/NiqqudNoto.ttf > /tmp/previous.ttf
    python scripts/rebuild_hebrew_font.py /tmp/previous.ttf

Only the learned rules are read back. The normal builder regenerates the glyphs,
class definitions, mark protection, abbreviations, stylistic sets and palettes.
The pin matters: lookup numbers and class conventions are internal to that build.
"""

import argparse
import hashlib
from pathlib import Path

from fontTools.ttLib import TTFont

if __package__:
    from .build_hebrew_font import HEB_LETTERS, compile_font
else:
    from build_hebrew_font import HEB_LETTERS, compile_font

SOURCE_SHA256 = "a14242a9ca3b4e00b24c62c00c66d39c0460237faa580876eff89a493408085b"


def frozen_model(source):
    if hashlib.sha256(source.read_bytes()).hexdigest() != SOURCE_SHA256:
        raise ValueError("Expected the NiqqudNoto.ttf from 6e77804")
    font = TTFont(source, lazy=True)
    lookups = font["GSUB"].table.LookupList.Lookup
    cmap = font.getBestCmap()
    chars = {g: chr(cp) for cp, g in cmap.items()}
    letters = HEB_LETTERS
    n = len(letters)

    def points(sequence):
        return "".join(chars[g] for g in sequence[1:])

    def inner(st):
        return st.ExtSubTable if hasattr(st, "ExtSubTable") else st

    def rules(index):
        # Drop each subtable after use, rather than holding all 440k+ rules twice.
        subtables = lookups[index].SubTable
        for i, subtable in enumerate(subtables):
            for first, group in enumerate(inner(subtable).ChainSubClassSet):
                if group:
                    for rule in group.ChainSubClassRule:
                        yield first, rule
            subtables[i] = None

    def context(classes):
        # 1 is the separator, 2..28 the boundary letters, 29..55 the rest.
        return tuple("".join(" " if c == 1 else letters[(c - 2) % n] for c in classes).split())

    alef = cmap[ord("א")]
    diacs = [""] + [points(inner(lk.SubTable[0]).mapping[alef]) for lk in lookups[1:66]]
    tanakh = {"t_long": [], "t_3w": [], "t_2w": [], "t_1w": {}}
    prev, nxt, lex = [], [], {}
    for index in range(84, 90):
        for first, rule in rules(index):
            word = "".join(letters[(c - 1) % n] for c in [first, *rule.Input])
            edits = [(r.SequenceIndex, diacs[r.LookupListIndex]) for r in reversed(rule.SubstLookupRecord)]
            if index == 89:
                # The builder uses only differences from the character prediction.
                lex[word] = (None, edits)
                continue
            marks = tuple(d for _, d in edits)
            before, after = context(reversed(rule.Backtrack)), context(rule.LookAhead)
            if index == 87:
                prev.append((before[0], word, marks))
            elif index == 88:
                nxt.append((word, after[0], marks))
            else:
                tier = ("t_long", "t_3w", "t_2w")[index - 84]
                tanakh[tier].append(((before, word, after), marks))

    # Context classes distinguish medial, initial, final and single-letter forms.
    tokens = [""] + [pattern.format(c) for pattern in ("{}", "^{}", "{}$", "^{}$") for c in letters]
    char_tables = {}
    for index, name in enumerate(("5C", "4R", "4L", "3C", "3R", "3L", "2R", "2L"), 91):
        table = char_tables[name] = {}
        for first, rule in rules(index):
            key = tuple(tokens[c] for c in [*reversed(rule.Backtrack), first, *rule.LookAhead])
            table[key] = diacs[rule.SubstLookupRecord[0].LookupListIndex]
    fallback = inner(lookups[99].SubTable[0]).mapping
    char_tables["1"] = {
        (tokens[1 + k * n + i],): points(fallback[cmap[ord(c)] + suffix])
        for k, suffix in enumerate(("", ".L2", ".E", ".L1")) for i, c in enumerate(letters)
    }
    font.close()
    return dict(diac_classes=diacs, char_tables=char_tables, pruned_lex=lex,
                prev_bigrams=prev, next_bigrams=nxt, tanakh=tanakh)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("--out", type=Path, default=Path("dist"))
    args = parser.parse_args()
    compile_font(Path("base/NotoSerifHebrew.ttf"), frozen_model(args.source),
                 args.out / "NiqqudNoto.ttf", args.out / "NiqqudNoto.woff2")
