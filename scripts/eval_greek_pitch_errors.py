#!/usr/bin/env python3
"""Study pitch-only restoration errors on independent Greek editions (GR-HQ-1).

Usage:
    .venv/bin/python scripts/eval_greek_pitch_errors.py --jobs 4 \
        --json experiments/greek-pitch/report.json \
        --md experiments/greek-pitch/report.md

Tracks supplied-mark conflicts, bare-text vs pitch-only accuracy, and a
mutually exclusive primary pitch-error taxonomy alongside cross-cutting
punctuation, enclitic, and retained-mark flags.
"""
import argparse
import json
import re
import unicodedata
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from build_greek_font import ENCLITICS_SET
import eval_greek_font as G
import eval_greek_partial as partial
import eval_greek_readers as readers
import eval_greek_works as works
from eval_greek_tei import sentences as tei_sentences

ROOT = Path(__file__).resolve().parents[1]
PITCH_CHARS = frozenset({"\u0300", "\u0301", "\u0342"})
PUNCT_CHARS = frozenset(",.;··;:!?")
WORD_RE = re.compile(r"[\u0370-\u03FF\u1F00-\u1FFF]+")


def pitch_positions(marks_tuple):
    """Return list of (index, pitch_char) pairs for a word's mark tuple."""
    out = []
    for i, m in enumerate(marks_tuple):
        for ch in m:
            if ch in PITCH_CHARS:
                out.append((i, ch))
    return out


def classify_pitch_error(wanted, completed):
    """Classify a single word mismatch (wanted != completed) into one primary bucket."""
    if wanted == completed:
        return None
    if G.strip_pitch_accents(wanted) != G.strip_pitch_accents(completed):
        return "non_pitch_change"
    if G.normalize_grave_to_acute(wanted) == G.normalize_grave_to_acute(completed):
        return "grave_acute_only"
    wp = pitch_positions(wanted)
    cp = pitch_positions(completed)
    if len(wp) >= 2 or len(cp) >= 2:
        return "enclitic_double_accent"
    if wp and not cp:
        return "missing_pitch"
    if cp and not wp:
        return "spurious_pitch"
    if len(wp) == 1 and len(cp) == 1 and wp[0][0] == cp[0][0]:
        return "pitch_kind_only"
    return "wrong_syllable"


def spell(letters, marks):
    return unicodedata.normalize("NFC", "".join(c + m for c, m in zip(letters, marks, strict=True)))


def word_punct_flags(gold, word_count):
    """Return list of booleans indicating whether each Greek word precedes punctuation."""
    matches = list(WORD_RE.finditer(gold))
    if len(matches) != word_count:
        return [False] * word_count
    flags = []
    for m in matches:
        tail = gold[m.end():].lstrip()
        flags.append(bool(tail) and tail[0] in PUNCT_CHARS)
    return flags


def analyze_work(task):
    group_name, work_name, lines, font_path = task
    _, shape = works.shaper(font_path)
    counts = Counter()
    categories = Counter()
    flags = Counter()
    all_pairs = Counter()
    both_pairs = Counter()

    for sentence in lines:
        gold = unicodedata.normalize("NFC", sentence)
        stripped_pitch = partial.strip_pitch(gold)
        if any(unicodedata.category(c).startswith("M") for c in gold + stripped_pitch):
            counts["excluded_sentences"] += 1
            continue
        words = G.extract_greek_words(gold)
        if not words:
            continue
        retained = [(w, G.strip_pitch_accents(d)) for w, d in words]
        bare = G.strip_diacritics(gold)
        bare_pred = shape(bare, words)
        part_pred = shape(stripped_pitch, words) if stripped_pitch != bare else bare_pred
        punct_after = word_punct_flags(gold, len(words))
        bare_lowers = [w.lower() for w, _ in words]

        counts["sentences"] += 1
        for i, ((letters, wanted), (_, kept), b_got, p_got) in enumerate(
            zip(words, retained, bare_pred, part_pred, strict=True)
        ):
            counts["words"] += 1
            counts["bare_exact"] += int(b_got == wanted)
            counts["partial_exact"] += int(p_got == wanted)
            is_both = False
            if any(kept):
                counts["supplied_words"] += 1
                counts["supplied_conflicts"] += int(partial.lost_mark(kept, p_got))
                if kept != wanted:
                    is_both = True
                    counts["both_words"] += 1
                    counts["both_exact"] += int(p_got == wanted)

            if p_got != wanted:
                cat = classify_pitch_error(wanted, p_got)
                categories[cat] += 1
                next_is_encl = (i + 1 < len(bare_lowers)) and (bare_lowers[i + 1] in ENCLITICS_SET)
                is_encl = bare_lowers[i] in ENCLITICS_SET
                if is_encl or next_is_encl or cat == "enclitic_double_accent":
                    flags["enclitic_context"] += 1
                if punct_after[i]:
                    flags["before_punctuation"] += 1
                if is_both:
                    flags["in_both_subset"] += 1
                    both_pairs[(spell(letters, wanted), spell(letters, p_got))] += 1
                all_pairs[(spell(letters, wanted), spell(letters, p_got))] += 1

    return group_name, work_name, dict(counts), dict(categories), dict(flags), all_pairs, both_pairs


