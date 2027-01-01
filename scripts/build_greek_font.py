#!/usr/bin/env python3
"""Train and compile Polytonic Gentium: pure-OpenType Ancient Greek auto-polytonic font.

Pipeline compiled into GSUB (prepended to ccmp, before GentiumPlus's native ccmp/GPOS):
  Pass 0:    Preserve repeated spaces and partial breathings, diaereses and subscripts in temporary glyphs.
             Tag word starts (@L1..@L9 lowercase + @UL1..@UL9 Title Case, skipping ALL-CAPS) & word ends (@E) [IgnoreMarks]
  Pass 0C:   Leave numerals (ιβʹ) and words that already bear an accent as typed; only a missing breathing on the
             first syllable is still added (αρχή -> ἀρχή, but ἄνθρωπος stays ἄνθρωπος) [IgnoreMarks]
  Pass 1:    Protect any letter followed by a user-typed Greek combining mark (@D_*); precomposed user input is natively untouched [flags=0]
  Pass 2G-1: SBLGNT Long & Exception overrides (4+ words & shared-phrase disambiguators) [IgnoreMarks]
  Pass 2G-2: SBLGNT 3-word exact differential overrides (all 7,927 NT verses) [IgnoreMarks]
  Pass 2G-3: SBLGNT 2-word exact overrides [IgnoreMarks]
  Pass 2E:   Words after an elided one (δι’ οὗ, μεθ’ ὧν); for the other passes the apostrophe ends a clause [IgnoreMarks]
  Pass 2A:   Classical + Koine + Biblical prev-word bigrams [IgnoreMarks]
  Pass 2B:   Classical + Koine + Biblical next-word bigrams [IgnoreMarks]
  Pass 2G-4: Standalone 1-word SBLGNT overrides (after bigrams) [IgnoreMarks]
  Pass 3:    Pruned citation-form word lexicon (SBLGNT + LXX + Perseus Classical + UD) [IgnoreMarks]
  Pass 4:    Pruned boundary-aware character n-gram backoff cascade (5C -> 4R -> 4L -> 3C -> 3R -> 3L -> 2R -> 2L -> 1) [IgnoreMarks]
  Pass 4B:   No accent beside one that was typed; no accent before the last three syllables; one accent per word [flags=0]
  Pass 5B-0: Tag spaces before Ancient Greek enclitics (τε, γε, μου, μοι, με, τις, τι, εἰμί, ἐστίν, φημί, ...) [IgnoreMarks]
  Pass 4C:   Second accent before enclitics (ἄνθρωπός τις, δῶρόν μου) [flags=0]
  Pass 5B-1: General Ancient Greek syntactic grave-accent rule (oxytone acute -> grave before non-enclitic word; excludes τίς/τί & punctuation) [flags=0]
  Pass 5A:   Cleanup: revert all temporary glyphs & enclitic spaces back to nominal GentiumPlus glyphs [flags=0]
  Pass 5C:   Compose [base_glyph, marker] -> native pixel-perfect GentiumPlus precomposed polytonic glyphs (incl. uppercase Ἐ Ἀ Ὁ Ῥ & ῇ ᾈ) [flags=0]

Additional OpenType user controls:
  - ss02: Breathings & iota subscript only (hides pitch accents while preserving breathings & iota subscript)
  - ss03: Raw unaccented mode (hides all polytonic diacritics)
  - COLR/CPAL: Composite-split color layers on every precomposed Greek glyph (foreground ink base + palette-colored diacritic):
               Palette 0 = Writing-Aid Blue, 1 = Black Ink, 2 = White Ink, 3 = Amber, 4 = Emerald
"""
import argparse
import copy
import pickle
import re
import time
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path

from fontTools.colorLib.builder import buildCOLR, buildCPAL
from fontTools.otlLib.builder import buildCoverage, buildLookup
from fontTools.ttLib import TTFont
from fontTools.ttLib.tables import otTables as ot
from fontTools.ttLib.tables._g_l_y_f import Glyph

if __package__:
    from .font_metadata import finalize_font
    from .packed_class_set import PackedClassSet
else:
    from font_metadata import finalize_font
    from packed_class_set import PackedClassSet

GREEK_LOW = "αβγδεζηθικλμνξοπρσςτυφχψω"
GREEK_UP = "ΑΒΓΔΕΖΗΘΙΚΛΜΝΞΟΠΡΣΤΥΦΧΨΩ"
assert len(GREEK_LOW) == 25 and len(GREEK_UP) == 24
GREEK_BASE_SET = set(GREEK_LOW) | set(GREEK_UP)
LOW_TO_IDX = {ch: i for i, ch in enumerate(GREEK_LOW)}
UP_TO_LOW_IDX = {ch: LOW_TO_IDX[ch.lower()] for ch in GREEK_UP}
GREEK_CONSONANTS = set("βγδζθκλμνξπρσςτφχψ")
GREEK_VOWELS = set("αεηιουω")

GREEK_MARKS = {"\u0300", "\u0301", "\u0308", "\u0313", "\u0314", "\u0342", "\u0345"}
IGNORE_MARKS = 0x0008

# Map oxytone acute diacritic classes -> corresponding grave diacritic classes
ACUTE_TO_GRAVE = {
    "\u0301": "\u0300",
    "\u0313\u0301": "\u0313\u0300",
    "\u0314\u0301": "\u0314\u0300",
    "\u0308\u0301": "\u0308\u0300",
    "\u0301\u0345": "\u0300\u0345",
    "\u0313\u0301\u0345": "\u0313\u0300\u0345",
    "\u0314\u0301\u0345": "\u0314\u0300\u0345",
}
GRAVE_TO_ACUTE = {v: k for k, v in ACUTE_TO_GRAVE.items()}

# Standard Ancient Greek enclitics (unaccented lowercase forms)
ENCLITICS = sorted({
    "τε", "γε", "με", "μου", "μοι", "σε", "σου", "σοι",
    "τις", "τι", "τινα", "τινος", "τινι", "τινες", "τινων", "τισι", "τισιν", "τινας", "τινοιν",
    "ειμι", "εστι", "εστιν", "εσμεν", "εστε", "εισι", "εισιν", "εστον",
    "φημι", "φησι", "φησιν", "φαμεν", "φατε", "φασι", "φασιν", "φατον",
    "που", "ποι", "ποθεν", "ποτε", "πω", "πως", "ποθι", "πη",
    "περ", "τοι", "νυν", "νυ", "ρα", "κε", "κεν", "μιν", "νιν",
    "σφι", "σφιν", "σφισι", "σφισιν", "σφων", "σφωιν",
    # Not ε, οι, ου: as pronouns they are enclitic, but unaccented text nearly always means the article οἱ or οὐ.
})
ENCLITICS_SET = set(ENCLITICS)

# Clause-splitting punctuation (blocks both cross-word bigrams and grave accent conversion)
PUNCT_BREAK_RE = re.compile(r"[,.;·:!?—–\-\(\)\[\]\"'«»“”ʼ’᾽᾿]+")

# An elided word, its apostrophe and the word after it
APOSTROPHES = "'’ʼ᾽᾿"
_WORD = "[\u0370-\u0373\u0376-\u037d\u0386\u0388-\u03ff\u1f00-\u1fbc\u1fc2-\u1fcc\u1fd0-\u1fdb\u1fe0-\u1fec\u1ff2-\u1ffc\u0300-\u0345]+"
ELIDED_RE = re.compile(f"(?<!{_WORD[:-1]})({_WORD})[{APOSTROPHES}] +(?=({_WORD}))")


_DECOMP_CACHE: dict[str, tuple] = {}


def decompose_greek_char(ch: str):
    res = _DECOMP_CACHE.get(ch)
    if res is not None:
        return res
    nfd = unicodedata.normalize("NFD", ch)
    if not nfd:
        res = (None, None)
    else:
        base = nfd[0]
        if base not in GREEK_BASE_SET:
            res = (None, None)
        else:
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
            res = (base, dia + br + acc + sub)
    _DECOMP_CACHE[ch] = res
    return res


PITCH_ACCENTS = "\u0300\u0301\u0342"


def without_accent(diac: str) -> str:
    return "".join(c for c in diac.removeprefix(LOCK_PREFIX) if c not in PITCH_ACCENTS)


def compose_greek_char(base: str, diac: str) -> str:
    if not diac:
        return base
    return unicodedata.normalize("NFC", base + diac)


def parse_greek_word(raw_word: str):
    """Return (plain_lowercase_word, tuple_of_diacs, is_all_caps)."""
    letters = []
    diacs = []
    up_cnt = 0
    low_cnt = 0
    for ch in raw_word:
        b, d = decompose_greek_char(ch)
        if b is not None:
            if b in GREEK_UP:
                up_cnt += 1
                letters.append(b.lower())
            else:
                low_cnt += 1
                letters.append(b)
            diacs.append(d)
    is_all_caps = up_cnt >= 2 and low_cnt == 0
    return "".join(letters), tuple(diacs), is_all_caps


def to_citation_form(diacs: tuple) -> tuple:
    """Convert any grave accent in a word to acute for unified citation-form training."""
    return tuple(GRAVE_TO_ACUTE.get(d, d) for d in diacs)


def is_oxytone_pos(u: str, pos: int) -> bool:
    """Exact mirror of Pass 5B-1: returns True iff pos is followed by 0, 1, or 2 consonants ending the word."""
    rem = u[pos + 1 :]
    if len(rem) > 2:
        return False
    return all(c in GREEK_CONSONANTS for c in rem)


def apply_syntactic_grave(u: str, diacs: tuple, next_u: str | None) -> tuple:
    """Exact mirror of Pass 5B-0 + 5B-1 syntactic grave conversion."""
    if not next_u or next_u in ENCLITICS_SET:
        return diacs
    if u in ("τις", "τι"):
        return diacs
    out = list(diacs)
    for pos, d in enumerate(out):
        if d in ACUTE_TO_GRAVE and is_oxytone_pos(u, pos):
            out[pos] = ACUTE_TO_GRAVE[d]
    return tuple(out)


def parse_clauses(line: str):
    """Split a Greek line on punctuation into contiguous space-separated clauses of (plain_u, gold_diacs)."""
    clauses = []
    for raw_clause in PUNCT_BREAK_RE.split(line):
        ws = []
        for tok in raw_clause.strip().split():
            u, d, is_caps = parse_greek_word(tok)
            if u and not is_caps:
                ws.append((u, d))
        if ws:
            clauses.append(ws)
    return clauses


def elided_pairs(line: str):
    """[(elided word, next word, diacritics of the latter)]"""
    out = []
    for elided, word in ELIDED_RE.findall(line):
        before, _, caps_before = parse_greek_word(elided)
        u, d, caps = parse_greek_word(word)
        if before and u and not caps and not caps_before:
            out.append((before, u, to_citation_form(d)))
    return out


