#!/usr/bin/env python3
"""End-to-end HarfBuzz evaluation of compiled PolytonicGentium.ttf across SBLGNT and Classical/Koine held-out corpora."""
import argparse
import json
import re
import time
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path

import uharfbuzz as hb
from fontTools.ttLib import TTFont

GREEK_LOW = "αβγδεζηθικλμνξοπρσςτυφχψω"
GREEK_UP = "ΑΒΓΔΕΖΗΘΙΚΛΜΝΞΟΠΡΣΤΥΦΧΨΩ"
GREEK_BASE_SET = set(GREEK_LOW) | set(GREEK_UP)
GREEK_MARKS = {"\u0300", "\u0301", "\u0308", "\u0313", "\u0314", "\u0342", "\u0345"}


def decompose_greek_char(ch: str):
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


def strip_diacritics(text: str) -> str:
    """Strip all polytonic diacritics while preserving exact case and punctuation."""
    out = []
    for ch in text:
        b, _ = decompose_greek_char(ch)
        out.append(b if b is not None else ch)
    return "".join(out)


def build_glyph_to_char(font: TTFont):
    cmap = font.getBestCmap()
    g2c = {}
    for cp, gn in cmap.items():
        # Prefer standard NFC Greek block / Greek Extended codepoints
        if gn not in g2c or (0x0370 <= cp <= 0x03FF) or (0x1F00 <= cp <= 0x1FFF):
            g2c[gn] = chr(cp)
    return g2c


def shape_to_polytonic(hb_font, glyph_order, g2c, plain: str, features=None, *, script=None) -> str:
    buf = hb.Buffer()
    buf.add_str(plain)
    buf.guess_segment_properties()
    if script is not None:
        buf.script = script
    hb.shape(hb_font, buf, features or {})

    out = []
    for info in buf.glyph_infos:
        gn = glyph_order[info.codepoint]
        if gn == "grk.blank":
            continue
        ch = g2c.get(gn)
        if ch is not None:
            out.append(ch)
        else:
            # Fallback to original input char at cluster if non-Greek glyph without reverse map
            if 0 <= info.cluster < len(plain):
                out.append(plain[info.cluster])
    return "".join(out)


def extract_greek_words(text: str):
    """Extract list of (plain_lower, diacs_tuple) for all non-ALL-CAPS Greek words in text."""
    words = []
    cur_b, cur_d = [], []
    up_cnt = low_cnt = 0
    for ch in text:
        b, d = decompose_greek_char(ch)
        if b is not None:
            if b in GREEK_UP:
                up_cnt += 1
                cur_b.append(b.lower())
            else:
                low_cnt += 1
                cur_b.append(b)
            cur_d.append(d)
        else:
            if cur_b:
                if not (up_cnt >= 2 and low_cnt == 0):
                    words.append(("".join(cur_b), tuple(cur_d)))
                cur_b, cur_d = [], []
                up_cnt = low_cnt = 0
    if cur_b and not (up_cnt >= 2 and low_cnt == 0):
        words.append(("".join(cur_b), tuple(cur_d)))
    return words


def strip_pitch_accents(d_tup: tuple) -> tuple:
    return tuple("".join(c for c in d if c not in ("\u0300", "\u0301", "\u0342")) for d in d_tup)


def normalize_grave_to_acute(d_tup: tuple) -> tuple:
    return tuple(d.replace("\u0300", "\u0301") for d in d_tup)


