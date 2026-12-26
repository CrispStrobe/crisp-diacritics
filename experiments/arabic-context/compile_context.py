"""Extend the pinned upstream binary; preserve Quran tiers & existing mark guards."""
import argparse, hashlib,json
from collections import defaultdict
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2] / "third_party" / "tashkeel-kitab" / "scripts"))
from fontTools.ttLib import TTFont
from fontTools.ttLib.tables.otBase import BaseTable
import build_font as b

UPSTREAM='2968c37f4a56bc026bb657ad56750a98936c0f1ba5459d771e76f4742aaf9a37'

def build(source, rules, dest):
    if hashlib.sha256(source.read_bytes()).hexdigest()!=UPSTREAM:raise ValueError('unexpected upstream')
    font=TTFont(source,recalcTimestamp=False)
    g=font['GSUB'].table
    lookups=g.LookupList.Lookup
    insertion=39 # immediately after three Quran passes
    assert len(lookups)==137 and lookups[38].LookupType==7 and lookups[39].LookupType==7
    # Class definitions from existing two-word contextual passes.
    prev=lookups[39].SubTable[0].ExtSubTable
    nxt=lookups[40].SubTable[0].ExtSubTable
    n=36; ix=b.LETTER_TO_IDX
    def left(w):return [1,*[38+ix[c] for c in w[:0:-1]],2+ix[w[0]]] if w else []
    def right(w):return [1,*[38+ix[c] for c in w[:-1]],2+ix[w[-1]]] if w else []
    buckets=defaultdict(list)
    for r in rules:
        w=r['word']
        c0=73+(min(len(w),9)-1)*n+ix[w[0]]
        tail=[1+ix[c] for c in w[1:-1]]+[37+ix[w[-1]]]
        acts=[(i,b.DIAC_CLASSES.index(d)) for i,d in enumerate(r['marks'])]
        buckets[c0].append((left(r['left']),tail,right(r['right']),acts))
    new=b.wrap_extension_lookup(b.build_chunked_chain_subtables(font.getReverseGlyphMap(),prev.InputClassDef.classDefs,prev.BacktrackClassDef.classDefs,nxt.LookAheadClassDef.classDefs,buckets),flags=b.IGNORE_MARKS)
    def shift(obj):
        if isinstance(obj,BaseTable):
            if type(obj).__name__=='SubstLookupRecord' and obj.LookupListIndex>=insertion:obj.LookupListIndex+=1
            for k,v in vars(obj).items():
                if k!='reader':shift(v)
        elif isinstance(obj,(list,tuple)):
            for v in obj:shift(v)
    # Force lazy decoding before walking object attributes.
    g.ensureDecompiled(recurse=True)
    for lookup in lookups:shift(lookup)
    for record in g.FeatureList.FeatureRecord:
        f=record.Feature
        f.LookupListIndex=[i+(i>=insertion) for i in f.LookupListIndex]
        if record.FeatureTag=='ccmp' and 40 in f.LookupListIndex:
            f.LookupListIndex.insert(f.LookupListIndex.index(40),insertion)
            f.LookupCount=len(f.LookupListIndex)
    lookups.insert(insertion,new);g.LookupList.LookupCount=len(lookups)
    b.set_font_metadata(font,'Crisp Tashkeel')
    font['name'].setName('Version 0.100 (experimental)',5,3,1,0x409)
    font.save(dest)
    font.flavor='woff2';font.save(dest.with_suffix('.woff2'))

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('source',type=Path);p.add_argument('rules',type=Path);p.add_argument('dest',type=Path)
    a=p.parse_args()
    data=json.loads(a.rules.read_bytes())
    if data['baseline_sha256']!=UPSTREAM:raise ValueError('rules baseline mismatch')
    build(a.source,data['rules'],a.dest)
