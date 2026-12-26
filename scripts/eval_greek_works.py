#!/usr/bin/env python3
"""Evaluate individual works with the released Polytonic Gentium fonts.

    python scripts/eval_greek_works.py --download --jobs 3 > data/greek-works.json
    python scripts/eval_greek_works.py --only plato-apology

Add --baseline data/old-grc.ttf to reproduce the comparison after running
git show 22dc600:dist/PolytonicGentium.ttf > data/old-grc.ttf

The default cache is data/greek-works/. The command verifies SHA-256 for each
source before parsing it. Downloads are opt-in. The report contains source metadata and counts.

Scoring follows eval_greek_font.GREEK_MARKS: two breathings, three pitch
marks, diaeresis and subscript. Vowel quantity is outside that inventory.
Each Greek word counts, including words with no marks, except multi-letter
ALL CAPS (the UD benchmark convention). A second input removes pitch only.
'both' isolates words that retain one or more marks and need pitch recovery.
'conflicts' counts words missing any supplied mark on its original letter.
Pitch includes acute, grave and circumflex. NFC is applied before extraction.
The existing benchmark parser reads one NFC character per letter. Exclude
and count a whole sentence if any combining mark cannot be represented this
way. Excluded token counts are whitespace estimates, outside all scores.
"""
import argparse
import hashlib
import json
import re
import unicodedata
import xml.etree.ElementTree as ET
from concurrent.futures import ProcessPoolExecutor
from itertools import groupby
from pathlib import Path
from urllib.request import urlopen

import eval_greek_font as G
from eval_greek_partial import lost_mark, shaper as make_shaper, strip_pitch


def shaper(path):
    # A Latin reference like "[p. 341 b]" can make HarfBuzz choose Latin for
    # a Greek sentence. Set the script of the run without modifying its text.
    return make_shaper(path, script="Grek")


def evaluate(sentences, shape):
    """Score an iterable of sentence strings with eval_greek_partial.shaper."""
    counts = dict.fromkeys((
        "sentences", "words", "marked_words", "bare_exact", "partial_exact",
        "both_words", "both_exact", "supplied_words", "conflicts",
        "excluded_sentences", "excluded_tokens",
    ), 0)
    for sentence in sentences:
        gold = unicodedata.normalize("NFC", sentence)
        partial = strip_pitch(gold)
        if any(unicodedata.category(c).startswith("M") for c in gold + partial):
            counts["excluded_sentences"] += 1
            counts["excluded_tokens"] += len(gold.split())
            continue
        words = G.extract_greek_words(gold)
        if not words:
            continue
        retained = [(w, G.strip_pitch_accents(d)) for w, d in words]
        if G.extract_greek_words(partial) != retained:
            raise ValueError("Removing pitch altered other Greek marks")
        bare = G.strip_diacritics(gold)
        bare_result = shape(bare, words)
        partial_result = shape(partial, words) if partial != bare else bare_result
        counts["sentences"] += 1
        for (_, wanted), (_, kept), predicted, completed in zip(
            words, retained, bare_result, partial_result, strict=True
        ):
            counts["words"] += 1
            counts["marked_words"] += any(wanted)
            counts["bare_exact"] += predicted == wanted
            counts["partial_exact"] += completed == wanted
            if any(kept):
                counts["supplied_words"] += 1
                counts["conflicts"] += lost_mark(kept, completed)
                if kept != wanted:
                    counts["both_words"] += 1
                    counts["both_exact"] += completed == wanted
    if not counts["words"]:
        raise ValueError("No scoreable Greek words")
    for mode in ("bare", "partial", "both"):
        total = counts["both_words" if mode == "both" else "words"]
        counts[mode + "_pct"] = round(100 * counts[mode + "_exact"] / total, 3) if total else None
    return counts


def split_sentences(text):
    """Collapse layout whitespace, keeping stops at the end of each run."""
    text = " ".join(unicodedata.normalize("NFC", text).split())
    return re.split(r"(?<=[.;·]) ", text)


