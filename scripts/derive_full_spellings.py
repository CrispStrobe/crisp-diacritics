#!/usr/bin/env python3
"""Point the full spellings of the Rabbinic texts by the words that the training knows -> scripts/hebrew_full_spellings.txt

    fetch_corpora.sh, prepare_hebrew_data.py          # once: the corpora
    derive_full_spellings.py [--check] [--show 200]

The Tosefta and the Midrashim write מקודשת, מתיירא, שיתחייב, where the pointed texts have מְקֻדֶּשֶׁת, מִתְיָרֵא, יִתְחַיֵּב. For each
word of the 77 works of Sefaria that is unknown and stands there three times at least, this looks for a known one that
lacks a vav or yod, or a conjunction or the like at its beginning, and takes over its points:

    u    a vav for the kubuts          מְקֻדֶּשֶׁת   מְקוּדֶּשֶׁת
    o    a vav for the holam           חֹטֶם      חוֹטֶם
    i    a yod after a hirik           מִדּוֹת     מִידּוֹת
    vv   a consonantal vav, twice      כַּוָּנָה     כַּוָּונָה
    yy   a consonantal yod, twice      חַיָּבִין    חַיָּיבִין
    ve, she, meha, kshe                וְ, שֶׁ, מֵהַ, כְּשֶׁ before a known word

Only what is clear is taken: the known word has to be common, and no other may come near it. Other prefixes (בכלמד) and
a yod after a tsere were tried and are wrong too often. --check hides words that the training does know in full spelling
and tells how many of them are found right.
"""

import argparse
import json
import math
import re
from collections import Counter, defaultdict
from itertools import combinations
from multiprocessing import Pool
from pathlib import Path

from prepare_hebrew_data import DAGESH, STRIP_MARKS_RE, format_word, parse_hebrew_word, rambam_forms, usual_form

HERE = Path(__file__).parent
OUT = HERE / "hebrew_full_spellings.txt"
# Weights as in build_hebrew_font.py
CORPORA = [
    ("data/hebrew_classical_train.txt", 1), ("data/hebrew_modern_train.txt", 3), ("data/hebrew_literary_train.txt", 1),
    (HERE / "hebrew_phrases.txt", 25), (HERE / "hebrew_rabbinic.txt", 25),
]
SHVA, SEGOL, TSERE, PATAH, QAMATS, HIRIK, HOLAM, KUBUTS = "\u05b0\u05b6\u05b5\u05b7\u05b8\u05b4\u05b9\u05bb"
HATAFS = "\u05b1\u05b2\u05b3"
VOWELS = set(HATAFS + SHVA + SEGOL + TSERE + PATAH + QAMATS + HIRIK + HOLAM + KUBUTS)
SHIN = "\u05c1"
COST = {"u": 0.6, "o": 0.6, "i": 0.6, "vv": 1.2, "yy": 1.0, "ve": 1.0, "she": 1.0, "meha": 1.0, "kshe": 1.0}
MIN_SCORE, MIN_LEAD = 1.5, 2.0
# Another word than the one these letters suggest, seen when the commonest were gone through
WRONG = set("שנין חיור ובאבוד שניסן בעיין".split())


def count_pointed(path):
    counts = Counter()
    with open(path, encoding="utf-8") as f:
        for line in f:
            counts.update(re.findall("[א-ת\u05b0-\u05c7]+", line))
    return counts


def count_unpointed(path):
    """Words of a work of Sefaria without numerals and abbreviations."""
    counts = Counter()

    def read(node):
        if isinstance(node, str):
            text = STRIP_MARKS_RE.sub("", re.sub("<[^>]*>", "", node))
            counts.update(w for w in re.findall("(?<![א-ת\"״׳'])[א-ת]{4,}(?![א-ת\"״׳'])", re.sub("[\u05b0-\u05c7]", "", text)))
        elif isinstance(node, (list, dict)):
            for child in node.values() if isinstance(node, dict) else node:
                read(child)

    read(json.loads(Path(path).read_text(encoding="utf-8"))["text"])
    return counts


def bare_start(word, marks):
    """The marks without the dagesh that a first letter has or lacks because of the word before."""
    return marks if word[0] == "ו" else (marks[0].replace(DAGESH, ""), *marks[1:])


def vowel(marks):
    return next((c for c in marks if c in VOWELS), "")


def add_letter(word, i, marks):
    """The marks of `word` by those of the same word without the vav or yod at i, and the rule; None if none fits."""
    before, after = marks[i - 1], marks[i] if i < len(marks) else None
    v = vowel(before)
    if word[i] == "ו":
        if v == KUBUTS:
            return (*marks[: i - 1], before.replace(KUBUTS, ""), DAGESH, *marks[i:]), "u"
        if v == HOLAM and word[i - 1] != "ו":
            return (*marks[: i - 1], before.replace(HOLAM, ""), HOLAM, *marks[i:]), "o"
        if word[i - 1] == "ו" and i > 1 and v and before != HOLAM:
            return (*marks[:i], "", *marks[i:]), "vv"
    elif after is not None:
        if v == HIRIK and word[i - 1] != "י" and word[i + 1] != "י" and DAGESH in after:
            return (*marks[:i], "", *marks[i:]), "i"
        if word[i - 1] == "י" and i > 1 and v:
            return (*marks[:i], "", *marks[i:]), "yy"
    return None