def load_tasks(data_dir, font_path):
    tasks = []
    # 1. Vetera Novis TEI (5 works: Dionysius & Proclus — outside training)
    tei_dir = data_dir / "greek-tei"
    if tei_dir.exists():
        for p in sorted(tei_dir.glob("*.xml")):
            tasks.append(("greek_tei", p.stem, list(tei_sentences(p.read_bytes())), font_path))

    # 2. Pinned 20 additional Greek readers (from dist/benchmark_greek_readers.json)
    readers_report = json.loads((ROOT / "dist/benchmark_greek_readers.json").read_text(encoding="utf-8"))
    readers_dir = data_dir / "greek-readers"
    if readers_dir.exists():
        for key, src in readers_report["sources"].items():
            fname = Path(src["file"]).name
            # Cached files use key + suffix
            cand = readers_dir / (key + Path(fname).suffix)
            if not cand.exists():
                cand = readers_dir / fname
            if not cand.exists():
                continue
            lines = list(tei_sentences(cand.read_bytes())) if cand.suffix == ".xml" else list(works.read_sentences(cand))
            tasks.append(("greek_readers_20", key, lines, font_path))

    # 3. 10 paired default-benchmark works (Vetera Novis Aristotle + Plato)
    defaults_dir = data_dir / "defaults"
    if defaults_dir.exists():
        for p in sorted(defaults_dir.glob("*.xml")):
            tasks.append(("paired_10", p.stem, list(tei_sentences(p.read_bytes())), font_path))

    # 4. UD Perseus & PROIEL test sets
    for name in ("greek_ud_perseus_test.txt", "greek_ud_proiel_test.txt"):
        p = data_dir / name
        if p.exists():
            lines = [line.strip() for line in p.read_text(encoding="utf-8").splitlines() if line.strip()]
            tasks.append(("ud_tests", p.stem, lines, font_path))

    return tasks


