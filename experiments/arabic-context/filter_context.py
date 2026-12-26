"""Remove any contextual rule matching the immutable Quran control."""
import json,re,sys
from pathlib import Path
import train_context as t

model=json.loads(Path(sys.argv[1]).read_bytes())
guard=set()
for line in Path(sys.argv[2]).read_text().splitlines():
 if not re.match(r'^\d+\|\d+\|',line):continue
 _, gold=t.words(line.split('|',2)[2]); tokens=[u for u,_ in gold]
 for i in range(len(tokens)):guard.update(t.contexts(tokens,i))
before=len(model['rules'])
model['rules']=[r for r in model['rules'] if (r['left'],r['word'],r['right']) not in guard]
# Upstream still wins in all guarded Quran contexts.
model['quran_guard_sha256']=t.sha(Path(sys.argv[2]))
print(before,len(model['rules']))
Path(sys.argv[3]).write_text(json.dumps(model,ensure_ascii=False,indent=2)+'\n')
