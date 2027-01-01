#!/usr/bin/env python3
"""Study Hebrew niqqud restoration errors across commentaries and held-out sets (HEB-HQ-1).

Usage:
    .venv/bin/python scripts/eval_hebrew_errors.py --jobs 4 \
        --json experiments/hebrew-errors/report.json \
        --md experiments/hebrew-errors/report.md

Measures exact word accuracy, ss01 reduced accuracy, ss03 lexicon coverage
(separating OOV vs in-vocabulary errors), a mutually exclusive 8-bucket primary
error taxonomy, and top in-vocabulary word and bigram error patterns.
"""
import argparse
import hashlib
import json
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import eval_corpora as C
import eval_hebrew_font as H
import eval_hebrew_works as works
import pby

ROOT = Path(__file__).resolve().parents[1]
PROCLITICS = frozenset("בכלמהוש")
A_VOWELS = frozenset({"\u05b8", "\u05b7", "\u05b2"})  # kamatz, patach, hataf-patach
E_VOWELS = frozenset({"\u05b5", "\u05b6", "\u05b1"})  # tzere, segol, hataf-segol
SHIN_SIN = frozenset({H.SHIN_DOT, H.SIN_DOT})

CATEGORIES = (
    "missing_niqqud",
    "dagesh_only",
    "shin_sin_only",
    "kamatz_patach_only",
    "tzere_segol_only",
    "prefix_only",
    "suffix_only",
    "stem_or_homograph",
)

CATEGORY_NOTES = {
    "missing_niqqud": "Predicted word left completely unpointed (e.g. long/skipped form)",
    "dagesh_only": "Differs only in non-shuruq dagesh/mappiq (matches under ss01 reduced)",
    "shin_sin_only": "Differs only in shin/sin dot (U+05C1 vs U+05C2)",
    "kamatz_patach_only": "Differs only in kamatz/patach/hataf-patach vowel length",
    "tzere_segol_only": "Differs only in tzere/segol/hataf-segol vowel length",
    "prefix_only": "Differs only on initial proclitic prefix letter (ב/כ/ל/מ/ה/ו/ש)",
    "suffix_only": "Differs only on the final letter (construct/pronominal/pausal ending)",
    "stem_or_homograph": "Other internal vowel/pattern mismatch (homograph, binyan, or OOV stem)",
}


def spell(base: str, marks: tuple) -> str:
    return "".join(ch + m for ch, m in zip(base, marks))


def _fold_marks(marks: tuple, fold_set: frozenset, replacement: str) -> tuple:
    return tuple("".join(replacement if c in fold_set else c for c in m) for m in marks)


def classify_hebrew_error(base: str, gold: tuple, pred: tuple):
    """Classify a single Hebrew word mismatch (gold != pred) into one primary bucket."""
    if gold == pred:
        return None
    if not any(pred):
        return "missing_niqqud"
    if H.strip_dagesh_except_shuruq(base, gold) == H.strip_dagesh_except_shuruq(base, pred):
        return "dagesh_only"
    if _fold_marks(gold, SHIN_SIN, "") == _fold_marks(pred, SHIN_SIN, ""):
        return "shin_sin_only"
    if _fold_marks(gold, A_VOWELS, "A") == _fold_marks(pred, A_VOWELS, "A"):
        return "kamatz_patach_only"
    if _fold_marks(gold, E_VOWELS, "E") == _fold_marks(pred, E_VOWELS, "E"):
        return "tzere_segol_only"
    if len(base) >= 3 and base[0] in PROCLITICS and gold[1:] == pred[1:]:
        return "prefix_only"
    if len(base) >= 3 and gold[:-1] == pred[:-1]:
        return "suffix_only"
    return "stem_or_homograph"


def load_tasks(data_dir: Path, font_path: Path):
    """Return list of (group, key, segments_list, font_path) tasks."""
    tasks = []
    # 1. Eight complete CC0 Sefaria commentaries (data/defaults/*.json)
    for path in sorted((data_dir / "defaults").glob("*.json")):
        book = json.loads(path.read_text(encoding="utf-8"))
        segs = list(works.segments(book))
        tasks.append(("commentaries_8", path.stem, segs, font_path))
    # 2. Held-out classical, modern, and Dicta test corpora
    for group, fname in (
        ("classical_test", "hebrew_classical_test.txt"),
        ("modern_test", "hebrew_modern_test.txt"),
        ("dicta_test", "hebrew_dicta_test.txt"),
    ):
        p = data_dir / fname
        if p.exists():
            lines = [ln.strip() for ln in p.read_text(encoding="utf-8").splitlines() if pby.WORD_RE.search(ln)]
            tasks.append((group, fname.removesuffix(".txt"), lines, font_path))
    return tasks