def aggregate(results):
    order = ["greek_tei", "greek_readers_20", "paired_10", "ud_tests"]
    by_group = {
        g: {
            "works": 0,
            "counts": Counter(),
            "categories": Counter(),
            "flags": Counter(),
            "all_pairs": Counter(),
            "both_pairs": Counter(),
        }
        for g in order
    }
    for group_name, _work_name, c, cats, fl, ap, bp in results:
        slot = by_group[group_name]
        slot["works"] += 1
        slot["counts"].update(c)
        slot["categories"].update(cats)
        slot["flags"].update(fl)
        slot["all_pairs"].update(ap)
        slot["both_pairs"].update(bp)

    groups_out = []
    grand_counts = Counter()
    grand_cats = Counter()
    grand_flags = Counter()
    grand_all_pairs = Counter()
    grand_both_pairs = Counter()

    for g in order:
        slot = by_group[g]
        if slot["works"] == 0:
            continue
        c = slot["counts"]
        cats = slot["categories"]
        fl = slot["flags"]
        errors = c["words"] - c["partial_exact"]
        if sum(cats.values()) != errors:
            raise ValueError(f"{g}: category sum {sum(cats.values())} != pitch errors {errors}")
        grand_counts.update(c)
        grand_cats.update(cats)
        grand_flags.update(fl)
        grand_all_pairs.update(slot["all_pairs"])
        grand_both_pairs.update(slot["both_pairs"])
        groups_out.append({
            "name": g,
            "works": slot["works"],
            "words": c["words"],
            "bare_exact": c["bare_exact"],
            "bare_pct": round(100 * c["bare_exact"] / c["words"], 3),
            "partial_exact": c["partial_exact"],
            "partial_pct": round(100 * c["partial_exact"] / c["words"], 3),
            "both_words": c["both_words"],
            "both_exact": c["both_exact"],
            "both_pct": round(100 * c["both_exact"] / c["both_words"], 3) if c["both_words"] else None,
            "supplied_words": c["supplied_words"],
            "supplied_conflicts": c["supplied_conflicts"],
            "pitch_errors": errors,
            "categories": dict(cats),
            "flags": dict(fl),
            "top_errors": [
                {"reference": r, "prediction": p, "count": n}
                for (r, p), n in slot["all_pairs"].most_common(12)
            ],
        })

    tot_errors = grand_counts["words"] - grand_counts["partial_exact"]
    return {
        "groups": groups_out,
        "totals": {
            "works": sum(g["works"] for g in groups_out),
            "words": grand_counts["words"],
            "bare_exact": grand_counts["bare_exact"],
            "bare_pct": round(100 * grand_counts["bare_exact"] / grand_counts["words"], 3),
            "partial_exact": grand_counts["partial_exact"],
            "partial_pct": round(100 * grand_counts["partial_exact"] / grand_counts["words"], 3),
            "both_words": grand_counts["both_words"],
            "both_exact": grand_counts["both_exact"],
            "both_pct": round(100 * grand_counts["both_exact"] / grand_counts["both_words"], 3),
            "supplied_words": grand_counts["supplied_words"],
            "supplied_conflicts": grand_counts["supplied_conflicts"],
            "pitch_errors": tot_errors,
            "categories": dict(grand_cats),
            "flags": dict(grand_flags),
            "top_errors": [
                {"reference": r, "prediction": p, "count": n}
                for (r, p), n in grand_all_pairs.most_common(20)
            ],
            "top_both_errors": [
                {"reference": r, "prediction": p, "count": n}
                for (r, p), n in grand_both_pairs.most_common(15)
            ],
        },
    }


