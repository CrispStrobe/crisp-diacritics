"""Local evaluations. See third_party/README.md for revisions and usage."""
import argparse
from collections import Counter
import csv
from itertools import islice
import json
from pathlib import Path
import re
import sys

from fontTools.ttLib import TTFont
import uharfbuzz as hb

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'third_party/tashkeel-kitab/scripts'))
import eval_font as tashkeel


def load(path):
    return hb.Font(hb.Face(hb.Blob(path.read_bytes()))), TTFont(path).getGlyphOrder()


def meter(font, text):
    face, names = font
    buf = hb.Buffer()
    buf.add_str(text)
    buf.guess_segment_properties()
    hb.shape(face, buf)
    glyphs = [names[i.codepoint] for i in buf.glyph_infos]
    if any(g.startswith('pk_wave_') for g in glyphs):
        return []
    return [g[9:] for g in glyphs if g.startswith('pk_badge_')]


def verse(poem, old, new):
    scores = Counter(lines=0, upstream=0, fork=0, spaces=0, changed_spaces=0)
    for line in poem['abyat']:
        halves = [line[k].strip() for k in ('sadr', 'ajuz')]
        if not all(halves):
            continue
        scores['lines'] += 1
        for key, font, sep in [('upstream', old, ' # '), ('fork', new, ' # '), ('spaces', new, '   ')]:
            result = meter(font, sep.join(halves))
            scores[key] += result == [poem['meter']]
        scores['changed_spaces'] += result != meter(old, '   '.join(halves))
    return scores


def prose(stream, font):
    scores = Counter(words=0, original=0, prepared=0, internal_original=0, internal_prepared=0)
    for row in islice(csv.reader(stream), 150):
        text = row[1]
        _, gold = tashkeel.parse_segment(text)
        bare = ''.join(c for c in text if c not in tashkeel.DIACRITICS)
        clean = re.sub(r'[ \t\xa0]+', ' ', bare.replace('\u200f', '')).strip()
        for key, sample in [('original', bare), ('prepared', clean)]:
            pred = tashkeel.parse_segment(tashkeel.shape_to_diacritized(*font, sample))[1]
            for (u, g), (v, d) in zip(gold, pred, strict=True):
                if u != v:
                    raise ValueError('Word boundaries changed')
                if any(g):
                    scores['words'] += key == 'original'
                    scores[key] += g == d
                    scores['internal_' + key] += g[:-1] == d[:-1]
    return scores


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('hadith', nargs='?', type=Path)
    parser.add_argument('--poems', nargs='+', type=Path)
    args = parser.parse_args()
    if args.hadith:
        vowel = load(Path('third_party/tashkeel-kitab/TashkeelKitab.ttf'))
        for source in ('Sunan_Al-Darimi', 'Sunan_Al-Nasai', 'Sunan_Ibn-Maja'):
            path = args.hadith / source / (source.lower() + '_ahadith_mushakkala_mufassala.utf8.csv')
            with path.open(encoding='utf-8-sig', newline='') as stream:
                print(source, prose(stream, vowel))
    if args.poems:
        old = load(Path('third_party/poetry-kitab/PoetryKitab.ttf'))
        new = load(Path('dist/CrispArud.ttf'))
        total = Counter()
        for path in args.poems:
            total.update(verse(json.loads(path.read_bytes()), old, new))
        print(total)
