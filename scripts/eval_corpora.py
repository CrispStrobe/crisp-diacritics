#!/usr/bin/env python3
"""Measure the fonts on texts from outside the benchmark sets of the README.

    fetch_corpora.sh                               # once: the corpora, at the commits pinned here
    eval_corpora.py greek  [--font F] [--top N]    # Byzantine New Testament (Robinson-Pierpont 2018, 2023)
    eval_corpora.py greek-editions --features ss06 # five other editions of the New Testament, by byztxt
    eval_corpora.py fathers [--font F] [--top N]   # Clement of Alexandria in the Patrologia Graeca
    eval_corpora.py hebrew [--font F] [--top N]    # Project Ben-Yehuda, modern and literary Hebrew
    eval_corpora.py rabbinic [--font F] [--top N]  # Sefaria: Tosefta, Midrashim, minor tractates, codes, philosophy

Greek is shaped twice: with the case and punctuation of the accented edition, and as bare lowercase words the way the
unaccented edition has it.

Greek editions: Antoniades, Elzevir, Scrivener, Stephens (1550) and Westcott-Hort are there without accents only. Each
verse is aligned with the accented Robinson-Pierpont and SBLGNT, and a word that has a counterpart in one of them must be
accented like it. Both are in the training, so this shows how the font copes with other readings around a word and with
missing punctuation, not how it does on unseen text. "words_without_counterpart" cannot be checked.

Fathers: volume 9 of the Patrologia Graeca (Stromata V-VIII, Quis dives salvetur and others) is the only one whose
transcription was corrected against the facsimile. No church fathers are in the training. Migne writes a grave before
commas too, so "word_grave_as_acute" is the number to look at.

Hebrew: "pointed" are works that are pointed throughout, by authors of whom nothing was used in training. "partial" are
the 715 works of CrispFolio's test, in which only some letters are pointed. A font can only disagree with those marks:
a word is in conflict when a letter has another vowel, lacks the dagesh or has the other dot of shin.

Rabbinic: the 77 works have no points to compare with. Counted is how many words the lexicon knows (ss03); the others are
pointed by the endings and letters around, which often goes wrong. Numbers in Hebrew letters count as unknown too.
"""
import argparse
import csv
import difflib
import hashlib
import json
import re
import subprocess
from collections import Counter, defaultdict
from multiprocessing import Pool
from pathlib import Path

import uharfbuzz as hb
from fontTools.ttLib import TTFont

import eval_greek_font as G
import eval_hebrew_font as H
import pby

SOURCES = "8e8c39816eb9d2313b17e2af9f448aaf472d17e8"  # commit of cstr/crispfolio-sources
SEFARIA, EDITIONS = "sefaria", "greek-nt-editions"
BYZTXT = ("byztxt", "ec71074459e13b7ef9c3831fcc804d5e364f2dfc")
_state = {}


def check_pin(directory: Path, commit: str):
    if not directory.exists():
        raise SystemExit(f"{directory} is missing: run scripts/fetch_corpora.sh")
    head = subprocess.run(
        ["git", "-C", str(directory), "rev-parse", "HEAD"], capture_output=True, text=True, check=True
    ).stdout.strip()
    if head != commit:
        raise SystemExit(f"{directory} is at {head}, expected {commit}")


def check_sources(directory: Path):
    if not directory.exists() or (directory / "REVISION").read_text().strip() != SOURCES:
        raise SystemExit(f"{directory} is missing or at another revision: run scripts/fetch_corpora.sh")


def open_font(path: str, features: dict):
    tt = TTFont(path)
    _state.update(
        font=hb.Font(hb.Face(hb.Blob(Path(path).read_bytes()))),
        order=tt.getGlyphOrder(),
        g2c=G.build_glyph_to_char(tt),
        g2m=H.build_glyph_to_niqqud(tt),
        features=features,
    )


# --- Greek -----------------------------------------------------------------

def byzantine_verses(data: Path):
    root = data / BYZTXT[0] / "editions/rp2018-2023/csv/accented/no-variants"
    for path in sorted(root.glob("*.csv")):
        with path.open(encoding="utf-8") as f:
            for row in csv.DictReader(f):
                yield f"{path.stem} {row['chapter']}:{row['verse']}", row["text"]


def greek_verse(job):
    ref, gold, bare = job
    plain = G.strip_diacritics(gold)
    if bare:
        plain = " ".join(u for u, _ in G.extract_greek_words(plain))
    got = G.shape_to_polytonic(_state["font"], _state["order"], _state["g2c"], plain, _state["features"])
    return ref, G.extract_greek_words(gold), G.extract_greek_words(got)