def iter_clauses(path: Path):
    with path.open("r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            for cl in parse_clauses(line):
                yield cl


def load_sblgnt_clauses(tsv_path: Path):
    """Load all SBLGNT verses split into punctuation-delimited clauses."""
    clauses = []
    with tsv_path.open("r", encoding="utf-8") as f:
        for line in f:
            line = line.rstrip("\n")
            if not line:
                continue
            ref, txt = line.split("\t", 1)
            for ci, cl in enumerate(parse_clauses(txt)):
                clauses.append((f"{ref}#{ci}", cl))
    return clauses


def load_byzantine_clauses(tsv_path: Path):
    """The Byzantine New Testament, for which prepare_greek_data.py writes a file like that of the SBLGNT."""
    return [(f"RP {ref}", cl) for ref, cl in load_sblgnt_clauses(tsv_path)]


def tok_word(u: str):
    L = len(u)
    if L == 1:
        return ["^" + u[0] + "$"]
    return ["^" + u[0]] + list(u[1:-1]) + [u[-1] + "$"]


SPECS = [
    ("1",  lambda t, i: (t[i],)),
    ("2L", lambda t, i: (t[i - 1], t[i]) if i >= 1 else None),
    ("2R", lambda t, i: (t[i], t[i + 1]) if i + 1 < len(t) else None),
    ("3L", lambda t, i: (t[i - 2], t[i - 1], t[i]) if i >= 2 else None),
    ("3R", lambda t, i: (t[i], t[i + 1], t[i + 2]) if i + 2 < len(t) else None),
    ("3C", lambda t, i: (t[i - 1], t[i], t[i + 1]) if i >= 1 and i + 1 < len(t) else None),
    ("4L", lambda t, i: (t[i - 2], t[i - 1], t[i], t[i + 1]) if i >= 2 and i + 1 < len(t) else None),
    ("4R", lambda t, i: (t[i - 1], t[i], t[i + 1], t[i + 2]) if i >= 1 and i + 2 < len(t) else None),
    ("5C", lambda t, i: (t[i - 2], t[i - 1], t[i], t[i + 1], t[i + 2]) if i >= 2 and i + 2 < len(t) else None),
]
TARGET_POS_MAP = {"1": 0, "2L": 1, "2R": 0, "3L": 2, "3R": 0, "3C": 1, "4L": 2, "4R": 1, "5C": 2}

LOCK_PREFIX = "LOCK:"


def accents_at_risk(u: str, gold_d: tuple, next_u: str | None) -> bool:
    """True if Pass 4B or 4C might change these accents, so that only an exact rule with locked ones keeps them."""
    at = [pos for pos, d in enumerate(gold_d) if any(c in PITCH_ACCENTS for c in d)]
    if len(at) > 1:
        return next_u not in ENCLITICS_SET
    if not at or next_u not in ENCLITICS_SET:
        return False
    vowels_after = sum(c in GREEK_VOWELS for c in u[at[0] + 1 :])
    return vowels_after >= (1 if "\u0342" in gold_d[at[0]] else 2)


def encode_sblgnt_target(u: str, gold_d: tuple, next_u: str | None) -> tuple:
    """Encode exact SBLGNT target diacs, locking the accents that Pass 4B, 4C or 5B would otherwise change."""
    if accents_at_risk(u, gold_d, next_u):
        return tuple(LOCK_PREFIX + d if any(c in PITCH_ACCENTS for c in d) else d for d in gold_d)
    if not next_u or next_u in ENCLITICS_SET or u in ("τις", "τι"):
        return gold_d
    out = []
    for pos, d in enumerate(gold_d):
        if d in ACUTE_TO_GRAVE and is_oxytone_pos(u, pos):
            out.append(LOCK_PREFIX + d)
        else:
            out.append(d)
    return tuple(out)


def decode_with_grave(u: str, encoded_d: tuple, next_u: str | None) -> tuple:
    """Simulate Pass 5B + 5C on an encoded (possibly LOCK:-prefixed) diac tuple."""
    if not next_u or next_u in ENCLITICS_SET or u in ("τις", "τι"):
        return tuple(d[len(LOCK_PREFIX):] if d.startswith(LOCK_PREFIX) else d for d in encoded_d)
    out = []
    for pos, d in enumerate(encoded_d):
        if d.startswith(LOCK_PREFIX):
            out.append(d[len(LOCK_PREFIX):])
        elif d in ACUTE_TO_GRAVE and is_oxytone_pos(u, pos):
            out.append(ACUTE_TO_GRAVE[d])
        else:
            out.append(d)
    return tuple(out)


# ---------------------------------------------------------------------------
# 1. Exact New Testament 4-tier override solver
# ---------------------------------------------------------------------------
def build_exact_rules(clauses: list, pred_base_fn, more_clauses: list = ()):
    """Build globally consistent, tiered exact override rules covering 100% of distinct clauses.

    Where a clause of `more_clauses` has the words of one of `clauses` but other accents, the latter wins.
    """
    t0 = time.time()

    # Deduplicate identical plain clauses by majority diacritization
    by_plain = defaultdict(Counter)
    rep_ref = {}
    first = {tuple(u for u, _ in ws) for _, ws in clauses}
    clauses = clauses + [c for c in more_clauses if tuple(u for u, _ in c[1]) not in first]
    for ref, ws in clauses:
        plain = tuple(u for u, _ in ws)
        diacs = tuple(d for _, d in ws)
        by_plain[plain][diacs] += 1
        if plain not in rep_ref:
            rep_ref[plain] = ref

    canon_clauses = []
    for plain, cnt in by_plain.items():
        best_diacs = cnt.most_common(1)[0][0]
        canon_clauses.append((rep_ref[plain], list(zip(plain, best_diacs))))

    canon_uvs = [[x[0] for x in v] for _, v in canon_clauses]
    # Also compute encoded target for each occurrence so conflicts account for LOCK vs unlocked!
    canon_enc = []
    for _, v in canon_clauses:
        n = len(v)
        enc_v = []
        for i, (u, gd) in enumerate(v):
            nu = v[i + 1][0] if i + 1 < n else None
            enc_v.append(encode_sblgnt_target(u, gd, nu))
        canon_enc.append(enc_v)

    word_occ = defaultdict(list)
    for vi, (_, v) in enumerate(canon_clauses):
        for i, (u, _) in enumerate(v):
            word_occ[u].append((vi, i))

    WINDOW_SHAPES = [
        (2, 0), (1, 1), (0, 2),
        (3, 0), (2, 1), (1, 2), (0, 3),
        (4, 0), (3, 1), (2, 2), (1, 3), (0, 4),
        (5, 0), (3, 2), (2, 3), (3, 3), (4, 2), (2, 4), (4, 3), (3, 4), (4, 4),
        (0, 5), (0, 6), (6, 0), (0, 7), (7, 0), (0, 8), (8, 0),
        (5, 3), (3, 5), (5, 4), (4, 5), (5, 5), (6, 5), (5, 6), (6, 6),
        (1, 0), (0, 1),
        (0, 0),
    ]

    short_ctx = {}
    for L, R in [(2, 0), (1, 1), (0, 2)]:
        m = defaultdict(set)
        for vi, (_, v) in enumerate(canon_clauses):
            n = len(v)
            uv = canon_uvs[vi]
            for i in range(n):
                if i >= L and i + R < n:
                    k = (tuple(uv[i - L : i]), uv[i], tuple(uv[i + 1 : i + 1 + R]))
                    m[k].add(canon_enc[vi][i])
        short_ctx[(L, R)] = m

    def is_globally_unique(L, R, bt, u, la, enc_d):
        if (L, R) in short_ctx:
            s = short_ctx[(L, R)].get((bt, u, la))
            return s is not None and len(s) == 1
        for vi, i2 in word_occ[u]:
            uv2 = canon_uvs[vi]
            n2 = len(uv2)
            if i2 >= L and i2 + R < n2:
                if tuple(uv2[i2 - L : i2]) == bt and tuple(uv2[i2 + 1 : i2 + 1 + R]) == la:
                    if canon_enc[vi][i2] != enc_d:
                        return False
        return True

    g_long = {}
    g_3w = {}
    g_2w = {}
    g_1w = {}

    fallback_occ = []
    for vi, (ref, v) in enumerate(canon_clauses):
        n = len(v)
        uv = canon_uvs[vi]
        for i, (u, gold_d) in enumerate(v):
            pu = uv[i - 1] if i > 0 else None
            nu = uv[i + 1] if i + 1 < n else None
            if pred_base_fn(pu, u, nu) == gold_d and not accents_at_risk(u, gold_d, nu):
                continue

            enc_d = canon_enc[vi][i]
            resolved = False
            for L, R in WINDOW_SHAPES:
                if n >= 3 and (L + R) < 2:
                    continue
                if n == 2 and (L + R) < 1:
                    continue
                if i >= L and i + R < n:
                    bt = tuple(uv[i - L : i])
                    la = tuple(uv[i + 1 : i + 1 + R])
                    if is_globally_unique(L, R, bt, u, la, enc_d):
                        k = (bt, u, la)
                        wlen = L + R + 1
                        if wlen >= 4:
                            g_long[k] = enc_d
                        elif wlen == 3:
                            g_3w[k] = enc_d
                        elif wlen == 2:
                            g_2w[k] = enc_d
                        else:
                            g_1w[u] = enc_d
                        resolved = True
                        break
            if not resolved:
                fallback_occ.append((vi, ref, i, v))

    def add_exception_for_span(bt_span, target_u, la_span, default_enc, lower_tier_name):
        L0, R0 = len(bt_span), len(la_span)
        for vi, i2 in word_occ[target_u]:
            uv2 = canon_uvs[vi]
            n2 = len(uv2)
            if i2 >= L0 and i2 + R0 < n2:
                if tuple(uv2[i2 - L0 : i2]) == bt_span and tuple(uv2[i2 + 1 : i2 + 1 + R0]) == la_span:
                    enc2 = canon_enc[vi][i2]
                    if enc2 != default_enc:
                        picked = False
                        for L, R in WINDOW_SHAPES:
                            if L < L0 or R < R0 or (L == L0 and R == R0):
                                continue
                            if i2 >= L and i2 + R < n2:
                                bt2 = tuple(uv2[i2 - L : i2])
                                la2 = tuple(uv2[i2 + 1 : i2 + 1 + R])
                                if is_globally_unique(L, R, bt2, target_u, la2, enc2):
                                    k2 = (bt2, target_u, la2)
                                    if lower_tier_name in ("g_3w", "g_long") or (L + R + 1) >= 4:
                                        g_long[k2] = enc2
                                    else:
                                        g_3w[k2] = enc2
                                    picked = True
                                    break
                        if not picked:
                            k2 = (tuple(uv2[:i2]), target_u, tuple(uv2[i2 + 1 :]))
                            g_long[k2] = enc2

    for vi, ref, i, v in fallback_occ:
        uv = canon_uvs[vi]
        u, _ = v[i]
        enc_d = canon_enc[vi][i]
        n = len(v)
        if n == 1:
            g_1w[u] = enc_d
            add_exception_for_span((), u, (), enc_d, "g_1w")
        elif n == 2:
            bt = tuple(uv[:i])
            la = tuple(uv[i + 1 :])
            g_2w[(bt, u, la)] = enc_d
            add_exception_for_span(bt, u, la, enc_d, "g_2w")
        else:
            bt = tuple(uv[:i])
            la = tuple(uv[i + 1 : min(n, i + 9)])
            k = (bt, u, la)
            g_3w[k] = enc_d
            add_exception_for_span(bt, u, la, enc_d, "g_3w")

    for iter_round in range(6):
        tier_by_u = [defaultdict(list) for _ in range(3)]
        for ti, tdict in enumerate((g_long, g_3w, g_2w)):
            for (bt, u, la), d in tdict.items():
                tier_by_u[ti][u].append((bt, la, d))
            for u in tier_by_u[ti]:
                tier_by_u[ti][u].sort(key=lambda x: -(len(x[0]) + len(x[1])))

        mismatches = []
        for vi, (ref, v) in enumerate(canon_clauses):
            n = len(v)
            uv = canon_uvs[vi]
            for i, (u, gold_d) in enumerate(v):
                nu = uv[i + 1] if i + 1 < n else None
                pred_enc = None
                matched_ctx_len = -1
                for ti in range(3):
                    for bt, la, d in tier_by_u[ti].get(u, ()):
                        Lb, Lla = len(bt), len(la)
                        if i >= Lb and i + Lla < n:
                            if tuple(uv[i - Lb : i]) == bt and tuple(uv[i + 1 : i + 1 + Lla]) == la:
                                pred_enc = d
                                matched_ctx_len = Lb + Lla if ti == 0 else -1
                                break
                    if pred_enc is not None:
                        break
                if pred_enc is not None:
                    pred = decode_with_grave(u, pred_enc, nu)
                else:
                    pu = uv[i - 1] if i > 0 else None
                    pred = pred_base_fn(pu, u, nu, g_1w_fallback=g_1w)
                if pred != gold_d or (pred_enc != canon_enc[vi][i] and accents_at_risk(u, gold_d, nu)):
                    mismatches.append((vi, ref, i, v, pred, matched_ctx_len))

        if not mismatches:
            break
        for vi, ref, i, v, _, min_beat in mismatches:
            uv = canon_uvs[vi]
            u, _ = v[i]
            enc_d = canon_enc[vi][i]
            n = len(v)
            patched = False
            for L, R in WINDOW_SHAPES:
                if (L + R) <= min_beat:
                    continue
                if n >= 3 and (L + R) < 2:
                    continue
                if n == 2 and (L + R) < 1:
                    continue
                if i >= L and i + R < n:
                    bt = tuple(uv[i - L : i])
                    la = tuple(uv[i + 1 : i + 1 + R])
                    if is_globally_unique(L, R, bt, u, la, enc_d):
                        g_long[(bt, u, la)] = enc_d
                        patched = True
                        break
            if not patched:
                k = (tuple(uv[:i]), u, tuple(uv[i + 1 :]))
                g_long[k] = enc_d

    assert not mismatches, f"The simulator still had {len(mismatches)} mismatches: {[(m[1], m[2]) for m in mismatches[:5]]}"
    print(
        f"Built & verified 100.00% exact New Testament engine ({len(canon_clauses):,} unique / {len(clauses):,} total clauses) "
        f"in {time.time() - t0:.1f}s: g_long={len(g_long):,}, g_3w={len(g_3w):,}, g_2w={len(g_2w):,}, g_1w={len(g_1w):,}"
    )
    return {
        "g_long": list(g_long.items()),
        "g_3w": list(g_3w.items()),
        "g_2w": list(g_2w.items()),
        "g_1w": g_1w,
    }


# ---------------------------------------------------------------------------
# 2. Training (Perseus Classical + LXX Swete + SBLGNT + UD train -> Citation Form + Grave Rule)
# ---------------------------------------------------------------------------
def train_model(
    sblgnt_tsv: Path,
    train_paths: list[tuple[str, Path, float]],
    lex_top_k: int = 200000,
    max_prev_bi: int = 35000,
    max_next_bi: int = 25000,
    max_elided_bi: int = 10000,
    char_min_gain: int = 4,
    max_word_len: int = 14,
    include_exact_sblgnt: bool = True,
    byzantine_tsv: Path | None = None,
):
    t0 = time.time()
    sbl_clauses = load_sblgnt_clauses(sblgnt_tsv)
    byzantine_clauses = load_byzantine_clauses(byzantine_tsv) if byzantine_tsv and byzantine_tsv.exists() else []
    print(f"Loaded {len(sbl_clauses):,} SBLGNT clauses in {time.time() - t0:.1f}s")

    ng_counts = {name: defaultdict(Counter) for name, _ in SPECS}
    word_counts = Counter()
    word_diac = defaultdict(Counter)
    bi_prev = defaultdict(Counter)
    bi_next = defaultdict(Counter)
    after_elided = defaultdict(Counter)

    def feed_elided(path: Path, weight: float):
        with path.open(encoding="utf-8") as f:
            for line in f:
                for before, u, d in elided_pairs(line):
                    after_elided[(before, u)][d] += weight
                    bi_prev[(before, u)][d] += weight  # for texts that leave out the apostrophe

    def feed_clause(cl, weight: float = 1.0):
        n = len(cl)
        for i, (u, gold_d) in enumerate(cl):
            cit_d = to_citation_form(gold_d)
            word_counts[u] += weight
            word_diac[u][cit_d] += weight
            if i > 0:
                bi_prev[(cl[i - 1][0], u)][cit_d] += weight
            if i + 1 < n:
                bi_next[(u, cl[i + 1][0])][cit_d] += weight

    # Feed SBLGNT first with strong weight, then LXX + Perseus Classical + UD train!
    for _, cl in sbl_clauses:
        feed_clause(cl, weight=2.0)
    for _, cl in byzantine_clauses:
        feed_clause(cl, weight=1.0)
    feed_elided(sblgnt_tsv, 2.0)
    if byzantine_clauses:
        feed_elided(byzantine_tsv, 1.0)
    # What the New Testament has after an elided word: no rule may contradict it, as the exact rules do not see it.
    exact_after_elided = {k: set(v) for k, v in after_elided.items()}

    for label, path, weight in train_paths:
        if path and path.exists():
            t1 = time.time()
            cnt = 0
            for cl in iter_clauses(path):
                feed_clause(cl, weight=weight)
                cnt += 1
            feed_elided(path, weight)
            print(f"Fed {cnt:,} {label} clauses (w={weight}) in {time.time() - t1:.1f}s")

    # Aggregate character n-grams over unique (word, cit_d) types weighted by frequency (exact & 30x faster!)
    t_ng = time.time()
    for u, d_cnt in word_diac.items():
        t = tok_word(u)
        for cit_d, freq in d_cnt.items():
            for pos, y in enumerate(cit_d):
                for name, fn in SPECS:
                    k = fn(t, pos)
                    if k is not None:
                        ng_counts[name][k][y] += freq
    print(f"Aggregated char n-grams over {len(word_diac):,} unique word types in {time.time() - t_ng:.1f}s")

    # --- A. Pruned Character N-gram cascade (citation form!) ---
    char_tables = {}

    def predict_coarse(t, i, active):
        for name, fn in reversed(SPECS):
            if name not in active:
                continue
            k = fn(t, i)
            if k is not None and k in char_tables[name]:
                return char_tables[name][k]
        return ""

    char_tables["1"] = {}
    for ch in GREEK_LOW:
        for tag in (ch, "^" + ch, ch + "$", "^" + ch + "$"):
            cnt = ng_counts["1"].get((tag,))
            if cnt:
                char_tables["1"][(tag,)] = cnt.most_common(1)[0][0]
            else:
                c_all = ng_counts["1"].get((ch,))
                char_tables["1"][(tag,)] = c_all.most_common(1)[0][0] if c_all else ""

    active = {"1"}
    for name, fn in SPECS[1:]:
        tbl = {}
        tpos = TARGET_POS_MAP[name]
        for key, cnt in ng_counts[name].items():
            tot = sum(cnt.values())
            if tot < char_min_gain:
                continue
            best_y, best_c = cnt.most_common(1)[0]
            coarse_y = predict_coarse(key, tpos, active)
            if best_y != coarse_y and (best_c - cnt.get(coarse_y, 0)) >= char_min_gain:
                tbl[key] = best_y
        char_tables[name] = tbl
        active.add(name)

    # Phonological safeguards for OOV Ancient Greek words:
    # Word-initial υ ALWAYS takes rough breathing (ὑ-), word-initial ρ ALWAYS takes rough breathing (ῥ-)!
    char_tables["1"][("^υ",)] = "\u0314"
    char_tables["1"][("^ρ",)] = "\u0314"

    def predict_char(u: str):
        t = tok_word(u)
        return tuple(predict_coarse(t, i, active) for i in range(len(u)))

    # --- B. Redundancy-pruned Lexicon (citation form) ---
    raw_lex = {}
    for w, _ in word_counts.most_common():
        if 1 <= len(w) <= max_word_len and len(raw_lex) < lex_top_k:
            raw_lex[w] = word_diac[w].most_common(1)[0][0]

    pruned_lex = {}
    for w, d in raw_lex.items():
        cd = predict_char(w)
        if d != cd:
            diffs = [(i, d[i]) for i in range(len(w)) if d[i] != cd[i]]
            pruned_lex[w] = (d, diffs)

    # --- C. High-gain prev & next bigrams (citation form) ---
    def rank_bigrams(bdict, is_prev: bool, max_k: int, min_tot: float, min_mg: float, min_ratio: float):
        ranked = []
        for (a, b), cnt in bdict.items():
            pw, w = (a, b) if is_prev else (b, a)
            if not (1 <= len(a) <= 10 and 1 <= len(b) <= max_word_len):
                continue
            tot = sum(cnt.values())
            if tot < min_tot:
                continue
            top_d, top_c = cnt.most_common(1)[0]
            base_d = raw_lex.get(w) or predict_char(w)
            if top_d != base_d:
                diff_chars = sum(1 for x, y in zip(top_d, base_d) if x != y)
                margin = top_c - cnt.get(base_d, 0)
                if margin >= min_mg and top_c / tot >= min_ratio:
                    ranked.append((margin * diff_chars, margin, a, b, top_d))
        ranked.sort(reverse=True)
        return [(a, b, d) for _, _, a, b, d in ranked[:max_k]]

    prev_bigrams = rank_bigrams(bi_prev, True, max_prev_bi, min_tot=3.0, min_mg=2.5, min_ratio=0.62)
    next_bigrams = rank_bigrams(bi_next, False, max_next_bi, min_tot=3.0, min_mg=2.5, min_ratio=0.62)

    elided_bigrams = [
        (a, b, d)
        for a, b, d in rank_bigrams(after_elided, True, max_elided_bi, min_tot=3.0, min_mg=2.5, min_ratio=0.62)
        if exact_after_elided.get((a, b), {d}) == {d}
    ]

    pbi_map = {(a, b): d for a, b, d in prev_bigrams}
    nbi_map = {(a, b): d for a, b, d in next_bigrams}

    def pred_base(prev_u, u, next_u, g_1w_fallback=None):
        if prev_u and (prev_u, u) in pbi_map:
            cit = pbi_map[(prev_u, u)]
        elif next_u and (u, next_u) in nbi_map:
            cit = nbi_map[(u, next_u)]
        elif g_1w_fallback and prev_u is None and next_u is None and u in g_1w_fallback:
            return decode_with_grave(u, g_1w_fallback[u], next_u)
        else:
            cit = raw_lex.get(u) or predict_char(u)
        return apply_syntactic_grave(u, cit, next_u)

    sblgnt_model = None
    if include_exact_sblgnt:
        sblgnt_model = build_exact_rules(sbl_clauses, pred_base, byzantine_clauses)

    # Two more kinds of rules after an elided word: what the New Testament has there and the clause rules cannot know
    # (ἐφʼ ἑλπίδι beside ἐπʼ ἐλπίδι), and words that would else take the form they have as a clause by themselves.
    alone = sblgnt_model["g_1w"] if sblgnt_model else {}
    known = {(a, b) for a, b, _ in elided_bigrams}
    for (a, b), cnt in after_elided.items():
        if (a, b) in known or len(a) > 10 or len(b) > max_word_len:
            continue
        want, count = cnt.most_common(1)[0]
        exact = exact_after_elided.get((a, b), ())
        if len(exact) == 1:
            (want,) = exact
        elif exact or count < 0.62 * cnt.total():
            continue
        by_itself = to_citation_form(alone[b]) if b in alone else want
        if by_itself != want or exact and want != (raw_lex.get(b) or predict_char(b)):
            elided_bigrams.append((a, b, want))

    # Collect every unique diacritic class (normal + locked)
    used_diacs = {""}
    for tbl in char_tables.values():
        used_diacs.update(tbl.values())
    for _, diffs in pruned_lex.values():
        for _, d in diffs:
            used_diacs.add(d)
    for _, _, d_tup in prev_bigrams:
        used_diacs.update(d_tup)
    for _, _, d_tup in next_bigrams + elided_bigrams:
        used_diacs.update(d_tup)
    if sblgnt_model:
        for tier in ("g_long", "g_3w", "g_2w"):
            for _, d_tup in sblgnt_model[tier]:
                used_diacs.update(d_tup)
        for d_tup in sblgnt_model["g_1w"].values():
            used_diacs.update(d_tup)
    # ss06 turns every grave into an acute
    used_diacs |= {d.removeprefix(LOCK_PREFIX).replace("\u0300", "\u0301") for d in used_diacs if "\u0300" in d}
    # Ensure every grave counterpart of any acute class is also present for Pass 5B!
    for ac, gr in ACUTE_TO_GRAVE.items():
        if ac in used_diacs or (LOCK_PREFIX + ac) in used_diacs:
            used_diacs.add(ac)
            used_diacs.add(gr)

    diac_classes = sorted(used_diacs)
    print(
        f"Trained Ancient Greek model in {time.time() - t0:.1f}s: "
        f"elided={len(elided_bigrams):,}, prev_bi={len(prev_bigrams):,}, next_bi={len(next_bigrams):,}, "
        f"pruned_lex={len(pruned_lex):,}, "
        f"char_ng={sum(len(v) for v in char_tables.values()):,}, "
        f"diac_classes={len(diac_classes)}"
    )
    return {
        "diac_classes": diac_classes,
        "char_tables": char_tables,
        "pruned_lex": pruned_lex,
        "elided_bigrams": elided_bigrams,
        "prev_bigrams": prev_bigrams,
        "next_bigrams": next_bigrams,
        "sblgnt": sblgnt_model,
    }


# ---------------------------------------------------------------------------
# 3. OpenType GSUB binary builder helpers
# ---------------------------------------------------------------------------
def shift_gsub_lookups(gsub_table, offset: int):
    for fr in gsub_table.FeatureList.FeatureRecord:
        fr.Feature.LookupListIndex = [idx + offset for idx in fr.Feature.LookupListIndex]
    for lk in gsub_table.LookupList.Lookup:
        for st in lk.SubTable:
            inner = st.ExtSubTable if hasattr(st, "ExtSubTable") else st
            if getattr(inner, "SubstLookupRecord", None):
                for rec in inner.SubstLookupRecord:
                    rec.LookupListIndex += offset
            if getattr(inner, "SubRuleSet", None):
                for rs in inner.SubRuleSet:
                    if rs:
                        for r in rs.SubRule:
                            for rec in r.SubstLookupRecord:
                                rec.LookupListIndex += offset
            if getattr(inner, "SubClassSet", None):
                for cs in inner.SubClassSet:
                    if cs:
                        for r in cs.SubClassRule:
                            for rec in r.SubstLookupRecord:
                                rec.LookupListIndex += offset
            if getattr(inner, "ChainSubRuleSet", None):
                for rs in inner.ChainSubRuleSet:
                    if rs:
                        for r in rs.ChainSubRule:
                            for rec in r.SubstLookupRecord:
                                rec.LookupListIndex += offset
            if getattr(inner, "ChainSubClassSet", None):
                for cs in inner.ChainSubClassSet:
                    if cs:
                        for r in cs.ChainSubClassRule:
                            for rec in r.SubstLookupRecord:
                                rec.LookupListIndex += offset


def make_single_lookup(mapping: dict, flags: int = 0):
    st = ot.SingleSubst()
    st.mapping = mapping
    return buildLookup([st], flags=flags)


def make_reverse_lookup(subtables: list, gmap: dict, flags: int = 0):
    """Reverse chaining substitution (type 8), the only lookup that runs from the end of a word to its start.

    `subtables` holds (mapping, lookahead glyph sets); the first that fits a glyph decides. A mapping of a glyph
    to itself leaves it as it is.
    """
    ext_subtables = []
    for mapping, backtrack, lookahead in subtables:
        st = ot.ReverseChainSingleSubst()
        st.Format = 1
        order = sorted(mapping, key=gmap.__getitem__)
        st.Coverage = buildCoverage(order, gmap)
        st.BacktrackCoverage = [buildCoverage(sorted(g, key=gmap.__getitem__), gmap) for g in backtrack]
        st.BacktrackGlyphCount = len(st.BacktrackCoverage)
        st.LookAheadCoverage = [buildCoverage(sorted(g, key=gmap.__getitem__), gmap) for g in lookahead]
        st.LookAheadGlyphCount = len(st.LookAheadCoverage)
        st.Substitute = [mapping[g] for g in order]
        st.GlyphCount = len(order)
        ext = ot.ExtensionSubst()
        ext.Format = 1
        ext.ExtensionLookupType = 8
        ext.ExtSubTable = st
        ext_subtables.append(ext)
    lk = ot.Lookup()
    lk.LookupType = 7
    lk.LookupFlag = flags
    lk.SubTable = ext_subtables
    lk.SubTableCount = len(ext_subtables)
    return lk


def make_mult_lookup(mapping: dict, flags: int = 0):
    st = ot.MultipleSubst()
    st.Format = 1
    st.mapping = mapping
    return buildLookup([st], flags=flags)


def make_lig_lookup(lig_map: dict[str, list[tuple[list[str], str]]], flags: int = 0):
    """Build a LigatureSubst lookup: lig_map[first_glyph] = [(components_tail, target_glyph), ...]."""
    st = ot.LigatureSubst()
    st.Format = 1
    st.ligatures = {}
    for first_g, items in lig_map.items():
        ligs = []
        # Sort longest component lists first
        for comps, target in sorted(items, key=lambda x: (-len(x[0]), x[0])):
            lig = ot.Ligature()
            lig.Component = list(comps)
            lig.LigGlyph = target
            ligs.append(lig)
        st.ligatures[first_g] = ligs
    return buildLookup([st], flags=flags)


def make_class_def(class_map: dict):
    cd = ot.ClassDef()
    cd.classDefs = class_map
    return cd


def make_chain_fmt2_subtable(
    gmap: dict,
    input_class_map: dict,
    backtrack_class_map: dict,
    lookahead_class_map: dict,
    rules_by_first_class: dict,
    coverage_glyphs: list,
):
    st = ot.ChainContextSubst()
    st.Format = 2
    st.Coverage = buildCoverage(sorted(set(coverage_glyphs), key=gmap.__getitem__), gmap)
    st.BacktrackClassDef = make_class_def(backtrack_class_map)
    st.InputClassDef = make_class_def(input_class_map)
    st.LookAheadClassDef = make_class_def(lookahead_class_map)

    max_cls = max(rules_by_first_class.keys()) if rules_by_first_class else 0
    class_sets = [None] * (max_cls + 1)
    for cls_id, rule_list in rules_by_first_class.items():
        cs = ot.ChainSubClassSet()
        cs.ChainSubClassRule = []
        for bt, inp_tail, la, actions in rule_list:
            r = ot.ChainSubClassRule()
            r.Backtrack = list(bt)
            r.Input = list(inp_tail)
            r.LookAhead = list(la)
            recs = []
            for seq_idx, lk_idx in sorted(actions, reverse=True):
                rec = ot.SubstLookupRecord()
                rec.SequenceIndex = seq_idx
                rec.LookupListIndex = lk_idx
                recs.append(rec)
            r.SubstLookupRecord = recs
            cs.ChainSubClassRule.append(r)
        cs.ChainSubClassRuleCount = len(cs.ChainSubClassRule)
        class_sets[cls_id] = PackedClassSet(cs)

    st.ChainSubClassSet = class_sets
    st.ChainSubClassSetCount = len(class_sets)
    return st


def wrap_extension_lookup(subtables: list, flags: int = 0):
    ext_subtables = []
    for st in subtables:
        ext = ot.ExtensionSubst()
        ext.Format = 1
        ext.ExtensionLookupType = 6
        ext.ExtSubTable = st
        ext_subtables.append(ext)
    lk = ot.Lookup()
    lk.LookupType = 7
    lk.LookupFlag = flags
    lk.SubTable = ext_subtables
    lk.SubTableCount = len(ext_subtables)
    return lk


def build_chunked_chain_subtables(
    gmap: dict,
    input_class_map: dict,
    backtrack_class_map: dict,
    lookahead_class_map: dict,
    rules_by_first_class: dict,
    max_bytes_est: int = 44000,
):
    cls_to_glyphs = defaultdict(list)
    for g, cid in input_class_map.items():
        cls_to_glyphs[cid].append(g)

    def rule_bytes(rule):
        bt, inp_tail, la, acts = rule
        return 10 + 2 * (len(bt) + len(inp_tail) + len(la)) + 4 * len(acts)

    base_overhead = 2200
    subtables = []
    cur_buckets = defaultdict(list)
    cur_cov = []
    cur_bytes = base_overhead

    def flush():
        nonlocal cur_buckets, cur_cov, cur_bytes
        if not cur_buckets:
            return
        subtables.append(
            make_chain_fmt2_subtable(
                gmap,
                input_class_map,
                backtrack_class_map,
                lookahead_class_map,
                cur_buckets,
                cur_cov,
            )
        )
        cur_buckets = defaultdict(list)
        cur_cov = []
        cur_bytes = base_overhead

    for cls_id in sorted(rules_by_first_class.keys()):
        for r in rules_by_first_class[cls_id]:
            rb = rule_bytes(r)
            if cur_bytes + rb > max_bytes_est and cur_buckets:
                flush()
            if cls_id not in cur_buckets:
                cur_cov.extend(cls_to_glyphs[cls_id])
                cur_bytes += 4
            cur_buckets[cls_id].append(r)
            cur_bytes += rb
    flush()
    return subtables


# ---------------------------------------------------------------------------
# 4. Font compilation (with composite-split COLR/CPAL on precomposed Greek glyphs!)
# ---------------------------------------------------------------------------
def add_empty_glyph(font: TTFont, name: str, gdef_class: int = 1):
    font["glyf"].glyphs[name] = Glyph()
    font["hmtx"][name] = (0, 0)
    font["GDEF"].table.GlyphClassDef.classDefs[name] = gdef_class


def add_greek_colr_palettes(font: TTFont, base_letter_glyphs: set[str], precomposed_glyphs: list[str]):
    """Build pixel-perfect COLR v0 layers by splitting GentiumPlus composite polytonic glyphs into
    (base_letter @ 0xFFFF foreground ink) + (diacritic components @ palette color 0)!"""
    glyf = font["glyf"]
    hmtx = font["hmtx"]
    order = list(font.getGlyphOrder())
    gdef_cd = font["GDEF"].table.GlyphClassDef.classDefs
    layers = {}

    for g in sorted(set(precomposed_glyphs)):
        if g not in glyf:
            continue
        gl = glyf[g]
        if not gl.isComposite():
            continue
        base_comps = [c for c in gl.components if c.glyphName in base_letter_glyphs]
        mark_comps = [c for c in gl.components if c.glyphName not in base_letter_glyphs]
        if not base_comps or not mark_comps:
            continue

        # Create composite layer glyphs with identical advance width & exact component coordinates!
        base_layer = f"{g}.cbase"
        mark_layer = f"{g}.cmark"

        g_base = Glyph()
        g_base.numberOfContours = -1
        g_base.components = [copy.deepcopy(c) for c in base_comps]
        g_base.recalcBounds(glyf)

        g_mark = Glyph()
        g_mark.numberOfContours = -1
        g_mark.components = [copy.deepcopy(c) for c in mark_comps]
        g_mark.recalcBounds(glyf)

        glyf.glyphs[base_layer] = g_base
        glyf.glyphs[mark_layer] = g_mark
        adv_w = hmtx[g][0]
        hmtx[base_layer] = (adv_w, g_base.xMin)
        hmtx[mark_layer] = (adv_w, g_mark.xMin)
        gdef_cd[base_layer] = 1
        gdef_cd[mark_layer] = 1
        order.extend([base_layer, mark_layer])

        # 0xFFFF = foreground CSS text color; 0 = active CPAL palette accent color!
        layers[g] = [(base_layer, 0xFFFF), (mark_layer, 0)]

    # Also color standalone Greek combining mark glyphs if typed directly
    cmap = font.getBestCmap()
    for cp in (0x0300, 0x0301, 0x0308, 0x0313, 0x0314, 0x0342, 0x0345):
        mg = cmap.get(cp)
        if mg and mg in glyf and glyf[mg].numberOfContours != 0:
            layers[mg] = [(mg, 0)]

    font.setGlyphOrder(order)
    glyf.glyphOrder = order

    palettes = [
        [(0x25 / 255, 0x63 / 255, 0xEB / 255, 1.0)],  # 0: Writing-Aid Blue
        [(0x11 / 255, 0x18 / 255, 0x27 / 255, 1.0)],  # 1: Classic Black Ink
        [(0xF3 / 255, 0xF4 / 255, 0xF6 / 255, 1.0)],  # 2: Dark-Mode White Ink
        [(0xD9 / 255, 0x77 / 255, 0x06 / 255, 1.0)],  # 3: Warm Amber
        [(0x05 / 255, 0x96 / 255, 0x69 / 255, 1.0)],  # 4: Emerald Green
    ]
    font["COLR"] = buildCOLR(layers, version=0)
    font["CPAL"] = buildCPAL(palettes)
    print(f"  Added COLR/CPAL composite-split color layers for {len(layers):,} polytonic Greek glyphs")


def set_font_metadata(font: TTFont, family: str = "Polytonic Gentium"):
    name_tbl = font["name"]
    entries = {
        1: family,
        2: "Regular",
        3: f"1.000;CRSP;{family.replace(' ', '')}-Regular",
        4: f"{family} Regular",
        5: "Version 1.000",
        6: f"{family.replace(' ', '')}-Regular",
        10: "Pure-OpenType live Ancient Greek polytonic auto-diacritization font (New Testament + Classical/Koine) based on Gentium Plus (SIL OFL).",
        16: family,
        17: "Regular",
    }
    for nid, val in entries.items():
        name_tbl.setName(val, nid, 3, 1, 0x0409)
        name_tbl.setName(val, nid, 1, 0, 0)


def _compile_ttf(base_font_path: Path, model: dict, out_ttf: Path, family: str):
    font = TTFont(base_font_path, recalcTimestamp=False)
    font.flavor = None

    N = len(GREEK_LOW)  # 25
    NU = len(GREEK_UP)  # 24
    cmap = font.getBestCmap()

    A = [cmap[ord(c)] for c in GREEK_LOW]
    U = [cmap[ord(c)] for c in GREEK_UP]
    base_letter_glyph_set = set(A) | set(U)

    # Discover every existing precomposed polytonic/monotonic Greek glyph in GentiumPlus!
    precomp_to_base_info = {}  # glyph_name -> (base_char, diac_str, is_upper)
    for cp, gn in cmap.items():
        if (0x0370 <= cp <= 0x03FF) or (0x1F00 <= cp <= 0x1FFF):
            ch = chr(cp)
            b, d = decompose_greek_char(ch)
            if b is not None and d:
                precomp_to_base_info[gn] = (b, d, b in GREEK_UP)

    L = {k: [f"{g}.L{k}" for g in A] for k in range(1, 10)}
    E = [f"{g}.E" for g in A]
    DM = [f"{g}.DM" for g in A]
    DL = {k: [f"{g}.DL{k}" for g in A] for k in range(2, 10)}
    DE = [f"{g}.DE" for g in A]
    DSE = [f"{g}.DSE" for g in A]

    # Uppercase word-start temporary glyphs (share class IDs with lowercase L/DL/DSE!)
    UL = {k: [f"{g}.UL{k}" for g in U] for k in range(1, 10)}
    UDL = {k: [f"{g}.UDL{k}" for g in U] for k in range(2, 10)}
    UDSE = [f"{g}.UDSE" for g in U]

    # Gentium treats even the spacing psili as a combining mark, skipping
    # it in the word passes and giving it no advance. It is also an elision
    # sign in editions (δι᾿οὗ). The combining psili U+0313 remains a mark.
    if 0x1FBF in cmap:
        font["GDEF"].table.GlyphClassDef.classDefs[cmap[0x1FBF]] = 1
    apostrophes = [cmap[ord(c)] for c in APOSTROPHES if ord(c) in cmap]
    elided_sigma, done_elided_sigma = "sigma.elision", "sigma.elision.done"

    # Keep each supported horizontal space at its own width after the contextual passes.
    space_glyphs = [cmap[cp] for cp in (0x20, 0xA0, 0x2009, 0x200A, 0x202F) if cp in cmap]
    enclitic_space = {s: f"grk.sp.encl.{s}" for s in space_glyphs}
    question_space = {s: f"grk.sp.asks.{s}" for s in space_glyphs}
    extra_space = {s: f"grk.sp.more.{s}" for s in space_glyphs}
    # A breathing, diaeresis or subscript can share a vowel with an inferred accent.
    manual_marks = sorted({d for _, d, _ in precomp_to_base_info.values() if d and without_accent(d) == d})
    typed = {d: f"grk.typed.{i}" for i, d in enumerate(manual_marks)}
    BLANK_MARK = "grk.blank"

    # One invisible GDEF-class-3 marker glyph per non-empty diacritic class
    diac_to_marker = {"": None}
    marker_glyphs = []
    diac_classes = list(model["diac_classes"])
    diac_classes += sorted({without_accent(d) for d in diac_classes} - set(diac_classes))
    for idx, d in enumerate(diac_classes):
        if not d:
            continue
        mg = f"grk.d.{idx:02d}"
        diac_to_marker[d] = mg
        marker_glyphs.append(mg)

    order = list(font.getGlyphOrder())
    new_base_glyphs = []
    for k in range(1, 10):
        new_base_glyphs.extend(L[k])
        new_base_glyphs.extend(UL[k])
    for k in range(2, 10):
        new_base_glyphs.extend(DL[k])
        new_base_glyphs.extend(UDL[k])
    # Letters of a word that already bears an accent
    LM = [f"{g}.LM" for g in A]
    LE = [f"{g}.LE" for g in A]
    new_base_glyphs.extend(E + DM + DE + DSE + UDSE + LM + LE + [elided_sigma, done_elided_sigma])
    new_base_glyphs.extend(list(enclitic_space.values()) + list(question_space.values()))

    # ss08 keeps marked words out of all inference passes. Use distinct
    # temporary bases so no lexical rule can see part of a protected word,
    # while boundary variants still expose word context to adjacent bare words.
    frozen_sources = [*precomp_to_base_info, *A, *U]
    frozen = {g: f"grk.keep.{i}" for i, g in enumerate(frozen_sources)}
    frozen_start = {g: f"grk.keeps.{i}" for i, g in enumerate(frozen_sources)}
    frozen_end = {g: f"grk.keepe.{i}" for i, g in enumerate(frozen_sources)}
    frozen_one = {g: f"grk.keep1.{i}" for i, g in enumerate(frozen_sources)}
    for mapping in (frozen, frozen_start, frozen_end, frozen_one):
        new_base_glyphs.extend(mapping.values())
    for g in new_base_glyphs:
        order.append(g)
        add_empty_glyph(font, g, gdef_class=1)
    for mg in marker_glyphs + [BLANK_MARK] + list(extra_space.values()) + list(typed.values()):
        order.append(mg)
        add_empty_glyph(font, mg, gdef_class=3)

    font.setGlyphOrder(order)
    font["glyf"].glyphOrder = order
    gmap = font.getReverseGlyphMap()

    to_done = {elided_sigma: done_elided_sigma}
    for i in range(N):
        to_done[A[i]] = DM[i]
        to_done[E[i]] = DE[i]
        to_done[L[1][i]] = DSE[i]
        for k in range(2, 10):
            to_done[L[k][i]] = DL[k][i]
    for j in range(NU):
        to_done[UL[1][j]] = UDSE[j]
        for k in range(2, 10):
            to_done[UL[k][j]] = UDL[k][j]

    # Atomic helper sub-lookups: base_temp -> [to_done[base_temp], marker_glyph]
    lookups = []
    diac_lk_idx = {}
    for d in diac_classes:
        mg = diac_to_marker[d]
        if not mg:
            lk = make_single_lookup(dict(to_done), flags=0)
        else:
            lk = make_mult_lookup({g: [dg, mg] for g, dg in to_done.items()}, flags=0)
        diac_lk_idx[d] = len(lookups)
        lookups.append(lk)

    a_to_L_idx = {}
    for k in range(1, 10):
        m = {A[i]: L[k][i] for i in range(N)}
        m.update({U[j]: UL[k][j] for j in range(NU)})
        a_to_L_idx[k] = len(lookups)
        lookups.append(make_single_lookup(m, flags=0))
    a_to_E_idx = len(lookups)
    lookups.append(make_single_lookup({A[i]: E[i] for i in range(N)}, flags=0))
    protect_done_idx = diac_lk_idx[""]

    sp_to_encl_idx = len(lookups)
    lookups.append(make_single_lookup(enclitic_space))

    ccmp_main_indices = []
    total_rules = 0

    # Seed with precomposed vowels and rho. Propagate in both directions
    # without a length cutoff. Spaces, punctuation and other scripts stop it.
    keep_indices = []
    def add_keep(lookup):
        keep_indices.append(len(lookups))
        lookups.append(lookup)

    add_keep(make_single_lookup({g: frozen[g] for g in precomp_to_base_info}))
    neighbors = {g: frozen[g] for g in A + U}
    freeze_idx = len(lookups)
    lookups.append(make_single_lookup(neighbors))
    add_keep(wrap_extension_lookup([make_chain_fmt2_subtable(
        gmap, {g: 1 for g in neighbors}, {g: 1 for g in frozen.values()}, {},
        {1: [([1], [], [], [(0, freeze_idx)])]}, list(neighbors),
    )], flags=IGNORE_MARKS))
    add_keep(make_reverse_lookup([(neighbors, [], [list(frozen.values())])], gmap, flags=IGNORE_MARKS))

    # Collapse runs of spaces for the IgnoreMarks passes alone. Each extra space
    # becomes a temporary mark until cleanup, without dropping a glyph or cluster.
    extra_idx = len(lookups)
    lookups.append(make_single_lookup(extra_space))
    ccmp_main_indices.append(len(lookups))
    lookups.append(wrap_extension_lookup([make_chain_fmt2_subtable(
        gmap, {g: 1 for g in space_glyphs}, {g: 1 for g in space_glyphs + list(extra_space.values())}, {},
        {1: [([1], [], [], [(0, extra_idx)])]}, space_glyphs,
    )]))

    # An unaccented enclitic following a protected word is itself a
    # plausible editorial reading. Match whole words, longest first, with a
    # no-op for a longer non-enclitic sharing a prefix (τι vs τιμη).
    encl_inputs = {g: i for i, g in enumerate(A, 1)}
    encl_bt = {**{g: 1 for g in space_glyphs}, **{g: 2 for g in frozen.values()}}
    encl_la = {g: 1 for g in neighbors}
    keep_rules = defaultdict(list)
    for word in sorted(ENCLITICS, key=lambda w: (-len(w), w)):
        head, *rest = [encl_inputs[cmap[ord(c)]] for c in word]
        keep_rules[head].append(([1, 2], rest, [1], []))
        keep_rules[head].append(([1, 2], rest, [], [(i, freeze_idx) for i in range(len(word))]))
    add_keep(wrap_extension_lookup([make_chain_fmt2_subtable(
        gmap, encl_inputs, encl_bt, encl_la, keep_rules, [g for g, i in encl_inputs.items() if i in keep_rules],
    )], flags=IGNORE_MARKS))

    # An additional acute on the host is evidence for an enclitic reading
    # of του. Do not add του to ENCLITICS: it is often the article τοῦ.
    # Work backwards to another pitch within this same protected word.
    letters = {g: 1 for g in [*neighbors, *frozen.values()]}
    host = {g: 1 for g in space_glyphs}
    for glyph, protected in frozen.items():
        marks = precomp_to_base_info.get(glyph, ("", ""))[1]
        host[protected] = 3 if "\u0301" in marks else 4 if "\u0342" in marks else 2
    tau, omicron, upsilon = [encl_inputs[cmap[ord(c)]] for c in "του"]
    tail = [omicron, upsilon]
    rules = [([], tail, [1], [])]
    for distance in range(1, 8):
        for pitch in (3, 4):
            rules.append(([1, 3] + [2] * distance + [pitch], tail, [],
                          [(i, freeze_idx) for i in range(3)]))
    add_keep(wrap_extension_lookup([make_chain_fmt2_subtable(
        gmap, encl_inputs, host, letters, {tau: rules}, [cmap[ord("τ")]],
    )], flags=IGNORE_MARKS))

    # In diagrams and syllogisms an isolated capital after a marked
    # article often names a point or term. Never freeze a title-case word.
    labels = ["τὸ", "τὰ", "τῷ", "τοῦ", "τὴν", "τῆς", "τῇ", "τῶν", "τὸν"]
    forms = sorted({word for label in labels for word in (label, label.capitalize())})
    back = {**letters, **{g: 2 for g in space_glyphs}}
    for index, c in enumerate(sorted(set("".join(forms))), 3):
        back[frozen[cmap[ord(c)]]] = index
    # Once Ζ is protected, ordinary all-caps detection can no longer see
    # it in τῶν Ζ Η. Carry protection across a run of isolated labels.
    capital = max(back.values()) + 1
    back.update({frozen[g]: capital for g in U if back[frozen[g]] == 1})
    label_rules = [([1], [], [], []), ([], [], [1], [])]
    for initial in sorted({back[frozen[g]] for g in U}):
        for preceding in sorted(set(back.values()) - {2}):
            label_rules.append(([2, initial, preceding], [], [], []))
        label_rules.append(([2, initial], [], [], [(0, freeze_idx)]))
    for word in forms:
        seq = [2] + [back[frozen[cmap[ord(c)]]] for c in reversed(word)]
        # A suffix of αὐτοῦ or αὐτὸν is not a separate article.
        for preceding in sorted(set(back.values()) - {2}):
            label_rules.append((seq + [preceding], [], [], []))
        label_rules.append((seq, [], [], [(0, freeze_idx)]))
    add_keep(wrap_extension_lookup([make_chain_fmt2_subtable(
        gmap, {g: 1 for g in U}, back, letters, {1: label_rules}, U,
    )], flags=IGNORE_MARKS))

    # Distinguish word-initial, word-final and single-letter protected glyphs so
    # adjacent bare words keep full bigram context, enclitic checks and grave flip.
    to_frozen_start_idx = len(lookups)
    lookups.append(make_single_lookup({frozen[g]: frozen_start[g] for g in frozen_sources}))
    to_frozen_end_idx = len(lookups)
    lookups.append(make_single_lookup({frozen[g]: frozen_end[g] for g in frozen_sources}))
    to_frozen_one_idx = len(lookups)
    lookups.append(make_single_lookup({frozen[g]: frozen_one[g] for g in frozen_sources}))
    fb_bt = {g: 1 for g in [*frozen.values(), *frozen_start.values()]}
    fb_la = {g: 1 for g in frozen.values()}
    add_keep(wrap_extension_lookup([make_chain_fmt2_subtable(
        gmap,
        {g: 1 for g in frozen.values()},
        fb_bt,
        fb_la,
        {1: [
            ([1], [], [1], []),
            ([1], [], [], [(0, to_frozen_end_idx)]),
            ([], [], [1], [(0, to_frozen_start_idx)]),
            ([], [], [], [(0, to_frozen_one_idx)]),
        ]},
        list(frozen.values()),
    )], flags=IGNORE_MARKS))

    # A precomposed ἀ or ῃ in an otherwise bare word used to block the
    # lexicon entirely. Put the manual mark aside while matching that word.
    # Keep the temporary mark before the vowel so it does not interrupt the
    # checks after an inferred accent (the last three syllables, enclitics).
    split = {g: [typed[d], cmap[ord(b)]] for g, (b, d, _) in precomp_to_base_info.items() if d in typed}
    split_idx = len(lookups)
    lookups.append(make_mult_lookup(split))
    context = {g: 1 for g in A + U}
    context.update({g: 1 if without_accent(d) == d else 2 for g, (_, d, _) in precomp_to_base_info.items()})
    skip = [[1] * n + [2] for n in range(20)] + [[1] * 20]
    split_rules = [(side, [], [], []) for side in skip] + [([], [], side, []) for side in skip]
    # Leave articles and εἰ alone. In a two-letter word allow a breathing
    # at the start (ἠν), a breathed upsilon (οὑ) or a final subscript (τῳ).
    first = ([], [], [1], [(0, split_idx)])
    last = ([1], [], [], [(0, split_idx)])
    middle = ([1, 1], [], [], [(0, split_idx)])
    split_input = {}
    breathed_singletons = {cmap[ord(c)] for c in "ἠἨὠὨἁἉ"}
    for g in split:
        b, d, _ = precomp_to_base_info[g]
        # A combined breathing and subscript also occurs alone (ᾧ).
        if len(d) > 1:
            split_input[g] = 3
        elif b.lower() == "υ" or d in ("\u0345", "\u0308"):
            split_input[g] = 2
        # A one-letter ἠ or ὠ needs pitch, unlike the articles ἡ and ὁ.
        # Keep the second letter of a diphthong outside this exception.
        elif g in breathed_singletons:
            split_input[g] = 4
        else:
            split_input[g] = 1
    split_guards = {
        1: split_rules + [first, middle],
        2: split_rules + [last, first],
        3: split_rules + [([], [], [], [(0, split_idx)])],
        4: split_rules + [first, middle, ([1], [], [], []), ([], [], [], [(0, split_idx)])],
    }
    ccmp_main_indices.append(len(lookups))
    lookups.append(wrap_extension_lookup([make_chain_fmt2_subtable(
        gmap, split_input, context, context, split_guards, list(split),
    )], flags=IGNORE_MARKS))

    # ------------------------------------------------------------------
    # PASS 0A & 0B: Word-start length tagging (lowercase + Title Case; skips ALL-CAPS!)
    # ------------------------------------------------------------------
    precomp_low = [g for g, (_, _, is_up) in precomp_to_base_info.items() if not is_up]
    precomp_up = [g for g, (_, _, is_up) in precomp_to_base_info.items() if is_up]

    # Backtrack: 1 = lowercase Greek, 2 = space, 3 = uppercase Greek
    p0a_bt = {g: 1 for g in A + precomp_low + [x for k in range(1, 10) for x in L[k]]}
    p0a_bt.update({g: 3 for g in U + precomp_up + [x for k in range(1, 10) for x in UL[k]]})
    p0a_bt.update({s: 2 for s in space_glyphs})
    # Input: 1 = lowercase, 2 = uppercase, 3 = uppercase that is no word by itself in most texts (Α, Ε, Ι, Ρ, Υ)
    p0a_inp = {g: 1 for g in A}
    for ch, g in zip(GREEK_UP, U):
        p0a_inp[g] = 3 if ch in "ΑΕΙΡΥ" else 2

    # Lookahead: 1 = lowercase Greek (plain or precomposed), 2 = space, 3 = uppercase Greek
    p0a_la = {g: 1 for g in A + precomp_low}
    for s in space_glyphs:
        p0a_la[s] = 2
    for g in U + precomp_up:
        p0a_la[g] = 3

    not_word_start = [([1], [], [], []), ([3], [], [], [])]
    tag_by_length = [([], [], [1] * (k - 1), [(0, a_to_L_idx[k])]) for k in range(9, 1, -1)]
    alone = ([], [], [], [(0, a_to_L_idx[1])])
    # Uppercase word-start (Title Case only!): in ALL-CAPS nothing is added, nor to a single capital among them,
    # as in Ο ΛΟΓΟΣ.
    all_caps = [([], [], [3], [])]
    alone_in_caps = [([], [], [2, 3, 3], []), ([2, 3, 3], [], [], [])]
    p0a_rules = {
        1: not_word_start + tag_by_length + [alone],
        # standalone capital (e.g. "Ὁ λόγος", "Ὦ Τιμόθεε", "τὸ Ὦ.") -> UL1!
        2: not_word_start + all_caps + tag_by_length + alone_in_caps + [alone],
        # ... but Α, Ε, ... only where a sentence goes on ("Ἃ ὀφθαλμὸς"), not as a label ("τὸ Α, ΑΒ, Α.")
        3: not_word_start + all_caps + tag_by_length + alone_in_caps
        + [([2, 1], [], [], []), ([], [], [2, 1], [(0, a_to_L_idx[1])])],
    }
    st_p0a = make_chain_fmt2_subtable(gmap, p0a_inp, p0a_bt, p0a_la, p0a_rules, A + U)
    ccmp_main_indices.append(len(lookups))
    lookups.append(wrap_extension_lookup([st_p0a], flags=IGNORE_MARKS))

    # Pass 0B: tag word-end lowercase letters
    p0b_inp = {g: 1 for g in A}
    p0b_la = {g: 1 for g in A + precomp_low}
    p0b_rules = {1: [([], [], [1], []), ([], [], [], [(0, a_to_E_idx)])]}
    st_p0b = make_chain_fmt2_subtable(gmap, p0b_inp, {}, p0b_la, p0b_rules, A)
    ccmp_main_indices.append(len(lookups))
    lookups.append(wrap_extension_lookup([st_p0b], flags=IGNORE_MARKS))

    # ------------------------------------------------------------------
    # PASS 0C: Numerals and words that already bear an accent [IgnoreMarks]
    # ------------------------------------------------------------------
    def add_main(lookup):
        ccmp_main_indices.append(len(lookups))
        lookups.append(lookup)

    letters_now = (
        A + U + E + precomp_low + precomp_up
        + [x for k in range(1, 10) for x in L[k]] + [x for k in range(1, 10) for x in UL[k]]
        + list(to_done.values())
    )
    keraia = [cmap[cp] for cp in (0x0374, 0x02B9) if cp in cmap]
    open_glyphs = list(to_done.keys())
    keraia_la = {g: 2 for g in letters_now}
    keraia_la.update({g: 1 for g in keraia})
    keraia_rules = {1: [([], [], [2] * k + [1], [(0, protect_done_idx)]) for k in range(5)]}
    add_main(wrap_extension_lookup(
        [make_chain_fmt2_subtable(gmap, {g: 1 for g in open_glyphs}, {}, keraia_la, keraia_rules, open_glyphs)],
        flags=IGNORE_MARKS,
    ))

    accented = [g for g, (_, d, _) in precomp_to_base_info.items() if without_accent(d) != d]
    unaccented = [g for g, (_, d, _) in precomp_to_base_info.items() if without_accent(d) == d]
    breathed = [g for g, (_, d, _) in precomp_to_base_info.items() if "\u0313" in d or "\u0314" in d]
    settled = accented + LM + LE
    to_locked = {**dict(zip(A, LM)), **dict(zip(E, LE))}
    # Forwards: all that follows the accent
    lock_idx = len(lookups)
    lookups.append(make_single_lookup(to_locked, flags=0))
    settled_bt = {**{g: 1 for g in settled}, **{g: 2 for g in unaccented}}
    add_main(wrap_extension_lookup(
        [make_chain_fmt2_subtable(
            gmap, {g: 1 for g in to_locked}, settled_bt, {},
            {1: [([1], [], [], [(0, lock_idx)]), ([2, 1], [], [], [(0, lock_idx)])]}, list(to_locked),
        )],
        flags=IGNORE_MARKS,
    ))
    # Backwards: all that stands before it, except where a breathing is missing: a first vowel or rho, and the
    # second letter of a diphthong. A first vowel before a letter with a breathing needs none.
    first_vowels = [
        x for k in range(2, 10) for x in
        [L[k][i] for i, ch in enumerate(GREEK_LOW) if ch in GREEK_VOWELS or ch == "ρ"]
        + [UL[k][j] for j, ch in enumerate(GREEK_UP) if ch.lower() in GREEK_VOWELS or ch == "Ρ"]
    ]
    seconds = {A[LOW_TO_IDX[ch]]: A[LOW_TO_IDX[ch]] for ch in "ιυ"}
    before = dict(zip(A, LM))
    add_main(make_reverse_lookup(
        [
            ({g: to_done[g] for g in first_vowels}, [], [breathed]),
            (seconds, [first_vowels], [settled]),
            (before, [], [settled]),
            (before, [], [unaccented, settled]),
        ],
        gmap,
        flags=IGNORE_MARKS,
    ))

    # ------------------------------------------------------------------
    # PASS 1: Protect letters already followed by a user-typed Greek combining mark
    # ------------------------------------------------------------------
    user_comb_glyphs = [cmap[cp] for cp in (0x0300, 0x0301, 0x0308, 0x0313, 0x0314, 0x0342, 0x0345) if cp in cmap]
    p1_glyphs = list(to_done.keys())
    p1_inp = {g: 1 for g in p1_glyphs}
    p1_la = {m: 1 for m in user_comb_glyphs}
    p1_rules = {1: [([], [], [1], [(0, protect_done_idx)])]}
    st_p1 = make_chain_fmt2_subtable(gmap, p1_inp, {}, p1_la, p1_rules, p1_glyphs)
    ccmp_main_indices.append(len(lookups))
    lookups.append(wrap_extension_lookup([st_p1], flags=0))

    # ------------------------------------------------------------------
    # Shared Case-Insensitive Class Maps (Lowercase + Uppercase share class IDs!)
    # ------------------------------------------------------------------
    word_inp_cls = {}
    for i in range(N):
        word_inp_cls[A[i]] = 1 + i
        word_inp_cls[DM[i]] = 1 + i
        word_inp_cls[E[i]] = 1 + N + i
        word_inp_cls[DE[i]] = 1 + N + i
        word_inp_cls[L[1][i]] = 1 + 2 * N + i
        for k in range(2, 10):
            word_inp_cls[L[k][i]] = 1 + (1 + k) * N + i
            word_inp_cls[DL[k][i]] = 1 + (1 + k) * N + i
    for j, uch in enumerate(GREEK_UP):
        li = UP_TO_LOW_IDX[uch]
        word_inp_cls[UL[1][j]] = 1 + 2 * N + li
        for k in range(2, 10):
            word_inp_cls[UL[k][j]] = 1 + (1 + k) * N + li
            word_inp_cls[UDL[k][j]] = 1 + (1 + k) * N + li

    # In εὕδουσ’ or τάσσ’ the last vowel has been elided, so the σ is
    # medial even though it ends the printed word.
    sigma_end = E[LOW_TO_IDX["σ"]]
    sigma_idx = len(lookups)
    lookups.append(make_single_lookup({sigma_end: elided_sigma}))
    add_main(wrap_extension_lookup([make_chain_fmt2_subtable(
        gmap, {sigma_end: 1}, {}, {g: 1 for g in apostrophes},
        {1: [([], [], [1], [(0, sigma_idx)])]}, [sigma_end],
    )], flags=IGNORE_MARKS))

    # Some transcriptions use σ throughout. Give a word-final σ the
    # statistical classes of ς, keeping the original glyph at cleanup.
    def final_sigma(classes):
        for forms, elided in ((E, elided_sigma), (DE, done_elided_sigma)):
            sigma, final = forms[LOW_TO_IDX["σ"]], forms[LOW_TO_IDX["ς"]]
            if final in classes:
                classes[elided] = classes[sigma]
                classes[sigma] = classes[final]

    final_sigma(word_inp_cls)

    def word_input_classes(w: str):
        n = len(w)
        lk = min(n, 9)
        cls0 = 1 + (1 + lk) * N + LOW_TO_IDX[w[0]]
        if n == 1:
            return cls0, []
        tail = [1 + LOW_TO_IDX[ch] for ch in w[1:-1]] + [1 + N + LOW_TO_IDX[w[-1]]]
        return cls0, tail

    # With a typed breathing these short forms can already be complete.
    # Preserve the explicit ἐν / εἰς and enclitic ἐστιν even when the bare
    # word would take an accent. Done letters still inform neighbouring words.
    typed_guard = defaultdict(list)
    guard_input = dict(word_inp_cls)
    guard_input.update({g: i for i, g in enumerate(typed.values(), max(guard_input.values()) + 1)})
    guard_space = max(guard_input.values()) + 1
    guard_bt = {**guard_input, **{g: guard_space for g in space_glyphs}}
    guard_bt.update({g: guard_space + 1 for g in extra_space.values()})
    guard_ei_iota = guard_space + 2
    guard_bt[cmap[ord("ἰ")]] = guard_ei_iota
    guard_punct = guard_space + 3
    for ch in ",.;:!?··;(—–":
        if ord(ch) in cmap:
            guard_bt[cmap[ord(ch)]] = guard_punct
    guard_apos = guard_space + 4
    for g in apostrophes:
        guard_bt[g] = guard_apos
    guard_cap_E4 = max(guard_input.values()) + 1
    guard_cap_E5 = guard_cap_E4 + 1
    guard_cap_A2 = guard_cap_E5 + 1
    guard_cap_P2 = guard_cap_A2 + 1
    guard_input[UL[4][GREEK_UP.index("Ε")]] = guard_cap_E4
    guard_input[UL[5][GREEK_UP.index("Ε")]] = guard_cap_E5
    guard_input[UL[2][GREEK_UP.index("Α")]] = guard_cap_A2
    guard_input[UL[2][GREEK_UP.index("Π")]] = guard_cap_P2
    guard_la = {cmap[ord(c)]: 1 for c in ",.;:!?··;" if ord(c) in cmap}
    guard_la.update({g: 2 for g in space_glyphs})
    guard_la.update({g: 3 for g in extra_space.values()})
    guard_la.update({g: 4 for g in apostrophes})
    guard_la[L[1][LOW_TO_IDX["δ"]]] = 5
    guard_la[L[3][LOW_TO_IDX["μ"]]] = 6
    guard_la[A[LOW_TO_IDX["η"]]] = 7
    for ch in ("ή", "ὴ"):
        if ord(ch) in cmap:
            guard_la[cmap[ord(ch)]] = 7
    guard_la[A[LOW_TO_IDX["ε"]]] = 8
    for ch in ("έ", "ὲ"):
        if ord(ch) in cmap:
            guard_la[cmap[ord(ch)]] = 8
    guard_la[E[LOW_TO_IDX["ν"]]] = 9
    guard_la[typed["\u0314"]] = 10
    guard_la[L[2][LOW_TO_IDX["ρ"]]] = 11
    guard_la[E[LOW_TO_IDX["α"]]] = 12
    guard_la[L[4][LOW_TO_IDX["μ"]]] = 13
    guard_la[A[LOW_TO_IDX["α"]]] = 14
    if ord("ά") in cmap:
        guard_la[cmap[ord("ά")]] = 14
    guard_la[A[LOW_TO_IDX["λ"]]] = 15
    guard_la[L[2][LOW_TO_IDX["δ"]]] = 16
    guard_la[E[LOW_TO_IDX["ε"]]] = 17
    for ch in ("έ", "ὲ"):
        if ord(ch) in cmap:
            guard_la[cmap[ord(ch)]] = 17
    guard_la[E[LOW_TO_IDX["η"]]] = 18
    for ch in ("ή", "ὴ"):
        if ord(ch) in cmap:
            guard_la[cmap[ord(ch)]] = 18
    # A supplied breathing can disambiguate e.g. ἑν (one) from ἐν (in).
    # Write only the missing pitch. The grave and enclitic passes still apply.
    for form in ("ὦ", "ἤ", "ἅ", "ἕν", "ᾖ", "ᾗ", "ᾧ", "ᾇ", "ἦν", "ἥν", "ὧν", "ὤν", "αὖ", "εὖ", "οὗ",
                 "εἷς", "οὕς", "ἑνί", "ἠδέ", "οἵδε", "αἵδε", "ὅδε", "αὗται", "αὐτῇ", "αὑτῇ",
                 "ἕξ", "ἥδε", "οὖς", "πρῴ", "ἑήν", "πάϊς", "εἰδῇ", "ἥπερ", "ἤπερ", "ἐρεῖς",
                 "αὕτη", "αὐτή", "ταὐτά", "αὐταί", "ἑκάστη", "ὁρᾷ", "ἐᾷ", "μιᾷ",
                 "παιδιᾷ", "οὐδεμιᾷ", "μηδεμιᾷ",
                 "κᾆτ", "κᾆτα", "ἐρωτᾷ", "ἐρωτᾷς", "ἀπαντᾷ", "ἕκτος", "ἐπαίνῳ",
                 "αἴρει", "αἴρειν", "αἱρεῖ", "αἱρεῖν", "αἱροῦσι", "αἱροῦσιν",
                 "ἡδεῖς", "εὑρεθῇ", "ἀπόρῳ", "ἀδίκῳ", "ὅρῳ", "ὄκνῳ", "ἐᾷς", "ἐᾷν",
                 "ἀφέλῃς", "ἀφέλῃ", "ἀξίῳ", "ἑῇ", "ἱστῷ", "ἱκανῷ", "ἐΰ", "ἐύ", "υἱέϊ",
                 "ἐν", "ἐκ", "ἐξ", "εἰς", "οὐ", "οὐκ", "οὐχ", "ὡς", "εἰμι", "ἐστι", "ἐστιν",
                 "ἐσμεν", "ἐστε", "ἐστον", "εἰσι", "εἰσιν"):
        word, marks, _ = parse_greek_word(form)
        c0, tail = word_input_classes(word)
        seq = []
        actions = []
        for cls_i, d in zip([c0] + tail, marks):
            base_m = without_accent(d)
            if base_m:
                seq.append(guard_input[typed[base_m]])
            actions.append((len(seq), diac_lk_idx["".join(m for m in d if m in PITCH_ACCENTS)]))
            seq.append(cls_i)
        if form == "ἤ":
            # Train-verified ἦ formulas: ἦ δ’ (99.75%), ἦ μήν (99.53%), ἦ μέν (100%), ἦ ῥα (97.99%), ἦ μάλα (95.31%).
            e_circ = [(1, diac_lk_idx["\u0342"])]
            for extra in range(3):
                sp = [2] + [3] * extra
                typed_guard[seq[0]].append(([], seq[1:], sp + [5, 4], e_circ))
                typed_guard[seq[0]].append(([], seq[1:], sp + [6, 7, 9], e_circ))
                typed_guard[seq[0]].append(([], seq[1:], sp + [6, 8, 9], e_circ))
                typed_guard[seq[0]].append(([], seq[1:], sp + [11, 12], e_circ))
                typed_guard[seq[0]].append(([], seq[1:], sp + [10, 11, 12], e_circ))
                typed_guard[seq[0]].append(([], seq[1:], sp + [13, 14, 15, 12], e_circ))
        if form == "οὐ":
            # Smyth §180a: οὐ before punctuation is accented οὔ.
            ou_accent = [(0, diac_lk_idx[""]), (2, diac_lk_idx["\u0301"])]
            typed_guard[seq[0]].append(([], seq[1:], [1], ou_accent))
        if form in ("εἰσι", "εἰσιν"):
            # Smyth §187a: εἰσί(ν) is accented at clause start (punct 100%, cap 100%), after ὡς (96.2%) & ὅτι (100%).
            eisi_oxy = [*actions[:3], (actions[3][0], diac_lk_idx["\u0301"]), *actions[4:]]
            w0, w_tail = word_input_classes("ως")
            ot0, ot_tail = word_input_classes("οτι")
            for extra in range(3):
                pad = [guard_space + 1] * extra + [guard_space]
                typed_guard[seq[0]].append((pad + [guard_punct], seq[1:], [], eisi_oxy))
                for breathing in ([], [guard_input[typed["\u0314"]]]):
                    typed_guard[seq[0]].append((pad + [w_tail[0], w0, *breathing], seq[1:], [], eisi_oxy))
                    typed_guard[seq[0]].append((pad + [ot_tail[1], ot_tail[0], ot0, *breathing], seq[1:], [], eisi_oxy))
            typed_guard[seq[0]].append(([guard_punct], seq[1:], [], eisi_oxy))
            cap_e = guard_cap_E4 if form == "εἰσι" else guard_cap_E5
            typed_guard[cap_e].append(([], seq[1:], [], eisi_oxy))
        if form in ("ἐστι", "ἐστιν"):
            # Smyth §187b: ἔστι(ν) is orthotone after οὐκ, εἰ, καί, ὡς (even with explicit breathing).
            o, uk = word_input_classes("ουκ")
            k, ai = word_input_classes("και")
            w0, w_tail = word_input_classes("ως")
            e0, _ = word_input_classes("ει")
            initial = [(1, diac_lk_idx["\u0301"]), *actions[1:]]
            for extra in range(3):
                pad = [guard_space + 1] * extra + [guard_space]
                for breathing in ([], [guard_input[typed["\u0313"]]]):
                    typed_guard[seq[0]].append((pad + [uk[1], uk[0], *breathing, o], seq[1:], [], initial))
                typed_guard[seq[0]].append((pad + [ai[1], ai[0], k], seq[1:], [], initial))
                for breathing in ([], [guard_input[typed["\u0314"]]]):
                    typed_guard[seq[0]].append((pad + [w_tail[0], w0, *breathing], seq[1:], [], initial))
                typed_guard[seq[0]].append((pad + [guard_ei_iota, e0], seq[1:], [], initial))
                # Clause-starting punctuation + 0..2 spaces
                typed_guard[seq[0]].append((pad + [guard_punct], seq[1:], [], initial))
            # Punctuation immediately before (e.g. (ἔστιν or —ἔστιν without space)
            typed_guard[seq[0]].append(([guard_punct], seq[1:], [], initial))
            # Elided ἀλλ’, οὐδ’, οὔτ’ (with or without space after apostrophe)
            for el_w, el_b_pos in (("αλλ", 0), ("ουδ", 1), ("ουτ", 1)):
                ec0, etail = word_input_classes(el_w)
                eb_cls = guard_input[typed["\u0313"]]
                for breathing in ([], [eb_cls]):
                    # reading order of elided word: [ec0, *etail] with optional typed breathing before vowel at el_b_pos
                    el_fwd = [ec0] + etail
                    if breathing:
                        el_fwd.insert(el_b_pos, breathing[0])
                    el_rev = el_fwd[::-1]
                    typed_guard[seq[0]].append(([guard_apos] + el_rev, seq[1:], [], initial))
                    typed_guard[seq[0]].append(([guard_space, guard_apos] + el_rev, seq[1:], [], initial))
            # Capitalized Ἔστι(ν) is 98.8% orthotone on train
            cap_e = guard_cap_E4 if form == "ἐστι" else guard_cap_E5
            typed_guard[seq[0]].append(([], [cap_e, *seq[2:]], [], initial))
        typed_guard[seq[0]].append(([], seq[1:], [], actions))

    # Contextual-only typed_guard entries (no unconditional fallback so mid-sentence enclitic/homograph stays untouched):
    # 1) Capitalized Ἆρ’ (100% capitalized, 97.7% <BOS> on train).
    _, ar_tail = word_input_classes("αρ")
    typed_guard[guard_input[typed["\u0313"]]].append(
        ([], [guard_cap_A2, ar_tail[0]], [4], [(1, diac_lk_idx["\u0342"]), (2, diac_lk_idx[""])])
    )
    # 2) Interrogative Πῇ / πῇ: capitalized (100%), after clause punct (96.1%), before δὲ (95.6%) or δὴ (100%).
    pe_c0, pe_tail = word_input_classes("πη")
    pe_seq_tail = [guard_input[typed["\u0345"]], pe_tail[0]]
    pe_act = [(0, diac_lk_idx[""]), (2, diac_lk_idx["\u0342"])]
    typed_guard[guard_cap_P2].append(([], pe_seq_tail, [], pe_act))
    for extra in range(3):
        pad = [guard_space + 1] * extra + [guard_space]
        sp = [2] + [3] * extra
        typed_guard[pe_c0].append((pad + [guard_punct], pe_seq_tail, [], pe_act))
        typed_guard[pe_c0].append(([], pe_seq_tail, sp + [16, 17], pe_act))
        typed_guard[pe_c0].append(([], pe_seq_tail, sp + [16, 18], pe_act))
    typed_guard[pe_c0].append(([guard_punct], pe_seq_tail, [], pe_act))

    add_main(wrap_extension_lookup([make_chain_fmt2_subtable(
        gmap, guard_input, guard_bt, guard_la, typed_guard, [g for g, c in guard_input.items() if c in typed_guard],
    )]))

    prev_bt_cls = {g: 1 for g in space_glyphs}
    for i in range(N):
        for k in range(1, 10):
            prev_bt_cls[L[k][i]] = 2 + i
        for k in range(2, 10):
            prev_bt_cls[DL[k][i]] = 2 + i
        prev_bt_cls[DSE[i]] = 2 + i
        for g in (A[i], E[i], DM[i], DE[i], LM[i], LE[i]):
            prev_bt_cls[g] = 2 + N + i
    for j, uch in enumerate(GREEK_UP):
        li = UP_TO_LOW_IDX[uch]
        for k in range(1, 10):
            prev_bt_cls[UL[k][j]] = 2 + li
        for k in range(2, 10):
            prev_bt_cls[UDL[k][j]] = 2 + li
        prev_bt_cls[UDSE[j]] = 2 + li
        prev_bt_cls[U[j]] = 2 + li
    for pg, (b, _, is_up) in precomp_to_base_info.items():
        li = UP_TO_LOW_IDX[b] if is_up else LOW_TO_IDX[b]
        prev_bt_cls[pg] = (2 + li) if is_up else (2 + N + li)

    final_sigma(prev_bt_cls)

    def prev_word_bt_classes(pw: str):
        res = [1]
        if len(pw) == 1:
            res.append(2 + LOW_TO_IDX[pw[0]])
        else:
            for idx in range(len(pw) - 1, 0, -1):
                res.append(2 + N + LOW_TO_IDX[pw[idx]])
            res.append(2 + LOW_TO_IDX[pw[0]])
        return res

    def prev_words_bt_classes(words_tuple):
        res = []
        for pw in reversed(words_tuple):
            res.extend(prev_word_bt_classes(pw))
        return res

    next_la_cls = {g: 1 for g in space_glyphs}
    for i in range(N):
        for g in (E[i], L[1][i], DE[i], DSE[i], LE[i]):
            next_la_cls[g] = 2 + i
        for k in range(2, 10):
            next_la_cls[L[k][i]] = 2 + N + i
            next_la_cls[DL[k][i]] = 2 + N + i
        for g in (A[i], DM[i], LM[i]):
            next_la_cls[g] = 2 + N + i
    for j, uch in enumerate(GREEK_UP):
        li = UP_TO_LOW_IDX[uch]
        next_la_cls[UL[1][j]] = 2 + li
        next_la_cls[UDSE[j]] = 2 + li
        for k in range(2, 10):
            next_la_cls[UL[k][j]] = 2 + N + li
            next_la_cls[UDL[k][j]] = 2 + N + li
        next_la_cls[U[j]] = 2 + N + li
    for pg, (b, _, is_up) in precomp_to_base_info.items():
        li = UP_TO_LOW_IDX[b] if is_up else LOW_TO_IDX[b]
        next_la_cls[pg] = 2 + N + li

    final_sigma(next_la_cls)

    # Separate lookahead table exposing ss08-protected words only where safe
    # (single-letter η/Η disambiguation and Pass 5B-0 enclitic space protection),
    # without altering backtrack or general bigram behavior on intact editions.
    frozen_next_la_cls = dict(next_la_cls)
    for i in range(N):
        end_li = LOW_TO_IDX["ς"] if i == LOW_TO_IDX["σ"] else i
        frozen_next_la_cls[frozen_end[A[i]]] = 2 + end_li
        frozen_next_la_cls[frozen_one[A[i]]] = 2 + i
        frozen_next_la_cls[frozen[A[i]]] = 2 + N + i
        frozen_next_la_cls[frozen_start[A[i]]] = 2 + N + i
    for j, uch in enumerate(GREEK_UP):
        li = UP_TO_LOW_IDX[uch]
        frozen_next_la_cls[frozen_end[U[j]]] = 2 + li
        frozen_next_la_cls[frozen_one[U[j]]] = 2 + li
        frozen_next_la_cls[frozen[U[j]]] = 2 + N + li
        frozen_next_la_cls[frozen_start[U[j]]] = 2 + N + li
    for pg, (b, _, is_up) in precomp_to_base_info.items():
        li = UP_TO_LOW_IDX[b] if is_up else LOW_TO_IDX[b]
        frozen_next_la_cls[frozen_end[pg]] = 2 + li
        frozen_next_la_cls[frozen_one[pg]] = 2 + li
        frozen_next_la_cls[frozen[pg]] = 2 + N + li
        frozen_next_la_cls[frozen_start[pg]] = 2 + N + li

    def next_word_la_classes(nw: str):
        res = [1]
        if len(nw) == 1:
            res.append(2 + LOW_TO_IDX[nw[0]])
        else:
            for idx in range(0, len(nw) - 1):
                res.append(2 + N + LOW_TO_IDX[nw[idx]])
            res.append(2 + LOW_TO_IDX[nw[-1]])
        return res

    def next_words_la_classes(words_tuple):
        res = []
        for nw in words_tuple:
            res.extend(next_word_la_classes(nw))
        return res

    # ------------------------------------------------------------------
    # PASS 2G-1 / 2G-2 / 2G-3: Exact SBLGNT Engine [IgnoreMarks]
    # ------------------------------------------------------------------
    sblgnt = model.get("sblgnt")
    if sblgnt:
        def emit_sbl_tier(tier_name: str, items: list):
            nonlocal total_rules
            if not items:
                return
            sorted_items = sorted(items, key=lambda kv: (-(len(kv[0][0]) + len(kv[0][2])), -len(kv[0][1]), kv[0]))
            buckets = defaultdict(list)
            for (bt_words, w, la_words), d in sorted_items:
                c0, tail = word_input_classes(w)
                bt = prev_words_bt_classes(bt_words) if bt_words else []
                la = next_words_la_classes(la_words) if la_words else []
                acts = [(pos, diac_lk_idx[d[pos]]) for pos in range(len(w))]
                buckets[c0].append((bt, tail, la, acts))
            sts = build_chunked_chain_subtables(gmap, word_inp_cls, prev_bt_cls, next_la_cls, buckets)
            ccmp_main_indices.append(len(lookups))
            lookups.append(wrap_extension_lookup(sts, flags=IGNORE_MARKS))
            total_rules += len(items)
            max_bkt = max((len(v) for v in buckets.values()), default=0)
            print(f"  {tier_name:26s}: {len(items):6,} rules -> {len(sts):3d} subtables (max bucket={max_bkt})")

        emit_sbl_tier("Pass 2G-1 (SBLGNT Long)", sblgnt["g_long"])
        emit_sbl_tier("Pass 2G-2 (SBLGNT 3-word)", sblgnt["g_3w"])
        emit_sbl_tier("Pass 2G-3 (SBLGNT 2-word)", sblgnt["g_2w"])

    # Before choosing either adjacent bigram, distinguish a few grammatical
    # contexts where the two sides compete. Typed readings have priority.
    short = defaultdict(list)

    def short_rule(form, *, before=(), after=(), skip=False):
        word, marks, _ = parse_greek_word(form)
        c0, tail = word_input_classes(word)
        acts = [] if skip else [(i, diac_lk_idx[d]) for i, d in enumerate(marks)]
        short[c0].append((before, tail, after, acts))

    # Explicit punctuation, never a line break inferred from a shaping run.
    stop = max(next_la_cls.values()) + 1
    short_la = dict(next_la_cls)
    for c in ",.;:!?··;":
        if ord(c) in cmap:
            short_la[cmap[ord(c)]] = stop
    short_rule("οὔ", after=[stop])
    for g in apostrophes:
        short_la[g] = stop + 1
    for word in ("ου", "ουκ", "ουχ", "ουν", "αν", "εστι", "εστιν"):
        short_rule("ἆρ", after=[stop + 1, *next_word_la_classes(word)])
    short_rule("ᾖ", before=prev_word_bt_classes("εαν"))

    # ἡ δ᾽ as for ἡ δέ. Carry the model's article evidence across postpositive
    # γάρ, e.g. ἡ γὰρ ψυχή. Do not assume every η γαρ starts a noun phrase.
    short_rule("ἡ", after=next_word_la_classes("δ"))
    for w, noun, marks in model["next_bigrams"]:
        if w == "η" and marks == ("\u0314",) and len(noun) >= 3:
            short_rule("ἡ", after=next_words_la_classes(("γαρ", noun)))
    # A contrasting alternative after a copula: ἐστιν ἢ οὐκ, ἦν ἢ μή.
    for copula in ("εστι", "εστιν", "ην", "εσται", "ειναι", "ον"):
        for word in ("ου", "ουκ", "ουχ", "μη", "το", "τα", "ο"):
            short_rule("ἤ", before=prev_word_bt_classes(copula), after=next_word_la_classes(word))

    # ἐν needs a complement. At a stop, or before a second genitive
    # article, prefer the numeral. Leave e.g. τὸ ἐν τῷ ... to the model.
    for word in ("του", "ουκ", "ουχ", "ου", "ουδε", "ηδη"):
        short_rule("ἕν", after=next_word_la_classes(word))
    short_rule("ἕν", after=[1], skip=True)
    short_rule("ἕν")
    add_main(wrap_extension_lookup(
        build_chunked_chain_subtables(gmap, word_inp_cls, prev_bt_cls, short_la, short),
        flags=IGNORE_MARKS,
    ))
    total_rules += sum(map(len, short.values()))

    # ------------------------------------------------------------------
    # PASS 2E: Words after an elided word and its apostrophe
    # ------------------------------------------------------------------
    apostrophe_cls = 2 + 2 * N
    elided_bt_cls = {**prev_bt_cls, **{g: apostrophe_cls for g in apostrophes}}
    p2e_buckets = defaultdict(list)
    for pw, w, d in model["elided_bigrams"]:
        c0, tail = word_input_classes(w)
        space, *letters = prev_word_bt_classes(pw)
        acts = [(pos, diac_lk_idx[d[pos]]) for pos in range(len(w))]
        # Both δι’ οὗ and δι’οὗ occur in edited and transcribed text.
        for gap in ([space], []):
            p2e_buckets[c0].append(([*gap, apostrophe_cls, *letters], tail, [], acts))
    st_p2e = build_chunked_chain_subtables(gmap, word_inp_cls, elided_bt_cls, {}, p2e_buckets)
    ccmp_main_indices.append(len(lookups))
    lookups.append(wrap_extension_lookup(st_p2e, flags=IGNORE_MARKS))
    elision_rules = sum(map(len, p2e_buckets.values()))
    total_rules += elision_rules
    print(f"  {'Pass 2E (After Elision)':26s}: {elision_rules:6,} rules -> {len(st_p2e):3d} subtables")

    # ------------------------------------------------------------------
    # PASS 2A & 2B: Contextual Word Bigrams
    # ------------------------------------------------------------------
    p2a_buckets = defaultdict(list)
    for pw, w, d in model["prev_bigrams"]:
        c0, tail = word_input_classes(w)
        bt = prev_word_bt_classes(pw)
        acts = [(pos, diac_lk_idx[d[pos]]) for pos in range(len(w))]
        p2a_buckets[c0].append((bt, tail, [], acts))
    st_p2a = build_chunked_chain_subtables(gmap, word_inp_cls, prev_bt_cls, {}, p2a_buckets)
    ccmp_main_indices.append(len(lookups))
    lookups.append(wrap_extension_lookup(st_p2a, flags=IGNORE_MARKS))
    total_rules += len(model["prev_bigrams"])
    print(f"  {'Pass 2A (Prev Bigrams)':26s}: {len(model['prev_bigrams']):6,} rules -> {len(st_p2a):3d} subtables")

    p2b_buckets = defaultdict(list)
    p2b_eta_buckets = defaultdict(list)
    for w, nw, d in model["next_bigrams"]:
        c0, tail = word_input_classes(w)
        la = next_word_la_classes(nw)
        acts = [(pos, diac_lk_idx[d[pos]]) for pos in range(len(w))]
        (p2b_eta_buckets if w == "η" else p2b_buckets)[c0].append(([], tail, la, acts))
    st_p2b = build_chunked_chain_subtables(gmap, word_inp_cls, {}, next_la_cls, p2b_buckets)
    ccmp_main_indices.append(len(lookups))
    lookups.append(wrap_extension_lookup(st_p2b, flags=IGNORE_MARKS))
    if p2b_eta_buckets:
        st_p2b_eta = build_chunked_chain_subtables(gmap, word_inp_cls, {}, frozen_next_la_cls, p2b_eta_buckets)
        ccmp_main_indices.append(len(lookups))
        lookups.append(wrap_extension_lookup(st_p2b_eta, flags=IGNORE_MARKS))
    # Modal ἂν ᾖ runs after next-bigrams so learned ἡ + feminine-noun/genitive
    # bigrams (e.g. εἴη ἂν ἡ ψυχή) take priority over subjunctive ᾖ.
    an_eta_buckets = defaultdict(list)
    an_word, an_marks, _ = parse_greek_word("ᾖ")
    an_c0, an_tail = word_input_classes(an_word)
    an_acts = [(i, diac_lk_idx[d]) for i, d in enumerate(an_marks)]
    an_eta_buckets[an_c0].append((prev_word_bt_classes("αν"), an_tail, [], an_acts))
    st_an_eta = build_chunked_chain_subtables(gmap, word_inp_cls, prev_bt_cls, {}, an_eta_buckets)
    ccmp_main_indices.append(len(lookups))
    lookups.append(wrap_extension_lookup(st_an_eta, flags=IGNORE_MARKS))
    total_rules += len(model["next_bigrams"]) + 1
    print(f"  {'Pass 2B (Next Bigrams)':26s}: {len(model['next_bigrams']):6,} rules -> {len(st_p2b):3d} subtables")

    # ------------------------------------------------------------------
    # PASS 2G-4: Standalone 1-word SBLGNT overrides (after bigrams)
    # ------------------------------------------------------------------
    if sblgnt and sblgnt["g_1w"]:
        # Guard: skip if preceded by [space, greek_letter] OR followed by [space, greek_letter]
        # so 1-word SBLGNT overrides only fire on standalone 1-word clauses (e.g. "ἕν." or ", Ναί,")!
        g1_bt_cls = {g: 1 for g in space_glyphs}
        g1_la_cls = {g: 1 for g in space_glyphs}
        for g in prev_bt_cls:
            if g not in g1_bt_cls:
                g1_bt_cls[g] = 2
        for g in next_la_cls:
            if g not in g1_la_cls:
                g1_la_cls[g] = 2
        g1_buckets = defaultdict(list)
        for w, d in sorted(sblgnt["g_1w"].items(), key=lambda kv: (-len(kv[0]), kv[0])):
            c0, tail = word_input_classes(w)
            acts = [(pos, diac_lk_idx[d[pos]]) for pos in range(len(w))]
            g1_buckets[c0].append(([1, 2], tail, [], []))
            g1_buckets[c0].append(([], tail, [1, 2], []))
            g1_buckets[c0].append(([], tail, [], acts))
        st_g1 = build_chunked_chain_subtables(gmap, word_inp_cls, g1_bt_cls, g1_la_cls, g1_buckets)
        ccmp_main_indices.append(len(lookups))
        lookups.append(wrap_extension_lookup(st_g1, flags=IGNORE_MARKS))
        total_rules += len(sblgnt["g_1w"])
        print(f"  {'Pass 2G-4 (SBLGNT 1w)':26s}: {len(sblgnt['g_1w']):6,} rules -> {len(st_g1):3d} subtables")

    # ------------------------------------------------------------------
    # PASS 3: Pruned Citation-Form Word Lexicon
    # ------------------------------------------------------------------
    p3_buckets = defaultdict(list)
    for w, (full_d, diffs) in sorted(model["pruned_lex"].items(), key=lambda kv: (-len(kv[0]), kv[0])):
        c0, tail = word_input_classes(w)
        acts = [(pos, diac_lk_idx[diac]) for pos, diac in diffs]
        p3_buckets[c0].append(([], tail, [], acts))
    st_p3 = build_chunked_chain_subtables(gmap, word_inp_cls, {}, {}, p3_buckets)
    del p3_buckets  # the packed class sets now own the lexicon
    ccmp_main_indices.append(len(lookups))
    lookups.append(wrap_extension_lookup(st_p3, flags=IGNORE_MARKS))
    total_rules += len(model["pruned_lex"])
    print(f"  {'Pass 3  (Pruned Lex)':26s}: {len(model['pruned_lex']):6,} rules -> {len(st_p3):3d} subtables")

    # Capitalized interrogatives Τί (293/293), Τίς (111/111), Τίνα (26/27 on train).
    # Only matches uppercase UL[k][Τ] so lowercase enclitics τι/τις/τινα are untouched.
    idx_T = GREEK_UP.index("Τ")
    cap_int_inp = {
        UL[2][idx_T]: 1, UL[3][idx_T]: 2, UL[4][idx_T]: 3,
        A[LOW_TO_IDX["ι"]]: 4, E[LOW_TO_IDX["ι"]]: 5,
        E[LOW_TO_IDX["ς"]]: 6, A[LOW_TO_IDX["ν"]]: 7, E[LOW_TO_IDX["α"]]: 8,
    }
    cap_int_rules = {
        1: [([], [5], [], [(0, diac_lk_idx[""]), (1, diac_lk_idx["\u0301"])])],
        2: [([], [4, 6], [], [(0, diac_lk_idx[""]), (1, diac_lk_idx["\u0301"]), (2, diac_lk_idx[""])])],
        3: [([], [4, 7, 8], [], [(0, diac_lk_idx[""]), (1, diac_lk_idx["\u0301"]), (2, diac_lk_idx[""]), (3, diac_lk_idx[""])])],
    }
    add_main(wrap_extension_lookup([make_chain_fmt2_subtable(
        gmap, cap_int_inp, {}, {}, cap_int_rules, [UL[2][idx_T], UL[3][idx_T], UL[4][idx_T]],
    )], flags=IGNORE_MARKS))

    # ------------------------------------------------------------------
    # PASS 4: Pruned Character N-gram Backoff Cascade [IgnoreMarks]
    # ------------------------------------------------------------------
    ng_inp_cls = {}
    ng_ctx_cls = {}
    for i in range(N):
        ng_inp_cls[A[i]] = 1 + i
        ng_ctx_cls[A[i]] = 1 + i
        ng_ctx_cls[DM[i]] = 1 + i
        ng_ctx_cls[LM[i]] = 1 + i
        for k in range(2, 10):
            ng_inp_cls[L[k][i]] = 1 + N + i
            ng_ctx_cls[L[k][i]] = 1 + N + i
            ng_ctx_cls[DL[k][i]] = 1 + N + i
        ng_inp_cls[E[i]] = 1 + 2 * N + i
        ng_ctx_cls[E[i]] = 1 + 2 * N + i
        ng_ctx_cls[DE[i]] = 1 + 2 * N + i
        ng_ctx_cls[LE[i]] = 1 + 2 * N + i
        ng_inp_cls[L[1][i]] = 1 + 3 * N + i
        ng_ctx_cls[L[1][i]] = 1 + 3 * N + i
        ng_ctx_cls[DSE[i]] = 1 + 3 * N + i
    for j, uch in enumerate(GREEK_UP):
        li = UP_TO_LOW_IDX[uch]
        for k in range(2, 10):
            ng_inp_cls[UL[k][j]] = 1 + N + li
            ng_ctx_cls[UL[k][j]] = 1 + N + li
            ng_ctx_cls[UDL[k][j]] = 1 + N + li
        ng_inp_cls[UL[1][j]] = 1 + 3 * N + li
        ng_ctx_cls[UL[1][j]] = 1 + 3 * N + li
        ng_ctx_cls[UDSE[j]] = 1 + 3 * N + li
    for pg, (b, _, is_up) in precomp_to_base_info.items():
        li = UP_TO_LOW_IDX[b] if is_up else LOW_TO_IDX[b]
        ng_ctx_cls[pg] = (1 + N + li) if is_up else (1 + li)

    final_sigma(ng_inp_cls)
    final_sigma(ng_ctx_cls)

    def tok_to_ng_cls(tok: str) -> int:
        if tok.startswith("^") and tok.endswith("$"):
            return 1 + 3 * N + LOW_TO_IDX[tok[1]]
        elif tok.startswith("^"):
            return 1 + N + LOW_TO_IDX[tok[1]]
        elif tok.endswith("$"):
            return 1 + 2 * N + LOW_TO_IDX[tok[0]]
        else:
            return 1 + LOW_TO_IDX[tok[0]]

    ng_order = [
        ("5C", 2), ("4R", 1), ("4L", 2), ("3C", 1), ("3R", 0), ("3L", 2), ("2R", 0), ("2L", 1),
    ]
    char_tables = model["char_tables"]
    tot_ng_st = 0
    for level, tpos in ng_order:
        tbl = char_tables[level]
        if not tbl:
            continue
        buckets = defaultdict(list)
        for key, diac in tbl.items():
            c0 = tok_to_ng_cls(key[tpos])
            bt = [tok_to_ng_cls(key[j]) for j in range(tpos - 1, -1, -1)]
            la = [tok_to_ng_cls(key[j]) for j in range(tpos + 1, len(key))]
            buckets[c0].append((bt, [], la, [(0, diac_lk_idx[diac])]))
        sts = build_chunked_chain_subtables(gmap, ng_inp_cls, ng_ctx_cls, ng_ctx_cls, buckets)
        ccmp_main_indices.append(len(lookups))
        lookups.append(wrap_extension_lookup(sts, flags=IGNORE_MARKS))
        tot_ng_st += len(sts)

    lvl1_map = {}
    for g, cid in ng_inp_cls.items():
        if cid <= N:
            tok = GREEK_LOW[cid - 1]
        elif cid <= 2 * N:
            tok = "^" + GREEK_LOW[cid - 1 - N]
        elif cid <= 3 * N:
            tok = GREEK_LOW[cid - 1 - 2 * N] + "$"
        else:
            tok = "^" + GREEK_LOW[cid - 1 - 3 * N] + "$"
        diac = char_tables["1"].get((tok,), "")
        mg = diac_to_marker.get(diac)
        lvl1_map[g] = [to_done[g], mg] if mg else [to_done[g]]
    ccmp_main_indices.append(len(lookups))
    lookups.append(make_mult_lookup(lvl1_map, flags=0))
    ng_rule_cnt = sum(len(v) for v in char_tables.values())
    total_rules += ng_rule_cnt
    print(f"  {'Pass 4  (CharNG)':26s}: {ng_rule_cnt:6,} rules -> {tot_ng_st + 1:3d} subtables")

    # ------------------------------------------------------------------
    # PASS 4B: No accent beside a typed one, and at most one accent, in the last three syllables [flags=0]
    # ------------------------------------------------------------------
    accent_markers = [mg for d, mg in diac_to_marker.items() if mg and without_accent(d) != d.removeprefix(LOCK_PREFIX)]
    other_markers = [mg for mg in marker_glyphs if mg not in set(accent_markers)]
    drop_accent_idx = len(lookups)
    lookups.append(make_single_lookup(
        {mg: diac_to_marker[without_accent(d)] or BLANK_MARK for d, mg in diac_to_marker.items() if mg in set(accent_markers)},
        flags=0,
    ))
    drop = [(0, drop_accent_idx)]
    # Locked accents come from the exact rules and stay.
    locked_markers = {mg for d, mg in diac_to_marker.items() if mg and d.startswith(LOCK_PREFIX)}
    open_accents = [mg for mg in accent_markers if mg not in locked_markers]
    marker_inp = {g: 1 for g in open_accents}
    typed_la = {
        **{g: 1 for g in settled},
        **{g: 2 for g in list(to_done.values())},
        **{g: 3 for g in marker_glyphs},
    }
    typed_rules = {1: [([], [], la, drop) for la in ([1], [2, 1], [2, 3, 1])]}
    add_main(wrap_extension_lookup(
        [make_chain_fmt2_subtable(gmap, marker_inp, {}, typed_la, typed_rules, open_accents)], flags=0
    ))

    # Classes of what is left of a word: consonant, the vowels by what they form with a following ι or υ, their
    # forms at the end of a word, and the markers.
    CONS, AO, EPS, LONG, IOTA, UPS, CONS_END, SHORT_END, LONG_END, IOTA_END, UPS_END, ACC, MARK, SPACE_ENCL = range(1, 15)
    middle = {"α": AO, "ο": AO, "ε": EPS, "η": LONG, "ω": LONG, "ι": IOTA, "υ": UPS}
    ending = {"α": SHORT_END, "ο": SHORT_END, "ε": SHORT_END, "η": LONG_END, "ω": LONG_END, "ι": IOTA_END, "υ": UPS_END}
    syllable_cls = {g: SPACE_ENCL for g in enclitic_space.values()}
    syllable_cls[done_elided_sigma] = CONS_END
    for i, ch in enumerate(GREEK_LOW):
        syllable_cls[DM[i]] = middle.get(ch, CONS)
        syllable_cls[DE[i]] = ending.get(ch, CONS_END)
        for k in range(2, 10):
            syllable_cls[DL[k][i]] = middle.get(ch, CONS)
    for j, ch in enumerate(GREEK_UP):
        for k in range(2, 10):
            syllable_cls[UDL[k][j]] = middle.get(ch.lower(), CONS)
    syllable_cls.update({g: ACC for g in accent_markers})
    syllable_cls.update({g: MARK for g in other_markers})

    vowels = [AO, EPS, LONG, IOTA, UPS]
    nuclei = [[v] for v in vowels] + [[v, w] for v in (AO, EPS, LONG) for w in (IOTA, UPS)] + [[UPS, IOTA]]

    # The accent is before the last three syllables if three more vowels follow. Coarser classes do for this:
    # an open vowel, ι or υ, a consonant, any marker.
    OPEN, CLOSE, CONSONANT, ANY_MARK = 1, 2, 3, 4
    coarse = {CONS: CONSONANT, AO: OPEN, EPS: OPEN, LONG: OPEN, IOTA: CLOSE, UPS: CLOSE, SHORT_END: OPEN,
              LONG_END: OPEN, IOTA_END: CLOSE, UPS_END: CLOSE, ACC: ANY_MARK, MARK: ANY_MARK}
    coarse_cls = {g: coarse[c] for g, c in syllable_cls.items() if c in coarse}
    early = []
    for c1 in range(4):
        for n1 in ([OPEN], [CLOSE], [OPEN, CLOSE], [CLOSE, CLOSE]):
            for m1 in ([], [ANY_MARK]):
                for c2 in range(4):
                    for n2 in ([OPEN], [CLOSE], [OPEN, CLOSE], [CLOSE, CLOSE]):
                        # Without a consonant between them, two vowels must not form a diphthong.
                        if c2 == 0 and len(n1) == 1 and n2[0] == CLOSE:
                            continue
                        for m2 in ([], [ANY_MARK]):
                            for c3 in range(4):
                                for v in (OPEN, CLOSE):
                                    if c3 == 0 and len(n2) == 1 and v == CLOSE:
                                        continue
                                    early.append(
                                        [CONSONANT] * c1 + n1 + m1 + [CONSONANT] * c2 + n2 + m2 + [CONSONANT] * c3 + [v]
                                    )
    # On the third syllable from the end only if the last is short, or in -εως and -εων (πόλεως). Asked only where
    # another accent competes, as there are more exceptions.
    long_ends = [
        [LONG_END], [LONG_END, MARK], [LONG_END, ACC], [LONG, CONS_END], [LONG, ACC, CONS_END], [LONG, MARK, CONS_END],
        [AO, UPS_END], [EPS, UPS_END], [EPS, IOTA_END], [AO, UPS_END, ACC], [EPS, UPS_END, ACC], [EPS, IOTA_END, ACC],
        *([v, w, *m, CONS_END] for v in (AO, EPS) for w in (IOTA, UPS) for m in ([], [ACC])),
    ]
    third = []
    for c1 in range(3):
        for nucleus in nuclei:
            for m1 in ([], [ACC]):
                for c2 in range(3):
                    for end in long_ends:
                        if nucleus == [EPS] and c2 == 0 and end[0] in (LONG, LONG_END):
                            continue
                        if ACC in m1 + end:
                            third.append([CONS] * c1 + nucleus + m1 + [CONS] * c2 + end)
    # Otherwise the first accent stays, and a later one goes unless an enclitic follows.
    enclitic_next = [[SPACE_ENCL], [CONS_END, SPACE_ENCL], [CONS, CONS_END, SPACE_ENCL]]
    in_word = {g: 1 for g, c in syllable_cls.items() if c not in (ACC, SPACE_ENCL)}
    in_word.update({g: 2 for g in accent_markers})
    accent_rules = {
        1: [([], [], la, drop) for la in third]
        + [([], [], la, []) for la in enclitic_next]
        + [([1] * n + [2], [], [], drop) for n in range(1, 11)]
    }

    # ------------------------------------------------------------------
    # PASS 5B-0: Tag spaces directly before Ancient Greek enclitics [IgnoreMarks]
    # ------------------------------------------------------------------
    encl_inp = {g: 1 for g in space_glyphs}
    encl_la_cls = dict(frozen_next_la_cls)
    encl_apos = max(encl_la_cls.values()) + 1
    for g in apostrophes:
        encl_la_cls[g] = encl_apos
    encl_rules = {1: []}
    for ew in sorted(ENCLITICS, key=lambda s: (-len(s), s)):
        # Lookahead without leading space class!
        la = next_word_la_classes(ew)[1:]
        encl_rules[1].append(([], [], la, [(0, sp_to_encl_idx)]))
    # Ionic/Epic enclitic μευ (99.3% unaccented, 100% oxytone acute on train).
    encl_rules[1].append(([], [], next_word_la_classes("μευ")[1:], [(0, sp_to_encl_idx)]))
    # Elided enclitics γ’ (γε), τ’/θ’ (τε), μ’ (με), ρ’/ῥ’ (ῥα): 97%–100% proclitic acute on train.
    for ch in ("γ", "τ", "θ", "μ", "ρ"):
        encl_rules[1].append(([], [], [2 + LOW_TO_IDX[ch], encl_apos], [(0, sp_to_encl_idx)]))
    # Precomposed ῥ’ uses non-end class (2 + N + idx) in next_la_cls.
    encl_rules[1].append(([], [], [2 + N + LOW_TO_IDX["ρ"], encl_apos], [(0, sp_to_encl_idx)]))
    st_5b0 = make_chain_fmt2_subtable(gmap, encl_inp, {}, encl_la_cls, encl_rules, space_glyphs)
    ccmp_main_indices.append(len(lookups))
    lookups.append(wrap_extension_lookup([st_5b0], flags=IGNORE_MARKS))

    # An enclitic that has an accent although no other enclitic follows is none (τίς, ποῦ, πῶς).
    asks_idx = len(lookups)
    lookups.append(make_single_lookup({enclitic_space[s]: question_space[s] for s in space_glyphs}))
    encl_to_sp_idx = len(lookups)
    lookups.append(make_single_lookup({enclitic_space[s]: s for s in space_glyphs}))
    circ_markers = [mg for d, mg in diac_to_marker.items() if mg and "\u0342" in d]
    circ_accented = [g for g, (_, d, _) in precomp_to_base_info.items() if "\u0342" in d]
    noncirc_accent_markers = [mg for mg in accent_markers if mg not in circ_markers]
    noncirc_accented = [g for g in accented if g not in circ_accented]
    user_noncirc_marks = [cmap[cp] for cp in (0x0300, 0x0301) if cp in cmap]
    user_circ_marks = [cmap[cp] for cp in (0x0342,) if cp in cmap]
    user_other_marks = [cmap[cp] for cp in (0x0308, 0x0313, 0x0314, 0x0345) if cp in cmap]
    asks_la = {g: 1 for g in marker_glyphs}
    asks_la.update({g: 3 for g in list(to_done.values()) + list(to_done.keys()) + LM + LE + unaccented + list(typed.values()) + user_other_marks})
    asks_la.update({g: 2 for g in noncirc_accent_markers + noncirc_accented + user_noncirc_marks})
    asks_la.update({g: 4 for g in enclitic_space.values()})
    asks_la.update({g: 5 for g in extra_space.values()})
    asks_la.update({g: 6 for g in circ_markers + circ_accented + user_circ_marks})
    # Class 7: initial ε of ἔστι(ν) (DL4/DL5/L4/L5/UDL4/UDL5/UL4/UL5[ε])
    # Class 8: precomposed accented ἔ/Ἔ (always orthotone)
    # Class 9: initial σ of σέ/σοί (DL2/DL3/L2/L3/UDL2/UDL3/UL2/UL3[σ])
    # Class 10: typed breathing before initial ε (for partial ἔστι(ν))
    idx_e, idx_E = LOW_TO_IDX["ε"], GREEK_UP.index("Ε")
    idx_s, idx_S = LOW_TO_IDX["σ"], GREEK_UP.index("Σ")
    for k in (4, 5):
        for g in (L[k][idx_e], DL[k][idx_e], UL[k][idx_E], UDL[k][idx_E]):
            asks_la[g] = 7
    for ch in ("ἔ", "Ἔ"):
        if ord(ch) in cmap:
            asks_la[cmap[ord(ch)]] = 8
    for k in (2, 3):
        for g in (L[k][idx_s], DL[k][idx_s], UL[k][idx_S], UDL[k][idx_S]):
            asks_la[g] = 9
    asks_la[typed["\u0313"]] = 10
    # Include classes 3, 7, 9, 10 as letter prefixes for circumflex & enclitic chains
    let_c = (3, 7, 9, 10)
    asks_chain = [[c0] + [3] * (n - 1) + [2] + [3] * m for c0 in let_c for n in range(1, 4) for m in range(3)]
    # 1) Circumflex (class 6: πῶς, νῦν, σοῦ, σφῶν, τινῶν, ποῦ, ποῖ) is never enclitic-thrown -> restore space_glyphs (allows grave).
    # 2) Orthotone ἔστι(ν) (precomp ἔ [8] or [10?, 7, 2]) -> restore space_glyphs (allows grave: καὶ ἔστιν).
    # 3) Enclitic chain (acute followed by another enclitic [4]) -> keep enclitic_space!
    # 4) Orthotone σέ/σοί ([9, 3, 2] or [9, 3, 3, 2] or [9, 2] or [9, 3, 2] without trailing [4]) -> restore space_glyphs (ἐπὶ σέ, καὶ σοί).
    # 5) Other acute interrogatives (τί, τίς, τίνα, τίνος, πότε) -> question_space (blocks enclitic throwback, keeps acute to avoid enclitic-default losses).
    asks_rules = {1: (
        [([], [], [c0] + [3] * (n - 1) + [6], [(0, encl_to_sp_idx)]) for c0 in let_c for n in range(1, 5)]
        + [([], [], [6], [(0, encl_to_sp_idx)])]
        + [([], [], [8], [(0, encl_to_sp_idx)])]
        + [([], [], [7, 2], [(0, encl_to_sp_idx)])]
        + [([], [], [10, 7, 2], [(0, encl_to_sp_idx)])]
        + [([], [], [7, 10, 3, 3, 3, 2], [(0, encl_to_sp_idx)])]
        + [([], [], la + [4], []) for la in asks_chain if len(la) > 1]
        + [([], [], [9] + [3] * n + [2], [(0, encl_to_sp_idx)]) for n in range(0, 3)]
        + [([], [], [c0] + [3] * (n - 1) + [2], [(0, asks_idx)]) for c0 in let_c for n in range(1, 4)]
        + [([], [], [2], [(0, asks_idx)])]
    )}
    add_main(wrap_extension_lookup(
        [make_chain_fmt2_subtable(
            gmap, {g: 1 for g in enclitic_space.values()}, {}, asks_la,
            {1: [(bt, inp, [5] * n + la, act) for n in range(4) for bt, inp, la, act in asks_rules[1]]},
            list(enclitic_space.values()),
        )], flags=0
    ))

    # Pass 4B needs the enclitics, so it stands here.
    add_main(wrap_extension_lookup(
        build_chunked_chain_subtables(
            gmap, marker_inp, {}, coarse_cls, {1: [([], [], la, drop) for la in early]}
        ),
        flags=0,
    ))
    print(f"  {'Pass 4B (One Accent)':26s}: {len(early) + len(accent_rules[1]):6,} rules")
    add_main(wrap_extension_lookup(
        build_chunked_chain_subtables(gmap, marker_inp, in_word, syllable_cls, accent_rules), flags=0
    ))

    # ------------------------------------------------------------------
    # PASS 4B-2: Long final iota-subscript (-ᾳ/-ῃ/-ῳ) phonological laws [flags=0]
    #   4B-2b (Smyth §176): penult circumflex before -ᾳ/-ῃ/-ῳ -> acute
    #     (μοῖρᾳ -> μοίρᾳ, θεῖᾳ -> θείᾳ, οἰκεῖᾳ -> οἰκείᾳ; 99.999% on train).
    #   4B-2c (Smyth §163): antepenult acute before -ᾳ/-ῃ/-ῳ -> penult acute
    #     (ἕτερᾳ -> ἑτέρᾳ, δεύτερᾳ -> δευτέρᾳ, ἐνέργειᾳ -> ἐνεργείᾳ; 99.9%+ on
    #     train; excludes Attic 2nd-decl -εῳ such as Μενέλεῳ/ἵλεῳ and Ἅιδᾳ/Ἅιδῃ).
    #   4B-2d (Smyth §183a): drop any stale enclitic-throwback acute on -ᾳ/-ῃ/-ῳ
    #     when a penult acute immediately precedes (fixes ἑτερᾳ τε -> ἑτέρᾳ τε
    #     and ἐνεργειᾳ ἐστιν -> ἐνεργείᾳ ἐστίν while preserving Μενέλεῴ τε).
    #   4B-2a (Smyth §214/§216): word-final acute on -ᾳ/-ῃ/-ῳ -> circumflex
    #     (-ᾷ/-ῇ/-ῷ; 99.9%+ on train; excludes earlier-accented words including
    #     those containing ρ, followed by a 1-rule restore for Attic πρῴ/πρῲ).
    #   All run before Pass 4C/4D so enclitic throwback and Smyth §183c apply cleanly.
    # ------------------------------------------------------------------
    acute_marker, circumflex_marker = diac_to_marker["\u0301"], diac_to_marker["\u0342"]
    add_acute_idx = len(lookups)
    finals = [g for i, ch in enumerate(GREEK_LOW) if ch in GREEK_VOWELS for g in (DM[i], DE[i])]
    lookups.append(make_mult_lookup({g: [g, acute_marker] for g in finals}, flags=0))

    unlocked_acute_markers = [
        mg for d, mg in diac_to_marker.items()
        if mg and not d.startswith(LOCK_PREFIX) and "\u0301" in d
    ]

    # PASS 4B-2b (Smyth §176): Penult circumflex -> acute before typed_sub + DE[α/η/ω]
    circ_to_acute_map = {}
    for d, mg in diac_to_marker.items():
        if not mg or d.startswith(LOCK_PREFIX) or "\u0342" not in d:
            continue
        ac_d = d.replace("\u0342", "\u0301")
        circ_to_acute_map[mg] = diac_to_marker.get(ac_d) or acute_marker
    circ_to_acute_idx = len(lookups)
    lookups.append(make_single_lookup(circ_to_acute_map, flags=0))
    p4b2b_inp = {mg: 1 for mg in circ_to_acute_map}
    p4b2b_la = {DM[i]: 1 for i, ch in enumerate(GREEK_LOW) if ch not in GREEK_VOWELS}
    p4b2b_la[typed["\u0345"]] = 2
    for ch in ("α", "η", "ω"):
        p4b2b_la[DE[LOW_TO_IDX[ch]]] = 3
    p4b2b_rules = {1: [([], [], [1] * c + [2, 3], [(0, circ_to_acute_idx)]) for c in range(4)]}
    add_main(wrap_extension_lookup([make_chain_fmt2_subtable(
        gmap, p4b2b_inp, {}, p4b2b_la, p4b2b_rules, list(circ_to_acute_map.keys()),
    )], flags=0))

    # PASS 4B-2c (Smyth §163): Antepenult acute -> penult acute before typed_sub + DE[α/η/ω]
    P_ACC, P_CONS, P_AO, P_EPS, P_LONG, P_IOTA, P_UPS = range(1, 8)
    p4b2c_inp = {mg: P_ACC for mg in unlocked_acute_markers}
    for i, ch in enumerate(GREEK_LOW):
        if ch not in GREEK_VOWELS:
            p4b2c_inp[DM[i]] = P_CONS
        elif ch in "αο":
            p4b2c_inp[DM[i]] = P_AO
        elif ch == "ε":
            p4b2c_inp[DM[i]] = P_EPS
        elif ch in "ηω":
            p4b2c_inp[DM[i]] = P_LONG
        elif ch == "ι":
            p4b2c_inp[DM[i]] = P_IOTA
        else:
            p4b2c_inp[DM[i]] = P_UPS
    L_CONS, L_SUB, L_END_AH, L_END_OM = 1, 2, 3, 4
    p4b2c_la = {DM[i]: L_CONS for i, ch in enumerate(GREEK_LOW) if ch not in GREEK_VOWELS}
    p4b2c_la[typed["\u0345"]] = L_SUB
    p4b2c_la[DE[LOW_TO_IDX["α"]]] = L_END_AH
    p4b2c_la[DE[LOW_TO_IDX["η"]]] = L_END_AH
    p4b2c_la[DE[LOW_TO_IDX["ω"]]] = L_END_OM
    p_nuclei = (
        [[v, w] for v in (P_AO, P_EPS, P_LONG) for w in (P_IOTA, P_UPS)]
        + [[P_UPS, P_IOTA]]
        + [[v] for v in (P_AO, P_EPS, P_LONG, P_IOTA, P_UPS)]
    )
    p4b2c_rules = {P_ACC: []}
    for c1 in range(4):
        for nuc in p_nuclei:
            # Guard adscript ι / hiatus immediately after antepenult vowel (e.g. Ἅιδᾳ / Ἅιδῃ).
            if c1 == 0 and nuc[0] in (P_IOTA, P_UPS):
                continue
            inp_tail = [P_CONS] * c1 + nuc
            penult_idx = len(inp_tail)
            acts = [(0, drop_accent_idx), (penult_idx, add_acute_idx)]
            for c2 in range(4):
                for end_c in (L_END_AH, L_END_OM):
                    # Preserve Attic 2nd-declension -εῳ (Μενέλεῳ, ἵλεῳ, ἀξιόχρεῳ, ἄνεῳ).
                    if end_c == L_END_OM and c2 == 0 and nuc == [P_EPS]:
                        continue
                    p4b2c_rules[P_ACC].append(([], inp_tail, [L_CONS] * c2 + [L_SUB, end_c], acts))
    add_main(wrap_extension_lookup(
        build_chunked_chain_subtables(gmap, p4b2c_inp, {}, p4b2c_la, p4b2c_rules), flags=0
    ))

    # PASS 4B-2d (Smyth §183a): Drop stale final enclitic-throwback acute on -ᾳ/-ῃ/-ῳ after a penult acute
    p4b2d_inp = {mg: 1 for mg in unlocked_acute_markers}
    p4b2d_bt = {DM[i]: 1 for i, ch in enumerate(GREEK_LOW) if ch not in GREEK_VOWELS}
    p4b2d_bt[typed["\u0345"]] = 2
    for ch in ("α", "η", "ω"):
        p4b2d_bt[DE[LOW_TO_IDX[ch]]] = 3
    for mg in (*accent_markers, *accented):
        p4b2d_bt[mg] = 4
    p4b2d_rules = {1: [([3, 2] + [1] * c + [4], [], [], [(0, drop_accent_idx)]) for c in range(4)]}
    add_main(wrap_extension_lookup([make_chain_fmt2_subtable(
        gmap, p4b2d_inp, p4b2d_bt, {}, p4b2d_rules, unlocked_acute_markers,
    )], flags=0))

    # PASS 4B-2a (Smyth §214/§216): Word-final acute on -ᾳ/-ῃ/-ῳ -> circumflex (-ᾷ/-ῇ/-ῷ)
    acute_to_circ_idx = len(lookups)
    lookups.append(make_single_lookup({mg: circumflex_marker for mg in unlocked_acute_markers}, flags=0))
    p4b2_inp = {mg: 1 for mg in unlocked_acute_markers}
    p4b2_bt = {g: 1 for g in in_word if in_word[g] == 1}
    p4b2_bt.update({g: 1 for g in (*typed.values(), *unaccented, *LM, *LE)})
    p4b2_bt[typed["\u0345"]] = 2
    for ch in ("α", "η", "ω"):
        p4b2_bt[DE[LOW_TO_IDX[ch]]] = 3
    for g in (*accent_markers, *accented):
        p4b2_bt[g] = 4
    p4b2_rules = {
        1: [([3, 2] + [1] * n + [4], [], [], []) for n in range(1, 14)]
        + [([3, 2], [], [], [(0, acute_to_circ_idx)])]
    }
    add_main(wrap_extension_lookup([make_chain_fmt2_subtable(
        gmap, p4b2_inp, p4b2_bt, {}, p4b2_rules, unlocked_acute_markers,
    )], flags=0))

    # PASS 4B-2a-fix: Preserve Attic πρῴ / Πρῴ (acute/grave, never circumflex) without splitting DM[ρ]
    p4b2_proi_bt = {
        DE[LOW_TO_IDX["ω"]]: 1,
        typed["\u0345"]: 2,
        DM[LOW_TO_IDX["ρ"]]: 3,
        DL[3][LOW_TO_IDX["π"]]: 4,
        UDL[3][GREEK_UP.index("Π")]: 4,
    }
    add_main(wrap_extension_lookup([make_chain_fmt2_subtable(
        gmap, {circumflex_marker: 1}, p4b2_proi_bt, {},
        {1: [([1, 2, 3, 4], [], [], [(0, circ_to_acute_idx)])]},
        [circumflex_marker],
    )], flags=0))

    # PASS 4B-2a-coda: Subscript + final ς/ν (-ᾷς/-ᾷν/-ῇν/-ῷς/-ῷν: 99.6% circumflex on train; excludes -ῃς)
    p4b2coda_inp = {
        DM[LOW_TO_IDX["α"]]: 1,
        DM[LOW_TO_IDX["ω"]]: 1,
        DM[LOW_TO_IDX["η"]]: 2,
        **{mg: 3 for mg in unlocked_acute_markers},
    }
    p4b2coda_bt = {g: 1 for g in in_word if in_word[g] == 1}
    p4b2coda_bt.update({g: 1 for g in (*typed.values(), *unaccented, *LM, *LE)})
    p4b2coda_bt[typed["\u0345"]] = 2
    for g in (*accent_markers, *accented):
        p4b2coda_bt[g] = 4
    p4b2coda_la = {DE[LOW_TO_IDX["ς"]]: 1, DE[LOW_TO_IDX["ν"]]: 2}
    p4b2coda_guard = [([2] + [1] * n + [4], [3], [], []) for n in range(1, 14)]
    p4b2coda_rules = {
        1: p4b2coda_guard
        + [([2], [3], [1], [(1, acute_to_circ_idx)]), ([2], [3], [2], [(1, acute_to_circ_idx)])],
        2: p4b2coda_guard
        + [([2], [3], [2], [(1, acute_to_circ_idx)])],
    }
    add_main(wrap_extension_lookup([make_chain_fmt2_subtable(
        gmap, p4b2coda_inp, p4b2coda_bt, p4b2coda_la, p4b2coda_rules,
        [DM[LOW_TO_IDX["α"]], DM[LOW_TO_IDX["ω"]], DM[LOW_TO_IDX["η"]]],
    )], flags=0))

    # ------------------------------------------------------------------
    # PASS 4B-3: Smyth §175 Anastrophe of disyllabic prepositions before punctuation [flags=0]
    #   πέρι (93.1%), πάρα (93.9%), μέτα (95.7%), ἄπο (94.7%), ὕπο (94.1%) immediately
    #   before clause-ending punctuation ,.;:!?··;) (guarded against .. ellipses and
    #   strictly matching unlocked acute markers so locked SBLGNT/ss08 forms stay untouched).
    # ------------------------------------------------------------------
    add_acute_to_breathing_idx = len(lookups)
    lookups.append(make_single_lookup({
        diac_to_marker["\u0313"]: diac_to_marker["\u0313\u0301"],
        diac_to_marker["\u0314"]: diac_to_marker["\u0314\u0301"],
    }, flags=0))
    anast_add_acute_idx = len(lookups)
    lookups.append(make_mult_lookup({
        g: [g, acute_marker]
        for g in (DM[LOW_TO_IDX["ε"]], DM[LOW_TO_IDX["α"]], DL[3][LOW_TO_IDX["α"]], DL[3][LOW_TO_IDX["υ"]])
    }, flags=0))
    p4b3_inp = {}
    def _p4b3_cls(g):
        if g not in p4b3_inp:
            p4b3_inp[g] = len(p4b3_inp) + 1
        return p4b3_inp[g]
    p4b3_acc = len(p4b3_inp) + 100
    for mg in unlocked_acute_markers:
        p4b3_inp[mg] = p4b3_acc
    p4b3_la = {}
    for ch in ",;:!?··;)":
        if ord(ch) in cmap:
            p4b3_la[cmap[ord(ch)]] = 1
    if ord(".") in cmap:
        p4b3_la[cmap[ord(".")]] = 2
    p4b3_rules = defaultdict(list)
    def _add_anast(seq_glyphs, penult_idx, penult_lk):
        seq_c = [_p4b3_cls(g) for g in seq_glyphs] + [p4b3_acc]
        act = [(len(seq_c) - 1, drop_accent_idx), (penult_idx, penult_lk)]
        p4b3_rules[seq_c[0]].append(([], seq_c[1:], [2, 2], []))
        p4b3_rules[seq_c[0]].append(([], seq_c[1:], [1], act))
        p4b3_rules[seq_c[0]].append(([], seq_c[1:], [2], act))
    for pw in ("περι", "παρα", "μετα"):
        _add_anast(
            [DL[4][LOW_TO_IDX[pw[0]]], DM[LOW_TO_IDX[pw[1]]], DM[LOW_TO_IDX[pw[2]]], DE[LOW_TO_IDX[pw[3]]]],
            1, anast_add_acute_idx,
        )
    for pw, bm in (("απο", "\u0313"), ("υπο", "\u0314")):
        # Retained breathing: typed[bm] before DL[3][v]
        _add_anast(
            [typed[bm], DL[3][LOW_TO_IDX[pw[0]]], DM[LOW_TO_IDX[pw[1]]], DE[LOW_TO_IDX[pw[2]]]],
            1, anast_add_acute_idx,
        )
        # Bare text: breathing marker after DL[3][v]
        _add_anast(
            [DL[3][LOW_TO_IDX[pw[0]]], diac_to_marker[bm], DM[LOW_TO_IDX[pw[1]]], DE[LOW_TO_IDX[pw[2]]]],
            1, add_acute_to_breathing_idx,
        )
    # Compact class IDs for p4b3_inp (replace sentinel p4b3_acc with next sequential class)
    p4b3_acc_final = max(c for c in p4b3_inp.values() if c != p4b3_acc) + 1
    p4b3_inp = {g: (p4b3_acc_final if c == p4b3_acc else c) for g, c in p4b3_inp.items()}
    p4b3_rules = {
        c0: [(bt, [p4b3_acc_final if x == p4b3_acc else x for x in inp], la, act) for bt, inp, la, act in rules]
        for c0, rules in p4b3_rules.items()
    }
    add_main(wrap_extension_lookup([make_chain_fmt2_subtable(
        gmap, p4b3_inp, {}, p4b3_la, p4b3_rules, [g for g, c in p4b3_inp.items() if c in p4b3_rules],
    )], flags=0))

    # ------------------------------------------------------------------
    # PASS 4C: Second accent before an enclitic [flags=0]
    #   An acute on the third syllable from the end or a circumflex on the second calls for one more on the last.
    # ------------------------------------------------------------------
    CIRC, ACUTE = 1, 2
    before_cls = {}
    for d, mg in diac_to_marker.items():
        if mg in locked_markers:
            before_cls[mg] = 9
        elif mg and "\u0342" in d:
            before_cls[mg] = CIRC
        elif mg and "\u0301" in d:
            before_cls[mg] = ACUTE
        elif mg:
            before_cls[mg] = 9
    for g, c in syllable_cls.items():
        if c in (CONS, AO, EPS, LONG, IOTA, UPS):
            before_cls[g] = 2 + c
    b_cons, b_ao, b_eps, b_long, b_iota, b_ups = range(3, 9)
    b_sub = 10
    before_cls[typed["\u0345"]] = b_sub
    b_nuclei = [[b_ao], [b_eps], [b_long], [b_iota], [b_ups]]
    b_nuclei += [[v, w] for v in (b_ao, b_eps, b_long) for w in (b_iota, b_ups)] + [[b_ups, b_iota]]
    b_open = (b_ao, b_eps, b_long)
    # Input: 1 = α ε η ο ω, 2 = ι υ, which may be the second half of a diphthong
    final_inp = {g: 2 if g in (DM[LOW_TO_IDX["ι"]], DE[LOW_TO_IDX["ι"]], DM[LOW_TO_IDX["υ"]], DE[LOW_TO_IDX["υ"]]) else 1 for g in finals}
    final_la = {g: 1 for g in enclitic_space.values()}
    final_la.update({g: 2 for g, c in syllable_cls.items() if c == CONS_END})
    final_la.update({g: 3 for g, c in syllable_cls.items() if c == CONS})
    second_accent = {1: [], 2: []}
    for la in ([1], [2, 1], [3, 2, 1]):
        for cls, nucleus_tails in ((1, [[]]), (2, [[], [b_ao], [b_eps], [b_long]])):
            for tail in nucleus_tails:
                # What stands before the vowel of the last syllable, in reading order
                for cons in range(4):
                    if cls == 2 and not tail and cons == 0:
                        continue
                    before_last = [b_cons] * cons + tail
                    ways = [[CIRC] + before_last]
                    for nucleus in b_nuclei:
                        if cons == 0 and nucleus[-1] in b_open and cls == 2 and not tail:
                            continue
                        for c2 in range(4):
                            ways.append([ACUTE] + [b_cons] * c2 + nucleus + before_last)
                            if cls == 1 and la == [1]:
                                ways.append([ACUTE] + [b_cons] * c2 + nucleus + before_last + [b_sub])
                    for way in ways:
                        second_accent[cls].append((way[::-1], [], la, [(0, add_acute_idx)]))
    add_main(wrap_extension_lookup(
        build_chunked_chain_subtables(gmap, final_inp, before_cls, final_la, second_accent), flags=0
    ))

    # ------------------------------------------------------------------
    # PASS 4C-1: High-precision syntactic relative ὃ/ὅ and οἳ/αἳ [flags=IGNORE_MARKS]
    #   Runs BEFORE Pass 4C-2 (enclitic proclitics) and Pass 5B-1 (acute->grave).
    #   Uses exact word-start length classes (backtrack) and word-end classes (lookahead)
    #   so prefix/suffix false matches (e.g. ὁ ἄνθρωπος, ἄνδρες ὁ) are impossible.
    #   Appends acute_marker via MultipleSubst so Pass 5B-1 flips it to grave before
    #   non-enclitic words while preserving acute before comma/enclitics and keeping
    #   exact HarfBuzz/Dart/ss02/ss06 parity.
    # ------------------------------------------------------------------
    rel_precomp_pairs = (
        ("ὁ", "ὅ", "ὃ"),
        ("Ὁ", "Ὅ", "Ὃ"),
        ("ἱ", "ἵ", "ἳ"),
    )
    rel_add_acute_idx = len(lookups)
    lookups.append(make_mult_lookup(
        {cmap[ord(a)]: [cmap[ord(a)], acute_marker] for a, _, _ in rel_precomp_pairs},
        flags=0,
    ))

    # Lookahead classes: 1..25 = non-end letter, 31..55 = word-end letter (E/DE/LE)
    p4c1_la = {}
    for i, ch in enumerate(GREEK_LOW):
        mid_id, end_id = 1 + i, 31 + i
        for g in (A[i], DM[i], LM[i]):
            p4c1_la[g] = mid_id
        for k in range(1, 10):
            p4c1_la[L[k][i]] = mid_id
        for k in range(2, 10):
            p4c1_la[DL[k][i]] = mid_id
        for g in (E[i], DE[i], LE[i], DSE[i]):
            p4c1_la[g] = end_id
    for j, uch in enumerate(GREEK_UP):
        mid_id = 1 + UP_TO_LOW_IDX[uch]
        for g in (U[j], UDSE[j]):
            p4c1_la[g] = mid_id
        for k in range(1, 10):
            p4c1_la[UL[k][j]] = mid_id
        for k in range(2, 10):
            p4c1_la[UDL[k][j]] = mid_id
    for pg, (b, _, is_up) in precomp_to_base_info.items():
        li = UP_TO_LOW_IDX[b] if is_up else LOW_TO_IDX[b]
        p4c1_la[pg] = 1 + li
    p4c1_la[elided_sigma] = p4c1_la[done_elided_sigma] = 31 + LOW_TO_IDX["σ"]

    p4c1_sp = 26
    for g in (*space_glyphs, *question_space.values(), *enclitic_space.values()):
        p4c1_la[g] = p4c1_sp
    p4c1_apos = 27
    for g in apostrophes:
        p4c1_la[g] = p4c1_apos
    p4c1_comma = 28
    if ord(",") in cmap:
        p4c1_la[cmap[ord(",")]] = p4c1_comma

    # Backtrack classes: 1..25 = any letter, plus dedicated word-start length classes for preps & οἱ/αἱ
    p4c1_bt = {}
    for i, ch in enumerate(GREEK_LOW):
        c_id = 1 + i
        for g in (A[i], E[i], DM[i], DE[i], DSE[i], LM[i], LE[i]):
            p4c1_bt[g] = c_id
        for k in range(1, 10):
            p4c1_bt[L[k][i]] = c_id
        for k in range(2, 10):
            p4c1_bt[DL[k][i]] = c_id
    for j, uch in enumerate(GREEK_UP):
        c_id = 1 + UP_TO_LOW_IDX[uch]
        for g in (U[j], UDSE[j]):
            p4c1_bt[g] = c_id
        for k in range(1, 10):
            p4c1_bt[UL[k][j]] = c_id
        for k in range(2, 10):
            p4c1_bt[UDL[k][j]] = c_id
    for pg, (b, _, is_up) in precomp_to_base_info.items():
        li = UP_TO_LOW_IDX[b] if is_up else LOW_TO_IDX[b]
        p4c1_bt[pg] = 1 + li
    p4c1_bt[elided_sigma] = p4c1_bt[done_elided_sigma] = 1 + LOW_TO_IDX["σ"]
    for g in (*space_glyphs, *question_space.values(), *enclitic_space.values()):
        p4c1_bt[g] = p4c1_sp
    for g in apostrophes:
        p4c1_bt[g] = p4c1_apos

    # Dedicated exact-length word-start classes for backtrack words
    next_bt_id = 30
    bt_start_cls = {}
    for ch, length in (("π", 4), ("ε", 2), ("κ", 3), ("δ", 2), ("π", 3), ("μ", 3), ("ο", 3)):
        cid = next_bt_id
        next_bt_id += 1
        bt_start_cls[(ch, length)] = cid
        li = LOW_TO_IDX[ch]
        for g in (L[length][li], DL[length][li]):
            p4c1_bt[g] = cid
        up = ch.upper()
        if up in GREEK_UP:
            ui = GREEK_UP.index(up)
            for g in (UL[length][ui], UDL[length][ui]):
                p4c1_bt[g] = cid
    # Word-start ο/α of length 2 for οἱ/αἱ
    p4c1_oi_start = next_bt_id
    next_bt_id += 1
    for ch in ("ο", "α"):
        li = LOW_TO_IDX[ch]
        ui = GREEK_UP.index(ch.upper())
        for g in (L[2][li], DL[2][li], UL[2][ui], UDL[2][ui]):
            p4c1_bt[g] = p4c1_oi_start

    def _bt_word_rev(w):
        first = bt_start_cls[(w[0], len(w))]
        return ([first] + [1 + LOW_TO_IDX[ch] for ch in w[1:]])[::-1]

    def _la_word(w):
        return [1 + LOW_TO_IDX[ch] for ch in w[:-1]] + [31 + LOW_TO_IDX[w[-1]]]

    p4c1_inp = {cmap[ord("ὁ")]: 1, cmap[ord("Ὁ")]: 1, cmap[ord("ἱ")]: 2}
    p4c1_rules = {1: [], 2: []}
    # Reject non-isolated ὁ/Ὁ (any letter class immediately before or after)
    bt_letter_ids = (*range(1, 26), *bt_start_cls.values(), p4c1_oi_start)
    la_letter_ids = (*range(1, 26), *range(31, 56))
    for c_let in bt_letter_ids:
        p4c1_rules[1].append(([c_let], [], [], []))
    for c_let in la_letter_ids:
        p4c1_rules[1].append(([], [], [c_let], []))
    for c_let in la_letter_ids:
        p4c1_rules[2].append(([], [], [c_let], []))

    # A. Accusative prepositions & οἶδ’ before isolated ὁ/Ὁ (train >= 96%):
    #    πρὸς (100%), ἐς (100%), ἐφ’ (100%), παρ’ (100%), μεθ’ (100%), οἶδ’ (100%), καθ’ (97.6%), δι’ (96.2%)
    for prep in ("προς", "ες"):
        p4c1_rules[1].append(([p4c1_sp] + _bt_word_rev(prep), [], [], [(0, rel_add_acute_idx)]))
    for prep in ("καθ", "δι", "εφ", "παρ", "μεθ", "οιδ"):
        p_rev = _bt_word_rev(prep)
        for sp_after in ([], [p4c1_sp]):
            p4c1_rules[1].append((sp_after + [p4c1_apos] + p_rev, [], [], [(0, rel_add_acute_idx)]))

    # B. Following syntactic triggers for isolated ὁ/Ὁ (train >= 95.8%):
    #    comma (95.8%), ἂν (97.9%), ἐστι(ν) (100%), λέγω (100%), δεῖ (100%), βούλεται (100%), σύ (100%), οἱ (100%)
    p4c1_rules[1].append(([], [], [p4c1_comma], [(0, rel_add_acute_idx)]))
    for nxt_w in ("αν", "εστιν", "εστι", "λεγω", "δει", "βουλεται", "συ", "οι"):
        p4c1_rules[1].append(([], [], [p4c1_sp] + _la_word(nxt_w), [(0, rel_add_acute_idx)]))

    # C. Following syntactic triggers for οἱ/αἱ (train: οἳ ἂν 100%, οἳ δὴ 97.5%, αἳ δὴ 91.4%):
    for nxt_w in ("αν", "δη"):
        p4c1_rules[2].append(([p4c1_oi_start], [], [p4c1_sp] + _la_word(nxt_w), [(0, rel_add_acute_idx)]))

    add_main(wrap_extension_lookup(
        build_chunked_chain_subtables(gmap, p4c1_inp, p4c1_bt, p4c1_la, p4c1_rules),
        flags=IGNORE_MARKS,
    ))

    # ------------------------------------------------------------------
    # PASS 4C-2: Proclitic acute before an unaccented enclitic [flags=0]
    #   Smyth §183e: εἰ, οὐ, ὡς, ἐν, εἰς, ἐκ, ὁ, ἡ, οἱ, αἱ receive an acute when
    #   followed by an unaccented enclitic (enclitic_space).
    # ------------------------------------------------------------------
    proc_add_vowels = list({
        *finals,
        DL[2][LOW_TO_IDX["ε"]], DL[2][LOW_TO_IDX["ω"]],
        UDL[2][GREEK_UP.index("Ε")], UDL[2][GREEK_UP.index("Ω")],
    })
    proc_add_acute_idx = len(lookups)
    lookups.append(make_mult_lookup({g: [g, acute_marker] for g in proc_add_vowels}, flags=0))

    p4c2_inp = {}
    def _p4c2_cls(g):
        if g not in p4c2_inp:
            p4c2_inp[g] = len(p4c2_inp) + 1
        return p4c2_inp[g]

    def _dl_forms(length, ch):
        li = LOW_TO_IDX[ch]
        res = [DL[length][li]]
        up = ch.upper()
        if up in GREEK_UP:
            res.append(UDL[length][GREEK_UP.index(up)])
        return res

    p4c2_la = {g: 1 for g in enclitic_space.values()}
    p4c2_la.update({g: 2 for g in accent_markers})
    p4c2_la.update({g: 3 for g in extra_space.values()})
    for ch in ("τ", "γ"):
        for g in (DL[2][LOW_TO_IDX[ch]], L[2][LOW_TO_IDX[ch]]):
            p4c2_la[g] = 4
    p4c2_la[DE[LOW_TO_IDX["ε"]]] = p4c2_la[E[LOW_TO_IDX["ε"]]] = 5
    for ch in ("τ", "θ", "γ"):
        for g in (DSE[LOW_TO_IDX[ch]], L[1][LOW_TO_IDX[ch]]):
            p4c2_la[g] = 6
    for g in apostrophes:
        p4c2_la[g] = 7
    p4c2_rules = defaultdict(list)

    for w_str, v_idx, b_mark in (
        ("ου", 1, "\u0313"),
        ("ως", 0, "\u0314"),
        ("εν", 0, "\u0313"),
        ("εις", 1, "\u0313"),
    ):
        n = len(w_str)
        for start_g in _dl_forms(n, w_str[0]):
            glyphs = [start_g]
            for pos in range(1, n):
                li = LOW_TO_IDX[w_str[pos]]
                glyphs.append(DE[li] if pos == n - 1 else DM[li])
            seq_typed = list(glyphs)
            seq_typed.insert(v_idx, typed[b_mark])
            seq_cls = [_p4c2_cls(g) for g in seq_typed]
            p4c2_rules[seq_cls[0]].append(([], seq_cls[1:], [1], [(v_idx + 1, proc_add_acute_idx)]))

    # Proclitic ἐκ -> ἔκ strictly before unambiguously enclitic τε (98.9%), γε (97.1%), τ’/θ’/γ’ (99%+)
    # (Smyth §187a: after prepositions, oblique τινῶν/τινός often stays orthotone).
    ek_las = [
        [1] + [3] * extra + tail
        for extra in range(3)
        for tail in ([4, 5], [6, 7])
    ]
    for start_g in _dl_forms(2, "ε"):
        glyphs = [start_g, DE[LOW_TO_IDX["κ"]]]
        seq_typed = [typed["\u0313"], *glyphs]
        sc_t = [_p4c2_cls(g) for g in seq_typed]
        seq_bare = [glyphs[0], diac_to_marker["\u0313"], glyphs[1]]
        sc_b = [_p4c2_cls(g) for g in seq_bare]
        for la in ek_las:
            p4c2_rules[sc_t[0]].append(([], sc_t[1:], la, [(1, proc_add_acute_idx)]))
            p4c2_rules[sc_b[0]].append(([], sc_b[1:], la, [(1, add_acute_to_breathing_idx)]))

    add_main(wrap_extension_lookup(
        build_chunked_chain_subtables(gmap, p4c2_inp, {}, p4c2_la, p4c2_rules), flags=0
    ))

    # ------------------------------------------------------------------
    # PASS 4C-3: Smyth §185 Enclitic Chains (unaccented enclitic before unaccented enclitic) [flags=0]
    #   An unaccented enclitic followed by another truly unaccented enclitic receives
    #   an acute on its ultima (guarded against already-accented followers such as
    #   ἐστίν / ἔστιν / φησίν / σοῦ so precision stays >= 95%).
    # ------------------------------------------------------------------
    p4c3_inp = {}
    def _p4c3_cls(g):
        if g not in p4c3_inp:
            p4c3_inp[g] = len(p4c3_inp) + 1
        return p4c3_inp[g]
    p4c3_la = {g: 1 for g in enclitic_space.values()}
    p4c3_la.update({g: 2 for g in extra_space.values()})
    p4c3_la.update({
        g: 3 for g in (
            *to_done.values(), *to_done.keys(), *LM, *LE, *unaccented,
            *typed.values(), *user_other_marks,
            *(mg for mg in marker_glyphs if mg not in accent_markers),
        )
    })
    p4c3_la.update({g: 4 for g in (*accent_markers, *accented, *user_noncirc_marks, *user_circ_marks)})
    p4c3_rules = defaultdict(list)

    def _add_chain_encl(seq_glyphs, acc_idx):
        sc = [_p4c3_cls(g) for g in seq_glyphs]
        for extra in range(3):
            for n_nonacc in range(7):
                p4c3_rules[sc[0]].append(([], sc[1:], [1] + [2] * extra + [3] * n_nonacc + [4], []))
        p4c3_rules[sc[0]].append(([], sc[1:], [1], [(acc_idx, add_acute_idx)]))

    for ew, acc_pos in (
        ("τε", 1), ("τις", 1), ("σοι", 2), ("μοι", 2),
        ("σε", 1), ("με", 1), ("πω", 1), ("νυ", 1),
        ("τοι", 2), ("κε", 1), ("κεν", 1),
        ("τινας", 3), ("τινες", 3), ("τινα", 3), ("τινι", 3), ("τινος", 3),
        ("ποτε", 3), ("φησι", 3), ("φησιν", 3), ("φασι", 3), ("φασιν", 3),
    ):
        n = len(ew)
        gs = [DL[n][LOW_TO_IDX[ew[0]]]] + [
            (DE[LOW_TO_IDX[ch]] if pos == n - 1 else DM[LOW_TO_IDX[ch]])
            for pos, ch in enumerate(ew[1:], 1)
        ]
        _add_chain_encl(gs, acc_pos)

    for ew, acc_pos in (("εισι", 3), ("εισιν", 3), ("ειμι", 3)):
        n = len(ew)
        gs = [DL[n][LOW_TO_IDX[ew[0]]]] + [
            (DE[LOW_TO_IDX[ch]] if pos == n - 1 else DM[LOW_TO_IDX[ch]])
            for pos, ch in enumerate(ew[1:], 1)
        ]
        g_typed = list(gs)
        g_typed.insert(1, typed["\u0313"])
        _add_chain_encl(g_typed, acc_pos + 1)
        g_bare = list(gs)
        g_bare.insert(2, diac_to_marker["\u0313"])
        _add_chain_encl(g_bare, acc_pos + 1)

    ra_end = DE[LOW_TO_IDX["α"]]
    _add_chain_encl([DL[2][LOW_TO_IDX["ρ"]], ra_end], 1)
    _add_chain_encl([DL[2][LOW_TO_IDX["ρ"]], diac_to_marker["\u0314"], ra_end], 2)
    _add_chain_encl([typed["\u0314"], DL[2][LOW_TO_IDX["ρ"]], ra_end], 2)
    if ord("ῥ") in cmap:
        _add_chain_encl([cmap[ord("ῥ")], ra_end], 1)

    add_main(wrap_extension_lookup(
        build_chunked_chain_subtables(gmap, p4c3_inp, {}, p4c3_la, p4c3_rules), flags=0
    ))

    # Append acute_marker / circumflex_marker (MultipleSubst) so Dart (diacritizer.dart)
    # reads the added accent as a standard marker delta and Pass 5C restore ligates it.
    precomp_proc_pairs = (("ἰ", "ἴ"), ("ἱ", "ἵ"), ("ὁ", "ὅ"), ("Ὁ", "Ὅ"), ("ἡ", "ἥ"), ("Ἡ", "Ἥ"))
    precomp_proc_idx = len(lookups)
    lookups.append(make_mult_lookup({cmap[ord(a)]: [cmap[ord(a)], acute_marker] for a, _ in precomp_proc_pairs}, flags=0))
    ei_circ_idx = len(lookups)
    lookups.append(make_mult_lookup({cmap[ord("ἰ")]: [cmap[ord("ἰ")], circumflex_marker]}, flags=0))
    bare_ei_circ_idx = len(lookups)
    lookups.append(make_single_lookup({diac_to_marker["\u0313"]: diac_to_marker["\u0313\u0342"]}, flags=0))
    pp_inp = {
        cmap[ord("ἰ")]: 1,
        cmap[ord("ἱ")]: 2,
        cmap[ord("ὁ")]: 3, cmap[ord("Ὁ")]: 3,
        cmap[ord("ἡ")]: 3, cmap[ord("Ἡ")]: 3,
        diac_to_marker["\u0313"]: 4,
    }
    pp_bt = {g: 1 for g in (*A, *U, *E, *precomp_to_base_info, *to_done.values())}
    for k in range(1, 10):
        for g in L[k] + UL[k]:
            pp_bt[g] = 1
    for ch_g in (L[2][LOW_TO_IDX["ε"]], UL[2][GREEK_UP.index("Ε")], DL[2][LOW_TO_IDX["ε"]], UDL[2][GREEK_UP.index("Ε")]):
        pp_bt[ch_g] = 2
    for ch_g in (
        L[2][LOW_TO_IDX["ο"]], UL[2][GREEK_UP.index("Ο")], DL[2][LOW_TO_IDX["ο"]], UDL[2][GREEK_UP.index("Ο")],
        L[2][LOW_TO_IDX["α"]], UL[2][GREEK_UP.index("Α")], DL[2][LOW_TO_IDX["α"]], UDL[2][GREEK_UP.index("Α")],
    ):
        pp_bt[ch_g] = 3
    pp_bt[DE[LOW_TO_IDX["ι"]]] = 4
    pp_la = {g: 1 for g in enclitic_space.values()}
    for ch in ";;··!?":
        if ord(ch) in cmap:
            pp_la[cmap[ord(ch)]] = 2
    if ord(".") in cmap:
        pp_la[cmap[ord(".")]] = 3
    pp_rules = {
        1: [
            ([2], [], [1], [(0, precomp_proc_idx)]),
            ([2], [], [3, 3], []),
            ([2], [], [2], [(0, ei_circ_idx)]),
            ([2], [], [3], [(0, ei_circ_idx)]),
        ],
        2: [([3], [], [1], [(0, precomp_proc_idx)])],
        3: [([1], [], [], []), ([2], [], [], []), ([3], [], [], []), ([4], [], [], []), ([], [], [1], [(0, precomp_proc_idx)])],
        4: [
            ([4, 2], [], [3, 3], []),
            ([4, 2], [], [2], [(0, bare_ei_circ_idx)]),
            ([4, 2], [], [3], [(0, bare_ei_circ_idx)]),
        ],
    }
    add_main(wrap_extension_lookup([make_chain_fmt2_subtable(
        gmap, pp_inp, pp_bt, pp_la, pp_rules, list(pp_inp.keys()),
    )], flags=0))

    # ------------------------------------------------------------------
    # PASS 4D: Disyllabic enclitic ἐστι(ν) / εἰσι(ν) accent retention after paroxytone or elision [flags=0]
    #   Smyth §183c: after a paroxytone word (acute on penult, unaccented ultima),
    #   and Smyth §187c: after an elided word (apostrophe; ἀλλ’/οὐδ’/οὔτ’ + ἐστι(ν)
    #   are already orthotone ἔστι(ν) in typed_guard), disyllabic enclitic
    #   ἐστι(ν) / εἰσι(ν) retains its ultima acute (later flipped to grave by
    #   Pass 5B-1 if followed by another word).
    # ------------------------------------------------------------------
    def _letter_p4d_cls(ch):
        v = ch.lower()
        if v not in GREEK_VOWELS:
            return b_cons
        return 2 + (AO if v in "αο" else EPS if v == "ε" else LONG if v in "ηω" else IOTA if v == "ι" else UPS)

    p4d_bt = dict(before_cls)
    for i, ch in enumerate(GREEK_LOW):
        cls_val = _letter_p4d_cls(ch)
        for g in (A[i], E[i], DM[i], DE[i], DSE[i], LM[i], LE[i]):
            p4d_bt[g] = cls_val
        for k in range(1, 10):
            p4d_bt[L[k][i]] = cls_val
        for k in range(2, 10):
            p4d_bt[DL[k][i]] = cls_val
    for j, uch in enumerate(GREEK_UP):
        cls_val = _letter_p4d_cls(uch)
        for g in (U[j], UDSE[j]):
            p4d_bt[g] = cls_val
        for k in range(1, 10):
            p4d_bt[UL[k][j]] = cls_val
        for k in range(2, 10):
            p4d_bt[UDL[k][j]] = cls_val
    for pg, (b, d, _) in precomp_to_base_info.items():
        if "\u0301" in d:
            p4d_bt[pg] = ACUTE
        elif "\u0342" in d:
            p4d_bt[pg] = CIRC
        else:
            p4d_bt[pg] = _letter_p4d_cls(b)
    p4d_sp = 10
    for g in (*enclitic_space.values(), *space_glyphs):
        p4d_bt[g] = p4d_sp
    p4d_apos = 11
    for g in apostrophes:
        p4d_bt[g] = p4d_apos
    p4d_extra = 12
    for g in extra_space.values():
        p4d_bt[g] = p4d_extra
    p4d_sub = 13
    p4d_bt[typed["\u0345"]] = p4d_sub
    p4d_bt[BLANK_MARK] = 9

    # Paroxytone backtrack patterns (reading order before enclitic space):
    #   ACUTE + 0..3 consonants + optional typed_sub (for -ᾳ/-ῃ/-ῳ) + 1 unaccented vowel nucleus
    #   + optional non-accent mark (subscript marker or BLANK_MARK) + 0..2 final consonants + space
    paroxytone_bts = []
    for c_mid in range(4):
        for nuc in b_nuclei:
            is_sub_v = nuc in ([b_ao], [b_long])
            sub_opts = ([], [p4d_sub]) if is_sub_v else ([],)
            mark_opts = ([], [9]) if is_sub_v else ([],)
            for opt_sub in sub_opts:
                for opt_mark in mark_opts:
                    for c_end in range(3):
                        if opt_mark and c_end > 0:
                            continue
                        base_fwd = [ACUTE] + [b_cons] * c_mid + opt_sub + nuc + opt_mark + [b_cons] * c_end + [p4d_sp]
                        for extra in range(3):
                            paroxytone_bts.append((base_fwd + [p4d_extra] * extra)[::-1])
    # Smyth §187c: after an elided word (with or without space after apostrophe) for ἐστι(ν)/εἰσι(ν).
    esti_eisi_bts = list(paroxytone_bts) + [[p4d_apos], [p4d_sp, p4d_apos], [p4d_extra, p4d_sp, p4d_apos]]

    add_circ_idx = len(lookups)
    lookups.append(make_mult_lookup({g: [g, circumflex_marker] for g in finals}, flags=0))

    p4d_inp = {}
    def _p4d_cls(g):
        if g not in p4d_inp:
            p4d_inp[g] = len(p4d_inp) + 1
        return p4d_inp[g]

    p4d_la = {mg: 1 for mg in accent_markers}
    p4d_rules = defaultdict(list)
    for form_w, v_pos, acc_pos, act_idx, bts in (
        ("εστι", 0, 3, add_acute_idx, esti_eisi_bts),
        ("εστιν", 0, 3, add_acute_idx, esti_eisi_bts),
        ("εισι", 1, 3, add_acute_idx, esti_eisi_bts),
        ("εισιν", 1, 3, add_acute_idx, esti_eisi_bts),
        # Smyth §183c: disyllabic enclitics after a paroxytone (98.8%–100.0% on train).
        ("τινος", None, 3, add_acute_idx, paroxytone_bts),
        ("τινι", None, 3, add_acute_idx, paroxytone_bts),
        ("τινα", None, 3, add_acute_idx, paroxytone_bts),
        ("τινες", None, 3, add_acute_idx, paroxytone_bts),
        ("τινων", None, 3, add_circ_idx, paroxytone_bts),
        ("τινας", None, 3, add_acute_idx, paroxytone_bts),
        ("ποτε", None, 3, add_acute_idx, paroxytone_bts),
        ("ποθεν", None, 3, add_acute_idx, paroxytone_bts),
        ("φησι", None, 3, add_acute_idx, paroxytone_bts),
        ("φησιν", None, 3, add_acute_idx, paroxytone_bts),
        ("φασι", None, 3, add_acute_idx, paroxytone_bts),
        ("φασιν", None, 3, add_acute_idx, paroxytone_bts),
    ):
        n = len(form_w)
        glyphs = [DL[n][LOW_TO_IDX[form_w[0]]]] + [
            (DE[LOW_TO_IDX[ch]] if idx == n - 1 else DM[LOW_TO_IDX[ch]])
            for idx, ch in enumerate(form_w[1:], 1)
        ]
        seq_g = list(glyphs)
        if v_pos is not None:
            seq_g.insert(v_pos, typed["\u0313"])
            target_idx = acc_pos + 1
        else:
            target_idx = acc_pos
        seq_c = [_p4d_cls(g) for g in seq_g]
        # Never double-accent a vowel-final enclitic that already carries an accent marker.
        if acc_pos == n - 1:
            p4d_rules[seq_c[0]].append(([], seq_c[1:], [1], []))
        for bt in bts:
            p4d_rules[seq_c[0]].append((bt, seq_c[1:], [], [(target_idx, act_idx)]))
    add_main(wrap_extension_lookup(
        build_chunked_chain_subtables(gmap, p4d_inp, p4d_bt, p4d_la, p4d_rules), flags=0
    ))

    # ------------------------------------------------------------------
    # PASS 5B-1: General Ancient Greek Syntactic Grave-Accent Rule [flags=0]
    #   Flips unlocked oxytone acute -> grave before `space + non-enclitic Greek word`
    #   Excludes interrogative τίς/τί, enclitics (SP_ENCL), and punctuation!
    # ------------------------------------------------------------------
    acute_to_grave_map = {}
    for ac, gr in ACUTE_TO_GRAVE.items():
        if ac in diac_to_marker and gr in diac_to_marker:
            acute_to_grave_map[diac_to_marker[ac]] = diac_to_marker[gr]

    grave_flip_idx = len(lookups)
    lookups.append(make_single_lookup(acute_to_grave_map, flags=0))

    # Backtrack classes for τίς/τί exclusion:
    #   1 = iota (DM[ι], DE[ι])
    #   2 = tau word-start of len 2 or 3 (DL2[τ], DL3[τ], UDL2[Τ], UDL3[Τ], L2[τ], L3[τ], UL2[Τ], UL3[Τ])
    idx_iota = LOW_TO_IDX["ι"]
    idx_tau = LOW_TO_IDX["τ"]
    idx_Tau = GREEK_UP.index("Τ")
    p5b_bt = {
        DM[idx_iota]: 1,
        DE[idx_iota]: 1,
        A[idx_iota]: 1,
        E[idx_iota]: 1,
        DL[2][idx_tau]: 2,
        DL[3][idx_tau]: 2,
        L[2][idx_tau]: 2,
        L[3][idx_tau]: 2,
        UDL[2][idx_Tau]: 2,
        UDL[3][idx_Tau]: 2,
        UL[2][idx_Tau]: 2,
        UL[3][idx_Tau]: 2,
    }
    # Lookahead classes:
    #   1 = normal space (NOT SP_ENCL, NOT punctuation!)
    #   2 = next Greek word start (any DL/DSE/L/UDL/UDSE/UL/precomp)
    #   3 = word-end consonant (DE[cons], E[cons])
    #   4 = word-mid consonant (DM[cons], A[cons])
    #   5 = opening square or angle bracket or quotation mark; before a parenthesis, editions keep the acute
    p5b_la = {g: 1 for g in space_glyphs}
    p5b_la.update({cmap[ord(c)]: 5 for c in "[<«‹“‘„\"'†⟨" if ord(c) in cmap})
    for i in range(N):
        for k in range(1, 10):
            p5b_la[L[k][i]] = 2
        for k in range(2, 10):
            p5b_la[DL[k][i]] = 2
        p5b_la[DSE[i]] = 2
        if GREEK_LOW[i] in GREEK_CONSONANTS:
            p5b_la[DE[i]] = 3
            p5b_la[E[i]] = 3
            p5b_la[DM[i]] = 4
            p5b_la[A[i]] = 4
            p5b_la[LE[i]] = 3
            p5b_la[LM[i]] = 4
    for j in range(NU):
        for k in range(1, 10):
            p5b_la[UL[k][j]] = 2
        for k in range(2, 10):
            p5b_la[UDL[k][j]] = 2
        p5b_la[UDSE[j]] = 2
        p5b_la[U[j]] = 2
    for pg in precomp_to_base_info:
        p5b_la[pg] = 2
    for g in (*frozen_start.values(), *frozen_one.values()):
        p5b_la[g] = 2

    p5b_inp = {g: 1 for g in acute_to_grave_map}
    p5b_la[done_elided_sigma] = 3
    p5b_la.update({g: 2 for g in typed.values()})
    p5b_la.update({g: 6 for g in extra_space.values()})
    # τίς / τί never turn grave. Otherwise allow up to two final consonants,
    # extra spaces and (optionally) an opening quote or bracket.
    p5b_rules = {1: [([1, 2], [], [], [])] + [
        ([], [], tail + [1] + [6] * n + quote + [2], [(0, grave_flip_idx)])
        for n in range(8) for tail in ([], [3], [4, 3]) for quote in ([], [5])
    ]}
    st_5b1 = make_chain_fmt2_subtable(gmap, p5b_inp, p5b_bt, p5b_la, p5b_rules, list(acute_to_grave_map.keys()))
    ccmp_main_indices.append(len(lookups))
    lookups.append(wrap_extension_lookup([st_5b1], flags=0))
    print(f"  {'Pass 5B (Syntactic Grave)':26s}: {len(encl_rules[1]):6,} enclitic guards + 3 oxytone grave patterns")

    # ------------------------------------------------------------------
    # PASS 5A: Cleanup — revert all temporary glyphs & enclitic spaces
    # ------------------------------------------------------------------
    # Keep just the missing pitch accent beside a typed mark. This also lets
    # the Dart exporter read the accent as a delta without duplicating a breathing.
    pitch_only = {
        mg: diac_to_marker["".join(m for m in d if m in PITCH_ACCENTS)] or BLANK_MARK
        for d, mg in diac_to_marker.items() if mg
    }
    keep_pitch_idx = len(lookups)
    lookups.append(make_single_lookup(pitch_only))
    add_main(wrap_extension_lookup([make_chain_fmt2_subtable(
        gmap, {g: 1 for g in marker_glyphs}, {g: 1 for g in typed.values()},
        {typed["\u0313"]: 1, typed["\u0314"]: 1},
        {1: [([0, 1], [], [], [(0, keep_pitch_idx)]), ([], [], [1], [(0, keep_pitch_idx)])]},
        marker_glyphs,
    )]))

    cleanup_map = {temp: s for mapping in (enclitic_space, question_space, extra_space) for s, temp in mapping.items()}
    cleanup_map[elided_sigma] = cleanup_map[done_elided_sigma] = A[LOW_TO_IDX["σ"]]
    for i in range(N):
        for g in (E[i], DM[i], DE[i], DSE[i], LM[i], LE[i]):
            cleanup_map[g] = A[i]
        for k in range(1, 10):
            cleanup_map[L[k][i]] = A[i]
        for k in range(2, 10):
            cleanup_map[DL[k][i]] = A[i]
    for j in range(NU):
        cleanup_map[UDSE[j]] = U[j]
        for k in range(1, 10):
            cleanup_map[UL[k][j]] = U[j]
        for k in range(2, 10):
            cleanup_map[UDL[k][j]] = U[j]
    ccmp_main_indices.append(len(lookups))
    lookups.append(make_single_lookup(cleanup_map, flags=0))

    thaw_map = {}
    for mapping in (frozen, frozen_start, frozen_end, frozen_one):
        thaw_map.update({v: k for k, v in mapping.items()})
    add_keep(make_single_lookup(thaw_map, flags=0))

    # For ss06 only: the acute in place of every added grave
    no_grave_idx = len(lookups)
    lookups.append(make_single_lookup(
        {
            mg: diac_to_marker[d.removeprefix(LOCK_PREFIX).replace("\u0300", "\u0301")]
            for d, mg in diac_to_marker.items() if "\u0300" in d
        },
        flags=0,
    ))

    # ------------------------------------------------------------------
    # PASS 5C: Compose [nominal_base, marker] -> native GentiumPlus precomposed polytonic glyph!
    # ------------------------------------------------------------------
    lig_map = defaultdict(list)
    used_precomp_glyphs = []
    for base_ch in GREEK_LOW + GREEK_UP:
        bg = cmap[ord(base_ch)]
        for d, mg in diac_to_marker.items():
            if not d or not mg:
                continue
            real_d = d[len(LOCK_PREFIX):] if d.startswith(LOCK_PREFIX) else d
            comp = compose_greek_char(base_ch, real_d)
            if len(comp) == 1 and ord(comp) in cmap:
                target_g = cmap[ord(comp)]
                lig_map[bg].append(([mg], target_g))
                used_precomp_glyphs.append(target_g)
    ccmp_main_indices.append(len(lookups))
    lookups.append(make_lig_lookup(lig_map, flags=0))

    # Reattach the typed mark to the vowel after ordinary composition.
    # Putting the manual mark first keeps any dropped automatic mark outside this pair.
    restore = defaultdict(list)
    for g, (b, d, _) in precomp_to_base_info.items():
        if d not in typed:
            continue
        base = cmap[ord(b)]
        restore[typed[d]].append(([base], g))
        for pitch in PITCH_ACCENTS:
            accented_base = compose_greek_char(b, pitch)
            combined = compose_greek_char(b, d + pitch)
            if len(accented_base) == 1 and ord(accented_base) in cmap:
                target = cmap.get(ord(combined), g) if len(combined) == 1 else g
                restore[typed[d]].append(([cmap[ord(accented_base)]], target))
            elif len(combined) == 1 and ord(combined) in cmap:
                # Capital Ω + circumflex has no precomposed intermediate,
                # but the complete Ω + smooth + circumflex (Ὦ) does.
                restore[typed[d]].append(([base, diac_to_marker[pitch]], cmap[ord(combined)]))
    grave_marker = diac_to_marker["\u0300"]
    for a, b in precomp_proc_pairs:
        restore[cmap[ord(a)]].append(([acute_marker], cmap[ord(b)]))
    restore[cmap[ord("ἰ")]].append(([circumflex_marker], cmap[ord("ἶ")]))
    for a, _, gr_b in rel_precomp_pairs:
        restore[cmap[ord(a)]].append(([grave_marker], cmap[ord(gr_b)]))
    ccmp_main_indices.append(len(lookups))
    lookups.append(make_lig_lookup(restore))

    # Strip any unmatched stray marker glyph (e.g. invalid combo on a consonant) -> blank
    stray_map = {mg: BLANK_MARK for mg in marker_glyphs}
    ccmp_main_indices.append(len(lookups))
    lookups.append(make_single_lookup(stray_map, flags=0))

    # Prepend our lookups to GentiumPlus's GSUB table
    gsub = font["GSUB"].table
    offset = len(lookups)
    shift_gsub_lookups(gsub, offset)
    gsub.LookupList.Lookup = lookups + gsub.LookupList.Lookup

    for fr in gsub.FeatureList.FeatureRecord:
        if fr.FeatureTag == "ccmp":
            fr.Feature.LookupListIndex = ccmp_main_indices + fr.Feature.LookupListIndex

    # ------------------------------------------------------------------
    # Stylistic Sets (ss02, ss03 and ss06 are not taken by GentiumPlus, unlike ss01/04/05/07/11/12):
    #   ss02: Breathings & Iota Subscript Only (strips pitch accents: acute/grave/circumflex)
    #   ss03: Raw Unaccented Greek (strips ALL polytonic diacritics back to bare letters)
    #   ss06: Acute in place of every added grave, for texts without punctuation, where the font cannot
    #         know whether a word stands before a pause
    # ------------------------------------------------------------------
    ss02_map = {}
    ss03_map = {}
    for pg, (b, d, _) in precomp_to_base_info.items():
        # ss03: bare base letter
        ss03_map[pg] = cmap[ord(b)]
        # ss02: strip acute/grave/circumflex, keep diaeresis + breathing + iota subscript
        d_no_acc = "".join(c for c in d if c not in ("\u0300", "\u0301", "\u0342"))
        if d_no_acc != d:
            comp = compose_greek_char(b, d_no_acc)
            if len(comp) == 1 and ord(comp) in cmap:
                ss02_map[pg] = cmap[ord(comp)]
            else:
                ss02_map[pg] = cmap[ord(b)]
    # Also hide standalone combining marks in ss02 / ss03
    for cp in (0x0300, 0x0301, 0x0342):
        if cp in cmap:
            ss02_map[cmap[cp]] = BLANK_MARK
    for cp in (0x0300, 0x0301, 0x0308, 0x0313, 0x0314, 0x0342, 0x0345):
        if cp in cmap:
            ss03_map[cmap[cp]] = BLANK_MARK

    ss02_idx = len(gsub.LookupList.Lookup)
    gsub.LookupList.Lookup.append(make_single_lookup(ss02_map, flags=0))
    ss03_idx = len(gsub.LookupList.Lookup)
    gsub.LookupList.Lookup.append(make_single_lookup(ss03_map, flags=0))

    def add_feature_record(tag: str, lk_indices: list):
        fr = ot.FeatureRecord()
        fr.FeatureTag = tag
        fr.Feature = ot.Feature()
        fr.Feature.FeatureParams = None
        fr.Feature.LookupListIndex = lk_indices
        fr.Feature.LookupCount = len(lk_indices)
        f_idx = len(gsub.FeatureList.FeatureRecord)
        gsub.FeatureList.FeatureRecord.append(fr)
        gsub.FeatureList.FeatureCount = len(gsub.FeatureList.FeatureRecord)
        for sr in gsub.ScriptList.ScriptRecord:
            if sr.Script.DefaultLangSys:
                sr.Script.DefaultLangSys.FeatureIndex.append(f_idx)
                sr.Script.DefaultLangSys.FeatureCount = len(sr.Script.DefaultLangSys.FeatureIndex)
            for lr in sr.Script.LangSysRecord:
                lr.LangSys.FeatureIndex.append(f_idx)
                lr.LangSys.FeatureCount = len(lr.LangSys.FeatureIndex)

    add_feature_record("ss02", [ss02_idx])
    add_feature_record("ss03", [ss03_idx])
    add_feature_record("ss06", [no_grave_idx])
    add_feature_record("ss08", keep_indices)
    gsub.LookupList.LookupCount = len(gsub.LookupList.Lookup)

    # Composite-split COLR/CPAL palettes on ALL precomposed Greek glyphs!
    add_greek_colr_palettes(font, base_letter_glyph_set, list(precomp_to_base_info.keys()))
    set_font_metadata(font, family)

    if "DSIG" in font:
        del font["DSIG"]

    out_ttf.parent.mkdir(parents=True, exist_ok=True)
    font.flavor = None
    finalize_font(font, "greek")
    font.save(out_ttf)
    ttf_kb = out_ttf.stat().st_size / 1024

    return len(font.getGlyphOrder()), len(gsub.LookupList.Lookup), total_rules, ttf_kb


def compile_font(base_font_path: Path, model: dict, out_ttf: Path, out_woff2: Path, family: str = "Polytonic Gentium"):
    # Release the compiler's contextual rules before allocating Brotli buffers.
    import gc
    t0 = time.time()
    glyph_count, lookup_count, total_rules, ttf_kb = _compile_ttf(base_font_path, model, out_ttf, family)
    gc.collect()
    # The compiled tables are taken over as they are; packing GSUB a second time would take a minute more.
    packed = TTFont(out_ttf, lazy=True, recalcTimestamp=False)
    packed.flavor = "woff2"
    packed.save(out_woff2)
    woff2_kb = out_woff2.stat().st_size / 1024

    print(
        f"Built {out_ttf.name} ({ttf_kb:,.1f} KB) and {out_woff2.name} ({woff2_kb:,.1f} KB) "
        f"with {glyph_count:,} glyphs, {lookup_count} GSUB lookups, "
        f"{total_rules:,} compiled rules in {time.time() - t0:.1f}s!"
    )
    return {
        "ttf_kb": round(ttf_kb, 1),
        "woff2_kb": round(woff2_kb, 1),
        "glyphs": glyph_count,
        "lookups": lookup_count,
        "rules": total_rules,
        "diac_classes": len(model["diac_classes"]),
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sblgnt", type=Path, default=Path("data/sblgnt_verses.tsv"))
    ap.add_argument("--byzantine", type=Path, default=Path("data/greek_byzantine_nt.tsv"))
    ap.add_argument("--lxx", type=Path, default=Path("data/greek_lxx_train.txt"))
    ap.add_argument("--perseus", type=Path, default=Path("data/greek_perseus_train.txt"))
    ap.add_argument("--ud-perseus", type=Path, default=Path("data/greek_ud_perseus_train.txt"))
    ap.add_argument("--ud-proiel", type=Path, default=Path("data/greek_ud_proiel_train.txt"))
    ap.add_argument("--base-font", type=Path, default=Path("base/GentiumPlus-Regular.ttf"))
    ap.add_argument("--out-ttf", type=Path, default=Path("dist/PolytonicGentium.ttf"))
    ap.add_argument("--out-woff2", type=Path, default=Path("dist/PolytonicGentium.woff2"))
    ap.add_argument("--lex-k", type=int, default=180000)
    ap.add_argument("--prev-bi", type=int, default=32000)
    ap.add_argument("--next-bi", type=int, default=22000)
    ap.add_argument("--char-min-gain", type=int, default=4)
    ap.add_argument("--no-exact-sblgnt", action="store_true")
    ap.add_argument("--cache", type=Path, default=Path("data/greek_model_cache.pkl"))
    ap.add_argument("--retrain", action="store_true")
    args = ap.parse_args()

    train_paths = [
        ("LXX Swete", args.lxx, 1.0),
        ("Perseus Classical", args.perseus, 1.0),
        ("UD Perseus train", args.ud_perseus, 1.0),
        ("UD PROIEL train", args.ud_proiel, 1.0),
    ]
    cache_key = (
        "grk_v6", str(args.sblgnt), str(args.byzantine), [(l, str(p), w) for l, p, w in train_paths],
        args.lex_k, args.prev_bi, args.next_bi, args.char_min_gain, not args.no_exact_sblgnt,
    )
    model = None
    if args.cache.exists() and not args.retrain:
        with args.cache.open("rb") as f:
            cached = pickle.load(f)
        if cached.get("key") == cache_key:
            model = cached["model"]
            print(f"Loaded cached Greek model from {args.cache}")
    if model is None:
        model = train_model(
            args.sblgnt,
            train_paths,
            lex_top_k=args.lex_k,
            max_prev_bi=args.prev_bi,
            max_next_bi=args.next_bi,
            char_min_gain=args.char_min_gain,
            include_exact_sblgnt=not args.no_exact_sblgnt,
            byzantine_tsv=args.byzantine,
        )
        args.cache.parent.mkdir(parents=True, exist_ok=True)
        with args.cache.open("wb") as f:
            pickle.dump({"key": cache_key, "model": model}, f)
    compile_font(args.base_font, model, args.out_ttf, args.out_woff2)


if __name__ == "__main__":
    main()
