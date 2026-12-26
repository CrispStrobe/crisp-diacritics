"""Recompile the context tier on the pinned 2.006 base without the training cache."""
from collections import defaultdict
import hashlib
from pathlib import Path
import struct
import sys

from fontTools.ttLib import TTFont
from fontTools.ttLib.tables.DefaultTable import DefaultTable
from fontTools.ttLib.tables.otBase import OTTableWriter, CountReference

import build_hebrew_font as builder
from font_metadata import finalize_font


def refresh(source, dest):
    if hashlib.sha256(source.read_bytes()).hexdigest() != '1220b783a1218aaa3385b902e2c7a81e4fefd7de11e94f7400576d68cdaddb41':
        raise ValueError('Expected the 2.006 desktop font from ccd6a3c')
    font = TTFont(source, lazy=True, recalcTimestamp=False)
    lookups = font['GSUB'].table.LookupList.Lookup
    context = lookups[89].SubTable[0].ExtSubTable
    chars = {glyph: chr(c) for c, glyph in font.getBestCmap().items()}
    diacs = {'': 0}
    for i, lookup in enumerate(lookups[1:], 1):
        sub = lookup.SubTable[0]
        if lookup.LookupType == 7:
            sub = sub.ExtSubTable
        if sub.__class__.__name__ != 'MultipleSubst':
            break
        seq = sub.mapping[font.getBestCmap()[ord('א')]]
        diacs[''.join(chars[g] for g in seq[1:])] = i

    n, ix = len(builder.HEB_LETTERS), builder.LETTER_TO_IDX

    def adjacent(words, reverse):
        if not words:
            return []
        word, = words
        letters = [2 + ix[c] + (n if i else 0) for i, c in enumerate(word if reverse else word[::-1])]
        return [1, *letters[::-1]]

    groups = defaultdict(list)
    for (before, w, after), marks in builder.rabbinic_rules():
        first = 1 + (1 + min(len(w), 9)) * n + ix[w[0]]
        tail = [1 + ix[c] + (n if i == len(w)-1 else 0) for i, c in enumerate(w[1:], 1)]
        actions = [(i, diacs[d]) for i, d in enumerate(marks)]
        groups[first].append((adjacent(before, True), tail, adjacent(after, False), actions))
    table, = builder.build_chunked_chain_subtables(
        font.getReverseGlyphMap(), context.InputClassDef.classDefs,
        context.BacktrackClassDef.classDefs, context.LookAheadClassDef.classDefs, groups)
    writer = OTTableWriter(tableTag='GSUB')
    writer["LookupType"] = CountReference({"LookupType": 6}, "LookupType")
    table.compile(writer, font)
    data = bytearray(font.reader['GSUB'])

    def offset(pos):
        return struct.unpack_from('>H', data, pos)[0]

    # Repoint just this extension, retaining shared offsets in other tables.
    directory = offset(8)
    lookup = directory + offset(directory + 2 + 2 * 89)
    extension = lookup + offset(lookup + 6)
    if (offset(lookup), offset(lookup+4), offset(extension), offset(extension+2)) != (7, 1, 1, 6):
        raise ValueError('Unexpected context lookup layout')
    struct.pack_into('>I', data, extension + 4, len(data) - extension)
    data.extend(writer.getAllData())
    finalize_font(font, 'hebrew')
    font['GSUB'] = DefaultTable('GSUB')
    font['GSUB'].data = bytes(data)
    font.save(dest)
    font.flavor = 'woff2'
    font.save(dest.with_suffix('.woff2'))


if __name__ == '__main__':
    refresh(Path(sys.argv[1]), Path(sys.argv[2]))