def by_letters(word, known, hidden):
    """(score, marks, rules) of each known word that lacks up to three vavs and yods of `word`."""
    places = [i for i in range(1, len(word)) if word[i] in "וי"]
    for k in range(4):
        for added in combinations(places, k):
            shorter = "".join(c for i, c in enumerate(word) if i not in added)
            if len(shorter) < 2 or shorter == hidden or shorter not in known:
                continue
            total = known[shorter].total()
            for marks, n in known[shorter].most_common(3):
                spelled, rules = shorter, []
                for i in added:
                    spelled = spelled[:i] + word[i] + spelled[i:]
                    found = add_letter(spelled, i, marks)
                    if found is None:
                        break
                    marks, rule = found
                    rules.append(rule)
                else:
                    # A rarer reading of an ambiguous word counts less than its number says.
                    score = math.log(n) - 1.5 * math.log(total / n) - sum(COST[r] for r in rules)
                    yield score, marks, tuple(rules)


def with_she(rest, marks):
    dagesh = "" if DAGESH in marks[0] or rest[0] in "אהחער" else DAGESH
    return SHIN + SEGOL, dagesh + marks[0], *marks[1:]


def with_ve(rest, marks):
    if rest[0] in "במפ" or vowel(marks[0]) == SHVA:
        if rest[0] == "י" and vowel(marks[0]) == SHVA:
            return HIRIK, marks[0].replace(SHVA, ""), *marks[1:]
        return DAGESH, *marks
    return None if vowel(marks[0]) in HATAFS and vowel(marks[0]) else (SHVA, *marks)


def with_me(rest, marks):
    return (TSERE, *marks) if vowel(marks[0]) in (PATAH, QAMATS, SEGOL) and vowel(marks[0]) else None


def with_k(rest, marks):
    return (DAGESH + SHVA, *marks) if marks[0] == SHIN + SEGOL else None


PREFIXES = [("ש", "", "she", with_she), ("ו", "", "ve", with_ve), ("מ", "ה", "meha", with_me), ("כ", "ש", "kshe", with_k)]


def derive(word, known, hidden=None):
    """The marks of `word` and the rules that lead to them, or None if nothing is clear."""
    found = {}

    def add(score, marks, rules):
        marks = bare_start(word, marks)
        if score > found.get(marks, (-math.inf,))[0]:
            found[marks] = (score, rules)

    for score, marks, rules in by_letters(word, known, hidden):
        if rules:
            add(score, marks, rules)
    for letter, following, name, join in PREFIXES:
        rest = word[1:]
        if word[0] == letter and rest.startswith(following) and len(rest) > 2:
            for score, marks, rules in by_letters(rest, known, hidden):
                if marks := join(rest, marks):
                    add(score - COST[name], marks, (name, *rules))
    ranked = sorted(found.items(), key=lambda item: -item[1][0])
    if not ranked or ranked[0][1][0] < MIN_SCORE:
        return None
    if len(ranked) > 1 and ranked[0][1][0] - ranked[1][1][0] < MIN_LEAD:
        return None
    return ranked[0][0], ranked[0][1][1]


def check(known, words):
    right, tried = Counter(), Counter()
    for word in words:
        counts = known.get(word)
        if not counts or counts.total() < 5:
            continue
        marks, n = counts.most_common(1)[0]
        if n < 0.9 * counts.total() or not (found := derive(word, known, hidden=word)):
            continue
        rule = "+".join(found[1])
        tried[rule] += 1
        right[rule] += found[0] == marks
    print(f"{right.total():,} of {tried.total():,} right: {100 * right.total() / tried.total():.1f} %")
    for rule, n in tried.most_common(12):
        print(f"  {rule:8s} {n:6,}  {100 * right[rule] / n:5.1f} %")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--sefaria", type=Path, default=Path("data/sefaria"))
    ap.add_argument("--min-count", type=int, default=3)
    ap.add_argument("--check", action="store_true", help="measure the rules, and write nothing")
    ap.add_argument("--show", type=int, default=0, help="print the commonest words that were found")
    ap.add_argument("--jobs", type=int, default=3)
    args = ap.parse_args()

    known, forms = defaultdict(Counter), rambam_forms()
    with Pool(args.jobs) as pool:
        texts = pool.map(count_pointed, [str(path) for path, _ in CORPORA], chunksize=1)
        words = sum(pool.map(count_unpointed, sorted(map(str, args.sefaria.glob("*.json")))), Counter())
    for (path, weight), counts in zip(CORPORA, texts):
        for raw, n in counts.items():
            word, marks = parse_hebrew_word(raw)
            if len(word) > 1:
                if "classical" in str(path):
                    marks = usual_form(word, marks, forms)
                known[word][bare_start(word, marks)] += n * weight
    known = dict(known)
    if args.check:
        return check(known, sorted(words))
    unknown = Counter({w: n for w, n in words.items() if w not in known and w not in WRONG and n >= args.min_count})
    found = {w: result for w in unknown if (result := derive(w, known))}
    print(f"{len(found):,} of {len(unknown):,} words, {sum(unknown[w] for w in found):,} of {unknown.total():,} places")
    for word in sorted(found, key=lambda w: (-unknown[w], w))[: args.show]:
        print(unknown[word], format_word(word, found[word][0]), "+".join(found[word][1]))
    OUT.write_text("".join(format_word(w, found[w][0]) + "\n" for w in sorted(found)), encoding="utf-8")


if __name__ == "__main__":
    main()
