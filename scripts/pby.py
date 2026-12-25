"""Project Ben-Yehuda (https://benyehuda.org), public domain Hebrew literature: which works serve for what.

Works that are pointed throughout are split by author, so that nobody's style is in training and in a test:
5 % of the authors are "pointed", the test, and 5 % "dev", for choosing settings; the others are "train".
The works of scripts/pby_test_works.txt are the test "partial" and never in training.
"""
import csv
import hashlib
import re
from pathlib import Path

DIRECTORY = "pby"
COMMIT = "5e4277fead7b565f32cc4b352abd3565023a77d8"
PARTS = ["train", "dev", "pointed", "partial"]

LETTER = "[\u05d0-\u05ea]"
MARKS = "\u05b0-\u05bc\u05c1\u05c2\u05c7"
# Letters and marks; an abbreviation with its gershayim or geresh is left out by the caller.
WORD_RE = re.compile(f"{LETTER}[\u05d0-\u05ea\u0591-\u05bd\u05bf-\u05c7]*")
OTHER_MARKS = re.compile("[\u0591-\u05af\u05bd\u05bf\u05c4\u05c5\u200d]")
VOWEL = re.compile("[\u05b0-\u05bb\u05c7]")


def strip_marks(text: str) -> str:
    return re.sub("[\u0591-\u05bd\u05bf\u05c1\u05c2\u05c4\u05c5\u05c7]", "", text)


def words(text: str):
    """[(consonants, marks of each)] of the words, without abbreviations."""
    from build_hebrew_font import parse_word

    out = []
    for m in WORD_RE.finditer(text):
        around = text[m.start() - 1 : m.start()] + text[m.end() : m.end() + 1]
        inside = m.end() + 1 < len(text) and text[m.end()] in "\"״" and "\u05d0" <= text[m.end() + 1] <= "\u05ea"
        if inside or "׳" in around or "'" in text[m.end() : m.end() + 1] or re.match(".[\"״]", text[m.start() - 2 : m.start()]):
            continue
        out.append(parse_word(m.group()))
    return out


def is_pointed(text: str) -> bool:
    """Whether nearly every word bears vowels."""
    full = long = 0
    for m in WORD_RE.finditer(text):
        if len(re.findall(LETTER, m.group())) >= 3:
            long += 1
            full += len(VOWEL.findall(m.group())) >= 2
    return long >= 20 and full >= 0.7 * long


def catalogue(data: Path):
    with (data / DIRECTORY / "pseudocatalogue.csv").open(encoding="utf-8") as f:
        yield from csv.DictReader(f)


def _part_of(author: str) -> str:
    bucket = int(hashlib.sha256(author.encode()).hexdigest(), 16) % 20
    return {0: "pointed", 1: "dev"}.get(bucket, "train")


def works(data: Path, part: str):
    """(catalogue row, text) of the works of a part."""
    listed = Path(__file__).with_name("pby_test_works.txt").read_text(encoding="utf-8")
    partial = set(re.findall(r"\d+", listed.split("\n", 1)[1]))
    for row in catalogue(data):
        if (row["ID"] in partial) != (part == "partial"):
            continue
        # A person writes and translates; the first name decides.
        if part != "partial" and _part_of(row["authors"].split(";")[0].strip()) != part:
            continue
        path = data / DIRECTORY / "txt" / f"{row['path'].strip('/')}.txt"
        if path.exists():
            text = path.read_text(encoding="utf-8", errors="replace")
            if part == "partial" or is_pointed(text):
                yield row, text


def lines(data: Path, part: str):
    """The lines of a part, without the note about the edition at the end of each file."""
    cache = data / f"pby_{part}.txt"
    if not cache.exists():
        with cache.open("w", encoding="utf-8") as f:
            for _, text in works(data, part):
                for line in text.splitlines():
                    if WORD_RE.search(line) and "בן־יהודה" not in line and "בן-יהודה" not in line:
                        f.write(line.strip() + "\n")
    return cache.read_text(encoding="utf-8").splitlines()
