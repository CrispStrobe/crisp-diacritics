#!/usr/bin/env python3
"""Prepare Ancient Greek datasets: 100% SBLGNT, Swete LXX, Perseus Classical Greek, and UD held-out splits."""
import csv
import re
import unicodedata
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path

GREEK_LOW = "αβγδεζηθικλμνξοπρσςτυφχψω"
GREEK_UP = "ΑΒΓΔΕΖΗΘΙΚΛΜΝΞΟΠΡΣΤΥΦΧΨΩ"
GREEK_BASE_SET = set(GREEK_LOW) | set(GREEK_UP)
GREEK_MARKS = {"\u0300", "\u0301", "\u0308", "\u0313", "\u0314", "\u0342", "\u0345"}

# Normalize archaic/variant apostrophes & elision marks cleanly
ELISION_CHARS = {"\u02bc", "\u1fbd", "\u1fbf", "\u2019", "'"}


def decompose_greek_char(ch: str):
    """Decompose a single Greek character into (base_letter, canonical_diacritics) or (None, None)."""
    nfd = unicodedata.normalize("NFD", ch)
    if not nfd:
        return None, None
    base = nfd[0]
    if base not in GREEK_BASE_SET:
        return None, None
    marks = []
    for m in nfd[1:]:
        if m == "\u0344":
            marks.extend(["\u0308", "\u0301"])
        elif m in GREEK_MARKS:
            marks.append(m)
    dia = "\u0308" if "\u0308" in marks else ""
    br = "\u0313" if "\u0313" in marks else ("\u0314" if "\u0314" in marks else "")
    acc = "\u0342" if "\u0342" in marks else ("\u0301" if "\u0301" in marks else ("\u0300" if "\u0300" in marks else ""))
    sub = "\u0345" if "\u0345" in marks else ""
    return base, dia + br + acc + sub


def compose_greek_char(base: str, diac: str) -> str:
    if not diac:
        return base
    return unicodedata.normalize("NFC", base + diac)


APPARATUS_RE = re.compile(r"[\u2e00-\u2e0d]+")


# Some editions have the apostrophe of an elision as a smooth breathing: δ̓, ἀλλ̓, παῤ, δἰ.
_CONSONANT = "[βγδζθκλμνπρστφχψ]"
_IN_WORD = "[\u0370-\u03ff\u1f00-\u1fbc\u1fc2-\u1ffc\u0300-\u0345]"
ELISION_RE = re.compile(f"(?:(?<={_CONSONANT})\u0313|(?<=(?<!{_IN_WORD})[δΔ]ι)\u0313)(?!{_IN_WORD})")
SMOOTH_RHO_RE = re.compile(f"(?<!{_IN_WORD})([ρΡ])\u0313(?={_IN_WORD})")


def restore_apostrophes(text: str) -> str:
    """Write the apostrophe where it stands as a breathing, and give a rho at the start of a word its rough one."""
    text = text.replace("ῤ", "ρ\u0313").replace("ἰ", "ι\u0313")
    text = SMOOTH_RHO_RE.sub("\\1\u0314", ELISION_RE.sub("’", text))
    return unicodedata.normalize("NFC", text)


def clean_greek_text(text: str) -> str:
    """Normalize NFC, strip SBLGNT apparatus markers, collapse whitespace, normalize oxia to acute."""
    text = restore_apostrophes(APPARATUS_RE.sub("", text))
    out = []
    for ch in text:
        b, d = decompose_greek_char(ch)
        if b is not None:
            out.append(compose_greek_char(b, d))
        else:
            out.append(ch)
    s = "".join(out)
    s = re.sub(r"\s+", " ", s).strip()
    return s


def has_greek_diacritics(text: str) -> bool:
    for ch in text:
        b, d = decompose_greek_char(ch)
        if b is not None and d:
            return True
    return False


def extract_sblgnt(sbl_dir: Path, out_tsv: Path):
    rows = []
    tot_words = 0
    for fp in sorted((sbl_dir / "data/sblgnt/text").glob("*.txt")):
        for line in fp.read_text(encoding="utf-8").splitlines():
            if "\t" not in line:
                continue
            ref, txt = line.split("\t", 1)
            cleaned = clean_greek_text(txt)
            if cleaned:
                rows.append((ref.strip(), cleaned))
                tot_words += len(cleaned.split())
    out_tsv.parent.mkdir(parents=True, exist_ok=True)
    with out_tsv.open("w", encoding="utf-8") as f:
        for ref, txt in rows:
            f.write(f"{ref}\t{txt}\n")
    print(f"SBLGNT: {len(rows):,} verses, {tot_words:,} tokens -> {out_tsv}")


