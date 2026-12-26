#!/usr/bin/env python3
"""Compare the released fonts on five individually pinned CrispFolio TEIs.

    git show 22dc600:dist/PolytonicGentium.ttf > data/old-grc.ttf
    python scripts/eval_greek_tei.py --download --baseline data/old-grc.ttf

Only Greek edition paragraphs count. Exclude headings, notes and embedded
translations. Count each work once. No reference texts enter the font build.
"""
import argparse
import hashlib
import json
import sys
import unicodedata
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path
from urllib.request import urlopen

from eval_greek_works import evaluate, shaper, split_sentences
from eval_greek_font import strip_diacritics, normalize_grave_to_acute

REV = "4c501792dc9a6e490cbaadece3b3f7f933774e95"
HUB = "https://huggingface.co/datasets/cstr/crispfolio-sources/resolve/" + REV
DIONYSIUS = "dionysius-the-areopagite"
WORKS = [
    (DIONYSIUS, "mystical-theology", "399cb16c9bcad668567bff4b1fd7c22f828fee04037d8a9d6f7ab4ffa802ac8a"),
    (DIONYSIUS, "on-the-divine-names", "4c6681b651c66e0aa162167b6efff94a36c3ecc012127d1f27c7d868fa9faa4e"),
    (DIONYSIUS, "the-celestial-hierarchy", "977a14172976fcb5b37feebb8a95ef50e7b578e25db1f934820ada8ceaf35a18"),
    ("proclus", "elementatio-theologica-proclus", "e5557ba3ed23191a2ef12b68ba4b96987f0ccf990cceaaa46caed298a4dbf297"),
    ("proclus", "proclus-in-platonis-cratylum", "8ef852cc806e8300f3918e536e75e0f2b165a7b55faff65b1c241b747976c1aa"),
]


def sentences(xml):
    def content(node):
        kind = node.tag.split("}")[-1]
        if kind in {"note", "del", "foreign", "head"}:
            return
        if kind == "lb" and node.get("break") != "no":
            yield " "
        yield node.text or ""
        for child in node:
            yield from content(child)
            yield child.tail or ""

    root = ET.fromstring(xml)
    for div in root.findall('.//{*}body//{*}div[@type="edition"]'):
        if div.get("{http://www.w3.org/XML/1998/namespace}lang") != "grc":
            continue
        for p in div.findall("{*}p"):
            yield from split_sentences("".join(content(p)))


def source_bytes(path, url, expected, download):
    if path.exists():
        data = path.read_bytes()
    elif download:
        with urlopen(url, timeout=90) as response:
            data = response.read()
    else:
        raise FileNotFoundError(f"{path} missing. Use --download to fetch the reference texts.")
    if hashlib.sha256(data).hexdigest() != expected:
        raise ValueError(f"{path} differs from the pinned TEI")
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
    return data


def spell(word, marks):
    return unicodedata.normalize("NFC", "".join(c + m for c, m in zip(word, marks, strict=True)))


def diagnose(lines, shape):
    """Count frequent bare-input errors without storing any passages."""
    errors = Counter()
    grave = 0

    def observe(text, words):
        nonlocal grave
        predicted = shape(text, words)
        # evaluate() reuses the first result when both inputs are the same.
        if strip_diacritics(text) == text:
            for (word, wanted), got in zip(words, predicted, strict=True):
                if wanted != got:
                    errors[(spell(word, wanted), spell(word, got))] += 1
                    grave += normalize_grave_to_acute(wanted) == normalize_grave_to_acute(got)
        return predicted

    row = evaluate(lines, observe)
    if sum(errors.values()) != row["words"] - row["bare_exact"]:
        raise ValueError("Bare-input error counts disagree")
    row["grave_acute_only"] = grave
    row["common_bare_errors"] = [
        {"reference": source, "prediction": predicted, "count": n}
        for (source, predicted), n in errors.most_common(6)
    ]
    return row


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=Path("data/greek-tei"))
    parser.add_argument("--download", action="store_true")
    parser.add_argument("--font", type=Path, default=Path("dist/PolytonicGentium.ttf"))
    parser.add_argument("--baseline", type=Path)
    args = parser.parse_args()
    digest, shape = shaper(args.font)
    report = {"font_sha256": digest, "source": "Vetera Novis contributors, via cstr/crispfolio-sources",
              "revision": REV, "scope": "Greek edition paragraphs, excluding headings and notes",
              "training": "These TEIs were not training sources. Shared passages and quotations are possible.",
              "works": []}
    if args.baseline:
        report["baseline_sha256"], old_shape = shaper(args.baseline)
    for author, work, expected in WORKS:
        path = f"authors/{author}/works/{work}/vetera-novis/grc-tei.xml"
        xml = source_bytes(args.data / (work + ".xml"), f"{HUB}/{path}", expected, args.download)
        lines = list(sentences(xml))
        row = dict(author=author, work=work, path=path, sha256=expected, **diagnose(lines, shape))
        if args.baseline:
            row["baseline"] = evaluate(lines, old_shape)
            for key in ("words", "both_words", "supplied_words", "sentences"):
                if row[key] != row["baseline"][key]:
                    raise ValueError(f"Denominator changed for {work}")
        print(work, row["words"], row["bare_pct"], row["partial_pct"], file=sys.stderr)
        report["works"].append(row)
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