def evaluate_sblgnt(font_path: Path, tsv_path: Path):
    tt = TTFont(font_path)
    glyph_order = tt.getGlyphOrder()
    g2c = build_glyph_to_char(tt)
    hb_font = hb.Font(hb.Face(hb.Blob(font_path.read_bytes())))

    rows = [l.rstrip("\n").split("\t", 1) for l in tsv_path.read_text(encoding="utf-8").splitlines() if l.strip()]

    tot_v = ok_v = tot_w = ok_w = tot_c = ok_c = 0
    bad_verses = []
    longest_ms = (0.0, "", 0)
    t0 = time.perf_counter()

    for ref, gold_txt in rows:
        plain = strip_diacritics(gold_txt)
        gold_words = extract_greek_words(gold_txt)
        vt0 = time.perf_counter()
        pred_txt = shape_to_polytonic(hb_font, glyph_order, g2c, plain)
        vt_ms = (time.perf_counter() - vt0) * 1000
        if len(gold_words) > longest_ms[2]:
            longest_ms = (vt_ms, ref, len(gold_words))
        pred_words = extract_greek_words(pred_txt)
        assert len(pred_words) == len(gold_words), f"Word count mismatch in {ref}: {len(pred_words)} vs {len(gold_words)}"

        tot_v += 1
        v_ok = True
        diffs = []
        for (gu, gd), (pu, pd) in zip(gold_words, pred_words):
            tot_w += 1
            if gd == pd:
                ok_w += 1
            else:
                v_ok = False
                g_str = "".join(unicodedata.normalize("NFC", c + d) for c, d in zip(gu, gd))
                p_str = "".join(unicodedata.normalize("NFC", c + d) for c, d in zip(pu, pd))
                diffs.append((g_str, p_str))
            for g, p in zip(gd, pd):
                tot_c += 1
                if g == p:
                    ok_c += 1
        if v_ok:
            ok_v += 1
        else:
            bad_verses.append((ref, diffs[:4]))

    elapsed = time.perf_counter() - t0
    print(f"\n=== End-to-End HarfBuzz Evaluation: ALL {tot_v:,} SBLGNT VERSES ===")
    print(f"Full-verse exact   : {ok_v:,}/{tot_v:,} ({100.0 * ok_v / tot_v:.4f}%) [mismatches: {len(bad_verses)}]")
    print(f"Word accuracy      : {ok_w:,}/{tot_w:,} ({100.0 * ok_w / tot_w:.4f}%)")
    print(f"Character accuracy : {ok_c:,}/{tot_c:,} ({100.0 * ok_c / tot_c:.4f}%)")
    print(f"Shaping speed      : {elapsed:.2f}s total ({elapsed * 1000 / tot_v:.2f} ms/verse, {tot_w / elapsed:,.0f} words/s) | Longest ({longest_ms[1]}, {longest_ms[2]}w): {longest_ms[0]:.2f} ms")
    if bad_verses:
        print(f"First {min(15, len(bad_verses))} mismatched verses:")
        for ref, ds in bad_verses[:15]:
            print(f"  {ref}: {ds}")

    print("\n=== Live Ancient Greek Shaping, Grave Flip, Enclitics & Case Checks ===")
    checks = [
        ("John 1:1", "Εν αρχη ην ο λογος, και ο λογος ην προς τον θεον, και θεος ην ο λογος."),
        ("Iliad 1.1", "Μηνιν αειδε θεα Πηληιαδεω Αχιληος"),
        ("Grave flip (alone)", "καλος"),
        ("Grave flip (+word)", "καλος ανθρωπος"),
        ("Grave flip (+encl)", "καλος εστιν"),
        ("Grave flip (+punct)", "καλος, και αγαθος"),
        ("Interrogative tis", "τις εστιν ουτος;"),
        ("ALL-CAPS preserved", "ΚΑΤΑ ΙΩΑΝΝΗΝ"),
        ("Manual mark guard", "ἀρχη ην ο λογος"),
    ]
    for label, inp in checks:
        out = shape_to_polytonic(hb_font, glyph_order, g2c, inp)
        print(f"  [{label:20s}] {out}")
    out_ss02 = shape_to_polytonic(hb_font, glyph_order, g2c, "Εν αρχη ην ο λογος, και ο λογος ην προς τον θεον.", features={"ss02": True})
    print(f"  [{'ss02 (breath+sub)':20s}] {out_ss02}")

    return {
        "verses_total": tot_v,
        "verses_exact": ok_v,
        "verse_exact_pct": round(100.0 * ok_v / tot_v, 4),
        "words_total": tot_w,
        "words_exact": ok_w,
        "word_acc_pct": round(100.0 * ok_w / tot_w, 4),
        "chars_total": tot_c,
        "chars_exact": ok_c,
        "char_acc_pct": round(100.0 * ok_c / tot_c, 4),
        "elapsed_s": round(elapsed, 3),
        "ms_per_verse": round(elapsed * 1000 / tot_v, 3),
        "words_per_sec": round(tot_w / elapsed, 1),
        "longest_verse": longest_ms[1],
        "longest_verse_ms": round(longest_ms[0], 2),
        "mismatched_count": len(bad_verses),
    }


