"""Add # to the Poetry Kitab delimiters without retraining the metre engine."""
from pathlib import Path
from fontTools.ttLib import TTFont


def build():
    source = Path('third_party/poetry-kitab/PoetryKitab.ttf')
    font = TTFont(source, recalcTimestamp=False)
    cmap = font.getBestCmap()
    star, hashmark = (cmap[ord(c)] for c in '*#')
    changed = 0
    for lookup in font['GSUB'].table.LookupList.Lookup:
        for sub in lookup.SubTable:
            mapping = getattr(getattr(sub, 'ExtSubTable', sub), 'mapping', {})
            if mapping.get(star) == [star, 'pk_sep']:
                mapping[hashmark] = [hashmark, 'pk_sep']
                changed += 1
    if changed != 2:
        raise ValueError('Unexpected Poetry Kitab delimiter lookups')
    names = {1:'Crisp Arud', 2:'Regular', 3:'Crisp Arud Regular 1.001',
             4:'Crisp Arud Regular', 5:'Version 1.001', 6:'CrispArud-Regular',
             16:'Crisp Arud', 17:'Regular'}
    for record in font['name'].names:
        if record.nameID in names:
            record.string = names[record.nameID].encode(record.getEncoding())
    font['head'].fontRevision = 1.001
    font.save('dist/CrispArud.ttf')
    font.flavor = 'woff2'
    font.save('dist/CrispArud.woff2')


if __name__ == '__main__':
    build()
