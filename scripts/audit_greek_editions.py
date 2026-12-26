"""Audit unwanted changes in the intact editions of eval_greek_readers.py."""
import argparse
import hashlib
import json
import re
import unicodedata
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from build_greek_font import ENCLITICS_SET
import eval_greek_partial as partial
import eval_greek_readers as readers
import eval_greek_works as works


def controls(text, words, baseline, guarded, counts):
    # Mask one class of readings at a time, retaining the surrounding text.
    for key, pattern in (("article", r"τοῦ"), ("capital", r"[ἩὉὮἪἬ]")):
        masked = re.sub(r"(?<!\w)" + pattern + r"(?!\w)", lambda m: works.G.strip_diacritics(m[0]), text)
        if masked == text:
            continue
        bare = works.G.extract_greek_words(masked)
        for (_, gold), (_, stripped), old, new in zip(
                words, bare, baseline(masked, bare), guarded(masked, bare), strict=True):
            if gold != stripped:
                counts[key] += 1
                counts[key + "_before"] += old == gold
                counts[key + "_after"] += new == gold


def audit(lines, default, guarded, baseline=None, probe=False):
    counts = Counter(dict.fromkeys(("words", "marked", "default_changes", "guarded_changes",
                                    "marked_changes", "bare_enclitic_changes", "lost_marks"), 0))
    if baseline:
        counts.update(dict.fromkeys(("previous_changes", "improved", "regressed"), 0))
    for raw in lines:
        text = unicodedata.normalize("NFC", raw)
        if any(unicodedata.category(c).startswith("M") for c in text + partial.strip_pitch(text)):
            continue
        words = works.G.extract_greek_words(text)
        if not words:
            continue
        new = guarded(text, words)
        if baseline:
            for (_, gold), old, revised in zip(words, baseline(text, words), new, strict=True):
                counts["previous_changes"] += old != gold
                counts["improved"] += old != gold and revised == gold
                counts["regressed"] += old == gold and revised != gold
            if probe:
                controls(text, words, baseline, guarded, counts)
        for (base, gold), normal, protected in zip(words, default(text, words), new, strict=True):
            counts["words"] += 1
            counts["marked"] += any(gold)
            counts["default_changes"] += normal != gold
            counts["guarded_changes"] += protected != gold
            counts["marked_changes"] += any(gold) and protected != gold
            counts["bare_enclitic_changes"] += not any(gold) and protected != gold and base in ENCLITICS_SET
            counts["lost_marks"] += partial.lost_mark(gold, protected)
    return dict(counts)


def score(task):
    key, source, args, probe = task
    path = works.checked_source(args.cache, key, f"{readers.URL}/{source['file']}", source["sha256"], args.download)
    lines = readers.sentences(path.read_bytes()) if path.suffix == ".xml" else works.read_sentences(path)
    def protected(path):
        return partial.shaper(path, script="Grek", features={"ss08": True})[1]
    return key, audit(lines, works.shaper(args.font)[1], protected(args.font), protected(args.baseline), probe)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--font", type=Path, default=readers.ROOT / "dist/PolytonicGentium.ttf")
    parser.add_argument("--baseline", type=Path, required=True, help="Polytonic Gentium 6.104 from d55f00b")
    parser.add_argument("--cache", type=Path, default=readers.ROOT / "data/greek-readers")
    parser.add_argument("--download", action="store_true")
    parser.add_argument("--jobs", type=int, default=1)
    args = parser.parse_args()
    sources = json.loads(readers.REPORT.read_text(encoding="utf-8"))["sources"]
    with ProcessPoolExecutor(args.jobs) as pool:
        report = readers.ROOT / "dist/benchmark_greek_intact.json"
        previous = json.loads(report.read_text(encoding="utf-8"))
        digest = hashlib.sha256(args.baseline.read_bytes()).hexdigest()
        if digest != previous["baseline_sha256"]:
            parser.error("Expected the 6.104 baseline from d55f00b")
        extra = previous["evaluation_sources"]
        fresh = previous["fresh_sources"]
        def run(batch, probe=False):
            return dict(pool.map(score, [(key, source, args, probe) for key, source in batch.items()]))
        holdout = run(fresh, True)
        rows = run(sources)
        evaluation = run(extra)
    print(json.dumps({"font_sha256": hashlib.sha256(args.font.read_bytes()).hexdigest(),
                      "sources": "benchmark_greek_readers.json", "revision": readers.REVISION,
                      "features": ["ss08"], "works": rows, "evaluation_sources": extra,
                      "evaluation": evaluation, "baseline_sha256": digest,
                      "fresh_sources": fresh, "fresh": holdout}, ensure_ascii=False, indent=2))
