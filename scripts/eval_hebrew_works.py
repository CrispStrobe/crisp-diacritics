#!/usr/bin/env python3
"""Measure the Hebrew font on edition-specific Sefaria files, with no training step.

    python scripts/eval_hebrew_works.py --download --out data/hebrew-works.json
    python scripts/eval_hebrew_works.py --only mishnah-kelim --top 10

Needs data/wlc_tanakh.tsv and data/hebrew_diacritized/ from the ordinary corpus
preparation. The published report doubles as the immutable download manifest.
After the first verified download, omit --download to rerun entirely offline.
"""
import argparse
import hashlib
import html
import json
import re
import sys
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from multiprocessing import Pool
from pathlib import Path
from urllib.request import urlopen

import eval_corpora as C
import eval_hebrew_font as H
import pby

REPORT = Path("dist/benchmark_hebrew_works.json")
WLC_HASH = "f3c1c090a40ed54e7e949421e64d027af2eedeae5fd5dba7df6ec5b2fc335733"
CHUNK_SIZE = 96
PERMITTED = {"PD", "Public Domain", "CC0", "CC-BY"}


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def verify(raw, item):
    if digest(raw) != item["sha256"]:
        raise ValueError(f"{item['title']} changed. Check the edition and license before updating the manifest.")
    book = json.loads(raw)
    if (book["license"] not in PERMITTED or book["language"] != "he"
            or book["license"] != item["license"] or book["versionTitle"] != item["edition"]
            or book["title"] != item["title"]):
        raise ValueError(f"Unexpected edition or rights for {item['title']}")
    return book


def fetch(root, slug, item):
    path = root / (slug + ".json")
    if path.exists():
        verify(path.read_bytes(), item)
        return
    url = item["url"]
    if not url.startswith(("https://storage.googleapis.com/sefaria-export/json/",
                           "https://huggingface.co/datasets/cstr/crispfolio-sources/resolve/")):
        raise ValueError(url)
    with urlopen(url, timeout=90) as response:
        raw = response.read()
    verify(raw, item)
    path.write_bytes(raw)


def segments(book):
    """Keep punctuation and paragraph context. Remove Sefaria's numbering and HTML."""
    for line in C.strings(book["text"]):
        line = re.sub(r"<small>\s*[א-ת]{1,3}\s*</small>", " ", line)
        line = re.sub(r"<br\s*/?>", " ", line)
        line = C.STRAY.sub("", html.unescape(re.sub(r"<[^>]*>", "", line)))
        parts = line.split()
        for start in range(0, len(parts), CHUNK_SIZE):
            chunk = " ".join(parts[start:start + CHUNK_SIZE])
            if pby.WORD_RE.search(chunk):
                yield chunk


def overlaps(words, index):
    hit = [False] * len(words)
    for i in range(len(words) - 4):
        if " ".join(words[i:i + 5]) in index:
            hit[i:i + 5] = [True] * 5
    return hit


def reference_index(data):
    """Conservative overlap screen against raw training candidates before filtering.

    Uses within-file five-word windows, ignoring punctuation and niqqud. Does not
    include Project Ben-Yehuda or manually derived entries. No claim of a blind split.
    """
    hd = data / "hebrew_diacritized"
    pm = sorted((hd / "pre_modern").rglob("*.txt"))
    files = sorted(p for p in (hd / "rabanit").glob("*.txt")
                   if p.name not in ("orhot_hayim.txt", "tomer_dvora.txt"))
    files += sorted((hd / "religious").rglob("*.txt")) + pm[:int(0.9 * len(pm))]
    files += sorted((hd / "modern").rglob("*.txt"))
    if not files:
        raise ValueError("Missing hebrew_diacritized")
    index = set()
    hashes = hashlib.sha256()

    def add(text):
        words = re.findall("[א-ת]+", pby.strip_marks(text))
        index.update(" ".join(words[i:i + 5]) for i in range(len(words) - 4))

    for path in files:
        raw = path.read_bytes()
        hashes.update(f"{path.relative_to(hd).as_posix()} {digest(raw)}\n".encode())
        add(raw.decode("utf-8", errors="ignore"))
    wlc = (data / "wlc_tanakh.tsv").read_bytes()
    if digest(wlc) != WLC_HASH:
        raise ValueError("Expected the WLC preparation named in the published report")
    add(wlc.decode())
    return index, hashes.hexdigest()


def predictions(job):
    """One shaping pass per chunk. Only unpointed works use known-words mode."""
    line, unpointed = job
    src = pby.words(line)
    bare = pby.strip_marks(line)
    state = C._state
    got = H.shape_to_vocalized(state["font"], state["order"], state["g2m"], bare, {**state["features"], "ss03": unpointed})
    pred = pby.words(got)
    if [u for u, _ in src] != [u for u, _ in pred]:
        raise ValueError(f"Shaping changed word boundaries in {bare!r}")
    return [(u, g, d) for (u, g), (_, d) in zip(src, pred)]


def score(words, unpointed, index, errors=None):
    """Optionally count mismatching pairs in memory for local diagnostics only."""
    rows = Counter()
    hits = [] if unpointed else overlaps([u for u, _, _ in words], index)
    for pos, (u, gold, predicted) in enumerate(words):
        if len(u) < 2:
            continue
        rows["words"] += 1
        rows["marked"] += any(gold)
        if unpointed:
            rows["pointed_by_ss03"] += any(predicted)
            if errors is not None and not any(predicted):
                errors[(u, "unpointed")] += 1
            continue
        if not any(gold):
            continue
        same = gold == predicted
        if errors is not None and not same:
            errors[("".join(map(str.__add__, u, gold)), "".join(map(str.__add__, u, predicted)))] += 1
        rows["exact"] += same
        rows["letters"] += len(u)
        rows["exact_letters"] += sum(a == b for a, b in zip(gold, predicted))
        rows["without_conflict"] += all(set(a) <= set(b) for a, b in zip(gold, predicted))
        rows["reduced_exact"] += H.strip_dagesh_except_shuruq(u, gold) == H.strip_dagesh_except_shuruq(u, predicted)
        if not hits[pos]:
            rows["screened_words"] += 1
            rows["screened_exact"] += same
    return rows


