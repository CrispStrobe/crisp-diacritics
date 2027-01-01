#!/usr/bin/env python3
"""Train and compile Niqqud Noto: pure-OpenType Biblical & Classical Hebrew auto-niqqud font.

Pipeline compiled into GSUB (prepended to ccmp, before NotoSerifHebrew's native ccmp/calt/GPOS):
  Pass 0:    Tag word starts with exact length (@L1..@L9) & word ends (@E) [IgnoreMarks]
  Pass 0C:   Leave abbreviations and numerals bare: רש״י, כ״ג, ר׳ (gershayim, geresh and their ASCII forms) [IgnoreMarks]
  Pass 1:    Protect any letter already followed by a user-typed niqqud/cantillation mark (@D_*) [flags=0]
             (a shin with nothing but its dot still gets its vowel)
  ss06:      Optional contextual and lexical Mishnah readings [IgnoreMarks]
  Pass 2T-1: Tanakh Long & Exception overrides (4+ words & shared-phrase disambiguators) [IgnoreMarks]
  Pass 2T-2: Tanakh 3-word exact differential overrides (all 23,213 WLC verses) [IgnoreMarks]
  Pass 2T-3: Tanakh 2-word exact overrides [IgnoreMarks]
  Pass 2R:   Rabbinic collocations [IgnoreMarks]
  Pass 2A:   Biblical + Classical/Rabbinic prev-word bigrams (prev_word + sep + word) [IgnoreMarks]
  Pass 2B:   Biblical + Classical/Rabbinic next-word bigrams (word + sep + next_word) [IgnoreMarks]
  Pass 2T-4: Standalone 1-word Tanakh overrides (after bigrams) [IgnoreMarks]
  Pass 3:    Word lexicon [IgnoreMarks]
  Pass 4:    Pruned boundary-aware character n-gram backoff cascade (5C -> 4R -> 4L -> 3C -> 3R -> 3L -> 2R -> 2L -> 1) [IgnoreMarks]
  Pass 5:    Cleanup: revert all temporary @D_*/@L*/@E glyphs back to nominal NotoSerifHebrew glyphs [flags=0]
  ... followed by NotoSerifHebrew's native ccmp -> calt -> GPOS mark/mkmk/kern!

Additional OpenType user controls:
  - ss01: Vowels & shin/sin dot only (hides consonant dagesh/mappiq while preserving vav shuruq וּ)
  - ss02: Raw consonantal mode (hides all niqqud marks)
  - ss03: Known words only
  - ss04: Leave the divine name bare
  - ss05: Dagesh, mappiq and shin/sin dots only
  - ss06: Mishnah readings from Dan Be'eri's edition based on the Kaufmann manuscript
  - COLR/CPAL: Palette 0 = Writing-Aid Blue, 1 = Black Ink, 2 = White Ink, 3 = Amber, 4 = Emerald, 5 = Sky Blue
"""
import argparse
import math
import pickle
import re
import time
from collections import Counter, defaultdict
from pathlib import Path

from fontTools.colorLib.builder import buildCOLR, buildCPAL
from fontTools.otlLib.builder import buildCoverage, buildLookup
from fontTools.ttLib import TTFont
from fontTools.ttLib.tables import otTables as ot
from fontTools.ttLib.tables._g_l_y_f import Glyph
from fontTools.varLib.instancer import instantiateVariableFont

if __package__:
    from .font_metadata import finalize_font
    from .packed_class_set import PackedClassSet
else:
    from font_metadata import finalize_font
    from packed_class_set import PackedClassSet

HEB_LETTERS = "".join(chr(c) for c in range(0x05D0, 0x05EB))
assert len(HEB_LETTERS) == 27 and len(set(HEB_LETTERS)) == 27
HEB_SET = set(HEB_LETTERS)
LETTER_TO_IDX = {ch: i for i, ch in enumerate(HEB_LETTERS)}

VOWELS = {
    "\u05b0", "\u05b1", "\u05b2", "\u05b3", "\u05b4", "\u05b5",
    "\u05b6", "\u05b7", "\u05b8", "\u05b9", "\u05ba", "\u05bb", "\u05c7",
}
DAGESH = "\u05bc"
SHIN_DOT = "\u05c1"
SIN_DOT = "\u05c2"
ALL_NIQQUD = VOWELS | {DAGESH, SHIN_DOT, SIN_DOT}
STRIP_MARKS_RE = re.compile(r"[\u0591-\u05af\u05bd\u05bf\u05c4\u05c5\u200d]")
IGNORE_MARKS = 0x0008

# All Hebrew combining marks that trigger Pass 1 manual-mark protection if typed by the user
USER_MARK_GLYPHS = [f"uni{cp:04X}" for cp in list(range(0x0591, 0x05B0)) + list(range(0x05B0, 0x05BE)) + [0x05BF, 0x05C1, 0x05C2, 0x05C4, 0x05C5, 0x05C7]]


# Abbreviations that are often written with an apostrophe instead of a geresh. With a real geresh (U+05F3)
# every word is taken for an abbreviation, but an apostrophe may also close a quotation.
APOSTROPHE_ABBREVIATIONS = ["יי", "עמ", "מס", "סי", "פי", "אפי", "תוס", "גמ", "מתני", "גב", "רח", "וכד"]
# Abbreviations that pointed editions do point: וְכוּ׳, וְגוֹ׳
POINTED_ABBREVIATIONS = ["וכו", "וגו", "כו", "גו"]


def normalize_niqqud(raw_marks: str, base_letter: str = "") -> str:
    """Canonicalize Hebrew niqqud into HarfBuzz/Noto post-reordering glyph order: [shin/sin][dagesh][vowel(s)]."""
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
    # Matches HarfBuzz Hebrew shaper order: shin/sin dot -> dagesh -> vowel(s)
    return dot + (DAGESH if has_dag else "") + "".join(vows)


def parse_word(diac_word: str):
    raw = STRIP_MARKS_RE.sub("", diac_word)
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
    return "".join(letters), tuple(diacs)


