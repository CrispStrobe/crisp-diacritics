#!/usr/bin/env python3
"""Compare the two releases on 20 more Greek works in CrispFolio.

    git show 22dc600:dist/PolytonicGentium.ttf > data/6.102.ttf
    python scripts/eval_greek_readers.py --download --baseline data/6.102.ttf --jobs 2

The published report provides the immutable list of source paths and digests.
None of these files are used by the build. Older training texts can overlap.
"""
import argparse
import hashlib
import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import eval_greek_works as works
from eval_greek_tei import sentences

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "dist/benchmark_greek_readers.json"
REVISION = "5548ba48f4e478774f2b653d4da217c8554c94e6"
URL = "https://huggingface.co/datasets/cstr/crispfolio-sources/resolve/" + REVISION


def score(task):
    key, source, args = task
    path = works.checked_source(args.cache, key, f"{URL}/{source['file']}", source["sha256"], args.download)
    lines = list(sentences(path.read_bytes())) if path.suffix == ".xml" else works.read_sentences(path)
    old = works.evaluate(lines, works.shaper(args.baseline)[1])
    new = works.evaluate(lines, works.shaper(args.font)[1])
    return key, new, old


def report(sources, font, baseline, results):
    rows = {}
    for key, new, old in results:
        for field in ("words", "marked_words", "both_words", "supplied_words", "sentences"):
            if new[field] != old[field]:
                raise ValueError(f"{key}: {field} denominator changed")
        rows[key] = {**new, "baseline": {k: v for k, v in old.items()
                                        if k.endswith(("_exact", "_pct")) or k == "conflicts"}}
    return {
        "font_sha256": hashlib.sha256(font.read_bytes()).hexdigest(),
        "baseline_sha256": hashlib.sha256(baseline.read_bytes()).hexdigest(),
        "method": "scripts/eval_greek_readers.py",
        "scope": "Plato and Aristotle Reader JSON and Greek edition paragraphs from Vetera Novis via CrispFolio.",
        "training": "No tuning on this batch. Original training may contain the same works or quotations.",
        "metric": "As in eval_greek_works.py. Both counts words retaining marks and lacking pitch after stripping pitch.",
        "revision": REVISION,
        "sources": sources,
        "works": rows,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--font", type=Path, default=ROOT / "dist/PolytonicGentium.ttf")
    parser.add_argument("--baseline", type=Path, required=True)
    parser.add_argument("--cache", type=Path, default=ROOT / "data/greek-readers")
    parser.add_argument("--download", action="store_true")
    parser.add_argument("--jobs", type=int, default=1)
    args = parser.parse_args()
    sources = json.loads(REPORT.read_text(encoding="utf-8"))["sources"]
    with ProcessPoolExecutor(args.jobs) as pool:
        results = pool.map(score, [(key, source, args) for key, source in sources.items()])
        print(json.dumps(report(sources, args.font, args.baseline, results), ensure_ascii=False, indent=2))
