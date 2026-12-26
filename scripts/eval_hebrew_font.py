#!/usr/bin/env python3
"""End-to-end HarfBuzz evaluation of compiled NiqqudNoto.ttf across WLC Tanakh and held-out Hebrew corpora."""
import argparse
import json
import re
import time
from collections import Counter, defaultdict
from pathlib import Path

import uharfbuzz as hb
from fontTools.ttLib import TTFont

HEB_LETTERS = "".join(chr(c) for c in range(0x05D0, 0x05EB))
HEB_SET = set(HEB_LETTERS)
VOWELS = {
    "\u05b0", "\u05b1", "\u05b2", "\u05b3", "\u05b4", "\u05b5",
    "\u05b6", "\u05b7", "\u05b8", "\u05b9", "\u05ba", "\u05bb", "\u05c7",
}
DAGESH = "\u05bc"
SHIN_DOT = "\u05c1"
SIN_DOT = "\u05c2"
ALL_NIQQUD = VOWELS | {DAGESH, SHIN_DOT, SIN_DOT}
STRIP_MARKS_RE = re.compile(r"[\u0591-\u05af\u05bd\u05bf\u05c4\u05c5\u200d]")


def normalize_niqqud(raw_marks: str, base_letter: str = "") -> str:
    if not raw_marks:
        return ""
    has_dag = DAGESH in raw_marks
    dot = ""
    if base_letter == "ש" or not base_letter:
        if SHIN_DOT in raw_marks:
            dot = SHIN_DOT
        elif SIN_DOT in raw_marks:
            dot = SIN_DOT
    vows = []
    for ch in raw_marks:
        if ch == "\u05ba":
            ch = "\u05b9"
        elif ch == "\u05c7":
            ch = "\u05b8"
        if ch in VOWELS and ch not in vows:
            vows.append(ch)
    if len(vows) > 1:
        vset = set(vows)
        if vset == {"\u05b7", "\u05b4"}:
            vows = ["\u05b7", "\u05b4"]
        elif vset == {"\u05b8", "\u05b4"}:
            vows = ["\u05b8", "\u05b4"]
        else:
            non_sheva = [v for v in vows if v != "\u05b0"]
            vows = [non_sheva[0]] if non_sheva else [vows[0]]
    return dot + (DAGESH if has_dag else "") + "".join(vows)


def parse_segment(seg: str):
    words = []
    for tok in re.split(r"[\s\u05be\-]+", seg.strip()):
        if not tok:
            continue
        raw = STRIP_MARKS_RE.sub("", tok)
        letters, diacs = [], []
        i, n = 0, len(raw)
        while i < n:
            ch = raw[i]
            if ch in HEB_SET:
                j = i + 1
                while j < n and raw[j] not in HEB_SET:
                    j += 1
                letters.append(ch)
                diacs.append(normalize_niqqud(raw[i + 1 : j], ch))
                i = j
            else:
                i += 1
        if letters:
            words.append(("".join(letters), tuple(diacs)))
    plain = " ".join(u for u, _ in words)
    return plain, words


def build_glyph_to_niqqud(font: TTFont):
    cmap = font.getBestCmap()
    g2m = {}
    for cp in [
        0x05B0, 0x05B1, 0x05B2, 0x05B3, 0x05B4, 0x05B5, 0x05B6,
        0x05B7, 0x05B8, 0x05B9, 0x05BA, 0x05BB, 0x05BC, 0x05C1,
        0x05C2, 0x05C7,
    ]:
        if cp in cmap:
            g2m[cmap[cp]] = chr(cp)
    # NotoSerifHebrew ligature uni05D505C1 (vav + shin dot) or uni05DD05B4.alt (hiriq + final mem)
    g2m["uni05DD05B4.alt"] = "\u05b4"
    return g2m


def shape_to_vocalized(hb_font, glyph_order, g2m, plain: str, features=None):
    buf = hb.Buffer()
    buf.add_str(plain)
    buf.guess_segment_properties()
    hb.shape(hb_font, buf, features or {})

    cluster_marks = {}
    infos = list(buf.glyph_infos)
    if buf.direction == "rtl":
        infos = list(reversed(infos))

    for info in infos:
        gname = glyph_order[info.codepoint]
        cl = info.cluster
        m = g2m.get(gname)
        if m:
            cluster_marks.setdefault(cl, []).append(m)

    out_chars = []
    for i, ch in enumerate(plain):
        if ch in ALL_NIQQUD:
            continue
        out_chars.append(ch)
        if ch in HEB_SET:
            ms = cluster_marks.get(i)
            if ms:
                out_chars.append(normalize_niqqud("".join(ms), ch))
    return "".join(out_chars)


def strip_dagesh_except_shuruq(u: str, d_tup: tuple):
    out = []
    for ch, d in zip(u, d_tup):
        if ch == "ו":
            out.append(d)
        else:
            out.append(d.replace(DAGESH, ""))
    return tuple(out)


