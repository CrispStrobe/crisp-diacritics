#!/usr/bin/env python3
"""Build the word list with which the Dart package reads Arabic typed in Latin letters (mar7aba -> مرحبا).

    pip install pyarrow            # besides requirements in the README
    build_latin_arabic.py          # downloads its sources to data/arabic once, about 420 MB

The list holds words and how frequent they are, nothing else of the texts. Sources: Arabic and Moroccan Wikipedia
(CC BY-SA 4.0), tweets in five dialects (MIT), the Arabic Dialects Dataset by El-Haj, Rayson and Aboelezz (CC BY 4.0).
"""

import argparse
import lzma
import math
import pickle
import re
import subprocess
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HUB = "https://huggingface.co/datasets/{}/resolve/{}/{}"
WIKIPEDIA = ("wikimedia/wikipedia", "b04c8d1ceb2f5cd4588862100d08de323dccfbaa")
TWEETS = ("amgadhasan/arabic_tweets_dialects", "423e3b7f3809c91de94332da20cd2226a82b21d5")
DIALECTS = ("drelhaj/Arabic-Dialects", "068483ac3c7fdf59dd1601cb98edb04bafe428ae")
SOURCES = {
    "wiki_2.parquet": (*WIKIPEDIA, "20231101.ar/train-00002-of-00007.parquet"),
    "wiki_6.parquet": (*WIKIPEDIA, "20231101.ar/train-00006-of-00007.parquet"),
    "wiki_ary.parquet": (*WIKIPEDIA, "20231101.ary/train-00000-of-00001.parquet"),
    "tweets.parquet": (*TWEETS, "data/train-00000-of-00001.parquet"),
    **{f"{x}.txt": (*DIALECTS, f"dialects-full-text/all{x}.txt") for x in ("EGY", "GLF", "LAV", "NOR")},
}
# How much each source counts for the final frequency of a word
SHARES = {"wiki": 0.40, "ary": 0.02, "EG": 0.16, "LB": 0.16, "SD": 0.06, "LY": 0.05, "MA": 0.03,
          "EGY": 0.03, "LAV": 0.05, "GLF": 0.03, "NOR": 0.01}

WORD = re.compile("[\u0621-\u063a\u0641-\u064a]+")
MARKS = re.compile("[\u064b-\u0652\u0670\u0640]")
LONG = re.compile(r"(.)\1\1")


def count(texts) -> Counter:
    counts = Counter()
    for text in texts:
        counts.update(WORD.findall(MARKS.sub("", text)))
    return counts


def count_file(path: Path) -> dict[str, Counter]:
    if path.suffix == ".txt":
        return {path.stem: count([path.read_text(encoding="utf-8", errors="replace")])}
    import pyarrow.parquet as pq

    if path.stem == "tweets":
        rows = pq.read_table(path).to_pydict()
        by_dialect = defaultdict(list)
        for text, dialect in zip(rows["text"], rows["dialect"]):
            by_dialect[dialect].append(text)
        return {d: count(t) for d, t in by_dialect.items()}
    counts = Counter()
    for batch in pq.ParquetFile(path).iter_batches(columns=["text"], batch_size=2000):
        counts.update(count(batch.column(0).to_pylist()))
    return {"ary" if path.stem == "wiki_ary" else "wiki": counts}


def bare(word: str) -> str:
    """Without what is often left out or confused in quick writing: hamza on alif, dots of ة and ى"""
    word = re.sub("[أإآ]", "ا", word)
    if word.endswith("ة"):
        word = word[:-1] + "ه"
    return word[:-1] + "ي" if word.endswith("ى") else word


def careful_spelling(everyday: Counter, standard: Counter) -> Counter:
    """Count quick spellings such as انا and مره for the careful ones, أنا and مرة, where these clearly prevail."""
    variants = defaultdict(list)
    for w in standard:
        variants[bare(w)].append(w)
    out = Counter()
    for w, n in everyday.items():
        best = max(variants.get(bare(w), ()), key=lambda v: (standard[v], v), default=w)
        # ه may be a pronoun and ي a real ending, so these need more evidence than a missing hamza.
        needed = 3 if best[-1:] == w[-1:] else 20
        out[best if best != w and standard[best] >= needed * (standard[w] + 1) else w] += n
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--data", type=Path, default=ROOT / "data/arabic")
    ap.add_argument("--words", type=int, default=200000)
    ap.add_argument("--out", type=Path, default=ROOT / "dart/lib/assets/arabic_words.xz")
    args = ap.parse_args()
    args.data.mkdir(parents=True, exist_ok=True)
    for name, (repo, commit, path) in SOURCES.items():
        if not (args.data / name).exists():
            part = args.data / f"{name}.part"
            subprocess.run(["curl", "-fsSL", "-o", part, HUB.format(repo, commit, path)], check=True)
            part.rename(args.data / name)
    cache = args.data / "counts.pkl"
    if cache.exists():
        counts = pickle.loads(cache.read_bytes())
    else:
        counts = defaultdict(Counter)
        with ProcessPoolExecutor(3) as pool:
            for found in pool.map(count_file, [args.data / name for name in SOURCES]):
                for name, c in found.items():
                    counts[name] += c
        cache.write_bytes(pickle.dumps(dict(counts)))

    standard = counts["wiki"]
    frequency = Counter()
    seen = Counter()
    for name, share in SHARES.items():
        c = counts[name] if name == "wiki" else careful_spelling(counts[name], standard)
        total = sum(c.values())
        for w, n in c.items():
            frequency[w] += share * n / total
            seen[w] += n
    words = [
        (w, f) for w, f in frequency.most_common()
        if seen[w] >= 3 and len(w) <= 15 and not LONG.search(w) and (len(w) > 1 or w == "و")
    ][: args.words]
    # Tenths of the natural logarithm: how much rarer than the most frequent word
    top = math.log(words[0][1])
    rows = sorted((w, min(255, round(10 * (top - math.log(f))))) for w, f in words)
    # Each word without the letters that it shares with the one before
    lines, last = [], ""
    for w, cost in rows:
        shared = next((i for i, (a, b) in enumerate(zip(w, last)) if a != b), min(len(w), len(last)))
        lines.append(f"{chr(48 + shared)}{w[shared:]}{cost}")
        last = w
    data = "\n".join(lines).encode()
    packed = lzma.compress(data, format=lzma.FORMAT_XZ, check=lzma.CHECK_CRC32, preset=9 | lzma.PRESET_EXTREME)
    args.out.write_bytes(packed)
    print(f"{args.out.name}: {len(rows):,} words, {len(packed) / 1e3:,.0f} kB")


if __name__ == "__main__":
    main()
