"""Cross-check the C++ transcriber on each full line in the frozen 20-poem panel."""
from collections import Counter
import hashlib
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'third_party/poetry-kitab/scripts'))
import arud_engine as engine


def main(binary, folder):
    lines = []
    for row in json.loads((ROOT / "dist/benchmark_arabic.json").read_text()).values():
        if not row['counts'].get('lines'):
            continue
        slug = row['url'].split('/')[-2]
        data = (Path(folder)/slug/'poem.json').read_bytes()
        assert hashlib.sha256(data).hexdigest() == row['sha256']
        poem = json.loads(data)
        for i, line in enumerate(poem['abyat']):
            a, b = [line[k].strip() for k in ('sadr', 'ajuz')]
            if a and b:
                lines.append((slug, i + 1, a, b, poem['meter']))
    inputs = ''.join(a + ' # ' + b + '\n' for _, _, a, b, _ in lines)
    out = subprocess.check_output([binary], input=inputs, text=True)
    stats = Counter()
    dfa = engine.build_exact_dfa(engine.build_submeter_languages())
    for (slug, i, a, b, target), result in zip(lines, out.splitlines(), strict=True):
        report = json.loads(result)
        stats[report['status']] += 1
        exact = [engine.base_meter(x['form']) for x in report.get('matches', [])]
        suggestions = {engine.base_meter(x['form']) for x in report.get('review', [])}
        valid, predicted, _ = dfa.check_bayt(a, b)
        if bool(exact) != valid or (valid and exact[0] != predicted):
            stats["decision_differences"] += 1
            print(slug, i, predicted, exact, file=sys.stderr)
        for key, text in [('first', a), ('second', b)]:
            if report.get(key) != engine.hemistich_to_bits(text):
                stats['transcription_differences'] += 1
                print(slug, i, key, report.get(key), engine.hemistich_to_bits(text), file=sys.stderr)
        stats['correct'] += exact[:1] == [target]
        stats['reviewed'] += bool(suggestions)
        stats['review_includes_target'] += target in suggestions
        stats['only_target'] += suggestions == {target}
    print(json.dumps(dict(stats, lines=len(lines)), indent=2))
    if len(lines) != 754 or stats['correct'] != 657 or stats['decision_differences'] or stats['transcription_differences']:
        raise SystemExit(1)


if __name__ == '__main__':
    main(*sys.argv[1:])