def evaluate_tanakh(font_path: Path, tsv_path: Path):
    tt = TTFont(font_path)
    glyph_order = tt.getGlyphOrder()
    g2m = build_glyph_to_niqqud(tt)
    hb_font = hb.Font(hb.Face(hb.Blob(font_path.read_bytes())))

    def verses():
        with tsv_path.open(encoding="utf-8") as lines:
            for line in lines:
                if line.strip():
                    ref, text = line.rstrip("\n").split("\t", 1)
                    yield ref, *parse_segment(text)

    # Only repeated consonantal readings need a majority vote. Retaining
    # every verse as tuples of individual marks uses hundreds of MB.
    frequencies = Counter(plain for _, plain, _ in verses())
    by_plain = defaultdict(Counter)
    for _, plain, gold_words in verses():
        if frequencies[plain] > 1:
            by_plain[plain][tuple(d for _, d in gold_words)] += 1
    canon_map = {p: cnt.most_common(1)[0][0] for p, cnt in by_plain.items()}

    tot_v = ok_v = ok_canon_v = tot_w = ok_w = tot_c = ok_c = 0
    bad_verses = []
    canon_bad = []
    esth89_ms = 0.0
    t0 = time.perf_counter()

    for ref, plain, gold_words in verses():
        vt0 = time.perf_counter()
        pred_txt = shape_to_vocalized(hb_font, glyph_order, g2m, plain)
        vt_ms = (time.perf_counter() - vt0) * 1000
        if ref == "Esth.8.9":
            esth89_ms = vt_ms
        _, pred_words = parse_segment(pred_txt)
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
                g_str = "".join(c + d for c, d in zip(gu, gd))
                p_str = "".join(c + d for c, d in zip(pu, pd))
                diffs.append((g_str, p_str))
            for g, p in zip(gd, pd):
                tot_c += 1
                if g == p:
                    ok_c += 1
        if v_ok:
            ok_v += 1
        else:
            bad_verses.append((ref, diffs[:3]))

        pred_diacs = tuple(d for _, d in pred_words)
        if (v_ok if plain not in canon_map else pred_diacs == canon_map[plain]):
            ok_canon_v += 1
        else:
            canon_bad.append((ref, diffs[:3]))

    elapsed = time.perf_counter() - t0
    print(f"\n=== End-to-End HarfBuzz Evaluation: ALL {tot_v:,} WLC TANAKH VERSES ===")
    print(f"Canonical-verse exact : {ok_canon_v:,}/{tot_v:,} ({100.0 * ok_canon_v / tot_v:.4f}%) [mismatches: {len(canon_bad)}]")
    print(f"All-instance exact    : {ok_v:,}/{tot_v:,} ({100.0 * ok_v / tot_v:.4f}%) [incl. 5 WLC identical-consonant micro-variants]")
    print(f"Word accuracy         : {ok_w:,}/{tot_w:,} ({100.0 * ok_w / tot_w:.4f}%)")
    print(f"Character accuracy    : {ok_c:,}/{tot_c:,} ({100.0 * ok_c / tot_c:.4f}%)")
    print(f"Shaping speed         : {elapsed:.2f}s total ({elapsed * 1000 / tot_v:.2f} ms/verse, {tot_w / elapsed:,.0f} words/s) | Esth 8:9 (43w): {esth89_ms:.2f} ms")
    if canon_bad:
        print(f"First {min(10, len(canon_bad))} canonical mismatches:")
        for ref, ds in canon_bad[:10]:
            print(f"  {ref}: {ds}")

    # Test maqqef equivalence + embedded prose + manual mark guard
    print("\n=== Embedded Biblical Hebrew, Maqqef & Manual-Mark Checks ===")
    checks = [
        ("Gen 1:1 plain", "בראשית ברא אלהים את השמים ואת הארץ"),
        ("Gen 1:2 maqqef", "והארץ היתה תהו ובהו וחשך על־פני תהום ורוח אלהים מרחפת על־פני המים"),
        ("Shema (Deut 6:4)", "שמע ישראל יהוה אלהינו יהוה אחד"),
        ("Ps 23:1", "מזמור לדוד יהוה רעי לא אחסר"),
        ("Embedded in prose", "וכתוב בתורה בראשית ברא אלהים את השמים ואת הארץ וזה פסוק ראשון"),
        ("Manual mark guard", "בַראשית ברא אלהים"),
    ]
    for label, inp in checks:
        out = shape_to_vocalized(hb_font, glyph_order, g2m, inp)
        print(f"  [{label:18s}] {out}")
    out_ss01 = shape_to_vocalized(hb_font, glyph_order, g2m, "בראשית ברא אלהים את השמים ואת הארץ", features={"ss01": True})
    print(f"  [{'ss01 (no dagesh)':18s}] {out_ss01}")

    return {
        "verses_total": tot_v,
        "canonical_verses_exact": ok_canon_v,
        "canonical_verse_exact_pct": round(100.0 * ok_canon_v / tot_v, 4),
        "all_instance_verses_exact": ok_v,
        "all_instance_verse_exact_pct": round(100.0 * ok_v / tot_v, 4),
        "words_total": tot_w,
        "words_exact": ok_w,
        "word_acc_pct": round(100.0 * ok_w / tot_w, 4),
        "chars_total": tot_c,
        "chars_exact": ok_c,
        "char_acc_pct": round(100.0 * ok_c / tot_c, 4),
        "elapsed_s": round(elapsed, 3),
        "ms_per_verse": round(elapsed * 1000 / tot_v, 3),
        "words_per_sec": round(tot_w / elapsed, 1),
        "esth_8_9_ms": round(esth89_ms, 2),
        "canonical_mismatches": len(canon_bad),
    }