def greek(args):
    check_pin(args.data / BYZTXT[0], BYZTXT[1])
    verses = list(byzantine_verses(args.data))
    out = {}
    with Pool(args.jobs, open_font, (str(args.font), args.features)) as pool:
        for bare in (False, True):
            n = exact = acute = breath = v_ok = v_acute = 0
            wrong = Counter()
            for _, gold, got in pool.imap(greek_verse, [(r, t, bare) for r, t in verses], chunksize=50):
                assert [u for u, _ in gold] == [u for u, _ in got]
                same = same_acute = True
                for (u, g), (_, d) in zip(gold, got):
                    n += 1
                    if g == d:
                        exact += 1
                        acute += 1
                        breath += 1
                        continue
                    same = False
                    if G.normalize_grave_to_acute(g) == G.normalize_grave_to_acute(d):
                        acute += 1
                    else:
                        same_acute = False
                    breath += G.strip_pitch_accents(g) == G.strip_pitch_accents(d)
                    wrong[(spell(u, g), spell(u, d))] += 1
                v_ok += same
                v_acute += same_acute
            name = "bare lowercase words" if bare else "with case and punctuation"
            out[name] = {
                "verses": len(verses), "words": n,
                "word_exact": round(100 * exact / n, 3), "word_grave_as_acute": round(100 * acute / n, 3),
                "word_breathing_iota": round(100 * breath / n, 3),
                "verse_exact": round(100 * v_ok / len(verses), 2),
                "verse_grave_as_acute": round(100 * v_acute / len(verses), 2),
            }
            show(name, out[name], wrong, args.top)
    return out


# Name of the book in the editions: in Robinson-Pierpont (some stand in two files), in SBLGNT
BOOKS = {
    "matthew": ("MAT", "Matt"), "mark": ("MAR", "Mark"), "luke": ("LUK", "Luke"), "john": ("JOH PA", "John"),
    "acts": ("ACT ACT24", "Acts"), "romans": ("ROM", "Rom"), "1-corinthians": ("1CO", "1Cor"),
    "2-corinthians": ("2CO", "2Cor"), "galatians": ("GAL", "Gal"), "ephesians": ("EPH", "Eph"),
    "philippians": ("PHP", "Phil"), "colossians": ("COL", "Col"), "1-thessalonians": ("1TH", "1Thess"),
    "2-thessalonians": ("2TH", "2Thess"), "1-timothy": ("1TI", "1Tim"), "2-timothy": ("2TI", "2Tim"),
    "titus": ("TIT", "Titus"), "philemon": ("PHM", "Phlm"), "hebrews": ("HEB", "Heb"), "james": ("JAM", "Jas"),
    "1-peter": ("1PE", "1Pet"), "2-peter": ("2PE", "2Pet"), "1-john": ("1JO", "1John"), "2-john": ("2JO", "2John"),
    "3-john": ("3JO", "3John"), "jude": ("JUD", "Jude"), "revelation": ("REV", "Rev"),
}


def edition_verse(job):
    """[(word, accents given, accents of the counterparts)] of a verse."""
    text, accented = job
    shaped = G.shape_to_polytonic(_state["font"], _state["order"], _state["g2c"], text, _state["features"])
    got = G.extract_greek_words(shaped)
    letters, wanted = [u for u, _ in got], [set() for _ in got]
    for verse in accented:
        gold = G.extract_greek_words(verse)
        for a, b, size in difflib.SequenceMatcher(None, letters, [u for u, _ in gold], False).get_matching_blocks():
            for i in range(size):
                wanted[a + i].add(gold[b + i][1])
    return [(u, d, w) for (u, d), w in zip(got, wanted)]


def greek_editions(args):
    root = args.data / EDITIONS
    check_sources(root)
    accented = defaultdict(list)
    for name in ("greek_byzantine_nt.tsv", "sblgnt_verses.tsv"):
        for line in (args.data / name).read_text(encoding="utf-8").splitlines():
            ref, _, text = line.partition("\t")
            accented[ref].append(text)
    out = {}
    with Pool(args.jobs, open_font, (str(args.font), args.features)) as pool:
        for edition in sorted({p.name.split("_")[0] for p in root.glob("*.txt")}):
            verses = []
            for book, names in BOOKS.items():
                parts = re.split(r"(\d+:\d+)", (root / f"{edition}_{book}.txt").read_text(encoding="utf-8"))
                for ref, text in zip(parts[1::2], parts[2::2]):
                    gold = [t for name in " ".join(names).split() for t in accented.get(f"{name} {ref}", ())]
                    verses.append((" ".join(text.split()), gold))
            n = alone = exact = acute = 0
            wrong = Counter()
            for words in pool.imap(edition_verse, verses, chunksize=50):
                for u, d, wanted in words:
                    n += 1
                    if not wanted:
                        alone += 1
                        continue
                    exact += d in wanted
                    if G.normalize_grave_to_acute(d) in map(G.normalize_grave_to_acute, wanted):
                        acute += 1
                    else:
                        wrong[(spell(u, min(wanted)), spell(u, d))] += 1
            out[edition] = {
                "verses": len(verses), "words": n, "words_without_counterpart": alone,
                "word_exact": round(100 * exact / (n - alone), 3),
                "word_grave_as_acute": round(100 * acute / (n - alone), 3),
            }
            show(edition, out[edition], wrong, args.top)
    return out