def analyze_work(task):
    group, key, lines, font_path = task
    C.open_font(str(font_path), {})
    state = C._state
    font, order, g2m = state["font"], state["order"], state["g2m"]

    counts = Counter()
    cats = Counter()
    cats_invocab = Counter()
    cats_oov = Counter()
    flags = Counter()
    top_all = Counter()
    top_invocab = Counter()
    top_invocab_base = Counter()
    prev_bigrams = Counter()
    next_bigrams = Counter()

    for line in lines:
        src = pby.words(line)
        if not src:
            continue
        bare = pby.strip_marks(line)
        got_def = H.shape_to_vocalized(font, order, g2m, bare, {})
        pred_def = pby.words(got_def)
        if [u for u, _ in src] != [u for u, _ in pred_def]:
            counts["skipped_lines"] += 1
            continue
        got_ss03 = H.shape_to_vocalized(font, order, g2m, bare, {"ss03": True})
        pred_ss03 = pby.words(got_ss03)
        if [u for u, _ in src] != [u for u, _ in pred_ss03]:
            counts["skipped_lines"] += 1
            continue

        n_words = len(src)
        for i, ((u, gold), (_, pred), (_, p_ss03)) in enumerate(zip(src, pred_def, pred_ss03)):
            if len(u) < 2 or not any(gold):
                continue
            counts["marked"] += 1
            counts["letters"] += len(u)
            counts["exact_letters"] += sum(a == b for a, b in zip(gold, pred))
            is_oov = not any(p_ss03)
            if is_oov:
                counts["oov_words"] += 1
            else:
                counts["invocab_words"] += 1

            red_ok = H.strip_dagesh_except_shuruq(u, gold) == H.strip_dagesh_except_shuruq(u, pred)
            if red_ok:
                counts["reduced_exact"] += 1

            if gold == pred:
                counts["exact"] += 1
                if is_oov:
                    counts["oov_exact"] += 1
                else:
                    counts["invocab_exact"] += 1
                continue

            cat = classify_hebrew_error(u, gold, pred)
            cats[cat] += 1
            if is_oov:
                cats_oov[cat] += 1
                flags["oov_ss03"] += 1
            else:
                cats_invocab[cat] += 1
                flags["invocab_ss03"] += 1
            if red_ok:
                flags["reduced_matches"] += 1
            if len(u) >= 3 and u[0] in PROCLITICS:
                flags["starts_with_proclitic"] += 1
            if len(u) <= 3:
                flags["short_word_2_3"] += 1

            gs, ps = spell(u, gold), spell(u, pred)
            top_all[(gs, ps)] += 1
            if not is_oov:
                top_invocab[(u, gs, ps)] += 1
                top_invocab_base[u] += 1
                if i > 0:
                    prev_u = src[i - 1][0]
                    if len(prev_u) >= 2:
                        prev_bigrams[(prev_u, u, gs, ps)] += 1
                if i + 1 < n_words:
                    next_u = src[i + 1][0]
                    if len(next_u) >= 2:
                        next_bigrams[(u, next_u, gs, ps)] += 1

    return {
        "group": group,
        "key": key,
        "counts": dict(counts),
        "categories": dict(cats),
        "categories_invocab": dict(cats_invocab),
        "categories_oov": dict(cats_oov),
        "flags": dict(flags),
        "top_all": top_all,
        "top_invocab": top_invocab,
        "top_invocab_base": top_invocab_base,
        "prev_bigrams": prev_bigrams,
        "next_bigrams": next_bigrams,
    }


def _pct(num: int, den: int) -> float:
    return round(100.0 * num / den, 3) if den else 0.0