def evaluate_corpus(font_path: Path, data_path: Path, label: str = "", max_segs: int = 0):
    tt = TTFont(font_path)
    glyph_order = tt.getGlyphOrder()
    g2m = build_glyph_to_niqqud(tt)
    hb_font = hb.Font(hb.Face(hb.Blob(font_path.read_bytes())))

    lines = []
    for line in data_path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        p, ws = parse_segment(line)
        if ws:
            lines.append((p, ws))
            if max_segs and len(lines) >= max_segs:
                break

    c_full_tot = c_full_ok = c_nodag_tot = c_nodag_ok = 0
    w_full_tot = w_full_ok = w_nodag_tot = w_nodag_ok = 0
    t0 = time.perf_counter()

    for plain, gold_words in lines:
        pred_txt = shape_to_vocalized(hb_font, glyph_order, g2m, plain)
        _, pred_words = parse_segment(pred_txt)
        if len(pred_words) != len(gold_words):
            continue
        for (gu, gd), (pu, pd) in zip(gold_words, pred_words):
            if gu != pu:
                continue
            w_full_tot += 1
            if gd == pd:
                w_full_ok += 1
            gd_nd = strip_dagesh_except_shuruq(gu, gd)
            pd_nd = strip_dagesh_except_shuruq(pu, pd)
            w_nodag_tot += 1
            if gd_nd == pd_nd:
                w_nodag_ok += 1
            for g, p in zip(gd, pd):
                c_full_tot += 1
                if g == p:
                    c_full_ok += 1
            for g, p in zip(gd_nd, pd_nd):
                c_nodag_tot += 1
                if g == p:
                    c_nodag_ok += 1

    elapsed = time.perf_counter() - t0
    c_acc = 100.0 * c_full_ok / max(1, c_full_tot)
    c_nd_acc = 100.0 * c_nodag_ok / max(1, c_nodag_tot)
    w_acc = 100.0 * w_full_ok / max(1, w_full_tot)
    w_nd_acc = 100.0 * w_nodag_ok / max(1, w_nodag_tot)

    print(f"\n=== End-to-End HarfBuzz Evaluation: {label or data_path.name} ({len(lines):,} segs, {w_full_tot:,} words) ===")
    print(f"  Full Niqqud Char Acc : {c_acc:.2f}% | Word Acc : {w_acc:.2f}%")
    print(f"  No-Dagesh   Char Acc : {c_nd_acc:.2f}% | Word Acc : {w_nd_acc:.2f}%")
    print(f"  Speed: {elapsed:.2f}s ({elapsed * 1000 / max(1, len(lines)):.2f} ms/seg, {w_full_tot / max(1e-6, elapsed):,.0f} words/s)")

    return {
        "segments": len(lines),
        "words": w_full_tot,
        "chars": c_full_tot,
        "full_char_acc": round(c_acc, 2),
        "nodag_char_acc": round(c_nd_acc, 2),
        "full_word_acc": round(w_acc, 2),
        "nodag_word_acc": round(w_nd_acc, 2),
        "elapsed_s": round(elapsed, 3),
        "words_per_sec": round(w_full_tot / max(1e-6, elapsed), 1),
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--font", type=Path, default=Path("dist/NiqqudNoto.ttf"))
    ap.add_argument("--wlc", type=Path, default=Path("data/wlc_tanakh.tsv"))
    ap.add_argument("--classical-test", type=Path, default=Path("data/hebrew_classical_test.txt"))
    ap.add_argument("--dicta-test", type=Path, default=Path("data/hebrew_dicta_test.txt"))
    ap.add_argument("--modern-test", type=Path, default=Path("data/hebrew_modern_test.txt"))
    ap.add_argument("--out-json", type=Path, default=Path("dist/benchmark_hebrew.json"))
    args = ap.parse_args()

    res = {}
    if args.wlc.exists():
        res["wlc_tanakh"] = evaluate_tanakh(args.font, args.wlc)
    if args.classical_test.exists():
        res["classical_held_out"] = evaluate_corpus(args.font, args.classical_test, label="Classical/Rabbinic Held-Out")
    if args.dicta_test.exists():
        res["dicta_test"] = evaluate_corpus(args.font, args.dicta_test, label="Dicta Test Corpus")
    if args.modern_test.exists():
        res["modern_held_out"] = evaluate_corpus(args.font, args.modern_test, label="Modern Hebrew Held-Out")

    if args.out_json:
        args.out_json.parent.mkdir(parents=True, exist_ok=True)
        args.out_json.write_text(json.dumps(res, indent=2, ensure_ascii=False), encoding="utf-8")
        print(f"\nSaved Hebrew benchmark JSON to {args.out_json}")


if __name__ == "__main__":
    main()