# clement315, Patrologiae Graecae Patris Migne, CC BY 4.0; the checksum is that of the corpus in the pinned commit
FATHERS = ("patrologia-graeca/PG009/PG009_Greek_Text.jsonl", "fabd33e61ecf5ed8f0b2b9fcb7f355f8d701d8668c4f1b47f20cd496e0d95e3d")
SENTENCE_END = re.compile(r"(?<=[.;·])\s+(?=\S)")


def fathers_sentences(data: Path):
    """The text without the breaks of lines and columns. Lines with verses or doubtful letters stay as they are."""
    path = data / FATHERS[0]
    if not path.exists():
        raise SystemExit(f"{path} is missing: run scripts/fetch_corpora.sh")
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != FATHERS[1]:
        raise SystemExit(f"{path} is not the pinned edition")
    lines = [row["text"] for page in raw.decode("utf-8").splitlines() for row in json.loads(page)["rows"]]
    text = re.sub(r"(?<=\w)-\s*\n\s*(?=\w)", "", "\n".join(lines))
    # The transcription has an acute accent sign for the apostrophe of an elision
    text = re.sub(r"\s+", " ", text).replace("\u00b4", "\u2019")
    return SENTENCE_END.split(text)


def fathers(args):
    n = exact = acute = breath = 0
    wrong = Counter()
    sentences = fathers_sentences(args.data)
    with Pool(args.jobs, open_font, (str(args.font), args.features)) as pool:
        for _, gold, got in pool.imap(greek_verse, [("", s, False) for s in sentences], chunksize=50):
            assert [u for u, _ in gold] == [u for u, _ in got]
            for (u, g), (_, d) in zip(gold, got):
                if not any(g):  # a numeral, an elided word or an error of the transcription
                    continue
                n += 1
                exact += g == d
                breath += G.strip_pitch_accents(g) == G.strip_pitch_accents(d)
                g, d = G.normalize_grave_to_acute(g), G.normalize_grave_to_acute(d)
                acute += g == d
                if g != d:
                    wrong[(spell(u, g), spell(u, d))] += 1
    out = {"sentences": len(sentences), "words": n, "word_exact": round(100 * exact / n, 2),
           "word_grave_as_acute": round(100 * acute / n, 2), "word_breathing_iota": round(100 * breath / n, 2)}
    show("Clement of Alexandria, PG 9", out, wrong, args.top)
    return {"PG 9": out}


def spell(u, d):
    return "".join(G.unicodedata.normalize("NFC", c + m) for c, m in zip(u, d))


# --- Hebrew ----------------------------------------------------------------

STRAY = re.compile("(?<![\u0591-\u05c7\u05d0-\u05ea])[\u0591-\u05bd\u05bf\u05c1\u05c2\u05c4\u05c5\u05c7]+")


def hebrew_line(gold):
    """The Hebrew words of a line with the marks of the edition and of the font."""
    gold = STRAY.sub("", gold)
    plain = pby.strip_marks(gold)
    got = H.shape_to_vocalized(_state["font"], _state["order"], _state["g2m"], plain, _state["features"])
    a, b = pby.words(gold), pby.words(got)
    assert [w[0] for w in a] == [w[0] for w in b], (a, b)
    return [(u, g, d) for (u, g), (_, d) in zip(a, b)]


VOWEL = re.compile("[\u05b0-\u05bb]")


def conflict(gold, got):
    """What of the marks in `gold` the font contradicts: "vowel", "dagesh", "dot" or None."""
    kinds = set()
    for g, d in zip(gold, got):
        if VOWEL.search(g) and VOWEL.findall(g) != VOWEL.findall(d):
            kinds.add("vowel")
        if H.DAGESH in g and H.DAGESH not in d:
            kinds.add("dagesh")
        if (H.SHIN_DOT in g) != (H.SHIN_DOT in d) and (H.SHIN_DOT in g or H.SIN_DOT in g):
            kinds.add("dot")
    return next((k for k in ("vowel", "dot", "dagesh") if k in kinds), None)


def without_initial_dagesh(d):
    return (d[0].replace(H.DAGESH, ""), *d[1:])