def summary(counts):
    result = dict(counts)
    for col, total in (("pointed_by_ss03", "words"), ("exact", "marked"), ("exact_letters", "letters"),
                       ("without_conflict", "marked"), ("reduced_exact", "marked"),
                       ("screened_exact", "screened_words")):
        if col in counts and counts[total]:
            result[col + "_pct"] = round(100 * counts[col] / counts[total], 3)
    return result


def evaluate(args, sources, features=None):
    index, ref_hash = reference_index(args.data)
    groups = defaultdict(Counter)
    results = {}
    with Pool(args.jobs, C.open_font, (str(args.font), features or {})) as pool:
        for slug, item in sorted(sources.items()):
            book = verify((args.cache / (slug + ".json")).read_bytes(), item)
            unpointed = item["group"].endswith("_unpointed")
            chunks = list(segments(book))
            counts = Counter(chunks=len(chunks))
            errors = Counter() if args.top > 0 else None
            tasks = ((chunk, unpointed) for chunk in chunks)
            for batch in pool.imap(predictions, tasks, chunksize=8):
                counts.update(score(batch, unpointed, index, errors))
            groups[item["group"]].update(counts)
            results[slug] = summary(counts)
            print(slug, counts["words"], results[slug].get("exact_pct", results[slug].get("pointed_by_ss03_pct")),
                  file=sys.stderr, flush=True)
            if errors is not None:
                for (reference, predicted), count in errors.most_common(args.top):
                    print(f"  {count:6}  {reference} → {predicted}", file=sys.stderr)
    return {
        "font_sha256": digest(args.font.read_bytes()),
        "method": "scripts/eval_hebrew_works.py",
        "sefaria_index": "Sefaria/Sefaria-Export@b271cadec2cb978599a7742a7626eefc37a41cfa",
        "mishnah_excluded": ["Mishnah Ta'anit", "Pirkei Avot"],
        "exclusion_reason": "These two files reported an unknown license.",
        "screen": {
            "wlc_tanakh_sha256": WLC_HASH,
            "hebrew_diacritized": "elazarg/hebrew_diacritized@cb1dfa190f345679fd38b163c89e168743484086",
            "candidate_paths_and_hashes_sha256": ref_hash,
            "limitations": "Pre-filter candidates plus WLC, without literary texts or hand-built rules. Not a blind test.",
        },
        "method_notes": [
            "All chunks of the vocalized editions. Exact counts compare normalized niqqud on marked reference words only.",
            "One-letter forms and abbreviations recognized by pby.words are excluded. Citations are retained.",
            "Without conflict means all reference marks were predicted, allowing additions. Reduced ignores dagesh except on vav.",
            "Screened excludes marked words in a matching five-word run within the chunk against the candidate index.",
            "Unpointed groups measure ss03 output coverage only. All works use chunks of up to 96 whitespace tokens.",
            "The 12 unpointed works come from the earlier CrispFolio corpus used to improve spelling coverage.",
        ],
        "groups": {name: summary(counts) for name, counts in sorted(groups.items())},
        "works": results,
        "sources": sources,
    }


def describe_mishnah(report):
    """Distinguish evaluation of ss06 from the 61-tractate default report."""
    report["features"] = ["ss06"]
    report["method_notes"][4:] = [
        "Only tractates reserved in derive_mishnah. No ss06 rules were derived from these files.",
        "The original font may have seen related passages. Chunks contain up to 96 whitespace tokens.",
    ]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--data", type=Path, default=Path("data"))
    parser.add_argument("--cache", type=Path, default=Path("data/hebrew-works"))
    parser.add_argument("--font", type=Path, default=Path("dist/NiqqudNoto.ttf"))
    parser.add_argument("--jobs", type=int, default=3)
    parser.add_argument("--download", action="store_true")
    parser.add_argument("--mishnah", action="store_true",
                        help="score only the 18 reserved Kaufmann tractates with ss06 enabled")
    parser.add_argument("--only", nargs="+", help="source keys to evaluate instead of all works")
    parser.add_argument("--top", type=int, default=0, help="print frequent errors or uncovered words to stderr")
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    saved = json.loads(REPORT.read_text(encoding="utf-8"))
    sources = saved["sources"]
    if args.mishnah:
        from derive_mishnah import HELD_OUT
        sources = {"mishnah-" + key: sources["mishnah-" + key] for key in HELD_OUT}
    if args.only:
        if set(args.only) - set(sources):
            parser.error("Unknown source key")
        sources = {key: sources[key] for key in args.only}
    if args.download:
        args.cache.mkdir(parents=True, exist_ok=True)
        with ThreadPoolExecutor(4) as threads:
            list(threads.map(lambda pair: fetch(args.cache, *pair), sources.items()))
    report = evaluate(args, sources, {"ss06": True} if args.mishnah else {})
    if args.mishnah:
        describe_mishnah(report)
    expected = saved.get("screen", {}).get("candidate_paths_and_hashes_sha256")
    if expected and report["screen"]["candidate_paths_and_hashes_sha256"] != expected:
        raise SystemExit("Training candidates changed. Check out the pinned hebrew_diacritized revision.")
    text = json.dumps(report, ensure_ascii=False, indent=2)
    if args.out:
        args.out.write_text(text + "\n", encoding="utf-8")
    else:
        print(text)
