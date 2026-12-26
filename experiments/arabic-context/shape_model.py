"""Return one normalized mark sequence per word from the actual OpenType font."""
import json
from pathlib import Path
import sys

import uharfbuzz as hb
from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "third_party" / "tashkeel-kitab" / "scripts"))
import eval_font as kitab


def main():
    path = Path(sys.argv[1])
    font = hb.Font(hb.Face(hb.Blob(path.read_bytes())))
    with TTFont(path, lazy=True) as ttf:
        order = ttf.getGlyphOrder()
    answers = []
    for row in json.load(sys.stdin):
        text = kitab.shape_to_diacritized(font, order, " ".join(row))
        words = kitab.parse_segment(text)[1]
        if [word for word, _ in words] != row:
            raise ValueError("Font changed word alignment")
        answers.extend(":".join(marks) for _, marks in words)
    json.dump(answers, sys.stdout, ensure_ascii=False)


if __name__ == "__main__":
    main()
