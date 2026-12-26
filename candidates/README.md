# Default reading candidates

The released files and their historical studies stay together in dist/. This directory separates experimental binaries from those results. Build the matching Hebrew and Arabic candidates with the commands in the branch workflow. The Greek files were built with scripts/rebuild_greek_font.py from the previous release. Run the paired scorer from the repository root with locally acquired TEI or Sefaria JSON editions.

```sh
python scripts/compare_defaults.py greek data/defaults/*.xml
python scripts/compare_defaults.py hebrew data/defaults/*-on-*.json
```

See the root README for edition pins, denominators, limitations and the five completed Hebrew samples. A work with no net improvement can still have changed readings.

| Vetera Novis work | Words | 6.105 | 6.106 | Gained | Lost |
|---|---:|---:|---:|---:|---:|
| aristotelis-de-mundo | 6441 | 6115 | 6115 | 0 | 0 |
| aristotelis-politica | 65499 | 63525 | 63531 | 10 | 4 |
| aristotelis-rhetorica | 43174 | 41440 | 41468 | 32 | 4 |
| plato-alcibiades-1 | 10272 | 9791 | 9829 | 41 | 3 |
| plato-greater-hippias | 8454 | 8097 | 8117 | 22 | 2 |
| plato-hipparchus | 2241 | 2168 | 2171 | 3 | 0 |
| plato-lesser-hippias | 4186 | 4022 | 4026 | 5 | 1 |
| plato-menexenus | 4810 | 4642 | 4642 | 0 | 0 |
| plato-minos | 2827 | 2718 | 2724 | 6 | 0 |
| plato-theages | 3465 | 3289 | 3292 | 3 | 0 |

| Sefaria edition | Words | 2.006 | 2.007 | Gained | Lost |
|---|---:|---:|---:|---:|---:|
| Sforno on Deuteronomy | 10000 | 8785 | 8817 | 32 | 0 |
| Rashi on Jonah | 725 | 623 | 624 | 1 | 0 |
| Rashi on Job | 10000 | 8433 | 8435 | 2 | 0 |
| Rashi on Amos | 3698 | 3094 | 3094 | 0 | 0 |
| Ramban on Genesis | 10000 | 8735 | 8738 | 3 | 0 |
