"""Audit unwanted changes in the intact editions of eval_greek_readers.py."""
import argparse
import hashlib
import json
import unicodedata
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from build_greek_font import ENCLITICS_SET
import eval_greek_partial as partial
import eval_greek_readers as readers
import eval_greek_works as works


def audit(lines, default, guarded):
    counts = Counter(dict.fromkeys(("words", "marked", "default_changes", "guarded_changes",
                                    "marked_changes", "bare_enclitic_changes", "lost_marks"), 0))
    for raw in lines:
        text = unicodedata.normalize("NFC", raw)
        if any(unicodedata.category(c).startswith("M") for c in text + partial.strip_pitch(text)):
            continue
        words = works.G.extract_greek_words(text)
        if not words:
            continue
        for (base, gold), normal, protected in zip(words, default(text, words), guarded(text, words), strict=True):
            counts["words"] += 1
            counts["marked"] += any(gold)
            counts["default_changes"] += normal != gold
            counts["guarded_changes"] += protected != gold
            counts["marked_changes"] += any(gold) and protected != gold
            counts["bare_enclitic_changes"] += not any(gold) and protected != gold and base in ENCLITICS_SET
            counts["lost_marks"] += partial.lost_mark(gold, protected)
    return dict(counts)


def score(task):
    key, source, args = task
    path = works.checked_source(args.cache, key, f"{readers.URL}/{source['file']}", source["sha256"], args.download)
    lines = readers.sentences(path.read_bytes()) if path.suffix == ".xml" else works.read_sentences(path)
    return key, audit(lines, works.shaper(args.font)[1],
                      partial.shaper(args.font, script="Grek", features={"ss08": True})[1])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--font", type=Path, default=readers.ROOT / "dist/PolytonicGentium.ttf")
    parser.add_argument("--cache", type=Path, default=readers.ROOT / "data/greek-readers")
    parser.add_argument("--download", action="store_true")
    parser.add_argument("--jobs", type=int, default=1)
    args = parser.parse_args()
    sources = json.loads(readers.REPORT.read_text(encoding="utf-8"))["sources"]
    with ProcessPoolExecutor(args.jobs) as pool:
        report = readers.ROOT / "dist/benchmark_greek_intact.json"
        extra = json.loads(report.read_text(encoding="utf-8"))["evaluation_sources"]
        def run(batch):
            return dict(pool.map(score, [(key, source, args) for key, source in batch.items()]))
        rows = run(sources)
        evaluation = run(extra)
    print(json.dumps({"font_sha256": hashlib.sha256(args.font.read_bytes()).hexdigest(),
                      "sources": "benchmark_greek_readers.json", "revision": readers.REVISION,
                      "features": ["ss08"], "works": rows, "evaluation_sources": extra,
                      "evaluation": evaluation}, ensure_ascii=False, indent=2))