def aggregate(work_results, font_path: Path):
    font_sha = hashlib.sha256(font_path.read_bytes()).hexdigest()
    by_group = {}
    tot_counts = Counter()
    tot_cats = Counter()
    tot_cats_in = Counter()
    tot_cats_oov = Counter()
    tot_flags = Counter()
    top_all = Counter()
    top_invocab = Counter()
    top_invocab_base = Counter()
    prev_bigrams = Counter()
    next_bigrams = Counter()

    for res in work_results:
        grp = res["group"]
        g_entry = by_group.setdefault(grp, {"works": 0, "counts": Counter(), "categories": Counter()})
        g_entry["works"] += 1
        g_entry["counts"].update(res["counts"])
        g_entry["categories"].update(res["categories"])

        tot_counts.update(res["counts"])
        tot_cats.update(res["categories"])
        tot_cats_in.update(res["categories_invocab"])
        tot_cats_oov.update(res["categories_oov"])
        tot_flags.update(res["flags"])
        top_all.update(res["top_all"])
        top_invocab.update(res["top_invocab"])
        top_invocab_base.update(res["top_invocab_base"])
        prev_bigrams.update(res["prev_bigrams"])
        next_bigrams.update(res["next_bigrams"])

    def summarize_counts(c: Counter):
        marked = c["marked"]
        exact = c["exact"]
        inv_w = c["invocab_words"]
        oov_w = c["oov_words"]
        return {
            "marked": marked,
            "exact": exact,
            "exact_pct": _pct(exact, marked),
            "mismatches": marked - exact,
            "letters": c["letters"],
            "exact_letters": c["exact_letters"],
            "exact_letters_pct": _pct(c["exact_letters"], c["letters"]),
            "reduced_exact": c["reduced_exact"],
            "reduced_exact_pct": _pct(c["reduced_exact"], marked),
            "invocab_words": inv_w,
            "invocab_exact": c["invocab_exact"],
            "invocab_exact_pct": _pct(c["invocab_exact"], inv_w),
            "oov_words": oov_w,
            "oov_exact": c["oov_exact"],
            "oov_exact_pct": _pct(c["oov_exact"], oov_w),
            "oov_rate_pct": _pct(oov_w, marked),
            "skipped_lines": c["skipped_lines"],
        }

    total_summary = summarize_counts(tot_counts)
    mismatches = total_summary["mismatches"]
    assert sum(tot_cats.values()) == mismatches, f"Category sum {sum(tot_cats.values())} != mismatches {mismatches}"

    groups_out = {}
    for grp, g_entry in by_group.items():
        groups_out[grp] = {
            "works": g_entry["works"],
            **summarize_counts(g_entry["counts"]),
            "categories": {k: g_entry["categories"][k] for k in CATEGORIES},
        }

    try:
        font_label = str(font_path.resolve().relative_to(ROOT))
    except ValueError:
        font_label = str(font_path)
    return {
        "font": font_label,
        "font_sha256": font_sha,
        "works_count": len(work_results),
        "total": total_summary,
        "groups": groups_out,
        "categories": {
            k: {
                "count": tot_cats[k],
                "share_pct": _pct(tot_cats[k], mismatches),
                "invocab": tot_cats_in[k],
                "oov": tot_cats_oov[k],
            }
            for k in CATEGORIES
        },
        "flags": {k: {"count": tot_flags[k], "share_pct": _pct(tot_flags[k], mismatches)} for k in sorted(tot_flags)},
        "top_mismatches_all": [{"gold": g, "pred": p, "count": n} for (g, p), n in top_all.most_common(30)],
        "top_mismatches_invocab": [
            {"base": u, "gold": g, "pred": p, "count": n} for (u, g, p), n in top_invocab.most_common(30)
        ],
        "top_invocab_base_errors": [{"base": u, "count": n} for u, n in top_invocab_base.most_common(25)],
        "top_prev_bigrams_invocab": [
            {"prev": pr, "base": u, "gold": g, "pred": p, "count": n}
            for (pr, u, g, p), n in prev_bigrams.most_common(25)
        ],
        "top_next_bigrams_invocab": [
            {"base": u, "next": nx, "gold": g, "pred": p, "count": n}
            for (u, nx, g, p), n in next_bigrams.most_common(25)
        ],
        "per_work": [
            {"group": r["group"], "key": r["key"], **summarize_counts(Counter(r["counts"]))} for r in work_results
        ],
    }


