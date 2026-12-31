# Testing ענין before זה

> **Status:** Promoted in **Niqqud Noto 2.008** (`3167d059...`): removing `זה` from the `ענין` / `בענין` construct overrides while retaining all six noun-construct rules improved the eight paired commentaries by `+19` net vs `2.007` (`+193 / -6`, net `+187` vs `2.006`) and gained `+129 / 0` regressions across the 86 Sefaria works, with WLC (`23,213/23,213`) and all 18 Mishnah tractates unchanged.

The earlier `2.007` construct override predicted patah under the yod before זה.
This trial removed that override for ענין and בענין while leaving the six noun rules intact.
It falls back to the existing model, so these source counts alone cannot predict font accuracy.

Across the first 13 editions in the pinned CrispFolio Sefaria collection, six contained the target pair.
All 13 SHA-256 digests matched. None is one of the 24 commentary books in the earlier trial.
These editions may overlap earlier training or evaluation corpora.

| Context | Qamats | Patah |
|---|---:|---:|
| ענין זה | 41 | 3 |
| בענין זה | 93 | 0 |
| ענין הכתוב | 1 | 3 |
| ענין המצוה | 1 | 6 |

Sefer HaChinukh contributes 118 of 137 target pairs. Excluding it leaves 16 qamats and three patah.
Sifrei Devarim has two patah against one qamats. The other exception comes from Mei HaShiloach.
The remaining four noun contexts had no hits. The audit counts only adjacent tokens in one segment,
allowing trailing sentence punctuation on the second word. It excludes plene עניין and other prefixes.

Run from the repository root with Node 20+, then use the normal Hebrew build prerequisites.

```sh
node experiments/hebrew-inyan/audit.mjs > /tmp/inyan.json
diff -u experiments/hebrew-inyan/counts.json /tmp/inyan.json
python -m unittest discover -s tests -p test_inyan_trial.py
python scripts/build_hebrew_font.py --inyan-trial-dir data/inyan
```

Compare shaped outputs with 2.007 on these segments, the original commentaries, scripture,
modern controls and Dart before considering a release. Check the three exceptions by hand.