def evaluate_corpus(font_path: Path, data_path: Path, label: str = "", max_segs: int = 0):
    tt = TTFont(font_path)
    glyph_order = tt.getGlyphOrder()
    g2c = build_glyph_to_char(tt)
    hb_font = hb.Font(hb.Face(hb.Blob(font_path.read_bytes())))

    lines = [l.strip() for l in data_path.read_text(encoding="utf-8").splitlines() if l.strip()]
    if max_segs:
        lines = lines[:max_segs]

    c_full_tot = c_full_ok = c_cit_ok = c_br_ok = 0
    w_full_tot = w_full_ok = w_cit_ok = w_br_ok = 0
    t0 = time.perf_counter()

    for gold_txt in lines:
        plain = strip_diacritics(gold_txt)
        gold_words = extract_greek_words(gold_txt)
        if not gold_words:
            continue
        pred_txt = shape_to_polytonic(hb_font, glyph_order, g2c, plain)
        pred_words = extract_greek_words(pred_txt)
        if len(pred_words) != len(gold_words):
            continue
        for (gu, gd), (pu, pd) in zip(gold_words, pred_words):
            if gu != pu:
                continue
            w_full_tot += 1
            if gd == pd:
                w_full_ok += 1
            g_cit, p_cit = normalize_grave_to_acute(gd), normalize_grave_to_acute(pd)
            if g_cit == p_cit:
                w_cit_ok += 1
            g_br, p_br = strip_pitch_accents(gd), strip_pitch_accents(pd)
            if g_br == p_br:
                w_br_ok += 1
            for g, p, gc, pc, gb, pb in zip(gd, pd, g_cit, p_cit, g_br, p_br):
                c_full_tot += 1
                if g == p:
                    c_full_ok += 1
                if gc == pc:
                    c_cit_ok += 1
                if gb == pb:
                    c_br_ok += 1

    elapsed = time.perf_counter() - t0
    c_acc = 100.0 * c_full_ok / max(1, c_full_tot)
    c_cit_acc = 100.0 * c_cit_ok / max(1, c_full_tot)
    c_br_acc = 100.0 * c_br_ok / max(1, c_full_tot)
    w_acc = 100.0 * w_full_ok / max(1, w_full_tot)
    w_cit_acc = 100.0 * w_cit_ok / max(1, w_full_tot)
    w_br_acc = 100.0 * w_br_ok / max(1, w_full_tot)

    print(f"\n=== End-to-End HarfBuzz Evaluation: {label or data_path.name} ({len(lines):,} sents, {w_full_tot:,} words) ===")
    print(f"  Full Polytonic  Char Acc : {c_acc:.2f}% | Word Acc : {w_acc:.2f}%")
    print(f"  Grave-Agnostic  Char Acc : {c_cit_acc:.2f}% | Word Acc : {w_cit_acc:.2f}%")
    print(f"  Breathings+Sub  Char Acc : {c_br_acc:.2f}% | Word Acc : {w_br_acc:.2f}%")
    print(f"  Speed: {elapsed:.2f}s ({elapsed * 1000 / max(1, len(lines)):.2f} ms/sent, {w_full_tot / max(1e-6, elapsed):,.0f} words/s)")

    return {
        "sentences": len(lines),
        "words": w_full_tot,
        "chars": c_full_tot,
        "full_char_acc": round(c_acc, 2),
        "citation_char_acc": round(c_cit_acc, 2),
        "breathing_char_acc": round(c_br_acc, 2),
        "full_word_acc": round(w_acc, 2),
        "citation_word_acc": round(w_cit_acc, 2),
        "breathing_word_acc": round(w_br_acc, 2),
        "elapsed_s": round(elapsed, 3),
        "words_per_sec": round(w_full_tot / max(1e-6, elapsed), 1),
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--font", type=Path, default=Path("dist/PolytonicGentium.ttf"))
    ap.add_argument("--sblgnt", type=Path, default=Path("data/sblgnt_verses.tsv"))
    ap.add_argument("--ud-perseus-test", type=Path, default=Path("data/greek_ud_perseus_test.txt"))
    ap.add_argument("--ud-proiel-test", type=Path, default=Path("data/greek_ud_proiel_test.txt"))
    ap.add_argument("--perseus-test", type=Path, default=Path("data/greek_perseus_test.txt"))
    ap.add_argument("--out-json", type=Path, default=Path("dist/benchmark_greek.json"))
    args = ap.parse_args()

    res = {}
    if args.sblgnt.exists():
        res["sblgnt"] = evaluate_sblgnt(args.font, args.sblgnt)
    if args.ud_perseus_test.exists():
        res["ud_perseus_test"] = evaluate_corpus(args.font, args.ud_perseus_test, label="UD Ancient Greek Perseus Test")
    if args.ud_proiel_test.exists():
        res["ud_proiel_test"] = evaluate_corpus(args.font, args.ud_proiel_test, label="UD Ancient Greek PROIEL Test (Herodotus)")
    if args.perseus_test.exists():
        res["perseus_work_held_out"] = evaluate_corpus(args.font, args.perseus_test, label="Perseus 5% Work-Split Held-Out", max_segs=5000)

    if args.out_json:
        args.out_json.parent.mkdir(parents=True, exist_ok=True)
        args.out_json.write_text(json.dumps(res, indent=2, ensure_ascii=False), encoding="utf-8")
        print(f"\nSaved Greek benchmark JSON to {args.out_json}")


if __name__ == "__main__":
    main()