def extract_byzantine(directory: Path, out_tsv: Path):
    """The Byzantine text-form of Robinson and Pierpont (2018, accents corrected 2023), public domain."""
    root = directory / "editions/rp2018-2023/csv/accented/no-variants"
    rows = []
    for path in sorted(root.glob("*.csv")):
        with path.open(encoding="utf-8") as f:
            for row in csv.DictReader(f):
                rows.append(f"{path.stem} {row['chapter']}:{row['verse']}\t{clean_greek_text(row['text'].replace('¶', ''))}")
    out_tsv.write_text("\n".join(rows) + "\n", encoding="utf-8")
    print(f"Byzantine NT: {len(rows):,} verses -> {out_tsv}")


def extract_lxx_swete(lxx_dir: Path, out_txt: Path):
    """Extract verses from Swete Septuagint (skipping ALL-CAPS incipit words with no diacritics)."""
    verses = []
    tot_words = 0
    for fp in sorted((lxx_dir / "data").glob("*.txt")):
        cur_ref = None
        cur_ws = []
        for line in fp.read_text(encoding="utf-8").splitlines():
            parts = line.strip().split()
            if len(parts) < 2:
                continue
            ref, tok = parts[0], parts[1]
            if ref != cur_ref:
                if cur_ws:
                    sent = clean_greek_text(" ".join(cur_ws))
                    if has_greek_diacritics(sent):
                        verses.append(sent)
                        tot_words += len(cur_ws)
                cur_ref = ref
                cur_ws = []
            # Skip unaccented ALL-CAPS incipits like ΕΝ ΑΡΧΗ at start of books
            if tok.isupper() and len(tok) > 1 and not has_greek_diacritics(tok):
                continue
            cur_ws.append(tok)
        if cur_ws:
            sent = clean_greek_text(" ".join(cur_ws))
            if has_greek_diacritics(sent):
                verses.append(sent)
                tot_words += len(cur_ws)
    out_txt.parent.mkdir(parents=True, exist_ok=True)
    with out_txt.open("w", encoding="utf-8") as f:
        for s in verses:
            f.write(s + "\n")
    print(f"LXX Swete: {len(verses):,} verses, {tot_words:,} words -> {out_txt}")


def extract_conllu(path: Path, out_txt: Path):
    """Extract sentences from a UD .conllu file and return set of referenced doc IDs."""
    sents = []
    doc_ids = set()
    cur_tokens = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.startswith("# newdoc id ="):
            doc_ids.add(line.split("=", 1)[1].strip())
        elif line.startswith("#"):
            continue
        elif not line.strip():
            if cur_tokens:
                # Reconstruct spacing cleanly using SpaceAfter=No
                pieces = []
                for form, no_space in cur_tokens:
                    pieces.append(form)
                    if not no_space:
                        pieces.append(" ")
                sent = clean_greek_text("".join(pieces))
                if sent and has_greek_diacritics(sent):
                    sents.append(sent)
                cur_tokens = []
        else:
            cols = line.split("\t")
            if len(cols) >= 10 and "-" not in cols[0] and "." not in cols[0]:
                form = cols[1]
                misc = cols[9]
                no_space = "SpaceAfter=No" in misc
                cur_tokens.append((form, no_space))
    if cur_tokens:
        pieces = []
        for form, no_space in cur_tokens:
            pieces.append(form)
            if not no_space:
                pieces.append(" ")
        sent = clean_greek_text("".join(pieces))
        if sent and has_greek_diacritics(sent):
            sents.append(sent)

    out_txt.parent.mkdir(parents=True, exist_ok=True)
    with out_txt.open("w", encoding="utf-8") as f:
        for s in sents:
            f.write(s + "\n")
    print(f"UD {path.name}: {len(sents):,} sentences -> {out_txt}")
    return doc_ids


SENT_SPLIT_RE = re.compile(r"(?<=[.;·!?])\s+|\n+")