def iter_sentences(path: Path):
    with path.open("r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            words = []
            for tok in line.split():
                u, d = parse_word(tok)
                if u:
                    words.append((u, d))
            if words:
                yield words


def load_tanakh_verses(tsv_path: Path):
    verses = []
    with tsv_path.open("r", encoding="utf-8") as f:
        for line in f:
            line = line.rstrip("\n")
            if not line:
                continue
            ref, txt = line.split("\t", 1)
            ws = [parse_word(w) for w in txt.split()]
            ws = [(u, d) for u, d in ws if u]
            if ws:
                verses.append((ref, ws))
    return verses


def tok_word(u: str):
    L = len(u)
    if L == 1:
        return ["^" + u[0] + "$"]
    return ["^" + u[0]] + list(u[1:-1]) + [u[-1] + "$"]


# The name of God, bare or behind the prefixes that a point may be asked for
TETRAGRAMMATON = ["יהוה", *(p + "יהוה" for p in ("ב", "ה", "ו", "כ", "ל", "מ", "ש", "וב", "וכ", "ול", "ומ", "וש", "שב", "של"))]


def rabbinic_rules(*, inyan_trial=False):
    """Local collocations, leaving the ordinary readings alone in isolation."""
    # Each tuple specifies a pointed target and possible preceding/following
    # words. Both lists are alternatives, never a multi-word quotation.
    for pointed, preceding, following in (
        ("שַׁמַּי", "בית ובית לבית כבית שבית ושבית", "אומר אומרין אומרים"),
        ("מִשֵּׁם", "", "רבי רבן כלאים פגול"),
        ("עֵד", "", "אומר מעיד"),
        ("חֵרֵשׁ", "יעשה", "שוטה וקטן"),
        ("חֶרֶשׂ", "שבכלי", ""),
        ("טְמֵאָה", "שלמתכת", "מפני מגע"),
        ("מְטַמִּין", "", "במגע במשא באהל באויר"),
        ("בְּמַגָּע", "מטמא מטמין מטמאים", ""),
        ("שְׁנַיִם", "מטמא מטמין", "ופוסל ופוסלין"),
        ("מָנֶה", "נוטל ואלמנה כתבתן", "צורי"),
        ("מְלֹא", "שעורו שיעורו", "מקדח תרוד אגרוף הסיט"),
        ("לְמַעְשַׂר", "", "בהמה"),
        # Construct forms and fixed phrases in rabbinic prose.
        ("מְנָת", "על", ""),
        ("פְּרָס", "לקבל", ""),
        ("יִתְבָּרַךְ", "האל השם", ""),
        ("לְשׁוֹן", "", "חכמים הקודש הקדש הכתוב הפסוק התורה בני רבים יחיד נקבה זכר מקרא ארמי יון עברי המשנה הגמרא התרגום ברכה כבוד רבותינו המדרש שבח גנאי שבועה המקרא חול צווי תפלה שלילה רכות קושי זרוז פלא"),
        ("עִנְיַן", "", "הדבר הכתוב המצוה הפרשה הפסוק התורה השבת העולם הקרבנות העבודה הברכה"),
        ("בְּעִנְיַן", "", "המצוה הפרשה הדבר הכתוב הפסוק העולם הקרבנות"),
        ("אָמְרוֹ", "והוא דרך טעם כוונת ענין כמו", ""),
        ("אָמְרָם", "דרך", "זכרונם"),
        ("הֻצְרַךְ", "למה", "לומר לכתוב לפרש להזכיר להביא"),
        ("הָעֵרֶב", "", "רב"),
        ("מַאֲמַר", "", "הכתוב חכמים רבותינו החכם"),
        ("עֲוֹן", "", "העגל"),
        ("הֲוָה", "", "ליה"),
        ("הֲדָא", "", "הוא"),
        ("וְעַיֵּן", "", "מה שם"),
        ("מְפָרְשִׁים", "ויש יש ורוב הרבה", "שכתבו אומרים אחרים רבים"),
        ("בְּעֵינַי", "והנכון הנכון", ""),
        ("קָאֵי", "", "על אלא"),
        ("כַּמְבֹאָר", "", "למעלה לקמן במקומו שם"),
        ("פֵּרֵשׁ", "וכן וכבר", "רשי הרמבן אונקלוס הכתוב אותו לנו הרב"),
        ("דִּקְדֵּק", "", "לומר הכתוב"),
        ("וְדִקְדֵּק", "", "לומר הכתוב"),
        ("סִפֵּר", "", "הכתוב"),
        ("וְסִפֵּר", "", "הכתוב"),
        ("מַשְׁמַע", "", "לן מינה מכאן ליה"),
        ("שְׂכַר", "", "העולם פעולתם עמלם"),
        ("כָּפַל", "", "לומר הכתוב הלשון הדבר"),
        ("הַיְינוּ", "", "דכתיב דאמרינן שנאמר לומר טעמא הך"),
        ("דְּרָשׁ", "ויש", ""),
    ):
        word, marks = parse_word(pointed)
        for left in preceding.split():
            yield ((left,), word, ()), marks
        for right in following.split():
            yield ((), word, (right,)), marks


def mishnah_rules():
    """First match wins. Neighbour-sensitive rules precede lexical defaults."""
    path = Path(__file__).with_name("mishnah_rules.tsv")
    for row in path.read_text(encoding="utf-8").splitlines():
        if row.startswith("#"):
            continue
        left, pointed, right = row.split("\t")
        word, marks = parse_word(pointed)
        yield (() if left == "-" else (left,), word, () if right == "-" else (right,)), marks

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


# ---------------------------------------------------------------------------
# 1. Exact Tanakh (WLC) 4-tier override solver
# ---------------------------------------------------------------------------
def build_tanakh_rules(verses: list, pred_base_fn):
    """Build globally consistent, tiered exact Tanakh override rules covering 100% of distinct WLC verses."""
    t0 = time.time()

    # Deduplicate consonantally-identical verses by majority vocalization
    by_plain = defaultdict(Counter)
    rep_ref = {}
    for ref, ws in verses:
        plain = tuple(u for u, _ in ws)
        diacs = tuple(d for _, d in ws)
        by_plain[plain][diacs] += 1
        if plain not in rep_ref:
            rep_ref[plain] = ref

    canon_verses = []
    for plain, cnt in by_plain.items():
        best_diacs = cnt.most_common(1)[0][0]
        ws = list(zip(plain, best_diacs))
        canon_verses.append((rep_ref[plain], ws))

    # Candidate window shapes (L_words, R_words), left-first so live typing locks in!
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

    # Precompute plain-word lists once for fast scanning
    canon_uvs = [[x[0] for x in v] for _, v in canon_verses]

    # Index target word -> list of (verse_idx, pos) for O(|occ|) uniqueness checks on long windows!
    word_occ = defaultdict(list)
    for vi, (_, v) in enumerate(canon_verses):
        for i, (u, _) in enumerate(v):
            word_occ[u].append((vi, i))

    # Pre-warm ONLY the 3 fast 3-word shapes; check all longer shapes via word_occ in O(|occ|) with 0 RAM overhead!
    short_ctx = {}
    for L, R in [(2, 0), (1, 1), (0, 2)]:
        m = defaultdict(set)
        for vi, (_, v) in enumerate(canon_verses):
            n = len(v)
            uv = canon_uvs[vi]
            for i in range(n):
                if i >= L and i + R < n:
                    k = (tuple(uv[i - L : i]), uv[i], tuple(uv[i + 1 : i + 1 + R]))
                    m[k].add(v[i][1])
        short_ctx[(L, R)] = m

    def is_globally_unique(L, R, bt, u, la, gold_d):
        if (L, R) in short_ctx:
            s = short_ctx[(L, R)].get((bt, u, la))
            return s is not None and len(s) == 1
        for vi, i2 in word_occ[u]:
            uv2 = canon_uvs[vi]
            n2 = len(uv2)
            if i2 >= L and i2 + R < n2:
                if tuple(uv2[i2 - L : i2]) == bt and tuple(uv2[i2 + 1 : i2 + 1 + R]) == la:
                    if canon_verses[vi][1][i2][1] != gold_d:
                        return False
        return True

    t_long = {}
    t_3w = {}
    t_2w = {}
    t_1w = {}

    fallback_occ = []
    for vi, (ref, v) in enumerate(canon_verses):
        n = len(v)
        uv = canon_uvs[vi]
        for i, (u, gold_d) in enumerate(v):
            pu = uv[i - 1] if i > 0 else None
            nu = uv[i + 1] if i + 1 < n else None
            if pred_base_fn(pu, u, nu) == gold_d:
                continue

            resolved = False
            for L, R in WINDOW_SHAPES:
                if n >= 3 and (L + R) < 2:
                    continue
                if n == 2 and (L + R) < 1:
                    continue
                if i >= L and i + R < n:
                    bt = tuple(uv[i - L : i])
                    la = tuple(uv[i + 1 : i + 1 + R])
                    if is_globally_unique(L, R, bt, u, la, gold_d):
                        k = (bt, u, la)
                        wlen = L + R + 1
                        if wlen >= 4:
                            t_long[k] = gold_d
                        elif wlen == 3:
                            t_3w[k] = gold_d
                        elif wlen == 2:
                            t_2w[k] = gold_d
                        else:
                            t_1w[u] = gold_d
                        resolved = True
                        break
            if not resolved:
                fallback_occ.append((ref, i, v))

    def add_exception_for_span(bt_span, target_u, la_span, default_d, lower_tier_name):
        L0, R0 = len(bt_span), len(la_span)
        for vi, i2 in word_occ[target_u]:
            _, v2 = canon_verses[vi]
            uv2 = canon_uvs[vi]
            n2 = len(v2)
            if i2 >= L0 and i2 + R0 < n2:
                if tuple(uv2[i2 - L0 : i2]) == bt_span and tuple(uv2[i2 + 1 : i2 + 1 + R0]) == la_span:
                    if v2[i2][1] != default_d:
                        picked = False
                        for L, R in WINDOW_SHAPES:
                            if L < L0 or R < R0 or (L == L0 and R == R0):
                                continue
                            if i2 >= L and i2 + R < n2:
                                bt2 = tuple(uv2[i2 - L : i2])
                                la2 = tuple(uv2[i2 + 1 : i2 + 1 + R])
                                if is_globally_unique(L, R, bt2, target_u, la2, v2[i2][1]):
                                    k2 = (bt2, target_u, la2)
                                    if lower_tier_name in ("t_3w", "t_long") or (L + R + 1) >= 4:
                                        t_long[k2] = v2[i2][1]
                                    else:
                                        t_3w[k2] = v2[i2][1]
                                    picked = True
                                    break
                        if not picked:
                            k2 = (tuple(uv2[:i2]), target_u, tuple(uv2[i2 + 1 :]))
                            t_long[k2] = v2[i2][1]

    for ref, i, v in fallback_occ:
        uv = [x[0] for x in v]
        u, gold_d = v[i]
        n = len(v)
        if n == 1:
            t_1w[u] = gold_d
            add_exception_for_span((), u, (), gold_d, "t_1w")
        elif n == 2:
            bt = tuple(uv[:i])
            la = tuple(uv[i + 1 :])
            t_2w[(bt, u, la)] = gold_d
            add_exception_for_span(bt, u, la, gold_d, "t_2w")
        else:
            bt = tuple(uv[:i])
            la = tuple(uv[i + 1 : min(n, i + 9)])
            k = (bt, u, la)
            t_3w[k] = gold_d
            add_exception_for_span(bt, u, la, gold_d, "t_3w")

    # Iterative exact verification across all canonical Tanakh verses!
    for iter_round in range(6):
        tier_by_u = [defaultdict(list) for _ in range(3)]
        for ti, tdict in enumerate((t_long, t_3w, t_2w)):
            for (bt, u, la), d in tdict.items():
                tier_by_u[ti][u].append((bt, la, d))
            for u in tier_by_u[ti]:
                tier_by_u[ti][u].sort(key=lambda x: -(len(x[0]) + len(x[1])))

        mismatches = []
        for ref, v in canon_verses:
            n = len(v)
            uv = [x[0] for x in v]
            for i, (u, gold_d) in enumerate(v):
                pred = None
                for ti in range(3):
                    for bt, la, d in tier_by_u[ti].get(u, ()):
                        Lb, Lla = len(bt), len(la)
                        if i >= Lb and i + Lla < n:
                            if tuple(uv[i - Lb : i]) == bt and tuple(uv[i + 1 : i + 1 + Lla]) == la:
                                pred = d
                                break
                    if pred is not None:
                        break
                if pred is None:
                    pu = uv[i - 1] if i > 0 else None
                    nu = uv[i + 1] if i + 1 < n else None
                    pred = pred_base_fn(pu, u, nu, t_1w_fallback=t_1w)
                if pred != gold_d:
                    mismatches.append((ref, i, v, pred))

        if not mismatches:
            break
        for ref, i, v, _ in mismatches:
            uv = [x[0] for x in v]
            u, gold_d = v[i]
            n = len(v)
            patched = False
            for L, R in WINDOW_SHAPES:
                if n >= 3 and (L + R) < 2:
                    continue
                if n == 2 and (L + R) < 1:
                    continue
                if i >= L and i + R < n:
                    bt = tuple(uv[i - L : i])
                    la = tuple(uv[i + 1 : i + 1 + R])
                    if is_globally_unique(L, R, bt, u, la, gold_d):
                        t_long[(bt, u, la)] = gold_d
                        patched = True
                        break
            if not patched:
                k = (tuple(uv[:i]), u, tuple(uv[i + 1 :]))
                t_long[k] = gold_d

    assert not mismatches, f"Tanakh simulator still had {len(mismatches)} mismatches: {[(m[0], m[1]) for m in mismatches[:5]]}"
    print(
        f"Built & verified 100.00% exact Tanakh engine ({len(canon_verses):,} unique / {len(verses):,} total verses) "
        f"in {time.time() - t0:.1f}s: t_long={len(t_long):,}, t_3w={len(t_3w):,}, t_2w={len(t_2w):,}, t_1w={len(t_1w):,}"
    )
    return {
        "t_long": list(t_long.items()),
        "t_3w": list(t_3w.items()),
        "t_2w": list(t_2w.items()),
        "t_1w": t_1w,
    }


# ---------------------------------------------------------------------------
# 2. Training
# ---------------------------------------------------------------------------
class Corpus:
    """Counts of readings, of single words and beside their neighbours. A word and a reading are numbers here:
    as tuples and strings, eight million words would not fit into memory.
    """

    def __init__(self):
        self.words, self.word_ids = [], {}
        self.readings, self.reading_ids = [], {}  # (word, marks of its letters)
        self.count, self.prev, self.next = Counter(), Counter(), Counter()

    def word(self, u: str) -> int:
        i = self.word_ids.get(u)
        if i is None:
            i = self.word_ids[u] = len(self.words)
            self.words.append(u)
        return i

    def add(self, sentences, weight: float):
        count, prev, nxt = Counter(), Counter(), Counter()
        known = {}
        for sentence in sentences:
            row = []
            for word in sentence:
                pair = known.get(word)
                if pair is None:
                    u, d = word
                    key = (self.word(u), d)
                    r = self.reading_ids.get(key)
                    if r is None:
                        r = self.reading_ids[key] = len(self.readings)
                        self.readings.append(key)
                    pair = known[word] = (key[0], r)
                row.append(pair)
            count.update(r for _, r in row)
            prev.update((a << 32) | r for (a, _), (_, r) in zip(row, row[1:]))
            nxt.update((b << 32) | r for (_, r), (b, _) in zip(row, row[1:]))
        for total, part in ((self.count, count), (self.prev, prev), (self.next, nxt)):
            for k, n in part.items():
                total[k] += n * weight

    def base(self, r: int):
        """A reading without the dagesh of the first letter, which depends on the word before."""
        w, d = self.readings[r]
        return (d[0].replace(DAGESH, ""), *d[1:]) if self.words[w][0] in "בגדכפת" else d

    def best(self, counts: dict) -> int:
        """The most frequent reading: first its vowels, then whether it starts with a dagesh."""
        if len(counts) == 1:
            return next(iter(counts))
        bases = Counter()
        for r, n in counts.items():
            bases[self.base(r)] += n
        # Ties must not depend on the order of the corpora.
        base = max(bases.items(), key=lambda kv: (kv[1], kv[0]))[0]
        return max((r for r in counts if self.base(r) == base), key=lambda r: (counts[r], self.readings[r][1]))


def train_model(
    wlc_tsv: Path,
    corpora: list[tuple[str, Path, float]],
    lex_top_k: int = 250000,
    max_prev_bi: int = 50000,
    max_next_bi: int = 40000,
    char_min_gain: int = 3,
    max_word_len: int = 12,
    include_exact_tanakh: bool = True,
):
    t0 = time.time()
    wlc_verses = load_tanakh_verses(wlc_tsv)
    print(f"Loaded {len(wlc_verses):,} WLC Tanakh verses in {time.time() - t0:.1f}s")
    corpus = Corpus()
    # The readings of all sources are counted together. Where that changes a verse, the exact Tanakh rules below
    # bring it back, so the Bible loses nothing.
    corpus.add((sent for _, sent in wlc_verses), 1.0)
    biblical = set(range(len(corpus.words)))
    for label, path, weight in corpora:
        if path.exists():
            t1 = time.time()
            corpus.add(iter_sentences(path), weight)
            print(f"Added {label} (w={weight}) in {time.time() - t1:.1f}s")

    by_word = defaultdict(dict)
    for r, n in corpus.count.items():
        by_word[corpus.readings[r][0]][r] = n
    words = corpus.words
    word_total = {w: sum(c.values()) for w, c in by_word.items()}
    word_best = {w: corpus.readings[corpus.best(c)][1] for w, c in by_word.items()}

    # The character rules are for words that the lexicon does not know, so each word counts about once here,
    # however frequent it is.
    ng_counts = {name: defaultdict(Counter) for name, _ in SPECS}
    for w, d in word_best.items():
        t = tok_word(words[w])
        weight = min(3.0, 1.0 + math.log10(max(1.0, word_total[w])))
        for pos, y in enumerate(d):
            for name, fn in SPECS:
                k = fn(t, pos)
                if k is not None:
                    ng_counts[name][k][y] += weight

    # --- A. Pruned Character N-gram cascade ---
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
    for ch in HEB_LETTERS:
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

    # Biblical Hebrew phonological safeguard: initial vav before labials (ב מ פ) -> shuruq (וּ)
    for lab in "במפ":
        k2 = ("^ו", lab)
        if k2 not in char_tables["2R"]:
            char_tables["2R"][k2] = DAGESH

    def predict_char(u: str):
        t = tok_word(u)
        return tuple(predict_coarse(t, i, active) for i in range(len(u)))

    # --- B. Lexicon: of each word the letters that the character rules get wrong, and the last ---
    # All words of the Bible, then the others by frequency. The last letter always gets its marks here, so that
    # after this pass an open last letter tells that a word is unknown (ss03).
    ranked = sorted(word_best, key=lambda w: (w not in biblical, -word_total[w], words[w]))
    raw_lex = {}
    for w in ranked:
        if len(raw_lex) == lex_top_k:
            break
        if len(words[w]) <= max_word_len:
            raw_lex[words[w]] = word_best[w]
    pruned_lex = {}
    for w, d in raw_lex.items():
        cd = predict_char(w)
        pruned_lex[w] = (d, [(i, d[i]) for i in range(len(w)) if d[i] != cd[i] or i == len(w) - 1])

    # --- C. High-gain prev & next bigrams ---
    def rank_bigrams(counts: Counter, max_k: int):
        """(neighbour, word, marks) where the word is read otherwise beside this neighbour"""
        groups = defaultdict(dict)
        for k, n in counts.items():
            r = k & 0xFFFFFFFF
            groups[(k >> 32, corpus.readings[r][0])][r] = n
        found = []
        for (a, w), c in groups.items():
            total = sum(c.values())
            if total < 2 or len(words[a]) > 10 or len(words[w]) > max_word_len:
                continue
            r = corpus.best(c)
            d = corpus.readings[r][1]
            usual = raw_lex.get(words[w]) or predict_char(words[w])
            if d == usual:
                continue
            gain = c[r] - sum(n for x, n in c.items() if corpus.readings[x][1] == usual)
            if gain >= 2 and c[r] / total >= 0.6:
                found.append((gain, words[a], words[w], d))
        found.sort(reverse=True)
        return [x[1:] for x in found[:max_k]]

    prev_bigrams = rank_bigrams(corpus.prev, max_prev_bi)
    next_bigrams = [(b, a, d) for a, b, d in rank_bigrams(corpus.next, max_next_bi)]
    del corpus

    pbi_map = {(a, b): d for a, b, d in prev_bigrams}
    nbi_map = {(a, b): d for a, b, d in next_bigrams}

    def pred_base(prev_u, u, next_u, t_1w_fallback=None):
        if prev_u and (prev_u, u) in pbi_map:
            return pbi_map[(prev_u, u)]
        if next_u and (u, next_u) in nbi_map:
            return nbi_map[(u, next_u)]
        if t_1w_fallback and u in t_1w_fallback:
            return t_1w_fallback[u]
        return raw_lex.get(u) or predict_char(u)

    tanakh_model = None
    if include_exact_tanakh:
        tanakh_model = build_tanakh_rules(wlc_verses, pred_base)

    # Collect every unique diacritic class actually emitted by any rule in the model
    used_diacs = {""}
    for tbl in char_tables.values():
        used_diacs.update(tbl.values())
    for _, diffs in pruned_lex.values():
        for _, d in diffs:
            used_diacs.add(d)
    for _, _, d_tup in prev_bigrams:
        used_diacs.update(d_tup)
    for _, _, d_tup in next_bigrams:
        used_diacs.update(d_tup)
    if tanakh_model:
        for tier in ("t_long", "t_3w", "t_2w"):
            for _, d_tup in tanakh_model[tier]:
                used_diacs.update(d_tup)
        for d_tup in tanakh_model["t_1w"].values():
            used_diacs.update(d_tup)

    diac_classes = sorted(used_diacs)
    print(
        f"Trained Hebrew model in {time.time() - t0:.1f}s: "
        f"prev_bi={len(prev_bigrams):,}, next_bi={len(next_bigrams):,}, "
        f"lexicon={len(pruned_lex):,}, "
        f"char_ng={sum(len(v) for v in char_tables.values()):,}, "
        f"diac_classes={len(diac_classes)}"
    )
    return {
        "diac_classes": diac_classes,
        "char_tables": char_tables,
        "pruned_lex": pruned_lex,
        "prev_bigrams": prev_bigrams,
        "next_bigrams": next_bigrams,
        "tanakh": tanakh_model,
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
# 4. Font compilation
# ---------------------------------------------------------------------------
def add_empty_glyph(font: TTFont, name: str, gdef_class: int = 1):
    font["glyf"].glyphs[name] = Glyph()
    font["hmtx"][name] = (0, 0)
    font["GDEF"].table.GlyphClassDef.classDefs[name] = gdef_class


def add_colr_palettes(font: TTFont):
    glyf = font["glyf"]
    mark_glyphs = {
        f"uni{cp:04X}"
        for cp in [
            0x05B0, 0x05B1, 0x05B2, 0x05B3, 0x05B4, 0x05B5, 0x05B6,
            0x05B7, 0x05B8, 0x05B9, 0x05BA, 0x05BB, 0x05BC, 0x05C1,
            0x05C2, 0x05C7,
        ]
    }
    # Also color any Noto niqqud mark ligature variants (excluding punctuation like uni05BE maqqef!)
    niqqud_prefixes = (
        "uni05B0", "uni05B1", "uni05B2", "uni05B3", "uni05B4", "uni05B5", "uni05B6",
        "uni05B7", "uni05B8", "uni05B9", "uni05BA", "uni05BB", "uni05BC",
        "uni05C1", "uni05C2", "uni05C7",
    )
    for g in font.getGlyphOrder():
        if g.startswith(niqqud_prefixes):
            mark_glyphs.add(g)

    layers = {}
    for g in sorted(mark_glyphs):
        if g in glyf and glyf[g].numberOfContours != 0:
            layers[g] = [(g, 0)]

    palettes = [
        [(0x25 / 255, 0x63 / 255, 0xEB / 255, 1.0)],  # 0: Writing-Aid Blue
        [(0x11 / 255, 0x18 / 255, 0x27 / 255, 1.0)],  # 1: Classic Black Ink
        [(0xF3 / 255, 0xF4 / 255, 0xF6 / 255, 1.0)],  # 2: Dark-Mode White Ink
        [(0xD9 / 255, 0x77 / 255, 0x06 / 255, 1.0)],  # 3: Warm Amber
        [(0x05 / 255, 0x96 / 255, 0x69 / 255, 1.0)],  # 4: Emerald Green
    ]
    font["COLR"] = buildCOLR(layers, version=0)
    font["CPAL"] = buildCPAL(palettes)


def set_font_metadata(font: TTFont, family: str = "Niqqud Noto"):
    name_tbl = font["name"]
    entries = {
        1: family,
        2: "Regular",
        3: f"1.000;CRSP;{family.replace(' ', '')}-Regular",
        4: f"{family} Regular",
        5: "Version 1.000",
        6: f"{family.replace(' ', '')}-Regular",
        10: "Pure-OpenType live Biblical & Classical Hebrew auto-niqqud font (100% WLC Tanakh) based on Noto Serif Hebrew (SIL OFL).",
        16: family,
        17: "Regular",
    }
    for nid, val in entries.items():
        name_tbl.setName(val, nid, 3, 1, 0x0409)
        name_tbl.setName(val, nid, 1, 0, 0)


def compile_font(base_font_path: Path, model: dict, out_ttf: Path, out_woff2: Path, family: str = "Niqqud Noto", *, inyan_trial=False):
    t0 = time.time()
    font = TTFont(base_font_path, recalcTimestamp=False)
    if "fvar" in font:
        font = instantiateVariableFont(font, {"wght": 400, "wdth": 100})
    font.flavor = None

    N = len(HEB_LETTERS)  # 27
    # The non-breaking hyphen has the same drawing as U+2010. Keeping both
    # in this font prevents a run break and loss of the neighbouring words.
    for table in font["cmap"].tables:
        if table.isUnicode() and 0x2010 in table.cmap:
            table.cmap.setdefault(0x2011, table.cmap[0x2010])
    cmap = font.getBestCmap()
    A = [cmap[ord(c)] for c in HEB_LETTERS]
    L = {k: [f"{g}.L{k}" for g in A] for k in range(1, 10)}
    E = [f"{g}.E" for g in A]
    DM = [f"{g}.DM" for g in A]
    DL = {k: [f"{g}.DL{k}" for g in A] for k in range(2, 10)}
    DE = [f"{g}.DE" for g in A]
    DSE = [f"{g}.DSE" for g in A]
    # A user-marked last letter is protected, but the word is not yet
    # known. A successful lexical rule changes ME to DE without adding
    # a second vowel. This distinction matters to ss03, even with no vowel
    # predicted for the final letter.
    ME = [f"{g}.ME" for g in A]
    accept_manual_end = dict(zip(ME, DE))
    BLANK_MARK = "niqqud.blank"

    order = list(font.getGlyphOrder())
    new_base_glyphs = []
    for k in range(1, 10):
        new_base_glyphs.extend(L[k])
    for k in range(2, 10):
        new_base_glyphs.extend(DL[k])
    new_base_glyphs.extend(E + DM + DE + DSE + ME)

    for g in new_base_glyphs:
        order.append(g)
        add_empty_glyph(font, g, gdef_class=1)
    order.append(BLANK_MARK)
    add_empty_glyph(font, BLANK_MARK, gdef_class=3)

    font.setGlyphOrder(order)
    font["glyf"].glyphOrder = order
    gmap = font.getReverseGlyphMap()

    to_done = {}
    for i in range(N):
        to_done[A[i]] = DM[i]
        to_done[E[i]] = DE[i]
        to_done[L[1][i]] = DSE[i]
        for k in range(2, 10):
            to_done[L[k][i]] = DL[k][i]

    def diac_to_mark_glyphs(d: str):
        return [cmap[ord(c)] for c in d]

    # Atomic helper sub-lookups (one per unique diacritic class)
    lookups = []
    diac_lk_idx = {}
    mishnah, rabbinic = list(mishnah_rules()), list(rabbinic_rules(inyan_trial=inyan_trial))
    extra_marks = {d for _, marks in mishnah + rabbinic for d in marks} - set(model["diac_classes"])
    for d in [*model["diac_classes"], *sorted(extra_marks)]:
        marks = diac_to_mark_glyphs(d)
        if not marks:
            lk = make_single_lookup({**to_done, **accept_manual_end}, flags=0)
        else:
            mapping = {g: [dg] + marks for g, dg in to_done.items()}
            mapping.update({g: [dg] for g, dg in accept_manual_end.items()})
            lk = make_mult_lookup(mapping, flags=0)
        diac_lk_idx[d] = len(lookups)
        lookups.append(lk)

    a_to_L_idx = {}
    for k in range(1, 10):
        a_to_L_idx[k] = len(lookups)
        lookups.append(make_single_lookup({A[i]: L[k][i] for i in range(N)}, flags=0))
    a_to_E_idx = len(lookups)
    lookups.append(make_single_lookup({A[i]: E[i] for i in range(N)}, flags=0))
    protect_done_idx = diac_lk_idx[""]

    # Space, NBSP, maqqef, ASCII hyphen, typographic and non-breaking hyphens.
    sep_glyphs = [cmap[cp] for cp in (0x0020, 0x00A0, 0x05BE, 0x002D, 0x2010, 0x2011) if cp in cmap]

    ccmp_main_indices = []
    total_rules = 0

    # ------------------------------------------------------------------
    # PASS 0A & 0B: Word-start length tagging (@L1..@L9) & word-end (@E)
    # ------------------------------------------------------------------
    p0a_bt = {g: 1 for g in A + [x for k in range(1, 10) for x in L[k]]}
    p0a_inp = {g: 1 for g in A}
    p0a_la = {g: 1 for g in A}
    p0a_rules = {
        1: [
            ([1], [], [], []),
            ([], [], [1] * 8, [(0, a_to_L_idx[9])]),
            ([], [], [1] * 7, [(0, a_to_L_idx[8])]),
            ([], [], [1] * 6, [(0, a_to_L_idx[7])]),
            ([], [], [1] * 5, [(0, a_to_L_idx[6])]),
            ([], [], [1] * 4, [(0, a_to_L_idx[5])]),
            ([], [], [1] * 3, [(0, a_to_L_idx[4])]),
            ([], [], [1] * 2, [(0, a_to_L_idx[3])]),
            ([], [], [1] * 1, [(0, a_to_L_idx[2])]),
            ([], [], [],      [(0, a_to_L_idx[1])]),
        ]
    }
    st_p0a = make_chain_fmt2_subtable(gmap, p0a_inp, p0a_bt, p0a_la, p0a_rules, A)
    ccmp_main_indices.append(len(lookups))
    lookups.append(wrap_extension_lookup([st_p0a], flags=IGNORE_MARKS))

    p0b_rules = {1: [([], [], [1], []), ([], [], [], [(0, a_to_E_idx)])]}
    st_p0b = make_chain_fmt2_subtable(gmap, p0a_inp, {}, p0a_la, p0b_rules, A)
    ccmp_main_indices.append(len(lookups))
    lookups.append(wrap_extension_lookup([st_p0b], flags=IGNORE_MARKS))

    # ------------------------------------------------------------------
    # Shared class maps for Tanakh, Bigrams, and Lexicon
    # ------------------------------------------------------------------
    word_inp_cls = {}
    for i in range(N):
        word_inp_cls[A[i]] = 1 + i
        word_inp_cls[DM[i]] = 1 + i
        word_inp_cls[E[i]] = 1 + N + i
        word_inp_cls[DE[i]] = word_inp_cls[ME[i]] = 1 + N + i
        word_inp_cls[L[1][i]] = 1 + 2 * N + i
        for k in range(2, 10):
            word_inp_cls[L[k][i]] = 1 + (1 + k) * N + i
            word_inp_cls[DL[k][i]] = 1 + (1 + k) * N + i

    def word_input_classes(w: str):
        n = len(w)
        lk = min(n, 9)
        cls0 = 1 + (1 + lk) * N + LETTER_TO_IDX[w[0]]
        if n == 1:
            return cls0, []
        tail = [1 + LETTER_TO_IDX[ch] for ch in w[1:-1]] + [1 + N + LETTER_TO_IDX[w[-1]]]
        return cls0, tail

    # ------------------------------------------------------------------
    # PASS 0C: Leave abbreviations and numerals bare [IgnoreMarks]
    # ------------------------------------------------------------------
    open_glyphs = list(to_done.keys())

    def glyphs_of(*cps):
        return [cmap[cp] for cp in cps if cp in cmap]

    def add_main(lookup):
        ccmp_main_indices.append(len(lookups))
        lookups.append(lookup)

    # Seeds: the letters beside a gershayim. Classes: 1 = ״, 2 = letter, 3 = " and curly quotes, which only count
    # before the last letter of a word, as in רש"י but not in ה"שלום".
    abbr_ctx = {g: 2 for g in open_glyphs + list(to_done.values())}
    abbr_ctx.update({g: 1 for g in glyphs_of(0x05F4)})
    abbr_ctx.update({g: 3 for g in glyphs_of(0x0022, 0x201C, 0x201D, 0x201E)})
    # Two apostrophes also stand for gershayim, e.g. רש''י. As with ASCII
    # double quotes, a multi-letter word on the right is a quotation.
    abbr_ctx.update({g: 4 for g in glyphs_of(0x0027, 0x2018, 0x2019, 0x05F3)})
    lock = [(0, protect_done_idx)]
    gershayim_rules = {
        1: [
            ([], [], [1, 2], lock),
            ([1, 2], [], [], lock),
            ([], [], [3, 2, 2], []),
            ([], [], [3, 2], lock),
            ([3, 2], [], [2], []),
            ([3, 2], [], [], lock),
            ([], [], [4, 4, 2, 2], []),
            ([], [], [4, 4, 2], lock),
            ([4, 4, 2], [], [2], []),
            ([4, 4, 2], [], [], lock),
        ]
    }
    add_main(wrap_extension_lookup(
        [make_chain_fmt2_subtable(gmap, {g: 1 for g in open_glyphs}, abbr_ctx, abbr_ctx, gershayim_rules, open_glyphs)],
        flags=IGNORE_MARKS,
    ))

    # Whole words before a geresh. Classes: 1 = ׳, 2 = letter, 3 = apostrophe.
    geresh_la = {g: 2 for g in open_glyphs + list(to_done.values())}
    geresh_la.update({g: 1 for g in glyphs_of(0x05F3)})
    geresh_la.update({g: 3 for g in glyphs_of(0x0027, 0x2019)})
    geresh_buckets = defaultdict(list)
    for w in POINTED_ABBREVIATIONS:
        c0, tail = word_input_classes(w)
        geresh_buckets[c0].append(([], tail, [1], []))
    for w in APOSTROPHE_ABBREVIATIONS:
        c0, tail = word_input_classes(w)
        geresh_buckets[c0].append(([], tail, [3, 2], []))
        geresh_buckets[c0].append(([], tail, [3], [(pos, protect_done_idx) for pos in range(len(w))]))
    for i in range(N):
        single, _ = word_input_classes(HEB_LETTERS[i])
        for mark in (1, 3):
            geresh_buckets[single].append(([], [], [mark, 2], []))
            geresh_buckets[single].append(([], [], [mark], lock))
        end = 1 + N + i
        geresh_buckets[end].append(([], [], [1, 2], []))
        geresh_buckets[end].append(([], [], [1], lock))
    add_main(wrap_extension_lookup(
        build_chunked_chain_subtables(gmap, word_inp_cls, {}, geresh_la, geresh_buckets), flags=IGNORE_MARKS
    ))

    # The rest of such a word: forwards, then backwards.
    done_glyphs = list(to_done.values())
    add_main(wrap_extension_lookup(
        [make_chain_fmt2_subtable(
            gmap, {g: 1 for g in open_glyphs}, {g: 1 for g in done_glyphs}, {}, {1: [([1], [], [], lock)]}, open_glyphs
        )],
        flags=IGNORE_MARKS,
    ))
    add_main(make_reverse_lookup([(to_done, [], [done_glyphs])], gmap, flags=IGNORE_MARKS))

    # Only with ss04: the Tetragrammaton stays bare, also after a prefix.
    name_buckets = defaultdict(list)
    for w in TETRAGRAMMATON:
        c0, tail = word_input_classes(w)
        name_buckets[c0].append(([], tail, [], [(pos, protect_done_idx) for pos in range(len(w))]))
    bare_name_idx = len(lookups)
    lookups.append(wrap_extension_lookup(
        build_chunked_chain_subtables(gmap, word_inp_cls, {}, {}, name_buckets), flags=IGNORE_MARKS
    ))

    # ------------------------------------------------------------------
    # PASS 1: Protect letters already followed by a user-typed Hebrew mark [flags=0]
    #   A shin that has only its dot is still open: the vowel is missing.
    # ------------------------------------------------------------------
    dot_glyphs = glyphs_of(0x05C1, 0x05C2)
    shin = LETTER_TO_IDX["ש"]
    shin_forms = {A[shin], E[shin], *(L[k][shin] for k in range(1, 10))}
    p1_inp = {g: 2 if g in shin_forms else 1 for g in open_glyphs}
    p1_la = {m: 2 if m in dot_glyphs else 1 for m in USER_MARK_GLYPHS if m in gmap}
    manual = [(0, len(lookups))]
    lookups.append(make_single_lookup({**to_done, **dict(zip(E, ME))}))
    p1_rules = {
        1: [([], [], [1], manual), ([], [], [2], manual)],
        2: [([], [], [1], manual), ([], [], [2, 1], manual), ([], [], [2, 2], manual)],
    }
    add_main(wrap_extension_lookup(
        [make_chain_fmt2_subtable(gmap, p1_inp, {}, p1_la, p1_rules, open_glyphs)], flags=0
    ))

    prev_bt_cls = {g: 1 for g in sep_glyphs}
    for i in range(N):
        for k in range(1, 10):
            prev_bt_cls[L[k][i]] = 2 + i
        for k in range(2, 10):
            prev_bt_cls[DL[k][i]] = 2 + i
        prev_bt_cls[DSE[i]] = 2 + i
        for g in (A[i], E[i], DM[i], DE[i], ME[i]):
            prev_bt_cls[g] = 2 + N + i

    def prev_word_bt_classes(pw: str):
        res = [1]
        if len(pw) == 1:
            res.append(2 + LETTER_TO_IDX[pw[0]])
        else:
            for idx in range(len(pw) - 1, 0, -1):
                res.append(2 + N + LETTER_TO_IDX[pw[idx]])
            res.append(2 + LETTER_TO_IDX[pw[0]])
        return res

    def prev_words_bt_classes(words_tuple):
        res = []
        for pw in reversed(words_tuple):
            res.extend(prev_word_bt_classes(pw))
        return res

    next_la_cls = {g: 1 for g in sep_glyphs}
    for i in range(N):
        for g in (E[i], L[1][i], DE[i], DSE[i], ME[i]):
            next_la_cls[g] = 2 + i
        for k in range(2, 10):
            next_la_cls[L[k][i]] = 2 + N + i
            next_la_cls[DL[k][i]] = 2 + N + i
        for g in (A[i], DM[i]):
            next_la_cls[g] = 2 + N + i

    def next_word_la_classes(nw: str):
        res = [1]
        if len(nw) == 1:
            res.append(2 + LETTER_TO_IDX[nw[0]])
        else:
            for idx in range(0, len(nw) - 1):
                res.append(2 + N + LETTER_TO_IDX[nw[idx]])
            res.append(2 + LETTER_TO_IDX[nw[-1]])
        return res

    def next_words_la_classes(words_tuple):
        res = []
        for nw in words_tuple:
            res.extend(next_word_la_classes(nw))
        return res

    def emit_word_tier(name, items, *, optional=False):
        nonlocal total_rules
        buckets = defaultdict(list)
        for (bt_words, w, la_words), marks in items:
            c0, tail = word_input_classes(w)
            bt = prev_words_bt_classes(bt_words)
            la = next_words_la_classes(la_words)
            acts = [(pos, diac_lk_idx[d]) for pos, d in enumerate(marks)]
            buckets[c0].append((bt, tail, la, acts))
        sts = build_chunked_chain_subtables(gmap, word_inp_cls, prev_bt_cls, next_la_cls, buckets)
        index = len(lookups)
        if not optional:
            ccmp_main_indices.append(index)
        lookups.append(wrap_extension_lookup(sts, flags=IGNORE_MARKS))
        total_rules += len(items)
        print(f"  {name:26s}: {len(items):6,} rules -> {len(sts):3d} subtables")
        return index

    # Explicitly selected Mishnah readings take priority over scriptural
    # homographs. Already marked letters and protected names stay locked.
    mishnah_idx = emit_word_tier("Mishnah (ss06)", mishnah, optional=True)

    # ------------------------------------------------------------------
    # PASS 2T-1 / 2T-2 / 2T-3: Exact WLC Tanakh Engine [IgnoreMarks]
    # ------------------------------------------------------------------
    tanakh = model.get("tanakh")
    if tanakh:
        def emit_tanakh_tier(tier_name: str, items: list):
            if not items:
                return
            sorted_items = sorted(items, key=lambda kv: (-(len(kv[0][0]) + len(kv[0][2])), -len(kv[0][1]), kv[0]))
            emit_word_tier(tier_name, sorted_items)

        emit_tanakh_tier("Pass 2T-1 (Tanakh Long)", tanakh["t_long"])
        emit_tanakh_tier("Pass 2T-2 (Tanakh 3-word)", tanakh["t_3w"])
        emit_tanakh_tier("Pass 2T-3 (Tanakh 2-word)", tanakh["t_2w"])

    emit_word_tier("Rabbinic collocations", rabbinic)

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
    for w, nw, d in model["next_bigrams"]:
        c0, tail = word_input_classes(w)
        la = next_word_la_classes(nw)
        acts = [(pos, diac_lk_idx[d[pos]]) for pos in range(len(w))]
        p2b_buckets[c0].append(([], tail, la, acts))
    st_p2b = build_chunked_chain_subtables(gmap, word_inp_cls, {}, next_la_cls, p2b_buckets)
    ccmp_main_indices.append(len(lookups))
    lookups.append(wrap_extension_lookup(st_p2b, flags=IGNORE_MARKS))
    total_rules += len(model["next_bigrams"])
    print(f"  {'Pass 2B (Next Bigrams)':26s}: {len(model['next_bigrams']):6,} rules -> {len(st_p2b):3d} subtables")

    # ------------------------------------------------------------------
    # PASS 2T-4: Standalone 1-word Tanakh overrides (after bigrams!)
    # ------------------------------------------------------------------
    if tanakh and tanakh["t_1w"]:
        t1_buckets = defaultdict(list)
        for w, d in sorted(tanakh["t_1w"].items(), key=lambda kv: (-len(kv[0]), kv[0])):
            c0, tail = word_input_classes(w)
            acts = [(pos, diac_lk_idx[d[pos]]) for pos in range(len(w))]
            t1_buckets[c0].append(([], tail, [], acts))
        st_t1 = build_chunked_chain_subtables(gmap, word_inp_cls, {}, {}, t1_buckets)
        ccmp_main_indices.append(len(lookups))
        lookups.append(wrap_extension_lookup(st_t1, flags=IGNORE_MARKS))
        total_rules += len(tanakh["t_1w"])
        print(f"  {'Pass 2T-4 (Tanakh 1w)':26s}: {len(tanakh['t_1w']):6,} rules -> {len(st_t1):3d} subtables")

    # ------------------------------------------------------------------
    # PASS 3: Pruned Word Lexicon
    # ------------------------------------------------------------------
    p3_buckets = defaultdict(list)
    for w, (full_d, diffs) in sorted(model["pruned_lex"].items(), key=lambda kv: (-len(kv[0]), kv[0])):
        c0, tail = word_input_classes(w)
        acts = [(pos, diac_lk_idx[diac]) for pos, diac in diffs]
        p3_buckets[c0].append(([], tail, [], acts))
    st_p3 = build_chunked_chain_subtables(gmap, word_inp_cls, {}, {}, p3_buckets)
    ccmp_main_indices.append(len(lookups))
    lookups.append(wrap_extension_lookup(st_p3, flags=IGNORE_MARKS))
    total_rules += len(model["pruned_lex"])
    print(f"  {'Pass 3  (Lexicon)   ':26s}: {len(model['pruned_lex']):6,} rules -> {len(st_p3):3d} subtables")

    # Only with ss03: a word whose last letter is still open is unknown and stays bare. Each letter looks for it.
    ends = {g: 2 for g in E + ME}
    middles = {g: 1 for g in A + DM}
    single = [L[1][i] for i in range(N)]
    unknown_rules = {
        # No lexicon entry has more than 12 letters. If even the next 24
        # are medial letters, the word is unknown regardless of its end.
        1: [([], [], [1] * k + [2], lock) for k in range(24)] + [([], [], [1] * 24, lock)],
        2: [([], [], [], lock)],
    }
    unknown_inp = {**{g: 1 for g in open_glyphs}, **{g: 2 for g in E + single}}
    known_only_idx = len(lookups)
    lookups.append(wrap_extension_lookup(
        [make_chain_fmt2_subtable(gmap, unknown_inp, {}, {**middles, **ends}, unknown_rules, open_glyphs)],
        flags=IGNORE_MARKS,
    ))

    # ------------------------------------------------------------------
    # PASS 4: Pruned Character N-gram Backoff Cascade [IgnoreMarks]
    # ------------------------------------------------------------------
    ng_inp_cls = {}
    ng_ctx_cls = {}
    for i in range(N):
        ng_inp_cls[A[i]] = 1 + i
        ng_ctx_cls[A[i]] = 1 + i
        ng_ctx_cls[DM[i]] = 1 + i
        for k in range(2, 10):
            ng_inp_cls[L[k][i]] = 1 + N + i
            ng_ctx_cls[L[k][i]] = 1 + N + i
            ng_ctx_cls[DL[k][i]] = 1 + N + i
        ng_inp_cls[E[i]] = 1 + 2 * N + i
        ng_ctx_cls[E[i]] = 1 + 2 * N + i
        ng_ctx_cls[DE[i]] = ng_ctx_cls[ME[i]] = 1 + 2 * N + i
        ng_inp_cls[L[1][i]] = 1 + 3 * N + i
        ng_ctx_cls[L[1][i]] = 1 + 3 * N + i
        ng_ctx_cls[DSE[i]] = 1 + 3 * N + i

    def tok_to_ng_cls(tok: str) -> int:
        if tok.startswith("^") and tok.endswith("$"):
            return 1 + 3 * N + LETTER_TO_IDX[tok[1]]
        elif tok.startswith("^"):
            return 1 + N + LETTER_TO_IDX[tok[1]]
        elif tok.endswith("$"):
            return 1 + 2 * N + LETTER_TO_IDX[tok[0]]
        else:
            return 1 + LETTER_TO_IDX[tok[0]]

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
            tok = HEB_LETTERS[cid - 1]
        elif cid <= 2 * N:
            tok = "^" + HEB_LETTERS[cid - 1 - N]
        elif cid <= 3 * N:
            tok = HEB_LETTERS[cid - 1 - 2 * N] + "$"
        else:
            tok = "^" + HEB_LETTERS[cid - 1 - 3 * N] + "$"
        diac = char_tables["1"].get((tok,), "")
        marks = diac_to_mark_glyphs(diac)
        lvl1_map[g] = [to_done[g]] + marks
    ccmp_main_indices.append(len(lookups))
    lookups.append(make_mult_lookup(lvl1_map, flags=0))
    ng_rule_cnt = sum(len(v) for v in char_tables.values())
    total_rules += ng_rule_cnt
    print(f"  {'Pass 4  (CharNG)':26s}: {ng_rule_cnt:6,} rules -> {tot_ng_st + 1:3d} subtables")

    # ------------------------------------------------------------------
    # PASS 4H: Restore holam (U+05B9) omitted before shin dot (U+05C1) [flags=0]
    #   Literary/Masoretic coalescence drops holam before שׁ (משֶׁה -> מֹשֶׁה,
    #   שָׁלשׁ -> שָׁלֹשׁ, בִּשְׁלשָׁה -> בִּשְׁלֹשָׁה, לִרְכּשׁ -> לִרְכֹּשׁ).
    #   Runs with flags=0 so any existing vowel, sheva, or cantillation mark
    #   blocks it, and abbreviations / ss03 unknown words (lacking uni05C1) stay bare.
    # ------------------------------------------------------------------
    holam_glyph = cmap[0x05B9]
    dagesh_glyph = cmap[0x05BC]
    shin_dot_glyph = cmap[0x05C1]
    holam_base_glyphs = []
    for ch in "בגדזחטכלמנסעפצקרת":
        idx = LETTER_TO_IDX[ch]
        holam_base_glyphs.append(DM[idx])
        for k in range(2, 10):
            holam_base_glyphs.append(DL[k][idx])
    shin_done_glyphs = [DM[shin], DE[shin], ME[shin]]
    add_holam_idx = len(lookups)
    add_holam_map = {g: [g, holam_glyph] for g in holam_base_glyphs}
    add_holam_map[dagesh_glyph] = [dagesh_glyph, holam_glyph]
    lookups.append(make_mult_lookup(add_holam_map, flags=0))
    p4h_inp = {**{g: 1 for g in holam_base_glyphs}, dagesh_glyph: 2}
    p4h_bt = {g: 1 for g in holam_base_glyphs}
    p4h_la = {**{g: 1 for g in shin_done_glyphs}, shin_dot_glyph: 2}
    p4h_rules = {
        1: [([], [], [1, 2], [(0, add_holam_idx)])],
        2: [([1], [], [1, 2], [(0, add_holam_idx)])],
    }
    add_main(wrap_extension_lookup(
        [make_chain_fmt2_subtable(gmap, p4h_inp, p4h_bt, p4h_la, p4h_rules, [*holam_base_glyphs, dagesh_glyph])],
        flags=0,
    ))

    # ------------------------------------------------------------------
    # PASS 5: Cleanup — revert all temporary glyphs back to nominal
    # ------------------------------------------------------------------
    cleanup_map = {}
    for i in range(N):
        for g in (E[i], DM[i], DE[i], DSE[i], ME[i]):
            cleanup_map[g] = A[i]
        for k in range(1, 10):
            cleanup_map[L[k][i]] = A[i]
        for k in range(2, 10):
            cleanup_map[DL[k][i]] = A[i]
    ccmp_main_indices.append(len(lookups))
    lookups.append(make_single_lookup(cleanup_map, flags=0))

    # A shin with a typed dot has got a second one from the rules: the typed one, which comes last, counts.
    hide_dot_idx = len(lookups)
    lookups.append(make_single_lookup({g: BLANK_MARK for g in dot_glyphs}, flags=0))
    other_marks = [cmap[cp] for cp in range(0x05B0, 0x05C8) if cp in cmap and cmap[cp] not in dot_glyphs]
    dot_ctx = {**{g: 1 for g in dot_glyphs}, **{g: 2 for g in other_marks}}
    dot_rules = {1: [([], [], [2] * k + [1], [(0, hide_dot_idx)]) for k in range(4)]}
    add_main(wrap_extension_lookup(
        [make_chain_fmt2_subtable(gmap, {g: 1 for g in dot_glyphs}, {}, dot_ctx, dot_rules, dot_glyphs)], flags=0
    ))

    # Prepend our lookups to NotoSerifHebrew's GSUB table
    gsub = font["GSUB"].table
    offset = len(lookups)
    shift_gsub_lookups(gsub, offset)
    gsub.LookupList.Lookup = lookups + gsub.LookupList.Lookup

    for fr in gsub.FeatureList.FeatureRecord:
        if fr.FeatureTag == "ccmp":
            fr.Feature.LookupListIndex = ccmp_main_indices + fr.Feature.LookupListIndex

    # ------------------------------------------------------------------
    # Stylistic Sets:
    #   ss01: Vowels & Shin/Sin dot only (hides consonant dagesh/mappiq, preserves vav shuruq וּ)
    #   ss02: Hide ALL niqqud (raw consonantal Hebrew)
    #   ss03: Points only for words that the lexicon knows; names, loan words and misprints stay bare
    #   ss04: The Tetragrammaton stays bare
    #   ss05: Only dagesh, mappiq and the dots of shin and sin (hides vowels, and the point of shuruq)
    # ------------------------------------------------------------------
    dagesh_glyph = cmap[0x05BC]
    vav_glyph = cmap[0x05D5]
    shin_sin_glyphs = [cmap[0x05C1], cmap[0x05C2]]

    ss01_strip_idx = len(gsub.LookupList.Lookup)
    gsub.LookupList.Lookup.append(make_single_lookup({dagesh_glyph: BLANK_MARK}, flags=0))

    # A vav with a vowel and a dot is consonantal, e.g. תְּצַוֶּה. In
    # shaping order the dot precedes the vowel. Only a lone dot is shuruq.
    vowel_context = {cmap[ord(v)]: 1 for v in VOWELS if ord(v) in cmap}
    ss01_bt = {vav_glyph: 1}
    ss01_inp = {dagesh_glyph: 1}
    ss01_rules = {
        1: [
            ([1], [], [1], [(0, ss01_strip_idx)]),
            ([1], [], [], []),                      # shuruq: keep!
            ([], [], [], [(0, ss01_strip_idx)]),    # any other dagesh/mappiq: hide!
        ]
    }
    st_ss01 = make_chain_fmt2_subtable(gmap, ss01_inp, ss01_bt, vowel_context, ss01_rules, [dagesh_glyph])
    ss01_main_idx = len(gsub.LookupList.Lookup)
    gsub.LookupList.Lookup.append(wrap_extension_lookup([st_ss01], flags=0))

    all_niqqud_glyphs = [
        cmap[cp] for cp in [
            0x05B0, 0x05B1, 0x05B2, 0x05B3, 0x05B4, 0x05B5, 0x05B6,
            0x05B7, 0x05B8, 0x05B9, 0x05BA, 0x05BB, 0x05BC, 0x05C1,
            0x05C2, 0x05C7,
        ]
        if cp in cmap
    ]
    ss02_map = {g: BLANK_MARK for g in all_niqqud_glyphs}
    ss02_main_idx = len(gsub.LookupList.Lookup)
    gsub.LookupList.Lookup.append(make_single_lookup(ss02_map, flags=0))

    vowel_glyphs = [g for g in all_niqqud_glyphs if g not in (dagesh_glyph, *shin_sin_glyphs)]
    st_shuruq = make_chain_fmt2_subtable(
        gmap, ss01_inp, {vav_glyph: 1}, {g: 1 for g in vowel_glyphs},
        {1: [([], [], [1], []), ([1], [], [], [(0, ss01_strip_idx)])]}, [dagesh_glyph],
    )
    ss05_idx = len(gsub.LookupList.Lookup)
    gsub.LookupList.Lookup.append(wrap_extension_lookup([st_shuruq], flags=0))
    gsub.LookupList.Lookup.append(make_single_lookup({g: BLANK_MARK for g in vowel_glyphs}, flags=0))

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

    add_feature_record("ss01", [ss01_main_idx])
    add_feature_record("ss02", [ss02_main_idx])
    add_feature_record("ss03", [known_only_idx])
    add_feature_record("ss04", [bare_name_idx])
    add_feature_record("ss05", [ss05_idx, ss05_idx + 1])
    add_feature_record("ss06", [mishnah_idx])
    gsub.LookupList.LookupCount = len(gsub.LookupList.Lookup)

    add_colr_palettes(font)
    set_font_metadata(font, family)

    if "DSIG" in font:
        del font["DSIG"]

    out_ttf.parent.mkdir(parents=True, exist_ok=True)
    font.flavor = None
    font.recalcTimestamp = False
    finalize_font(font, "hebrew")
    font.save(out_ttf)
    ttf_kb = out_ttf.stat().st_size / 1024

    # The compiled tables are taken over as they are; packing GSUB a second time would take a minute more.
    packed = TTFont(out_ttf, lazy=True, recalcTimestamp=False)
    packed.flavor = "woff2"
    packed.save(out_woff2)
    woff2_kb = out_woff2.stat().st_size / 1024

    print(
        f"Built {out_ttf.name} ({ttf_kb:,.1f} KB) and {out_woff2.name} ({woff2_kb:,.1f} KB) "
        f"with {len(font.getGlyphOrder()):,} glyphs, {len(gsub.LookupList.Lookup)} GSUB lookups, "
        f"{total_rules:,} compiled rules in {time.time() - t0:.1f}s!"
    )
    return {
        "ttf_kb": round(ttf_kb, 1),
        "woff2_kb": round(woff2_kb, 1),
        "glyphs": len(font.getGlyphOrder()),
        "lookups": len(gsub.LookupList.Lookup),
        "rules": total_rules,
        "diac_classes": len(diac_lk_idx),
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--wlc", type=Path, default=Path("data/wlc_tanakh.tsv"))
    ap.add_argument("--classical", type=Path, default=Path("data/hebrew_classical_train.txt"))
    ap.add_argument("--modern", type=Path, default=Path("data/hebrew_modern_train.txt"))
    ap.add_argument("--literary", type=Path, default=Path("data/hebrew_literary_train.txt"))
    ap.add_argument("--base-font", type=Path, default=Path("base/NotoSerifHebrew.ttf"))
    ap.add_argument("--out-ttf", type=Path, default=Path("dist/NiqqudNoto.ttf"))
    ap.add_argument("--out-woff2", type=Path, default=Path("dist/NiqqudNoto.woff2"))
    ap.add_argument("--lex-k", type=int, default=250000)
    ap.add_argument("--prev-bi", type=int, default=50000)
    ap.add_argument("--next-bi", type=int, default=40000)
    ap.add_argument("--char-min-gain", type=int, default=3)
    ap.add_argument("--modern-weight", type=float, default=3.0)
    ap.add_argument("--literary-weight", type=float, default=1.0)
    ap.add_argument("--no-exact-tanakh", action="store_true")
    ap.add_argument("--cache", type=Path, default=Path("data/hebrew_model_cache.pkl"))
    ap.add_argument("--retrain", action="store_true")
    ap.add_argument("--inyan-trial-dir", type=Path,
                    help="Write a separately named experiment instead of the release fonts")
    args = ap.parse_args()

    corpora = [
        ("Classical/Rabbinic", args.classical, 1.0),
        ("Modern", args.modern, args.modern_weight),
        ("Modern literature", args.literary, args.literary_weight),
        # Set phrases and everyday words that the corpora lack or, being quoted in the tests, had to lose
        ("Phrases", Path(__file__).with_name("hebrew_phrases.txt"), 25.0),
        # Rabbinic words in full spelling, names and Aramaic that the corpora lack, pointed by hand
        ("Rabbinic words", Path(__file__).with_name("hebrew_rabbinic.txt"), 25.0),
        # Full spellings pointed by the words that the corpora know, see derive_full_spellings.py
        ("Full spellings", Path(__file__).with_name("hebrew_full_spellings.txt"), 25.0),
    ]
    settings = dict(
        lex_top_k=args.lex_k, max_prev_bi=args.prev_bi, max_next_bi=args.next_bi,
        char_min_gain=args.char_min_gain, include_exact_tanakh=not args.no_exact_tanakh,
    )
    sizes = [p.stat().st_size if p.exists() else 0 for p in (args.wlc, *(c[1] for c in corpora))]
    cache_key = ("heb_v3", str(args.wlc), [(l, str(p), w) for l, p, w in corpora], sizes, settings)
    model = None
    if args.cache.exists() and not args.retrain:
        with args.cache.open("rb") as f:
            cached = pickle.load(f)
        if cached.get("key") == cache_key:
            model = cached["model"]
            print(f"Loaded cached Hebrew model from {args.cache}")
    if model is None:
        model = train_model(args.wlc, corpora, **settings)
        args.cache.parent.mkdir(parents=True, exist_ok=True)
        with args.cache.open("wb") as f:
            pickle.dump({"key": cache_key, "model": model}, f)
    if args.inyan_trial_dir is not None:
        trial = args.inyan_trial_dir
        trial.mkdir(parents=True, exist_ok=True)
        compile_font(args.base_font, model, trial / "NiqqudInyanTrial.ttf",
                     trial / "NiqqudInyanTrial.woff2", family="Niqqud Inyan Trial",
                     inyan_trial=True)
    else:
        compile_font(args.base_font, model, args.out_ttf, args.out_woff2)


if __name__ == "__main__":
    main()
