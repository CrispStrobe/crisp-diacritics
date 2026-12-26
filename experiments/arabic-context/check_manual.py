"""Regression: supplied diacritics on every target character are never displaced."""
import argparse, json, re
from pathlib import Path
import uharfbuzz as hb
import train_context as t
from collections import Counter

def shape(font,text):
    f,names=font
    buf=hb.Buffer();buf.add_str(text);buf.guess_segment_properties();hb.shape(f,buf)
    return [(names[i.codepoint],i.cluster,p.x_advance,p.y_advance,p.x_offset,p.y_offset) for i,p in zip(buf.glyph_infos,buf.glyph_positions)]

def check(base,candidate,corpus):
    fs=t.font(base),t.font(candidate)
    counts=Counter()
    for book,ref,text in t.verses(corpus):
        if t.split(book)!='test':continue
        bare,gold=t.words(text)
        if not gold:continue
        # Apply gold marks to every marked word (including intentionally bare letters).
        marked=' '.join(''.join(c+d for c,d in zip(w,marks,strict=True)) for w,marks in gold)
        if not marked:continue
        counts['segments']+=1
        counts['fully_marked_changed']+=shape(fs[0],marked)!=shape(fs[1],marked)
        # Compare deliberately marked words at alternate positions in a partially
        # vocalized sentence; ignore advances/positions of other words.
        parts=[]; explicit=set(); cursor=0
        for i,(w,marks) in enumerate(gold):
            p=''.join(c+d for c,d in zip(w,marks)) if i%2==0 else w
            if i%2==0 and any(marks):explicit.update(range(cursor,cursor+len(p)))
            parts.append(p);cursor+=len(p)+1
        partial=' '.join(parts)
        a,b=[[(x[0],x[1]) for x in shape(f,partial) if x[1] in explicit] for f in fs]
        counts['partially_marked_changed']+=a!=b
    return dict(counts)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('base',type=Path);p.add_argument('candidate',type=Path);p.add_argument('corpus',type=Path)
    a=p.parse_args();print(json.dumps(check(a.base,a.candidate,a.corpus),indent=2))
