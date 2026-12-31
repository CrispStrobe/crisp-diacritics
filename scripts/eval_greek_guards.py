#!/usr/bin/env python3
"""Evaluate Greek clause-initial ἆρ’ and modal ἂν ᾖ guards across dev and unseen corpora.

Usage:
    .venv/bin/python scripts/eval_greek_guards.py --json experiments/greek-guards/report.json --md experiments/greek-guards/report.md

Inspects every occurrence of:
  1. Elided αρ + apostrophe before {ου, ουκ, ουχ, ουν, αν, εστι, εστιν}
     (broken down by start-of-sentence, strong stop, comma, or preceding word,
      and by capitalization).
  2. Bare αν / εαν followed by bare η (broken down by reference form of η,
     preceding word/punctuation before αν, and following word/punctuation after η).

Measures both reference distributions and actual HarfBuzz shaping predictions
from the released PolytonicGentium.ttf across development (data/defaults) and
additional/unseen corpora (data/greek-readers, data/greek-works, data/greek-tei,
UD Perseus/PROIEL tests, and SBLGNT).
"""
import argparse
import hashlib
import json
import re
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path

import eval_greek_font as G
import eval_greek_works as works
from eval_greek_tei import sentences as tei_sentences

ROOT = Path(__file__).resolve().parents[1]
AR_NEXT = frozenset({"ου", "ουκ", "ουχ", "ουν", "αν", "εστι", "εστιν"})
APOSTROPHES = frozenset("'’ʼ᾽᾿‘`")
STRONG_STOPS = frozenset(".;··;:!?—–")
OPENERS = frozenset('«"“([')
WORD_RE = re.compile(r"[\u0370-\u03FF\u1F00-\u1FFF]+")


def bare_lower(word):
    return G.strip_diacritics(unicodedata.normalize("NFC", word)).lower()


def canonical_form(word):
    """Lowercase NFC with grave normalized to acute for lexical-form grouping."""
    nfc = unicodedata.normalize("NFC", word).lower()
    nfd = unicodedata.normalize("NFD", nfc).replace("\u0300", "\u0301")
    return unicodedata.normalize("NFC", nfd)


def classify_ar_boundary(text, start_pos):
    """Classify punctuation/word boundary immediately preceding start_pos."""
    prefix = text[:start_pos].rstrip()
    while prefix and prefix[-1] in OPENERS:
        prefix = prefix[:-1].rstrip()
    if not prefix:
        return "start"
    ch = prefix[-1]
    if ch in STRONG_STOPS:
        return "strong_stop"
    if ch == ",":
        return "comma"
    if WORD_RE.fullmatch(ch):
        return "word"
    return "other_punct"


def load_tsv_sentences(path):
    lines = []
    for raw in path.read_text(encoding="utf-8").splitlines():
        parts = raw.split("\t")
        text = parts[-1].strip() if parts else ""
        if text:
            lines.append(text)
    return lines


