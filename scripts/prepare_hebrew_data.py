#!/usr/bin/env python3
"""Prepare Biblical Hebrew (WLC Tanakh) and General Hebrew (Rabbinic/Pre-Modern/Modern) datasets."""
import re
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path

NS = {"osis": "http://www.bibletechnologies.net/2003/OSIS/namespace"}

HEB_LETTERS = "".join(chr(c) for c in range(0x05D0, 0x05EB))
assert len(HEB_LETTERS) == 27
HEB_SET = set(HEB_LETTERS)

# Standard niqqud marks (vowels + dagesh/mappiq + shin/sin dot; excludes cantillation 0591-05AF, meteg 05BD, rafe 05BF)
VOWELS = {
    "\u05b0",  # sheva
    "\u05b1",  # hataf segol
    "\u05b2",  # hataf patah
    "\u05b3",  # hataf qamats
    "\u05b4",  # hiriq
    "\u05b5",  # tsere
    "\u05b6",  # segol
    "\u05b7",  # patah
    "\u05b8",  # qamats
    "\u05b9",  # holam
    "\u05ba",  # holam haser for vav -> normalized to 05B9 for consistency across corpora
    "\u05bb",  # qubuts
    "\u05c7",  # qamats qatan -> normalized to 05B8 (qamats) for standard niqqud consistency
}
DAGESH = "\u05bc"
SHIN_DOT = "\u05c1"
SIN_DOT = "\u05c2"
ALL_HEB_MARKS = VOWELS | {DAGESH, SHIN_DOT, SIN_DOT}
# Cantillation + meteg + rafe + other Hebrew combining marks stripped during normalization
STRIP_MARKS_RE = re.compile(r"[\u0591-\u05af\u05bd\u05bf\u05c4\u05c5\u200d]")


def normalize_niqqud(raw_marks: str, base_letter: str = "") -> str:
    """Canonicalize Hebrew niqqud on a single letter into HarfBuzz/Noto order: [dagesh][shin/sin][vowel(s)]."""
    if not raw_marks:
        return ""
    has_dag = DAGESH in raw_marks
    dot = ""
    if base_letter == "ש" or not base_letter:
        if SHIN_DOT in raw_marks:
            dot = SHIN_DOT
        elif SIN_DOT in raw_marks:
            dot = SIN_DOT
    # Normalize holam haser (05BA -> 05B9) and qamats qatan (05C7 -> 05B8)
    vows = []
    for ch in raw_marks:
        if ch == "\u05ba":
            ch = "\u05b9"
        elif ch == "\u05c7":
            ch = "\u05b8"
        if ch in VOWELS and ch not in vows:
            vows.append(ch)
    # Preserve at most one vowel, except authentic Biblical patah+hiriq (יְרוּשָׁלִַם) and qamats+hiriq
    if len(vows) > 1:
        vset = set(vows)
        if vset == {"\u05b7", "\u05b4"}:
            vows = ["\u05b7", "\u05b4"]
        elif vset == {"\u05b8", "\u05b4"}:
            vows = ["\u05b8", "\u05b4"]
        else:
            # Keep the primary vowel (prefer non-sheva over sheva if dual vocalization)
            non_sheva = [v for v in vows if v != "\u05b0"]
            vows = [non_sheva[0]] if non_sheva else [vows[0]]
    # Canonical order matching HarfBuzz Hebrew shaper: dagesh, shin/sin dot, vowel(s)
    return (DAGESH if has_dag else "") + dot + "".join(vows)


def parse_hebrew_word(raw: str):
    """Extract (consonants, tuple_of_normalized_niqqud) from a vocalized Hebrew word."""
    raw = STRIP_MARKS_RE.sub("", raw.replace("/", ""))
    letters, marks = [], []
    i, n = 0, len(raw)
    while i < n:
        ch = raw[i]
        if ch in HEB_SET:
            j = i + 1
            while j < n and raw[j] not in HEB_SET:
                j += 1
            m = normalize_niqqud(raw[i + 1 : j], ch)
            letters.append(ch)
            marks.append(m)
            i = j
        else:
            i += 1
    return "".join(letters), tuple(marks)


def format_word(u: str, m: tuple) -> str:
    return "".join(c + d for c, d in zip(u, m))