def hebrew(args):
    check_pin(args.data / pby.DIRECTORY, pby.COMMIT)
    out = {}
    with Pool(args.jobs, open_font, (str(args.font), args.features)) as pool:
        for part in args.parts:
            lines = pby.lines(args.data, part)
            if part == "partial":
                lines = [line for line in lines if VOWEL.search(line)]
            step = max(1, len(lines) // args.lines)
            n = exact = initial = letters = letters_ok = bare = 0
            kinds, wrong = Counter(), Counter()
            for words in pool.imap(hebrew_line, lines[::step], chunksize=50):
                for u, g, d in words:
                    if not any(g):
                        continue
                    n += 1
                    kind = conflict(g, d)
                    bare += not any(d)
                    kinds[kind] += 1
                    exact += g == d
                    initial += without_initial_dagesh(g) == without_initial_dagesh(d)
                    letters += len(u)
                    letters_ok += sum(x == y for x, y in zip(g, d))
                    if kind if part == "partial" else g != d:
                        wrong["".join(map(str.__add__, u, g)), "".join(map(str.__add__, u, d))] += 1
            out[part] = {
                "words": n, "word_exact": round(100 * exact / n, 2),
                "word_exact_but_for_first_dagesh": round(100 * initial / n, 2),
                "letter_exact": round(100 * letters_ok / letters, 2),
                "word_without_conflict": round(100 * kinds[None] / n, 2),
                **{f"{k}_conflicts": round(100 * kinds[k] / n, 2) for k in ("vowel", "dagesh", "dot")},
                "left_bare": round(100 * bare / n, 2),
            }
            show(part, out[part], wrong, args.top)
    return out


# --- Rabbinic Hebrew -------------------------------------------------------

def strings(node):
    if isinstance(node, str):
        yield node
    elif isinstance(node, (list, dict)):
        for child in node.values() if isinstance(node, dict) else node:
            yield from strings(child)


def known_words(line):
    """The words of a line as the font points them, and whether its lexicon knows them."""
    def shaped(features):
        return pby.words(H.shape_to_vocalized(_state["font"], _state["order"], _state["g2m"], line, features))

    return [
        ("".join(map(str.__add__, u, d)), any(k))
        for (u, d), (_, k) in zip(shaped(_state["features"]), shaped({**_state["features"], "ss03": True}))
        if len(u) > 1
    ]


def rabbinic(args):
    root = args.data / SEFARIA
    check_sources(root)
    groups = {"tosefta": [], "midrash": [], "other": []}
    for path in sorted(root.glob("*.json")):
        name = next((g for g in ("tosefta", "midrash") if path.name.startswith(g)), "other")
        text = strings(json.loads(path.read_text(encoding="utf-8"))["text"])
        groups[name] += [pby.strip_marks(re.sub("<[^>]*>", "", s)) for s in text if s.strip()]
    out = {}
    with Pool(args.jobs, open_font, (str(args.font), args.features)) as pool:
        for name, lines in groups.items():
            step = max(1, len(lines) // max(1, args.lines // 10))
            n, unknown = 0, Counter()
            for words in pool.imap(known_words, lines[::step], chunksize=20):
                n += len(words)
                unknown.update(word for word, known in words if not known)
            out[name] = {"words": n, "words_known": round(100 * (1 - unknown.total() / n), 2)}
            show(name, out[name], {}, 0)
            for word, count in unknown.most_common(args.top):
                print(f"  {count:5d}  {word}")
    return out


def show(name, result, wrong, top):
    print(f"\n{name}")
    for k, v in result.items():
        print(f"  {k:32s} {v:,}")
    for (gold, got), count in wrong.most_common(top) if top else ():
        print(f"  {count:5d}  {gold} -> {got}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("language", choices=["greek", "greek-editions", "fathers", "hebrew", "rabbinic"])
    ap.add_argument("--data", type=Path, default=Path("data"))
    ap.add_argument("--font", type=Path)
    ap.add_argument("--features", nargs="*", default=[], help="OpenType features to turn on, such as ss04")
    ap.add_argument("--parts", nargs="*", default=["pointed", "partial"], choices=pby.PARTS)
    ap.add_argument("--lines", type=int, default=20000, help="how many lines of each Hebrew part, evenly spread")
    ap.add_argument("--top", type=int, default=0, help="show the most frequent errors")
    ap.add_argument("--jobs", type=int, default=4)
    ap.add_argument("--json", type=Path)
    args = ap.parse_args()
    args.features = {f: True for f in args.features}
    args.font = args.font or Path("dist") / ("PolytonicGentium.ttf" if args.language.startswith(("greek", "fathers")) else "NiqqudNoto.ttf")
    out = {
        "greek": greek, "greek-editions": greek_editions, "fathers": fathers, "hebrew": hebrew, "rabbinic": rabbinic,
    }[args.language](args)
    if args.json:
        args.json.write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
