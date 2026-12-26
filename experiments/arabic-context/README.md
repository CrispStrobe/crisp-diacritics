# Arabic contextual rule and neural-teacher pilot (not a release)

This is research against the exact upstream Tashkeel Kitab binary SHA-256 `2968c37f4a56bc026bb657ad56750a98936c0f1ba5459d771e76f4742aaf9a37`. The current default font and Qur'an/poetry modes are unchanged.

Training text: public-domain [Van Dyck Arabic Bible](https://ebible.org/Scriptures/arb-vd_vpl.zip), extracted `arb-vd_vpl.txt` SHA-256 `d4c5f88685286f43d1bbd406883adda836d7ca2a69febe5af7b0d3c2d5841e93`. Train/dev/test by whole books (no random verse leakage between these splits, but a common edition and possible repeated quotations). Normalize hamzat waṣl to plain alef for both competitors. Score only words with at least one source mark. The held-out group comprises Ruth, Jonah, Mark, Job, Isaiah and Romans; the development group Exodus, 2 Samuel, Proverbs, Matthew and 1 Corinthians.

| Evaluation | Words | Upstream | Guarded rules |
|---|---:|---:|---:|
| Van Dyck dev books | 56,146 | 35,893 | 37,333 |
| Van Dyck test books | 44,689 | 28,013 | 29,003 |
| Tanzil Simple, normalized test | 78,218 | 68,294 | 68,294 |
| Nahw speech transcription | 4,036 | 1,674 | 1,674 |
| Abu Dawud first 400, separate evaluation-only edition | 24,155 | 16,726 | 16,758 |

Initial 2,299 rules rejected: Quran losses and modern-speech losses. Guarding all observed Tanzil contexts leaves 2,182 rules and exact Quran segment agreement on all 6,236 verses. This is a fixed control, not an independent Quran test. The candidate changed glyphs on 94 fully supplied test segments (including letters with no marks) and in 48 partially marked segments at explicitly marked words, compared with upstream. It is not safe to promote until these differences are explained and a strict preservation test passes.

The separate CPU MLP trained on 199,999 Arabic characters from training books only, 48 hidden units and 99,038 parameters. Dev chose confidence threshold 0.65. On held-out test books it yielded 29,708/44,689 whole-word matches (+1,695, 3,546 gains and 1,851 losses). It did not converge fully in six epochs, is not independently validated across genres, and has no deployment path. It must not be used to replace explicit input marks.

## Reproduce

From this directory, download the source Bible zip, extract the VPL, and use the exact source SHA. For the Quran guard, use Tanzil Simple numbered verbatim text with full licence notice; its control-only SHA is recorded in `rules-safe.json`. Nahw's CC BY 4.0 dataset is pinned at `67fe23fcce97629d29353498e74323d8775946b3`; use the source transcripts only. The optional Abu Dawud evaluation is the first 400 records from the fawazahmed0/hadith-api `df57907be35291c91ad6a6691180e22ca9920784` edition. Do not redistribute that evaluation source until the edition rights are resolved.

```sh
UP=../../third_party/tashkeel-kitab/TashkeelKitab.ttf
python train_context.py avd.txt "$UP" rules.json
python filter_context.py rules.json quran.txt rules-safe.json
python compile_context.py "$UP" rules-safe.json CrispTashkeelSafe.ttf
python train_context.py avd.txt "$UP" safe-report.json --candidate CrispTashkeelSafe.ttf
python check_controls.py "$UP" CrispTashkeelSafe.ttf > safe-controls.json
python check_manual.py "$UP" CrispTashkeelSafe.ttf avd.txt > manual.json
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python train_teacher.py avd.txt "$UP" teacher.json --out teacher.npz
```

Next: collect fully pointed historical text independent from this Bible; separate script styles and editions; test actual mark preservation, independent Quran contexts and modern Arabic; define case-ending and partial-pointing tasks separately. Never silently substitute raw OCR or unvocalized books as correct labels. The historical corpus plan is maintained in CrispFolio.