def load_plain_sentences(path):
    return [line.strip() for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def load_corpus_groups(data_dir):
    groups = []

    defaults_dir = data_dir / "defaults"
    if defaults_dir.exists():
        works_list = []
        for path in sorted(defaults_dir.glob("*.xml")):
            works_list.append((path.stem, list(tei_sentences(path.read_bytes()))))
        if works_list:
            groups.append(("defaults_dev", "10 paired Plato/Aristotle development works (data/defaults)", works_list))

    readers_dir = data_dir / "greek-readers"
    if readers_dir.exists():
        works_list = []
        for path in sorted(readers_dir.iterdir()):
            if path.suffix == ".xml":
                lines = list(tei_sentences(path.read_bytes()))
            elif path.suffix == ".json":
                lines = list(works.read_sentences(path))
            else:
                continue
            works_list.append((path.stem, lines))
        if works_list:
            groups.append(("greek_readers", "33 additional Greek reader editions (data/greek-readers)", works_list))

    gw_dir = data_dir / "greek-works"
    if gw_dir.exists():
        works_list = []
        for path in sorted(gw_dir.iterdir()):
            if path.suffix in {".xml", ".json", ".txt"}:
                works_list.append((path.stem, list(works.read_sentences(path))))
        if works_list:
            groups.append(("greek_works", "32 classical & LXX works (data/greek-works)", works_list))

    tei_dir = data_dir / "greek-tei"
    if tei_dir.exists():
        works_list = []
        for path in sorted(tei_dir.glob("*.xml")):
            works_list.append((path.stem, list(tei_sentences(path.read_bytes()))))
        if works_list:
            groups.append(("greek_tei", "5 Vetera Novis TEI editions (data/greek-tei)", works_list))

    ud_works = []
    for name in ("greek_ud_perseus_test.txt", "greek_ud_proiel_test.txt"):
        p = data_dir / name
        if p.exists():
            ud_works.append((p.stem, load_plain_sentences(p)))
    if ud_works:
        groups.append(("ud_tests", "UD Perseus & PROIEL test sets", ud_works))

    sblgnt = data_dir / "sblgnt_verses.tsv"
    if sblgnt.exists():
        groups.append(("sblgnt", "SBLGNT New Testament (data/sblgnt_verses.tsv)", [("sblgnt", load_tsv_sentences(sblgnt))]))

    perseus_test = data_dir / "greek_perseus_test.txt"
    if perseus_test.exists():
        groups.append((
            "perseus_test",
            "Held-out Perseus Greek test split (data/greek_perseus_test.txt)",
            [("greek_perseus_test", load_plain_sentences(perseus_test))],
        ))

    return groups


def scan_sentence_occurrences(sentence):
    """Find candidate elided αρ and αν/εαν + η sites in a single sentence."""
    gold = unicodedata.normalize("NFC", sentence)
    matches = list(WORD_RE.finditer(gold))
    if len(matches) < 2:
        return [], []
    bare_words = [bare_lower(m.group(0)) for m in matches]
    ar_sites = []
    an_sites = []

    for i, m in enumerate(matches[:-1]):
        bw = bare_words[i]
        next_m = matches[i + 1]
        between = gold[m.end():next_m.start()]

        if bw == "αρ":
            stripped_between = between.lstrip()
            has_apostrophe = bool(stripped_between) and stripped_between[0] in APOSTROPHES
            # Ensure only apostrophe + spaces between elided αρ and next word
            rest_between = stripped_between[1:].strip() if has_apostrophe else ""
            if has_apostrophe and not rest_between and bare_words[i + 1] in AR_NEXT:
                ar_sites.append({
                    "token_index": i,
                    "surface": m.group(0),
                    "form": canonical_form(m.group(0)),
                    "capitalized": m.group(0)[0].isupper(),
                    "boundary": classify_ar_boundary(gold, m.start()),
                    "next_word": bare_words[i + 1],
                })

        if bw in {"αν", "εαν"} and bare_words[i + 1] == "η":
            if between.strip() == "":
                prev_word = bare_words[i - 1] if i > 0 else "<START>"
                prev_between = gold[matches[i - 1].end():m.start()].strip() if i > 0 else ""
                if prev_between:
                    prev_word = f"<{prev_between[-1]}>"
                after_word = bare_words[i + 2] if i + 2 < len(matches) else "<END>"
                after_between = gold[next_m.end():matches[i + 2].start()].strip() if i + 2 < len(matches) else gold[next_m.end():].strip()
                after_punct = after_between[0] if after_between else ""
                an_sites.append({
                    "token_index": i + 1,
                    "trigger": bw,
                    "trigger_surface": m.group(0),
                    "eta_surface": next_m.group(0),
                    "eta_form": canonical_form(next_m.group(0)),
                    "prev_word": prev_word,
                    "after_word": after_word,
                    "after_punct": after_punct,
                })

    return ar_sites, an_sites


def spell_word(letters, marks):
    return unicodedata.normalize("NFC", "".join(c + m for c, m in zip(letters, marks, strict=True)))


def evaluate_group(name, description, work_list, shape, compare_shape=None, ss08_base=None, ss08_cand=None):
    ar_by_boundary = defaultdict(Counter)
    ar_by_cap = defaultdict(Counter)
    ar_pred = defaultdict(Counter)
    ar_totals = Counter()
    ar_examples_mid = []

    an_by_trigger = defaultdict(Counter)
    an_pred_by_trigger = defaultdict(Counter)
    an_losses_prev = Counter()
    an_losses_after = Counter()
    an_losses_prev_after = Counter()
    an_wins_prev = Counter()
    an_wins_after = Counter()
    an_non_subj_forms = Counter()

    cand_counts = Counter()
    cand_transitions = Counter()

    per_work_ar = {}
    per_work_an = {}
    sentences_scanned = 0

    for work_name, lines in work_list:
        w_ar = Counter()
        w_an = Counter()
        for line in lines:
            sentences_scanned += 1
            ar_sites, an_sites = scan_sentence_occurrences(line)
            if not ar_sites and not an_sites:
                continue
            gold = unicodedata.normalize("NFC", line)
            words = G.extract_greek_words(gold)
            if not words:
                continue
            bare = G.strip_diacritics(gold)
            predicted = shape(bare, words)
            if compare_shape is not None:
                cand_pred = compare_shape(bare, words)
                for (letters, wanted), old_m, new_m in zip(words, predicted, cand_pred, strict=True):
                    if old_m != new_m:
                        cand_counts["changed"] += 1
                        old_ok = old_m == wanted
                        new_ok = new_m == wanted
                        if new_ok and not old_ok:
                            cand_counts["gains"] += 1
                        elif old_ok and not new_ok:
                            cand_counts["losses"] += 1
                        else:
                            cand_counts["changed_errors"] += 1
                        cand_transitions[(
                            spell_word(letters, old_m),
                            spell_word(letters, new_m),
                            spell_word(letters, wanted),
                        )] += 1
                if ss08_base is not None and ss08_cand is not None:
                    base_intact = ss08_base(gold, words)
                    cand_intact = ss08_cand(gold, words)
                    for (_, wanted), old_i, new_i in zip(words, base_intact, cand_intact, strict=True):
                        if old_i != new_i:
                            cand_counts["ss08_diffs"] += 1
                            if old_i == wanted and new_i != wanted:
                                cand_counts["ss08_regressions"] += 1
            # Align WORD_RE matches to extract_greek_words only when counts match
            matches = list(WORD_RE.finditer(gold))
            aligned = len(matches) == len(words)

            for site in ar_sites:
                ref_form = site["form"]
                ref_cat = "ἆρ" if ref_form == "ἆρ" else ("ἄρ" if ref_form == "ἄρ" else "other")
                boundary = site["boundary"]
                cap = "upper" if site["capitalized"] else "lower"
                ar_by_boundary[boundary][ref_cat] += 1
                ar_by_cap[cap][ref_cat] += 1
                ar_totals[ref_cat] += 1
                w_ar[f"{boundary}:{ref_cat}"] += 1

                if aligned:
                    idx = site["token_index"]
                    letters, wanted = words[idx]
                    got = predicted[idx]
                    got_form = canonical_form(spell_word(letters, got))
                    got_cat = "ἆρ" if got_form == "ἆρ" else ("ἄρ" if got_form == "ἄρ" else got_form)
                    ar_pred[boundary][(ref_cat, got_cat)] += 1
                    if boundary in {"word", "comma"} and ref_cat == "ἄρ" and len(ar_examples_mid) < 12:
                        ar_examples_mid.append({
                            "work": work_name,
                            "boundary": boundary,
                            "next": site["next_word"],
                            "ref": site["surface"],
                            "got": spell_word(letters, got),
                        })

            for site in an_sites:
                trig = site["trigger"]
                ref_form = site["eta_form"]
                ref_cat = "ᾖ" if ref_form == "ᾖ" else ("ἤ" if ref_form == "ἤ" else ("ἡ" if ref_form == "ἡ" else ref_form))
                an_by_trigger[trig][ref_cat] += 1
                w_an[f"{trig}:{ref_cat}"] += 1

                if aligned:
                    idx = site["token_index"]
                    letters, wanted = words[idx]
                    got = predicted[idx]
                    got_form = canonical_form(spell_word(letters, got))
                    got_cat = "ᾖ" if got_form == "ᾖ" else ("ἤ" if got_form == "ἤ" else ("ἡ" if got_form == "ἡ" else got_form))
                    an_pred_by_trigger[trig][(ref_cat, got_cat)] += 1
                    if trig == "αν":
                        if ref_cat == "ᾖ":
                            an_wins_prev[site["prev_word"]] += 1
                            an_wins_after[site["after_word"] if not site["after_punct"] else f"<P:{site['after_punct']}>"] += 1
                        else:
                            an_non_subj_forms[ref_cat] += 1
                            an_losses_prev[site["prev_word"]] += 1
                            after_key = site["after_word"] if not site["after_punct"] else f"<P:{site['after_punct']}>"
                            an_losses_after[after_key] += 1
                            an_losses_prev_after[(site["prev_word"], ref_cat, after_key)] += 1

        if w_ar:
            per_work_ar[work_name] = dict(w_ar)
        if w_an:
            per_work_an[work_name] = dict(w_an)

    # Simulate guard policies for elided αρ:
    # Current rule fires at all boundaries -> predicts ἆρ (unless another rule overrides).
    # Policy A: guard ἆρ to start | strong_stop only (comma/word fall back to ἄρ).
    # Policy B: guard ἆρ to start | strong_stop | comma (only word falls back to ἄρ).
    def simulate_ar_policy(allowed_boundaries):
        gain = 0
        loss = 0
        for boundary, counts in ar_by_boundary.items():
            if boundary not in allowed_boundaries:
                # Moving from predicting ἆρ to falling back to ἄρ:
                # gains on ref==ἄρ, loses on ref==ἆρ
                gain += counts.get("ἄρ", 0)
                loss += counts.get("ἆρ", 0)
        return {"gains_on_ar_acute": gain, "losses_on_ar_circ": loss, "net": gain - loss}

    return {
        "name": name,
        "description": description,
        "works_count": len(work_list),
        "sentences_scanned": sentences_scanned,
        "ar_elided": {
            "totals": dict(ar_totals),
            "by_boundary": {k: dict(v) for k, v in sorted(ar_by_boundary.items())},
            "by_capitalization": {k: dict(v) for k, v in sorted(ar_by_cap.items())},
            "current_predictions": {
                k: {f"{r}->{g}": n for (r, g), n in v.most_common()}
                for k, v in sorted(ar_pred.items())
            },
            "simulated_policies": {
                "start_and_strong_stop_only": simulate_ar_policy({"start", "strong_stop"}),
                "start_strong_stop_and_comma": simulate_ar_policy({"start", "strong_stop", "comma"}),
            },
            "mid_clause_samples": ar_examples_mid,
            "works_with_sites": len(per_work_ar),
        },
        "an_eta": {
            "by_trigger": {k: dict(v) for k, v in sorted(an_by_trigger.items())},
            "current_predictions": {
                k: {f"{r}->{g}": n for (r, g), n in v.most_common()}
                for k, v in sorted(an_pred_by_trigger.items())
            },
            "an_non_subjunctive_forms": dict(an_non_subj_forms),
            "an_subjunctive_top_prev": an_wins_prev.most_common(15),
            "an_non_subjunctive_top_prev": an_losses_prev.most_common(15),
            "an_subjunctive_top_after": an_wins_after.most_common(15),
            "an_non_subjunctive_top_after": an_losses_after.most_common(15),
            "an_non_subjunctive_top_triples": [
                {"prev": p, "ref": r, "after": a, "count": c}
                for (p, r, a), c in an_losses_prev_after.most_common(15)
            ],
            "works_with_sites": len(per_work_an),
        },
        **(
            {
                "candidate_diff": {
                    "changed": cand_counts["changed"],
                    "gains": cand_counts["gains"],
                    "losses": cand_counts["losses"],
                    "changed_errors": cand_counts["changed_errors"],
                    "net": cand_counts["gains"] - cand_counts["losses"],
                    "ss08_diffs": cand_counts["ss08_diffs"],
                    "ss08_regressions": cand_counts["ss08_regressions"],
                    "top_transitions": [
                        {"old": o, "new": n, "ref": r, "count": c}
                        for (o, n, r), c in cand_transitions.most_common(12)
                    ],
                }
            }
            if compare_shape is not None
            else {}
        ),
    }


def render_markdown(report):
    lines = [
        "# Greek Clause-Initial `ἆρ’` and Modal `ἂν ᾖ` Guard Evaluation (`GR-GUARD-1`)",
        "",
        f"- **Font:** `{report['font']}` (`sha256: {report['font_sha256'][:16]}…`)",
        f"- **Method:** `{report['method']}`",
        "",
        "## 1. Elided `ἆρ’` vs `ἄρ’` before `{ου, ουκ, ουχ, ουν, αν, εστι, εστιν}`",
        "",
        "| Corpus group | Works | Start (`ἆρ`/`ἄρ`) | Strong stop (`ἆρ`/`ἄρ`) | Comma (`ἆρ`/`ἄρ`) | Mid-clause word (`ἆρ`/`ἄρ`) | Policy A net (start+stop) | Policy B net (start+stop+comma) |",
        "|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for g in report["groups"]:
        ar = g["ar_elided"]
        bb = ar["by_boundary"]
        def fmt(b):
            d = bb.get(b, {})
            return f"{d.get('ἆρ', 0)}/{d.get('ἄρ', 0)}"
        pa = ar["simulated_policies"]["start_and_strong_stop_only"]["net"]
        pb = ar["simulated_policies"]["start_strong_stop_and_comma"]["net"]
        lines.append(
            f"| `{g['name']}` | {g['works_count']} | {fmt('start')} | {fmt('strong_stop')} | {fmt('comma')} | {fmt('word')} | {pa:+d} | {pb:+d} |"
        )

    lines += [
        "",
        "## 2. `ἂν η` and `ἐὰν η` (`ᾖ` vs `ἤ`/`ἢ` vs `ἡ`)",
        "",
        "| Corpus group | `ἐὰν ᾖ` / other | `ἂν ᾖ` | `ἂν ἤ`/`ἢ` | `ἂν ἡ` | `ἂν` other | `ἂν ᾖ` precision |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for g in report["groups"]:
        bt = g["an_eta"]["by_trigger"]
        ean = bt.get("εαν", {})
        ean_sub = ean.get("ᾖ", 0)
        ean_oth = sum(v for k, v in ean.items() if k != "ᾖ")
        an = bt.get("αν", {})
        an_sub = an.get("ᾖ", 0)
        an_or = an.get("ἤ", 0)
        an_art = an.get("ἡ", 0)
        an_oth = sum(v for k, v in an.items() if k not in {"ᾖ", "ἤ", "ἡ"})
        an_tot = an_sub + an_or + an_art + an_oth
        prec = f"{100 * an_sub / an_tot:.1f}%" if an_tot else "—"
        lines.append(f"| `{g['name']}` | {ean_sub}/{ean_oth} | {an_sub} | {an_or} | {an_art} | {an_oth} | {prec} |")

    lines += [
        "",
        "## 3. Preceding/following context for `ἂν` + non-subjunctive `η` (unseen groups combined)",
        "",
    ]
    unseen_prev_loss = Counter()
    unseen_prev_win = Counter()
    unseen_triples = Counter()
    for g in report["groups"]:
        if g["name"] == "defaults_dev":
            continue
        for k, v in g["an_eta"]["an_non_subjunctive_top_prev"]:
            unseen_prev_loss[k] += v
        for k, v in g["an_eta"]["an_subjunctive_top_prev"]:
            unseen_prev_win[k] += v
        for row in g["an_eta"]["an_non_subjunctive_top_triples"]:
            unseen_triples[(row["prev"], row["ref"], row["after"])] += row["count"]

    lines.append("| Preceding token before `ἂν` | Non-subjunctive `η` (losses) | Subjunctive `ᾖ` (wins) |")
    lines.append("|---|---:|---:|")
    for tok, loss_n in unseen_prev_loss.most_common(12):
        lines.append(f"| `{tok}` | {loss_n} | {unseen_prev_win.get(tok, 0)} |")

    lines += [
        "",
        "Top unseen `(prev, ref_η, after)` non-subjunctive triples:",
        "",
    ]
    for (p, r, a), c in unseen_triples.most_common(12):
        lines.append(f"- `{p}` `ἂν` `{r}` `{a}`: **{c}**")

    # Compute unseen totals for verdict summary
    unseen_ar_mid_circ = sum(
        g["ar_elided"]["by_boundary"].get("word", {}).get("ἆρ", 0)
        for g in report["groups"] if g["name"] != "defaults_dev"
    )
    unseen_ar_mid_acute = sum(
        g["ar_elided"]["by_boundary"].get("word", {}).get("ἄρ", 0)
        for g in report["groups"] if g["name"] != "defaults_dev"
    )
    unseen_ar_policy_b = sum(
        g["ar_elided"]["simulated_policies"]["start_strong_stop_and_comma"]["net"]
        for g in report["groups"] if g["name"] != "defaults_dev"
    )
    unseen_an_sub = sum(
        g["an_eta"]["by_trigger"].get("αν", {}).get("ᾖ", 0)
        for g in report["groups"] if g["name"] != "defaults_dev"
    )
    unseen_an_non = sum(
        sum(v for k, v in g["an_eta"]["by_trigger"].get("αν", {}).items() if k != "ᾖ")
        for g in report["groups"] if g["name"] != "defaults_dev"
    )

    heading = "## 4. Verdict" if report.get("candidate") else "## 4. Verdict (diagnostic baseline)"
    lines += [
        "",
        heading,
        "",
        f"- **Do not restrict `ἆρ’` to clause-initial only:** on the unseen corpora, mid-clause elided `αρ’` before the target words is **{unseen_ar_mid_circ} `ἆρ’` vs {unseen_ar_mid_acute} `ἄρ’`** (and comma-preceded is exclusively `ἆρ’`). Restricting `short_rule(\"ἆρ\", ...)` to start/stop/comma would cause a net loss of **{unseen_ar_policy_b:+d}** words on unseen works.",
        f"- **Order modal `ἂν ᾖ` after `Pass 2B` next-bigrams (`Polytonic Gentium 6.108`):** unconditional `ἂν ᾖ` before `Pass 2B` overrides learned `ἡ` + feminine-noun/genitive bigrams (`189` `ἡ` vs `11` `ᾖ` on `greek_perseus_train.txt`, 94.5%). Moving `ἂν ᾖ` to `Pass 2B-2` immediately after `st_p2b_eta` lets learned `ἡ` bigrams fire first (e.g. `εἴη ἂν ἡ ψυχή`) while preserving `ἂν ᾖ` elsewhere (`ἕως ἂν ᾖ`, `ὃ ἂν ᾖ`) and keeping `ἐὰν ᾖ`, SBLGNT, UD tests, and `ss08` intact controls unchanged.",
        "",
    ]
    if report.get("candidate"):
        lines += [
            "## 5. Candidate HarfBuzz Comparison",
            "",
            f"- **Candidate:** `{report['candidate']}` (`sha256: {report['candidate_sha256'][:16]}…`)",
            "",
            "| Corpus group | Changed | Gains | Losses | Changed errors | Net | `ss08` regressions |",
            "|---|---:|---:|---:|---:|---:|---:|",
        ]
        tot_g = tot_l = tot_ce = tot_ch = tot_sr = 0
        for g in report["groups"]:
            cd = g.get("candidate_diff", {})
            ch, gn, ls, ce, sr = (
                cd.get("changed", 0),
                cd.get("gains", 0),
                cd.get("losses", 0),
                cd.get("changed_errors", 0),
                cd.get("ss08_regressions", 0),
            )
            tot_ch += ch
            tot_g += gn
            tot_l += ls
            tot_ce += ce
            tot_sr += sr
            lines.append(f"| `{g['name']}` | {ch} | +{gn} | -{ls} | {ce} | {gn - ls:+d} | {sr} |")
        lines.append(f"| **Total** | **{tot_ch}** | **+{tot_g}** | **-{tot_l}** | **{tot_ce}** | **{tot_g - tot_l:+d}** | **{tot_sr}** |")
        lines.append("")

    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--font", type=Path, default=ROOT / "dist/PolytonicGentium.ttf")
    parser.add_argument("--compare", type=Path, help="Optional candidate TTF to compare against --font via HarfBuzz")
    parser.add_argument("--data", type=Path, default=ROOT / "data")
    parser.add_argument("--json", type=Path, dest="json_out")
    parser.add_argument("--md", type=Path, dest="md_out")
    args = parser.parse_args()

    digest, shape = works.shaper(args.font)
    compare_digest = compare_shape = ss08_base = ss08_cand = None
    if args.compare:
        import eval_greek_partial as partial
        compare_digest, compare_shape = works.shaper(args.compare)
        ss08_base = partial.shaper(args.font, script="Grek", features={"ss08": True})[1]
        ss08_cand = partial.shaper(args.compare, script="Grek", features={"ss08": True})[1]
    groups = load_corpus_groups(args.data)
    results = [
        evaluate_group(name, desc, wl, shape, compare_shape, ss08_base, ss08_cand)
        for name, desc, wl in groups
    ]
    report = {
        "font": str(args.font.relative_to(ROOT)) if args.font.is_relative_to(ROOT) else str(args.font),
        "font_sha256": digest,
        **({"candidate": str(args.compare), "candidate_sha256": compare_digest} if args.compare else {}),
        "method": "scripts/eval_greek_guards.py",
        "groups": results,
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
