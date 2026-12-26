"""Measure controls without training, retaining the same preprocessing for both."""
import sys,json,re,hashlib
from pathlib import Path
from collections import Counter
import train_context as t

base,candidate=map(Path,sys.argv[1:3])
fonts=t.font(base),t.font(candidate)
def data():
 for line in Path('quran.txt').read_text().splitlines():
  if re.match(r'^\d+\|\d+\|',line):yield 'quran',line.split('|',2)[2]
 for line in Path('nahw-transcriptions.jsonl').read_text().splitlines():
  yield 'nahw',json.loads(line)['transcription']
 # separately licensed existing hadith evaluation; no fitting on these
 if Path('abudawud.json').exists():
  for row in json.loads(Path('abudawud.json').read_text())['hadiths'][:400]:
   yield 'hadith_abudawud_first_400',row['text']
counts={}
for group,text in data():
 bare,gold=t.words(text)
 if not gold:continue
 a,b=[t.predict(f,bare,gold) for f in fonts]
 c=counts.setdefault(group,Counter())
 c.update(segments=1,exact_before=int(all(x==g for (_,g),x in zip(gold,a))),exact_after=int(all(x==g for (_,g),x in zip(gold,b))),changed_segments=int(a!=b))
 for (_,g),x,y in zip(gold,a,b):
  if not any(g):continue
  c.update(words=1,before=int(x==g),after=int(y==g),gains=int(x!=g and y==g),losses=int(x==g and y!=g),internal_before=int(x[:-1]==g[:-1]),internal_after=int(y[:-1]==g[:-1]))
print(json.dumps(counts,indent=2))