def extract_perseus(perseus_dir: Path, exclude_tlgs: set[str], out_train: Path, out_test: Path):
    """Extract Classical Greek prose & poetry from Perseus canonical-greekLit, excluding UD test works."""
    xmls = sorted((perseus_dir / "data").rglob("*-grc*.xml"))
    train_sents = []
    test_sents = []
    train_words = test_words = skipped = 0

    # Deterministic 5% work-level holdout (excluding UD test TLG works completely from training!)
    kept_xmls = []
    for xp in xmls:
        stem = xp.name
        # Exclude any work overlapping UD Perseus test or Herodotus (tlg0016, in UD PROIEL test)
        if any(stem.startswith(tlg) for tlg in exclude_tlgs) or stem.startswith("tlg0016"):
            skipped += 1
            continue
        kept_xmls.append(xp)

    for idx, xp in enumerate(kept_xmls):
        try:
            tree = ET.parse(xp)
            root = tree.getroot()
        except Exception:
            continue
        # Extract text only from <body> (skip teiHeader metadata, notes, bibl, head)
        body = None
        for el in root.iter():
            if el.tag.endswith("}body") or el.tag == "body":
                body = el
                break
        if body is None:
            continue

        # Collect text excluding editorial <note>, <bibl>, <foreign>, <label>
        chunks = []
        def walk(node):
            tag = node.tag.split("}")[-1]
            if tag in ("note", "bibl", "label", "speaker", "head", "del"):
                if node.tail:
                    chunks.append(node.tail)
                return
            if node.text:
                chunks.append(node.text)
            for child in node:
                walk(child)
            if tag in ("p", "l", "div", "ab"):
                chunks.append("\n")
            if node.tail:
                chunks.append(node.tail)

        walk(body)
        full_text = "".join(chunks)
        is_test = (idx % 20 == 19)  # 5% strictly by work ID

        for seg in SENT_SPLIT_RE.split(full_text):
            seg = clean_greek_text(seg)
            if len(seg) < 12:
                continue
            # Require majority Greek characters and diacritics
            g_cnt = sum(1 for c in seg if decompose_greek_char(c)[0] is not None)
            if g_cnt < 8 or g_cnt < len(seg) * 0.55:
                continue
            if not has_greek_diacritics(seg):
                continue
            wcnt = len(seg.split())
            if is_test:
                test_sents.append(seg)
                test_words += wcnt
            else:
                train_sents.append(seg)
                train_words += wcnt

    out_train.parent.mkdir(parents=True, exist_ok=True)
    with out_train.open("w", encoding="utf-8") as f:
        for s in train_sents:
            f.write(s + "\n")
    with out_test.open("w", encoding="utf-8") as f:
        for s in test_sents:
            f.write(s + "\n")
    print(
        f"Perseus canonical-greekLit ({len(kept_xmls)} works, {skipped} excluded for zero-leakage): "
        f"train={len(train_sents):,} sents ({train_words:,}w), test={len(test_sents):,} sents ({test_words:,}w)"
    )


def main():
    data = Path("data")
    extract_sblgnt(data / "SBLGNT", data / "sblgnt_verses.tsv")
    extract_byzantine(data / "byztxt", data / "greek_byzantine_nt.tsv")
    extract_lxx_swete(data / "lxx-swete", data / "greek_lxx_train.txt")

    # UD Perseus & PROIEL
    perseus_test_docs = extract_conllu(
        data / "ud_grc_perseus/grc_perseus-ud-test.conllu",
        data / "greek_ud_perseus_test.txt",
    )
    extract_conllu(
        data / "ud_grc_perseus/grc_perseus-ud-train.conllu",
        data / "greek_ud_perseus_train.txt",
    )
    extract_conllu(
        data / "ud_grc_proiel/grc_proiel-ud-test.conllu",
        data / "greek_ud_proiel_test.txt",
    )
    extract_conllu(
        data / "ud_grc_proiel/grc_proiel-ud-train.conllu",
        data / "greek_ud_proiel_train.txt",
    )

    exclude_tlgs = set()
    for d in perseus_test_docs:
        m = re.match(r"(tlg\d+\.tlg\d+)", d)
        if m:
            exclude_tlgs.add(m.group(1))
    print(f"Excluding {len(exclude_tlgs)} UD Perseus test TLGs + tlg0016 (Herodotus) from Perseus train")
    extract_perseus(
        data / "canonical-greekLit",
        exclude_tlgs,
        data / "greek_perseus_train.txt",
        data / "greek_perseus_test.txt",
    )


if __name__ == "__main__":
    main()
