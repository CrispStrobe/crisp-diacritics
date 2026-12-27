"""Audit scansion by line without retaining the edition. Supply local Shawared files."""
from collections import Counter
import argparse
import hashlib
import json
from pathlib import Path
import sys

from compare_arabic import load, hb, meter

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'third_party/poetry-kitab/scripts'))
import arud_engine as engine


def render(font, text):
    face, names = font
    buf = hb.Buffer()
    buf.add_str(text)
    buf.guess_segment_properties()
    hb.shape(face, buf)
    glyphs = [names[i.codepoint] for i in buf.glyph_infos]
    return ([g[9:] for g in glyphs if g.startswith('pk_badge_')],
            sum(g.startswith('pk_wave_') for g in glyphs))


def classify(badges, waves, target, reference):
    if not waves and badges == [target]:
        return 'match'
    valid, name, side = reference
    if valid and name == target:
        return 'font_disagreement'
    if valid:
        return 'other_metre'
    return 'incompatible_halves' if side == 'mismatch' else 'unmatched_' + side


def inspect(dfa, font, sample, index):
    expected = sample['meter']
    counts, records = Counter(), []
    for line, item in enumerate(sample['abyat'], 1):
        a, b = [item[k].strip() for k in ('sadr', 'ajuz')]
        if not a or not b:
            continue
        badges, waves = render(font, a + ' # ' + b)
        result = classify(badges, waves, expected, dfa.check_bayt(a, b))
        counts[result] += 1
        if result == 'match':
            continue
        halves = []
        for half in (a, b):
            _, choices, dead, position = dfa.check_hemistich(half)
            halves.append(dict(accepted=sorted(choices), first_dead_bit=position if dead else None))
        records.append(dict(line=line, expected=expected, badges=badges, waves=waves,
                            reason=result, halves=halves,
                            spaces_match=meter(font, a+'   '+b) == [expected]))
    if sum(counts.values()) != index['lines'] or counts['match'] != index['fork']:
        raise ValueError('published denominator or match count changed')
    return counts, records


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('poems', type=Path, help='local content/poems directory')
    parser.add_argument('out', type=Path)
    args = parser.parse_args()
    pinned = json.loads((ROOT/'dist/benchmark_arabic.json').read_text())
    font = load(ROOT / 'dist/CrispArud.ttf')
    dfa = engine.build_exact_dfa(engine.build_submeter_languages())
    totals, results = Counter(), {}
    for entry in pinned.values():
        if not entry['counts'].get('lines'):
            continue
        slug = entry['url'].split('/')[-2]
        raw = (args.poems / slug / 'poem.json').read_bytes()
        if hashlib.sha256(raw).hexdigest() != entry['sha256']:
            raise ValueError('source changed: ' + slug)
        counts, results[slug] = inspect(dfa, font, json.loads(raw), entry['counts'])
        totals.update(counts)
    if len(results) != 20 or sum(totals.values()) != 754 or totals['match'] != 657:
        raise ValueError('expected all 20 pinned poems')
    report = dict(font_sha256=hashlib.sha256((ROOT/'dist/CrispArud.ttf').read_bytes()).hexdigest(),
                  counts=totals, misses=results)
    args.out.write_text(json.dumps(report, indent=2, sort_keys=True)+'\n')
    print(dict(totals))


if __name__ == '__main__':
    main()
