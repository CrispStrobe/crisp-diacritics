# Connecting vowels on additional Arabic editions

**Keep the retained CLI.** The narrow rule improved all five sampled volumes of al-Ṭūsī, from 16,473 to 16,511 normalized matches in 24,529 marked words (+0.155 percentage points). It gained 42 and lost four. On the Van Dyck Bible it gained 41 and lost 21. Ten biblical books and three Tashkeela excerpts declined overall. The grammar sample was too small to distinguish the rules on whole words.

The [previous diagnosis](calibration.md) suggested protecting kasra from substitution with sukūn. We fixed the two policies before scoring these editions. Both apply only to additional edits proposed by the selective predictor and leave the retained model's own decisions intact.

- **Selective** uses the original experimental margins.
- **Broad** blocks every plain kasra → sukūn substitution by that predictor.
- **Before ال** blocks it only when the following parsed word starts with alif and lām, including normalized alif waṣla. The prefix test does not identify every connecting vowel or distinguish all instances of the article.

## Interpretation

The three new evaluation groups together supplied 81,223 marked words. The narrow rule gained 58 matches over the CLI, compared with 30 for broad protection and 47 for selective alone. These are grouped observations from one author's five volumes, a grammar and a single translation spanning 66 books. Treat the nine previously examined Tashkeela excerpts separately. On those controls, selective alone gained more than either protective rule.

The tables give net normalized word matches / net recovered supplied positions against the same CLI on the same marked words. Whole words ignore dagger alif. Position recovery requires every supplied mark at that letter. Three narrow edits across the entire experiment fell on unlabeled endings. No trial changed mark counts relative to the CLI. This measures reconstruction of normalized bare text. It does not measure edits to partially pointed input in the reader.

## Reproduction and limits