def render_markdown(report: dict) -> str:
    t = report["total"]
    lines = [
        "# Hebrew Niqqud Error Study (`HEB-HQ-1`)",
        "",
        f"- **Font:** `{report['font']}` (`sha256: {report['font_sha256'][:16]}…`)",
        "- **Method:** `scripts/eval_hebrew_errors.py` (reusing `eval_hebrew_font.py` / `eval_hebrew_works.py` normalization)",
        f"- **Scope:** {report['works_count']} sources ({t['marked']:,} pointed words; {t['invocab_words']:,} in-vocabulary under `ss03`, {t['oov_words']:,} OOV).",
        "",
        "## 1. Accuracy and `ss03` Vocabulary Split by Corpus Group",
        "",
        "| Corpus group | Sources | Marked words | Exact words | Reduced (`ss01`) | Exact letters | In-vocab (`ss03`) exact | OOV rate | OOV exact |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for grp, g in report["groups"].items():
        lines.append(
            f"| `{grp}` | {g['works']} | {g['marked']:,} | {g['exact_pct']:.3f}% | {g['reduced_exact_pct']:.3f}% "
            f"| {g['exact_letters_pct']:.3f}% | {g['invocab_exact_pct']:.3f}% | {g['oov_rate_pct']:.2f}% | {g['oov_exact_pct']:.3f}% |"
        )
    lines.append(
        f"| **Total** | **{report['works_count']}** | **{t['marked']:,}** | **{t['exact_pct']:.3f}%** "
        f"| **{t['reduced_exact_pct']:.3f}%** | **{t['exact_letters_pct']:.3f}%** | **{t['invocab_exact_pct']:.3f}%** "
        f"| **{t['oov_rate_pct']:.2f}%** | **{t['oov_exact_pct']:.3f}%** |"
    )

    lines.extend([
        "",
        "## 2. Mutually Exclusive Primary Error Taxonomy",
        "",
        f"Across all **{t['mismatches']:,}** word mismatches (`marked - exact`):",
        "",
        "| Error category | Count | Share | In-vocab (`ss03`) | OOV (`ss03`) | Notes |",
        "|---|---:|---:|---:|---:|---|",
    ])
    for k in CATEGORIES:
        c = report["categories"][k]
        lines.append(
            f"| `{k}` | {c['count']:,} | {c['share_pct']:.1f}% | {c['invocab']:,} | {c['oov']:,} | {CATEGORY_NOTES[k]} |"
        )

    lines.extend(["", "### Cross-cutting structural flags (non-exclusive)", ""])
    for k, label in (
        ("invocab_ss03", "In-vocabulary (`ss03`-known word, disambiguation/context error)"),
        ("oov_ss03", "Out-of-vocabulary (`ss03`-bare word, char-ngram fallback)"),
        ("starts_with_proclitic", "Starts with proclitic prefix (`ב/כ/ל/מ/ה/ו/ש`, len ≥ 3)"),
        ("short_word_2_3", "Short word (2–3 consonants)"),
        ("reduced_matches", "Matches in `ss01` reduced mode (non-shuruq dagesh only)"),
    ):
        f = report["flags"].get(k, {"count": 0, "share_pct": 0.0})
        lines.append(f"- **{label}:** **{f['count']:,}** ({f['share_pct']:.1f}%)")

    lines.extend([
        "",
        "## 3. Top In-Vocabulary Mismatches (`ss03`-Known Words)",
        "",
        "| Base | Reference | Prediction | Count |",
        "|---|---|---|---:|",
    ])
    for row in report["top_mismatches_invocab"][:25]:
        lines.append(f"| `{row['base']}` | `{row['gold']}` | `{row['pred']}` | {row['count']:,} |")

    lines.extend([
        "",
        "## 4. Top In-Vocabulary Contextual Bigram Error Candidates",
        "",
        "### Preceding word (`prev + word`)",
        "",
        "| Previous | Base | Reference | Prediction | Count |",
        "|---|---|---|---|---:|",
    ])
    for row in report["top_prev_bigrams_invocab"][:20]:
        lines.append(f"| `{row['prev']}` | `{row['base']}` | `{row['gold']}` | `{row['pred']}` | {row['count']:,} |")

    lines.extend([
        "",
        "### Following word (`word + next`)",
        "",
        "| Base | Next | Reference | Prediction | Count |",
        "|---|---|---|---|---:|",
    ])
    for row in report["top_next_bigrams_invocab"][:20]:
        lines.append(f"| `{row['base']}` | `{row['next']}` | `{row['gold']}` | `{row['pred']}` | {row['count']:,} |")

    lines.append("")
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--font", type=Path, default=ROOT / "dist/NiqqudNoto.ttf")
    parser.add_argument("--data", type=Path, default=ROOT / "data")
    parser.add_argument("--jobs", type=int, default=4)
    parser.add_argument("--json", type=Path, default=None)
    parser.add_argument("--md", type=Path, default=None)
    args = parser.parse_args()

    tasks = load_tasks(args.data, args.font)
    with ProcessPoolExecutor(max_workers=args.jobs) as ex:
        results = list(ex.map(analyze_work, tasks))
    report = aggregate(results, args.font)
    md = render_markdown(report)
    print(md)
    if args.json:
        args.json.parent.mkdir(parents=True, exist_ok=True)
        args.json.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    if args.md:
        args.md.parent.mkdir(parents=True, exist_ok=True)
        args.md.write_text(md, encoding="utf-8")


if __name__ == "__main__":
    main()