def kroll_body(xml):
    # Omit critical apparatus and metadata. Preserve tails following notes.
    body = ET.fromstring(xml).find(".//{*}body")
    if body is None:
        raise ValueError("No TEI body")

    def walk(node):
        tag = node.tag.split("}")[-1]
        if tag not in {"head", "note", "foreign", "del"}:
            yield node.text or ""
            for child in node:
                yield from walk(child)
            if tag in {"p", "div", "l"}:
                yield " "
        yield node.tail or ""

    # Printer's line breaks can divide a single Greek word in two.
    text = unicodedata.normalize("NFC", "".join(walk(body)))
    return re.sub(r"(?<=[Α-ωἀ-῿])\|?-\s*\n\s*(?=[α-ωἀ-῿])", "", text)


def read_sentences(path):
    if path.suffix == ".xml":
        return split_sentences(kroll_body(path.read_bytes()))
    if path.suffix == ".json":
        # A Stephanus or Bekker reference boundary can interrupt a sentence.
        rows = json.loads(path.read_text(encoding="utf-8"))
        return split_sentences(" ".join(row["text"] for row in rows))
    # Swete records each surface form in the second column, keyed by verse.
    lines = (line.split() for line in path.read_text(encoding="utf-8").splitlines() if line.strip())
    return [" ".join(row[1] for row in verse) for _, verse in groupby(lines, key=lambda row: row[0])]


# Each reader entry names the work, likely overlap and SHA-256 of the Greek
# text. Swete is a known training collection. No English translations used.
READERS = {
    "plato-apology": ("Apology", "possible",
        "9513ccd67800039fce7d3bdbea38007e4ddd9cac9dc8d7b411a92fc1ec8d9716"),
    "plato-phaedo": ("Phaedo", "possible",
        "eda61093b53305a8e5a0090c08059ad39dd98f67a06d5f6146007638342ebaa6"),
    "plato-symposium": ("Symposium", "possible",
        "45d8ed035c607a85aba9c92f6d31ccbaae56032f63a4795f2a82ad587e1de98a"),
    "plato-parmenides": ("Parmenides", "possible",
        "87d1b958079e9306930de15ea89bd87f28bb95d7eac6c036346c6358a8641b6b"),
    "plato-laches": ("Laches", "work_split",
        "9e888ff506935374f181a0c76daa5cb2a79131bd5f61f7d4064a503df919f443"),
    "plato-gorgias": ("Gorgias", "possible",
        "dec454486b8e436f293f3bfe48d781d0806d90c700cfdde8cbbbdae1f74d1519"),
    "plato-republic": ("Republic", "possible",
        "e8680efa69a40e962e10e89359ebef140366a86b1bae48ab515ac235bf052565"),
    "plato-timaeus": ("Timaeus", "possible",
        "0245f5ab360bc145207615f1b747360eb28ca46200120844b33aa4899b5d01dd"),
    "aristotle-cat": ("Categories", "not_listed",
        "4a389875999391722f9526bf4c149b5bc5f825586f8b0ccf9189421894a107e1"),
    "aristotle-int": ("De Interpretatione", "not_listed",
        "6fb4a0e0ec6f9cc9acfa40f9b386091c00b11648aa11bc52cd05b2ee0edc5e24"),
    "aristotle-phys": ("Physics", "not_listed",
        "418cd8006955ba65543a1addf23154cb7207d1327f7b19cefcb00467927b1ae6"),
    "aristotle-da": ("De Anima", "not_listed",
        "7f3ab620613f75b65c9551017edb57bc5181d8347563ebcd2b9faf7543f47bb5"),
    "aristotle-meta": ("Metaphysics", "possible",
        "41fe77070ae3734b2d4d91b23ad7812392872caa83e78d736b317932acddca4f"),
    "aristotle-en": ("Nicomachean Ethics", "possible",
        "c2a26d5c998c23a6c36395fa39956d68da8d4d6de6302effa3e92b4fa39c45ce"),
    "aristotle-poet": ("Poetics", "possible",
        "ba5566550ed4c9a1ce6a2d56f06c42f32648c6f8f45ece009bbc3b5c80298d6c"),
}
SWETE = {
    "17.Esdras_A.txt": ("1 Esdras",
        "f6c5eb90525214da21f03fce1cef9aa27d8c953fc0ad1c3808a4923bd291141c"),
    "20.Judith.txt": ("Judith",
        "ba3754992acd36d62bb33deb9e55d36c0afff9a0bd85a0477a6faa6346d14b65"),
    "21.Tobias.txt": ("Tobit",
        "8579c33a068422a483a0ed9f8a8c18ca4e47a939a8ed905cfeb781870fcd47a5"),
    "23.Machabaeorum_i.txt": ("1 Maccabees",
        "eadb7e31bef384a95c04f1e87215161e888adcb0a1eb7c3b8ad622538f21d2dd"),
    "24.Machabaeorum_ii.txt": ("2 Maccabees",
        "dfc6fa72df82fc9f7b7dddfba217bd9d23f594f2becbc842cea06ab67bef20e0"),
    "25.Machabaeorum_iii.txt": ("3 Maccabees",
        "d25c51be1121d1bffa81f4ce9438c43f840aa3f8629be7fd903c0ca9434fda56"),
    "26.Machabaeorum_iv.txt": ("4 Maccabees",
        "1e5ff49eb9a28401d97a23f876e42ff51b07871c7d28dd8668608f6549f50146"),
    "33.Sapientia_Salomonis.txt": ("Wisdom of Solomon",
        "7cc9ee8002a4779df009da3882cc375326326e30fad7e0d08554de9cb1577d49"),
    "34.Ecclesiasticus.txt": ("Sirach",
        "2f7dc2f23fee709008d56c25d8bcd55f708bc8c0412872463c46dbde876b3482"),
    "35.Psalmi_Salomonis.txt": ("Psalms of Solomon",
        "c1fc63b38fa47c4122c748c25a00031072403622a4a8cf2c2028ce8404ac4855"),
    "50.Baruch.txt": ("Baruch",
        "7bfcb974fee799e9494e3db0892c6d28f90e90e20f5bb8ec6c2125fb263f0b65"),
    "52.Epistula_Jeremiae.txt": ("Letter of Jeremiah",
        "9259f2bf8f623730fe5c0ecb3c874c1433a71e3e8e38a48d3d4f51b5d1bbe587"),
    "54.Susanna_translatio_Graeca.txt": ("Susanna (Old Greek)",
        "d2bb68ccf067fb56c89189a19e2a4c8ba3aa39ff2094597c3f49fcbbdef91d7a"),
    "55.Susanna_Theodotionis_versio.txt": ("Susanna (Theodotion)",
        "6cda918133aac828d9bb80b1c2bc56ee8409bf242a916ef566e9c2a8e1e8c633"),
    "58.Bel_et_Draco_translatio_Graeca.txt": ("Bel and the Dragon (Old Greek)",
        "32c0d1d26d98cd93ceb57ba3b82f6ef9352deae12a79d17da2e03fb44f0d4df5"),
    "59.Bel_et_Draco_Theodotionis_versio.txt": ("Bel and the Dragon (Theodotion)",
        "53158038827e0b0d1c288ad7f9a759632d9a0cf5ab6bf7852d4211181e919f72"),
}

