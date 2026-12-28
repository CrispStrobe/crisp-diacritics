"""Extract the pinned Tier B benchmark for offline evaluation (never training)."""
import argparse
import hashlib
import json
from pathlib import Path
import pyarrow.parquet as pq
from collections import Counter

SHA = 'd727d08f1e18ac514526ad572c26d9647bdc08395ef9aceb8673c0f69fdd08a9'

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('parquet', type=Path)
    p.add_argument('output', type=Path)
    args = p.parse_args()
    if hashlib.sha256(args.parquet.read_bytes()).hexdigest() != SHA:
        raise ValueError('benchmark checksum mismatch')
    data = pq.read_table(args.parquet)
    if data.column_names != ['filename', 'output', 'input']:
        raise ValueError('benchmark schema mismatch')
    rows = data.to_pylist()
    if Counter(r['filename'] for r in rows) != {'Fadel_test.txt':600, 'Our-Benchmark.csv':454, 'WikiNewsTruth.txt':146}:
        raise ValueError('benchmark split mismatch')
    if any(not isinstance(v,str) or not v for r in rows for v in r.values()):
        raise ValueError('invalid benchmark row')
    with args.output.open('x',encoding='utf-8') as f:
        json.dump({'sha256': SHA, 'rows':rows},f,ensure_ascii=False)

if __name__ == '__main__':
    main()
