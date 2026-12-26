#!/usr/bin/env python3
"""Measure robustness to alternative inputs on the SBLGNT and held-out Greek.

    git show 6e77804:dist/PolytonicGentium.ttf > data/old-grc.ttf
    python scripts/eval_greek_variants.py --font data/old-grc.ttf
    python scripts/eval_greek_variants.py
    python scripts/eval_greek_variants.py --sentences data/greek_ud_proiel_test.txt

Use the same word counting as eval_greek_font.py. SBLGNT is a training edition,
so results on it measure reproduction. Pass a held-out file to test other texts.
"""
import argparse
import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path

from eval_greek_font import extract_greek_words, strip_diacritics
from eval_greek_partial import lost_mark, shaper, strip_pitch


def evaluate(path, font, sentences=False):
    font_hash, shape = shaper(font)
    scores = defaultdict(Counter)
    data = path.read_bytes()
    for line in data.decode().splitlines():
        if not line.strip():
            continue
        gold = line if sentences else line.split("\t", 1)[1]
        # Compare spelling like for like. The σ variant must still have σ in
        # its output, and only the stress marks are missing from the partial input.
        medial = gold.replace("ς", "σ")
        for mode, text, target in (
            ("as_printed", gold, gold),
            ("partial", strip_pitch(gold), gold),
            ("medial_sigma", strip_diacritics(medial), medial),
        ):
            words = extract_greek_words(target)
            given = extract_greek_words(text)
            if [w for w, _ in given] != [w for w, _ in words]:
                raise ValueError(f"Unaligned Greek input for {mode} on {gold!r}")
            got = shape(text, words)
            exact = sum(want == actual for (_, want), actual in zip(words, got))
            row = scores[mode]
            row["words"] += len(words)
            row["words_exact"] += exact
            row["lines"] += 1
            row["lines_exact"] += exact == len(words)
            row["conflicts"] += sum(lost_mark(kept, actual) for (_, kept), actual in zip(given, got))
    if not scores:
        raise ValueError(f"No lines in {path}")
    return {"source_sha256": hashlib.sha256(data).hexdigest(), "font_sha256": font_hash, "scores": scores}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--sentences", type=Path, help="one sentence per line")
    source.add_argument("--sblgnt", type=Path, default=Path("data/sblgnt_verses.tsv"))
    parser.add_argument("--font", type=Path, default=Path("dist/PolytonicGentium.ttf"))
    args = parser.parse_args()
    print(json.dumps(evaluate(args.sentences or args.sblgnt, args.font, sentences=bool(args.sentences)), indent=2))