FOLIO = "https://huggingface.co/datasets/cstr/crispfolio-sources/resolve/4c501792dc9a6e490cbaadece3b3f7f933774e95"
RAW = "https://raw.githubusercontent.com"
KROLL_URL = (f"{RAW}/OpenGreekAndLatin/First1KGreek/7d1ceb0a8849a07f79705836bd573917432bd173/"
             "data/tlg4036/tlg001/tlg4036.tlg001.opp-grc1.xml")
LXX_URL = f"{RAW}/nathans/lxx-swete/26bad3eb42bba98471d154c954e36a6f30a0279d/data"
ROOT = Path(__file__).resolve().parents[1]
EXPOSURE = {
    "possible": "The same work occurs in the reconstructed Perseus training split, possibly in another edition.",
    "work_split": "The work falls into the reconstructed Perseus 5% work split. Original training revision unknown.",
    "not_listed": "No matching work in the audited Perseus or UD training lists. Quotations may overlap.",
    "training": "Swete LXX is a training source. These results measure reproduction.",
}


def sources():
    for key, (title, exposure, digest) in READERS.items():
        author, slug = key.split("-", 1)
        url = f"{FOLIO}/authors/{author}/works/{slug}/{author}-reader/grc.json"
        yield key, author.title(), title, exposure, url, digest
    yield ("proclus-republic", "Proclus", "Commentary on the Republic", "not_listed",
           KROLL_URL, "7b379ed45f92878d94c45fa073caf8542c20ec458f2b82ad8349f4a5e5c67f80")
    for filename, (title, digest) in SWETE.items():
        yield "swete-" + filename[:2], "Swete", title, "training", f"{LXX_URL}/{filename}", digest


