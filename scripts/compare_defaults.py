"""Score matching bare inputs with two font releases."""
import argparse
from collections import Counter
import hashlib
from itertools import islice
import json
from pathlib import Path
import unicodedata
from urllib.request import urlopen

import eval_greek_works as greek
import eval_greek_tei as tei
import eval_hebrew_works as hebrew


def compare(rows):
    c = Counter(dict.fromkeys(('words', 'before', 'after', 'gains', 'losses'), 0))
    for gold, old, new in rows:
        c['words'] += 1
        c['before'] += old == gold
        c['after'] += new == gold
        c['gains'] += old != gold and new == gold
        c['losses'] += old == gold and new != gold
    return dict(c)


def greek_words(data, fonts):
    for line in tei.sentences(data):
        text = unicodedata.normalize("NFC", line)
        if any(unicodedata.category(c).startswith('M') for c in text + greek.strip_pitch(text)):
            continue
        words = greek.G.extract_greek_words(text)
        if words:
            bare = greek.G.strip_diacritics(text)
            old, new = (f(bare, words) for f in fonts)
            for (_, gold), a, b in zip(words, old, new, strict=True):
                yield gold, a, b


def hebrew_words(data, fonts):
    for line in hebrew.segments(json.loads(data)):
        outputs = []
        for state in fonts:
            hebrew.C._state = state
            outputs.append(hebrew.predictions((line, False)))
        for (u, gold, a), (_, _, b) in zip(*outputs, strict=True):
            if len(u) > 1 and any(gold):
                yield gold, a, b


def run(args):
    is_gr = args.lang == 'greek'
    name = 'PolytonicGentium.ttf' if is_gr else 'NiqqudNoto.ttf'
    fonts, hashes = [], []
    for folder in (args.baseline, args.fonts):
        path = folder / name
        hashes.append(hashlib.sha256(path.read_bytes()).hexdigest())
        if is_gr:
            fonts.append(greek.shaper(path)[1])
        else:
            hebrew.C.open_font(str(path), {})
            fonts.append(hebrew.C._state.copy())
    rows = {}
    if args.download:
        if args.paths:
            raise ValueError('Specify local files or --download')
        manifest = json.loads(Path('dist/benchmark_defaults.json').read_bytes())
        args.cache.mkdir(parents=True, exist_ok=True)
        for expected, item in manifest[args.lang]['works'].items():
            path = args.cache / item['file']
            if not path.exists():
                with urlopen(item['url'], timeout=90) as response:
                    data = response.read()
                if hashlib.sha256(data).hexdigest() != expected:
                    raise ValueError(item['file'])
                path.write_bytes(data)
            if hashlib.sha256(path.read_bytes()).hexdigest() != expected:
                raise ValueError(path)
            args.paths.append(path)
    if not args.paths:
        raise ValueError('No sources')
    for path in args.paths:
        data = path.read_bytes()
        digest = hashlib.sha256(data).hexdigest()
        if digest in rows:
            raise ValueError('Duplicate edition')
        tokens = greek_words(data, fonts) if is_gr else islice(hebrew_words(data, fonts), args.limit)
        rows[digest] = dict(file=path.name, counts=compare(tokens))
    return dict(baseline_sha256=hashes[0], font_sha256=hashes[1], works=rows)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('lang', choices=['greek', 'hebrew'])
    parser.add_argument('paths', nargs='*', type=Path)
    parser.add_argument('--baseline', type=Path, required=True)
    parser.add_argument('--fonts', type=Path, default=Path('dist'))
    parser.add_argument('--download', action='store_true')
    parser.add_argument('--cache', type=Path, default=Path('data/defaults'))
    parser.add_argument('--limit', type=int, default=None, help='pointed words per Hebrew work')
    print(json.dumps(run(parser.parse_args()), ensure_ascii=False, indent=2))