def render_markdown(report):
    t = report["totals"]
    cats = t["categories"]
    fl = t["flags"]
    err = t["pitch_errors"]

    def pct(n):
        return f"{100 * n / err:.1f}%" if err else "0.0%"

    lines = [
        "# Ancient Greek Pitch-Only Error Study (`GR-HQ-1`)",
        "",
        f"- **Font:** `{report['font']}` (`sha256: {report['font_sha256'][:16]}…`)",
        f"- **Method:** `{report['method']}`",
        f"- **Scope:** {t['works']} Greek works ({t['words']:,} scored words; {t['both_words']:,} words retaining non-pitch marks and needing pitch recovery).",
        "",
        "## 1. Bare-Text vs Pitch-Only Accuracy by Edition Group",
        "",
        "| Edition group | Works | Words | Bare exact | Pitch-removed exact | Retained-mark subset (`both`) | Supplied conflicts |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for g in report["groups"]:
        lines.append(
            f"| `{g['name']}` | {g['works']} | {g['words']:,} | {g['bare_pct']:.3f}% | {g['partial_pct']:.3f}% | "
            f"{g['both_pct']:.3f}% ({g['both_exact']:,}/{g['both_words']:,}) | {g['supplied_conflicts']} / {g['supplied_words']:,} |"
        )
    lines.append(
        f"| **Total** | **{t['works']}** | **{t['words']:,}** | **{t['bare_pct']:.3f}%** | **{t['partial_pct']:.3f}%** | "
        f"**{t['both_pct']:.3f}% ({t['both_exact']:,}/{t['both_words']:,})** | **{t['supplied_conflicts']} / {t['supplied_words']:,}** |"
    )

    lines += [
        "",
        "## 2. Mutually Exclusive Pitch-Error Taxonomy",
        "",
        f"Across all **{err:,}** pitch-removed word mismatches (`words - partial_exact`):",
        "",
        "| Error category | Count | Share of errors | Notes |",
        "|---|---:|---:|---|",
        f"| `grave_acute_only` | {cats.get('grave_acute_only', 0):,} | {pct(cats.get('grave_acute_only', 0))} | Oxytone acute vs grave only (punctuation, enclitics, or clause boundary) |",
        f"| `wrong_syllable` | {cats.get('wrong_syllable', 0):,} | {pct(cats.get('wrong_syllable', 0))} | Single pitch placed on a different vowel (e.g. OOV / homograph / inflection) |",
        f"| `pitch_kind_only` | {cats.get('pitch_kind_only', 0):,} | {pct(cats.get('pitch_kind_only', 0))} | Acute/grave vs circumflex on the same vowel |",
        f"| `spurious_pitch` | {cats.get('spurious_pitch', 0):,} | {pct(cats.get('spurious_pitch', 0))} | Added pitch to an unaccented word (enclitics/proclitics) |",
        f"| `enclitic_double_accent` | {cats.get('enclitic_double_accent', 0):,} | {pct(cats.get('enclitic_double_accent', 0))} | Missing or extra second accent from enclitic throwback |",
        f"| `missing_pitch` | {cats.get('missing_pitch', 0):,} | {pct(cats.get('missing_pitch', 0))} | Left an accented word without pitch |",
        f"| `non_pitch_change` | {cats.get('non_pitch_change', 0):,} | {pct(cats.get('non_pitch_change', 0))} | Breathing/subscript difference on a bare word lacking supplied marks |",
        "",
        "### Cross-cutting structural flags (non-exclusive)",
        "",
        f"- **Enclitic context** (enclitic word, word before an enclitic, or double-accent throwback): **{fl.get('enclitic_context', 0):,}** ({pct(fl.get('enclitic_context', 0))})",
        f"- **Immediately before punctuation** (`, . ; · · ; : ! ?`): **{fl.get('before_punctuation', 0):,}** ({pct(fl.get('before_punctuation', 0))})",
        f"- **Inside retained-mark subset (`both`)**: **{fl.get('in_both_subset', 0):,}** ({pct(fl.get('in_both_subset', 0))})",
        "",
        "## 3. Top Pitch-Only Mismatches (All Words)",
        "",
        "| Reference | Prediction | Count |",
        "|---|---|---:|",
    ]
    for row in t["top_errors"]:
        lines.append(f"| `{row['reference']}` | `{row['prediction']}` | {row['count']:,} |")

    lines += [
        "",
        "## 4. Top Mismatches in the Retained-Mark Subset (`both`)",
        "",
        "| Reference | Prediction | Count |",
        "|---|---|---:|",
    ]
    for row in t["top_both_errors"]:
        lines.append(f"| `{row['reference']}` | `{row['prediction']}` | {row['count']:,} |")
    lines.append("")
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--font", type=Path, default=ROOT / "dist/PolytonicGentium.ttf")
    parser.add_argument("--data", type=Path, default=ROOT / "data")
    parser.add_argument("--jobs", type=int, default=4)
    parser.add_argument("--json", type=Path, dest="json_out")
    parser.add_argument("--md", type=Path, dest="md_out")
    args = parser.parse_args()

    digest, _ = works.shaper(args.font)
    tasks = load_tasks(args.data, args.font)
    with ProcessPoolExecutor(args.jobs) as pool:
        results = list(pool.map(analyze_work, tasks))
    summary = aggregate(results)
    report = {
        "font": str(args.font.relative_to(ROOT)) if args.font.is_relative_to(ROOT) else str(args.font),
        "font_sha256": digest,
        "method": "scripts/eval_greek_pitch_errors.py",
        **summary,
    }
    md = render_markdown(report)
    if args.json_out:
        args.json_out.parent.mkdir(parents=True, exist_ok=True)
        args.json_out.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    if args.md_out:
        args.md_out.parent.mkdir(parents=True, exist_ok=True)
        args.md_out.write_text(md, encoding="utf-8")
    print(md)


if __name__ == "__main__":
    main()