def checked_source(cache, key, url, digest, download):
    path = cache / (key + Path(url).suffix)
    if not path.exists():
        if not download:
            raise FileNotFoundError(f"{path} missing. Re-run with --download to cache sources.")
        with urlopen(url, timeout=90) as response:
            data = response.read()
        if hashlib.sha256(data).hexdigest() != digest:
            raise ValueError(f"Checksum mismatch for download of {key}")
        cache.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
    if hashlib.sha256(path.read_bytes()).hexdigest() != digest:
        raise ValueError(f"Checksum mismatch for {path}")
    return path


def score_work(args):
    source, cache, download, font, baseline = args
    key, author, title, exposure, url, digest = source
    sentences = read_sentences(checked_source(cache, key, url, digest, download))
    row = {"author": author, "title": title, "exposure": exposure, "url": url, "sha256": digest}
    row.update(evaluate(sentences, shaper(font)[1]))
    if baseline:
        old = evaluate(sentences, shaper(baseline)[1])
        row["baseline"] = {k: v for k, v in old.items() if k.endswith(("_exact", "_pct")) or k == "conflicts"}
    return key, row


def report(rows, font, baseline):
    result = {
        "font_sha256": hashlib.sha256(font.read_bytes()).hexdigest(),
        "baseline_sha256": hashlib.sha256(baseline.read_bytes()).hexdigest() if baseline else None,
        "method": "scripts/eval_greek_works.py",
        "unit": "Greek words including unmarked words, excluding multi-letter capitals. Scores compare breathings, pitch, diaeresis and iota subscript. Vowel length is outside the scoring inventory.",
        "inputs": {
            "bare": "All Greek diacritics removed.",
            "partial": "Only pitch accents removed across the entire text.",
            "both": "Subset of partial with at least one mark supplied and one pitch accent removed.",
            "conflicts": "Words losing one or more supplied marks in the partial-input run.",
        },
        "sources": {
            "Plato": "The Plato Reader, CC0 Greek via CrispFolio.",
            "Aristotle": "The Aristotle Reader, CC0 Greek via CrispFolio.",
            "Proclus": "Kroll 1899–1901, University of Leipzig / First1KGreek, CC BY-SA 4.0, evaluation only.",
            "Swete": "nathans/lxx-swete, CC BY-SA 4.0, evaluation only. Two readings each for Susanna and Bel.",
        },
        "exposure": EXPOSURE,
        "audit": {
            "method": "Reconstruct scripts/prepare_greek_data.py by sorted TEI path, omitting tlg0008.tlg001 "
                      "and tlg0016. Match works by CTS identifier. Check UD training headers for the same works. "
                      "The original training commit was not pinned. These are exposure estimates, not blind tests.",
            "PerseusDL/canonical-greekLit": "7d430e754771db61a4ae6dc3e79965bf937623e9",
            "UniversalDependencies/UD_Ancient_Greek-Perseus": "b4bac91d2e3ab80cf7ba8c117d35c1656b345086",
            "UniversalDependencies/UD_Ancient_Greek-PROIEL": "67c85ccd0db2cf19106a20691e4475b8e1e88047",
        },
        "works": dict(rows),
    }
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--font", type=Path, default=ROOT / "dist/PolytonicGentium.ttf")
    parser.add_argument("--baseline", type=Path)
    parser.add_argument("--cache", type=Path, default=ROOT / "data/greek-works")
    parser.add_argument("--download", action="store_true", help="download and verify missing evaluation sources")
    parser.add_argument("--only", action="append", choices=[s[0] for s in sources()])
    parser.add_argument("--jobs", type=int, default=1)
    args = parser.parse_args()
    tasks = [(s, args.cache, args.download, args.font, args.baseline)
             for s in sources() if not args.only or s[0] in args.only]
    with ProcessPoolExecutor(args.jobs) as pool:
        results = report(pool.map(score_work, tasks), args.font, args.baseline)
    print(json.dumps(results, indent=2, ensure_ascii=False))