The [input manifest](connecting-inputs.json) records the [CrispFolio snapshot](https://huggingface.co/datasets/cstr/crispfolio-sources/tree/1feeb1f2999dd0549db2b31ffc29625e2e7006f6), hashes, licences and attribution. No text is bundled. Thaqalayn provides Arabic reports only. Vocalization provenance is uncertain. The Wikisource grammar includes a page awaiting correction. Tashkeela witnesses are excerpts. Share-alike and GPL material stays evaluation-only.

Sample at most 512 rows per input, or 64 verses per Bible book, at evenly spaced midpoints. Remove empty rows, within-input duplicates and shared passages against training, the original nine controls and earlier scored inputs in manifest order. The screen checks full rows and eight-word spans. It cannot rule out shorter quotations, exposure during upstream font training or overlap with earlier evaluation rounds. This left 479 al-Ṭūsī reports, 46 grammar rows, 3,864 verses and 965 Tashkeela rows with marked words.

Run from this directory after [local setup](README.md) with a new report path.

```sh
node connecting.mjs ./cache ./connecting-report.json
node connecting_summary.mjs ./connecting-report.json
```

The compact model reproduced SHA-256 `992d816dfd8055bbee1157be023bcf321711af52da14aaeb1537e3a6ecd1d9ef`. The report records counts before and after each trial. The summary validates paired counts and emits the tables below.

## By source

| Input | Marked words | Supplied positions | Selective | Broad | Before ال |
|---|---:|---:|---:|---:|---:|
| thaqalayn | 24529 | 75122 | +28 / +37 | +9 / +18 | +38 / +47 |
| arabic-wikisource | 1425 | 3758 | -1 / 0 | 0 / +1 | 0 / +1 |
| tashkeela | 71168 | 227898 | +36 / +48 | +12 / +23 | +17 / +29 |
| van-dyck | 55269 | 187429 | +20 / +32 | +21 / +32 | +20 / +32 |

## Per input

| Input | Marked words | Supplied positions | Selective | Broad | Before ال |
|---|---:|---:|---:|---:|---:|
| tahdhib-al-ahkam | 8811 | 27177 | +12 / +16 | +7 / +11 | +15 / +19 |
| tahdhib-al-ahkam-vol-2 | 3982 | 12257 | +6 / +6 | +1 / +1 | +8 / +8 |
| tahdhib-al-ahkam-vol-3 | 4385 | 13238 | +6 / +9 | +1 / +4 | +9 / +12 |
| tahdhib-al-ahkam-vol-4 | 3539 | 10781 | +2 / +4 | +1 / +3 | +3 / +5 |
| tahdhib-al-ahkam-vol-5 | 3812 | 11669 | +2 / +2 | -1 / -1 | +3 / +3 |
| al-ajurrumiyya | 1425 | 3758 | -1 / 0 | 0 / +1 | 0 / +1 |
| ahkam-al-quran | 9204 | 29588 | +1 / +1 | -2 / -2 | -2 / -2 |
| akhlaq-hamalat-al-quran | 7368 | 23364 | +4 / +5 | +1 / +2 | +1 / +2 |
| al-waraqat | 1476 | 4752 | 0 / -1 | 0 / -1 | 0 / -1 |
| al-rawd-al-unuf | 20434 | 64271 | +8 / +15 | +7 / +14 | +8 / +15 |
| al-siyasa-al-shariyya | 2258 | 7363 | 0 / +1 | 0 / +1 | 0 / +1 |
| ilam-al-muwaqqiin | 2693 | 8971 | -1 / -1 | -1 / -1 | -1 / -1 |
| al-turuq-al-hukmiyya | 18539 | 60287 | +12 / +14 | +4 / +5 | +8 / +10 |
| nasb-al-raya | 2788 | 8507 | +5 / +5 | -1 / -1 | -1 / -1 |
| nayl-al-awtar | 6408 | 20795 | +7 / +9 | +4 / +6 | +4 / +6 |
| van-dyck-gen | 879 | 2919 | -1 / 0 | -1 / 0 | -1 / 0 |
| van-dyck-exo | 953 | 3303 | +2 / +2 | +2 / +2 | +2 / +2 |
| van-dyck-lev | 941 | 3136 | +1 / +1 | +1 / +1 | +1 / +1 |
| van-dyck-num | 838 | 2959 | +1 / +1 | +1 / +1 | +1 / +1 |
| van-dyck-deu | 1043 | 3450 | 0 / 0 | 0 / 0 | 0 / 0 |
| van-dyck-jos | 1020 | 3497 | +1 / +1 | +1 / +1 | +1 / +1 |
| van-dyck-jdg | 966 | 3317 | +2 / +2 | +2 / +2 | +2 / +2 |
| van-dyck-rut | 1069 | 3549 | +1 / +1 | +1 / +1 | +1 / +1 |
| van-dyck-1sa | 1022 | 3444 | +3 / +3 | +3 / +3 | +3 / +3 |
| van-dyck-2sa | 1137 | 3774 | 0 / +1 | 0 / +1 | 0 / +1 |
| van-dyck-1ki | 1041 | 3516 | 0 / 0 | 0 / 0 | 0 / 0 |
| van-dyck-2ki | 1156 | 3835 | +1 / +1 | +1 / +1 | +1 / +1 |
| van-dyck-1ch | 732 | 2535 | +1 / +1 | +1 / +1 | +1 / +1 |
| van-dyck-2ch | 1083 | 3777 | +3 / +3 | +3 / +3 | +3 / +3 |
| van-dyck-ezr | 860 | 2964 | +1 / +1 | +1 / +1 | +1 / +1 |
| van-dyck-neh | 890 | 3126 | -1 / 0 | -1 / 0 | -1 / 0 |
| van-dyck-est | 1195 | 4163 | 0 / 0 | 0 / 0 | 0 / 0 |
| van-dyck-job | 545 | 1878 | 0 / 0 | 0 / 0 | 0 / 0 |
| van-dyck-psa | 557 | 1956 | -1 / -1 | -1 / -1 | -1 / -1 |
| van-dyck-pro | 553 | 2007 | +2 / +2 | +2 / +2 | +2 / +2 |
| van-dyck-ecc | 919 | 3021 | +2 / +2 | +2 / +2 | +2 / +2 |
| van-dyck-sol | 729 | 2543 | 0 / -2 | 0 / -2 | 0 / -2 |
| van-dyck-isa | 936 | 3295 | -1 / -1 | -1 / -1 | -1 / -1 |
| van-dyck-jer | 1157 | 3894 | 0 / 0 | 0 / 0 | 0 / 0 |
| van-dyck-lam | 731 | 2498 | -1 / -1 | -1 / -1 | -1 / -1 |
| van-dyck-eze | 966 | 3365 | 0 / 0 | 0 / 0 | 0 / 0 |
| van-dyck-dan | 1060 | 3762 | 0 / 0 | 0 / 0 | 0 / 0 |
| van-dyck-hos | 839 | 2992 | +1 / +1 | +1 / +1 | +1 / +1 |
| van-dyck-joe | 886 | 3117 | +1 / +2 | +1 / +2 | +1 / +2 |
| van-dyck-amo | 969 | 3304 | +1 / +1 | +1 / +1 | +1 / +1 |
| van-dyck-oba | 321 | 1093 | 0 / 0 | 0 / 0 | 0 / 0 |
| van-dyck-jon | 741 | 2373 | 0 / 0 | 0 / 0 | 0 / 0 |
| van-dyck-mic | 937 | 3288 | 0 / 0 | 0 / 0 | 0 / 0 |
| van-dyck-nah | 628 | 2257 | -2 / -2 | -2 / -2 | -2 / -2 |
| van-dyck-hab | 744 | 2648 | +2 / +3 | +2 / +3 | +2 / +3 |
| van-dyck-zep | 821 | 2822 | 0 / 0 | 0 / 0 | 0 / 0 |
| van-dyck-hag | 638 | 2086 | 0 / 0 | 0 / 0 | 0 / 0 |
| van-dyck-zec | 990 | 3370 | 0 / +1 | 0 / +1 | 0 / +1 |
| van-dyck-mal | 913 | 3163 | 0 / +2 | 0 / +2 | 0 / +2 |
| van-dyck-mat | 850 | 2832 | 0 / 0 | 0 / 0 | 0 / 0 |
| van-dyck-mar | 822 | 2755 | -1 / 0 | -1 / 0 | -1 / 0 |
| van-dyck-luk | 811 | 2703 | 0 / +1 | 0 / +1 | 0 / +1 |
| van-dyck-joh | 841 | 2633 | 0 / 0 | 0 / 0 | 0 / 0 |
| van-dyck-act | 915 | 3117 | 0 / +1 | 0 / +1 | 0 / +1 |
| van-dyck-rom | 811 | 2620 | 0 / 0 | 0 / 0 | 0 / 0 |
| van-dyck-1co | 800 | 2631 | -1 / -1 | -1 / -1 | -1 / -1 |
| van-dyck-2co | 956 | 3149 | 0 / +1 | 0 / +1 | 0 / +1 |
| van-dyck-gal | 857 | 2855 | 0 / 0 | 0 / 0 | 0 / 0 |
| van-dyck-eph | 767 | 2557 | 0 / 0 | 0 / 0 | 0 / 0 |
| van-dyck-phi | 928 | 3006 | 0 / 0 | 0 / 0 | 0 / 0 |
| van-dyck-col | 859 | 2869 | -1 / -1 | -1 / -1 | -1 / -1 |
| van-dyck-1th | 851 | 2839 | 0 / 0 | 0 / 0 | 0 / 0 |
| van-dyck-2th | 614 | 2057 | -1 / -1 | -1 / -1 | -1 / -1 |
| van-dyck-1ti | 828 | 2790 | +1 / +1 | +1 / +1 | +1 / +1 |
| van-dyck-2ti | 808 | 2749 | +1 / +2 | +1 / +2 | +1 / +2 |
| van-dyck-tit | 616 | 2189 | 0 / 0 | 0 / 0 | 0 / 0 |
| van-dyck-phm | 283 | 898 | 0 / 0 | 0 / 0 | 0 / 0 |
| van-dyck-heb | 913 | 2966 | +1 / +1 | +1 / +1 | +1 / +1 |
| van-dyck-jam | 860 | 2907 | 0 / 0 | 0 / 0 | 0 / 0 |
| van-dyck-1pe | 967 | 3262 | 0 / +1 | 0 / 0 | 0 / +1 |
| van-dyck-2pe | 969 | 3353 | +1 / +1 | +1 / +1 | +1 / +1 |
| van-dyck-1jo | 1013 | 3134 | 0 / 0 | +1 / +1 | 0 / 0 |
| van-dyck-2jo | 204 | 640 | 0 / 0 | 0 / 0 | 0 / 0 |
| van-dyck-3jo | 205 | 687 | 0 / 0 | 0 / 0 | 0 / 0 |
| van-dyck-jud | 386 | 1401 | 0 / 0 | 0 / 0 | 0 / 0 |
| van-dyck-rev | 1130 | 3834 | +1 / +1 | +1 / +1 | +1 / +1 |
