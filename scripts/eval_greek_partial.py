#!/usr/bin/env python3
"""Compare polytonic completion from two inputs on Clement of Alexandria (PG 9).

    git show 6e77804:dist/PolytonicGentium.ttf > data/old-grc.ttf
    python scripts/eval_greek_partial.py --baseline data/old-grc.ttf

Uses the pinned text, segmentation and scoring exclusions of eval_corpora.py fathers.
All rows use the Greek tokenization of fathers, omitting multi-letter ALL-CAPS words.
"marked" excludes words with no marks in the edition. "pitch" further requires
a pitch accent in the edition. "partial" removes only acute, grave and circumflex.
"both" restricts the score to words with a pitch mark removed AND a mark retained.
"A conflict" means at least one supplied mark is absent on its original letter.
"""
import argparse
import hashlib
import json
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path

import uharfbuzz as hb
from fontTools.ttLib import TTFont

import eval_greek_font as G
from eval_corpora import FATHERS, fathers_sentences

PITCH = dict.fromkeys((0x0300, 0x0301, 0x0342))


def shaper(path, *, script=None, features=None):
    data = path.read_bytes()
    font = hb.Font(hb.Face(hb.Blob(data)))
    with TTFont(path, lazy=True) as tt:
        order, cmap = tt.getGlyphOrder(), G.build_glyph_to_char(tt)

    def shape(text, words):
        got = G.extract_greek_words(G.shape_to_polytonic(font, order, cmap, text, features=features, script=script))
        if [w for w, _ in got] != [w for w, _ in words]:
            raise ValueError(f"Unaligned Greek words in {path} on {text!r}")
        return [d for _, d in got]

    return hashlib.sha256(data).hexdigest(), shape


def strip_pitch(text):
    decomp = unicodedata.normalize("NFD", text)
    return unicodedata.normalize("NFC", decomp.translate(PITCH))


def evaluate(data, font, baseline):
    sentences = fathers_sentences(data)  # includes the SHA-256 check
    current_hash, current = shaper(font)
    old_hash, old = shaper(baseline) if baseline else (None, None)
    scores = defaultdict(lambda: defaultdict(Counter))
    total = supplied = conflicts = old_conflicts = 0
    for sentence in sentences:
        gold = unicodedata.normalize("NFC", sentence)
        words = G.extract_greek_words(gold)
        total += len(words)
        retained = [(word, G.strip_pitch_accents(marks)) for word, marks in words]
        partial = strip_pitch(gold)
        if G.extract_greek_words(partial) != retained:
            raise ValueError(f"Pitch removal also changed retained marks in {gold!r}")
        for mode, text in (("bare", G.strip_diacritics(gold)), ("partial", partial)):
            got = current(text, words)
            before = old(text, words) if old else None
            for i, (_, wanted) in enumerate(words):
                if not any(wanted):
                    continue
                kept = retained[i][1]
                if mode == "partial" and any(kept):
                    supplied += 1
                    conflicts += lost_mark(kept, got[i])
                    if old:
                        old_conflicts += lost_mark(kept, before[i])
                exact = got[i] == wanted
                normalized = G.normalize_grave_to_acute(got[i]) == G.normalize_grave_to_acute(wanted)
                for group, include in (("marked", True), ("pitch", kept != wanted),
                                       ("both", any(kept) and kept != wanted)):
                    if not include:
                        continue
                    row = scores[group][mode]
                    row["words"] += 1
                    row["exact"] += exact
                    row["grave_as_acute"] += normalized
                    if old:
                        was_exact = before[i] == wanted
                        row["baseline_exact"] += was_exact
                        row["baseline_grave_as_acute"] += (
                            G.normalize_grave_to_acute(before[i]) == G.normalize_grave_to_acute(wanted)
                        )
                        row["improvements"] += exact and not was_exact
                        row["regressions"] += was_exact and not exact
                        row["changed"] += got[i] != before[i]
    for modes in scores.values():
        for row in modes.values():
            for key in ("exact", "grave_as_acute", "baseline_exact", "baseline_grave_as_acute"):
                if key in row:
                    row[key + "_pct"] = round(100 * row[key] / row["words"], 3)
    return {
        "corpus": FATHERS[0], "sha256": FATHERS[1], "font_sha256": current_hash,
        "baseline_sha256": old_hash, "sentences": len(sentences), "words": total,
        "excluded_unmarked": total - scores["marked"]["bare"]["words"], "scores": scores,
        "words_with_supplied_marks": supplied, "conflicts": conflicts,
        "baseline_conflicts": old_conflicts if old else None,
    }


def lost_mark(kept, prediction):
    return any(mark not in got for original, got in zip(kept, prediction) for mark in original)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=Path("data"))
    parser.add_argument("--font", type=Path, default=Path("dist/PolytonicGentium.ttf"))
    parser.add_argument("--baseline", type=Path)
    args = parser.parse_args()
    print(json.dumps(evaluate(args.data, args.font, args.baseline), indent=2))