def extract_wlc(morphhb_dir: Path, out_tsv: Path):
    """Extract all 23,213 WLC Tanakh verses (using Qere readings for Ketiv/Qere variants)."""
    xmls = sorted(p for p in (morphhb_dir / "wlc").glob("*.xml") if p.name != "VerseMap.xml")
    verses = []
    combo_counts = Counter()
    total_words = 0

    for xp in xmls:
        tree = ET.parse(xp)
        root = tree.getroot()
        for v in root.findall(".//osis:verse", NS):
            ref = v.attrib.get("osisID", "")
            children = list(v)
            words = []
            idx = 0
            while idx < len(children):
                el = children[idx]
                tag = el.tag.split("}")[-1]
                if tag == "w":
                    if el.attrib.get("type") == "x-ketiv":
                        # Look ahead for matching <note type="variant"> with <rdg type="x-qere">
                        if idx + 1 < len(children) and children[idx + 1].tag.split("}")[-1] == "note":
                            note = children[idx + 1]
                            qere_ws = note.findall(".//osis:rdg[@type='x-qere']/osis:w", NS)
                            if qere_ws:
                                for qw in qere_ws:
                                    u, m = parse_hebrew_word("".join(qw.itertext()))
                                    if u:
                                        words.append((u, m))
                                idx += 2
                                continue
                        # Ketiv with no Qere: skip unvocalized ketiv
                        idx += 1
                        continue
                    u, m = parse_hebrew_word("".join(el.itertext()))
                    if u:
                        words.append((u, m))
                elif tag == "note" and el.attrib.get("type") == "variant":
                    # Standalone Qere without preceding Ketiv (qere velo ketiv)
                    qere_ws = el.findall(".//osis:rdg[@type='x-qere']/osis:w", NS)
                    for qw in qere_ws:
                        u, m = parse_hebrew_word("".join(qw.itertext()))
                        if u:
                            words.append((u, m))
                idx += 1

            if words:
                for u, m in words:
                    total_words += 1
                    for d in m:
                        combo_counts[d] += 1
                verse_str = " ".join(format_word(u, m) for u, m in words)
                verses.append((ref, verse_str))

    out_tsv.parent.mkdir(parents=True, exist_ok=True)
    with out_tsv.open("w", encoding="utf-8") as f:
        for ref, txt in verses:
            f.write(f"{ref}\t{txt}\n")

    print(f"WLC Tanakh: {len(verses):,} verses, {total_words:,} words -> {out_tsv}")
    print(f"WLC unique normalized niqqud classes: {len(combo_counts)}")
    for d, c in combo_counts.most_common(15):
        print(f"  {c:8d}  {[f'U+{ord(x):04X}' for x in d]}")
    return verses, combo_counts


WORD_RE = re.compile(r"[\u05d0-\u05ea][\u0591-\u05c7]*")
SENT_SPLIT_RE = re.compile(r"[\n\r.!?;:׃]+")


def extract_text_dir(paths: list[Path], out_txt: Path, min_mark_ratio: float = 0.25):
    """Extract clean vocalized Hebrew segments from text files (filtering unvocalized lines)."""
    segs = []
    tot_words = 0
    for p in paths:
        if p.is_dir():
            files = sorted(p.rglob("*.txt"))
        else:
            files = [p]
        for fp in files:
            text = fp.read_text(encoding="utf-8", errors="ignore")
            for raw_seg in SENT_SPLIT_RE.split(text):
                raw_seg = raw_seg.strip()
                if not raw_seg:
                    continue
                # Extract Hebrew words (breaking on spaces, maqqef, punctuation)
                # Keep contiguous Hebrew words separated by spaces/maqqef/hyphens
                tokens = re.split(r"[\s\u05be\-–—,\"'()\[\]{}״׳]+", raw_seg)
                words = []
                marked_letters = 0
                total_letters = 0
                for tok in tokens:
                    if not tok:
                        continue
                    # Only keep pure Hebrew tokens
                    cleaned = STRIP_MARKS_RE.sub("", tok)
                    if not cleaned:
                        continue
                    if not all(c in HEB_SET or c in ALL_HEB_MARKS for c in cleaned):
                        # Split clause on non-Hebrew token
                        if words and total_letters > 0 and marked_letters / total_letters >= min_mark_ratio:
                            segs.append(" ".join(format_word(u, m) for u, m in words))
                            tot_words += len(words)
                        words = []
                        marked_letters = 0
                        total_letters = 0
                        continue
                    u, m = parse_hebrew_word(cleaned)
                    if u:
                        words.append((u, m))
                        total_letters += len(u)
                        marked_letters += sum(1 for d in m if d)
                if words and total_letters > 0 and marked_letters / total_letters >= min_mark_ratio:
                    segs.append(" ".join(format_word(u, m) for u, m in words))
                    tot_words += len(words)

    out_txt.parent.mkdir(parents=True, exist_ok=True)
    with out_txt.open("w", encoding="utf-8") as f:
        for s in segs:
            f.write(s + "\n")
    print(f"Extracted {len(segs):,} segments ({tot_words:,} words) -> {out_txt}")


def main():
    data = Path("data")
    extract_wlc(data / "morphhb", data / "wlc_tanakh.tsv")

    hd = data / "hebrew_diacritized"
    if hd.exists():
        # Split rabanit + pre_modern deterministically: hold out rabanit/orhot_hayim.txt + rabanit/tomer_dvora.txt
        # and last 10% of pre_modern files for held-out Classical/Rabbinic evaluation!
        rab_files = sorted((hd / "rabanit").glob("*.txt"))
        rab_test = [p for p in rab_files if p.name in ("orhot_hayim.txt", "tomer_dvora.txt")]
        rab_train = [p for p in rab_files if p not in rab_test]

        pm_files = sorted((hd / "pre_modern").rglob("*.txt"))
        pm_split = int(len(pm_files) * 0.9)
        pm_train, pm_test = pm_files[:pm_split], pm_files[pm_split:]

        mod_files = sorted((hd / "modern").rglob("*.txt"))
        rel_files = sorted((hd / "religious").rglob("*.txt"))

        extract_text_dir(rab_train + rel_files + pm_train, data / "hebrew_classical_train.txt")
        extract_text_dir(rab_test + pm_test, data / "hebrew_classical_test.txt")
        extract_text_dir(mod_files, data / "hebrew_modern_train.txt")
        if (hd / "dictaTestCorpus").exists():
            extract_text_dir([hd / "dictaTestCorpus"], data / "hebrew_dicta_test.txt")
        if (hd / "test_modern").exists():
            extract_text_dir([hd / "test_modern"], data / "hebrew_modern_test.txt")


if __name__ == "__main__":
    main()
