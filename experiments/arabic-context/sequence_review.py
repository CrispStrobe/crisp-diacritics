"""Build a text-free, revision-pinned human review queue for dense tafsir.

Non-marked letters are UNKNOWN until reviewed; even a dense paragraph may
use script conventions such as unmarked long vowels or partial vocalization.
The queue is not training data, and no score/model prediction selects rows.
"""
import csv
import hashlib
import io
import json
from pathlib import Path
import re
import sys
import unicodedata

ROOT = Path(__file__).parent
IDS = ('al-baghawi', 'al-tabari')
WORD = re.compile(r'(?:[ابتثجحخدذرزسشصضطظعغفقكلمنهوىيءآأؤإئة][\u064b-\u0652\u0670]*)+')
LETTER = re.compile(r'.[\u064b-\u0652\u0670]*')
VOWEL = re.compile(r'[\u064b-\u0650\u0652]')
MARK = re.compile(r'[\u064b-\u0652\u0670]')


def sha(data):
    return hashlib.sha256(data).hexdigest()


def stats(text):
    words = WORD.findall(unicodedata.normalize('NFC', text.replace('ٱ', 'ا')))
    letters = [LETTER.findall(w) for w in words]
    n = len(words)
    marked = sum(bool(MARK.search(w)) for w in words)
    inner = sum(len(w)-1 for w in letters)
    marked_inner = sum(bool(VOWEL.search(c)) for w in letters for c in w[:-1])
    marked_final = sum(bool(VOWEL.search(w[-1])) for w in letters)
    return dict(words=n, marked_words=marked, internal_positions=inner,
                observed_internal_vowels=marked_inner, observed_final_vowels=marked_final,
                unknown_internal_positions=inner-marked_inner, unknown_final_positions=n-marked_final,
                # These flags are only review cues, not quotation detection.
                bracketed_quote_cue=any(c in text for c in '{ }﴿﴾«»'.replace(' ', '')),
                other_editorial_cue=any(c in text for c in '()[]'))



def outside_brackets(text):
    """Contiguous spans outside balanced explicit quote cues.

    This is deliberately not a semantic Quran/hadith quotation classifier.
    Malformed or crossed delimiters reject segmentation for the whole row.
    Returned offsets are Python Unicode codepoint indices into the original.
    """
    pairs = {'{': '}', '﴿': '﴾', '«': '»'}
    ends = set(pairs.values())
    spans = []
    stack = []
    start = 0
    for i, c in enumerate(text):
        if c in pairs:
            if not stack and i > start:
                spans.append((start, i))
            stack.append(pairs[c])
        elif c in ends:
            if not stack or stack.pop() != c:
                return []
            if not stack:
                start = i + 1
    if stack:
        return []
    if start < len(text):
        spans.append((start, len(text)))
    return spans


def dense(q):
    return (20 <= q['words'] <= 160 and q['marked_words'] >= .85*q['words']
            and q['observed_internal_vowels'] >= .30*q['internal_positions'])


def read_source(cache, pin):
    raw = (cache / pin['hash']).read_bytes()
    if sha(raw) != pin['hash'] or len(raw) != pin['bytes']:
        raise ValueError('input digest mismatch')
    csv.field_size_limit(128 << 20)
    yield from csv.reader(io.StringIO(raw.decode('utf-8-sig')))


def review(cache, pins):
    result = {}
    for ident in IDS:
        pin = pins[ident]
        if pin['split'] != 'validate' or pin['licence'] != 'CC-BY-4.0':
            raise ValueError('requires held-out Tier A source')
        totals = dict(rows=0, words=0, marked_words=0, internal_positions=0,
                      observed_internal_vowels=0, observed_final_vowels=0,
                      unknown_internal_positions=0, unknown_final_positions=0)
        candidates = {'unflagged': [], 'bracketed': [], 'outside-brackets': []}
        for i, (ref, body) in enumerate(read_source(cache,pin)):
            if not re.fullmatch(r'\d+\.\d+', ref):
                raise ValueError('unexpected verse key '+ref)
            q = stats(body);totals['rows'] += 1
            for key in totals.keys()-{'rows'}:
                totals[key] += q[key]
            body_hash = sha(body.encode())
            if dense(q):
                grp = 'bracketed' if q['bracketed_quote_cue'] else 'unflagged'
                candidates[grp].append(dict(row=i, ref=ref, text_sha256=body_hash,
                                            **q, annotation_status='pending-human-review'))
            if q['bracketed_quote_cue']:
                for start, end in outside_brackets(body):
                    span = body[start:end]
                    x = stats(span)
                    if dense(x):
                        candidates['outside-brackets'].append(dict(row=i, ref=ref,
                            row_sha256=body_hash, start=start, end=end,
                            text_sha256=sha(span.encode()), **x,
                            annotation_status='pending-human-review'))
        selected={}
        for group, items in candidates.items():
            n=min(24,len(items))
            selected[group]=[items[(2*i+1)*len(items)//(2*n)] for i in range(n)]
        result[ident] = dict(pin=pin['pin'],file=pin['file'],sha256=pin['hash'],
                             totals=totals, eligible={k:len(v) for k,v in candidates.items()},
                             review=selected)
    return dict(schema=1, purpose='human review only; blank positions are unknown',
                criteria='20-160 words, >=85% marked words, >=30% observed internal vowels, evenly spaced per quote-cue class; outside-brackets spans use original codepoint offsets, not verified quotation exclusion',
                sources=result)


if __name__ == '__main__':
    if len(sys.argv) != 3:
        raise SystemExit('usage: sequence_review.py CACHE OUTPUT_JSON')
    pin=json.loads((ROOT/'sequence-inputs.json').read_text())
    output=review(Path(sys.argv[1]),pin)
    with open(sys.argv[2],'x',encoding='utf-8') as f:
        json.dump(output,f,indent=2,ensure_ascii=False)
        f.write('\n')
    print({k:{'eligible':v['eligible'],'review':sum(map(len,v['review'].values()))} for k,v in output['sources'].items()})
