#!/usr/bin/env python3
"""Sample 20 individually pinned Vetera Novis Greek witnesses.

Inputs are the separate Greek TEI exports from the CrispFolio commentary
registry (normalised publication export date), or the matching unchanged
old HF payload for reuse. English, notes, headings and apparatus excluded.
This is a non-independent reader stress panel, never model training.
"""
import argparse
from concurrent.futures import ProcessPoolExecutor
import hashlib
import json
from pathlib import Path
from eval_greek_tei import sentences
from eval_greek_works import evaluate, shaper

def sha(raw):return hashlib.sha256(raw).hexdigest()

def sample(lines,limit):
    if limit<=0:raise ValueError('positive sample size required')
    n=len(lines);k=min(n,limit)
    return [lines[(2*i+1)*n//(2*k)] for i in range(k)] if k else []

def score(task):
    p,cache,font,baseline,limit=task
    old=p.get('reuse')
    # The cache contains the exact registered Greek export bytes, or its
    # previously published equivalent with the pinned original header.
    raw=(cache/(p['slug']+'.grc.xml')).read_bytes()
    expected=old if old and sha(raw)==old['sha256'] else p
    if len(raw)!=expected['bytes'] or sha(raw)!=expected['sha256']:raise ValueError(p['slug']+': source bytes changed')
    if p['language']!='grc' or p['source']['license_code'] not in ('CC-BY-4.0','CC-BY-SA-4.0'):raise ValueError('unsupported witness')
    all_lines=[line for line in sentences(raw) if line.strip()]
    lines=sample(all_lines,limit)
    new=evaluate(lines,shaper(font)[1]);previous=evaluate(lines,shaper(baseline)[1])
    for key in ('words','marked_words','both_words','supplied_words','sentences','excluded_sentences','excluded_tokens'):
        if new[key]!=previous[key]:raise ValueError('denominator changed: '+p['slug'])
    return dict(slug=p['slug'],author=p['author'],source=p['source']['source_url'],
                licence=p['source']['license_code'],sha256=sha(raw),bytes=len(raw),available_sentences=len(all_lines),
                sampled_sentences=len(lines),current=new,baseline=previous)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--registry',type=Path,required=True)
    parser.add_argument('--cache',type=Path,required=True)
    parser.add_argument('--font',type=Path,default=Path('dist/PolytonicGentium.ttf'))
    parser.add_argument('--baseline',type=Path,required=True)
    parser.add_argument('--limit',type=int,default=250)
    parser.add_argument('--jobs',type=int,default=1)
    args=parser.parse_args();raw=args.registry.read_bytes()
    entries=[p for p in json.loads(raw)['works'] if p['language']=='grc']
    if len(entries)!=20 or len({p['slug'] for p in entries})!=20:raise ValueError('expected 20 distinct Greek witnesses')
    with ProcessPoolExecutor(max_workers=args.jobs) as pool:
        results=list(pool.map(score,[(p,args.cache,args.font,args.baseline,args.limit) for p in entries]))
    print(json.dumps(dict(schema=1,registry_sha256=sha(raw),font_sha256=sha(args.font.read_bytes()),
        baseline_sha256=sha(args.baseline.read_bytes()),sample_limit=args.limit,
        provenance='Corrected digital editions, often First1K Greek; potential overlap with existing evaluation and training. Not independent gold. No text used for fitting.',
        works=results),ensure_ascii=False,indent=2))
if __name__=='__main__':main()
