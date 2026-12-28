# Additional Arabic reference rights review (2026-12-28)

The app's Tier A is for store-safe redistribution and model fitting. Tier B is
for eligible openly licensed, separately identified downloads and evaluation;
a research-only or no-derivatives grant is neither. Cross-check editions and
the rights to annotations, not just the copyright status of an ancient author.

| Resource | Evidence | Decision |
|---|---|---|
| CAMeL Treebank 1.1 | [Project](https://sites.google.com/nyu.edu/camel-treebank/home), [registration form and actual grant](https://docs.google.com/forms/d/e/1FAIpQLScNp_1VBfnptYhXDM9jAGP0B8Zo8VDAKOJepqECZAx3KAOtHA/viewform), [paper](https://aclanthology.org/2022.lrec-1.286/) | Excluded. The form grants internal research/evaluation only and explicitly withholds redistribution and modification rights; 188K words of corrected treebank are not an open redistribution grant. Do not register on the user's behalf. Ask NYU rights holders for a separate, explicit grant if needed; seek the underlying editions directly. |
| CATT dataset | [Repository](https://github.com/abjadai/catt) announces Apache-2.0 for the implementation; [paper, §3.2](https://aclanthology.org/2024.arabicnlp-1.21.pdf) describes 742 sentences sourced from 2023 online news and independently marked | Excluded from app/dataset/model fit pending explicit data and source-news rights. The repository code licence does not by itself clear scraped articles, annotation rights or a particular released checkpoint. A reference-only external comparison is a separate licensing question, not an import. |
| Hallberg Arabic E-Book Corpus | [Dataset](https://doi.org/10.5878/7rbh-gy93), [data paper](https://doi.org/10.1016/j.dib.2025.111456), publisher colophons and existing verified CrispFolio pins | Prioritize the original publisher-born EPUB conversions with edition evidence. The 81.5M-word corpus is mostly modern; many classical and 19th-century texts remain valuable, but most are only partly marked. Preserve supplied-only and strict metrics separately; do not make a blanket accuracy or full-vocalization claim. |
| Digital Corpus for Graeco-Arabic Studies | [About](https://www.graeco-arabic-studies.org/about) distinguishes downloadable texts from copyrighted view-only material | Select only original downloadable TEI with edition-specific evidence. Existing 15 vetted Arabic editions are CC BY-SA Tier B, not training inputs. Do not scrape view-only copyrighted editions. |

## Next acquisition priorities

1. Original, explicitly licensed full-vocalization prose/grammar/fiqh of
   distinct classical authors. Prefer editions that disclose who supplied the
   marks, and record a manual review of complete paragraphs before treating
   blank positions as negatives.
2. Publisher E-Books in the Hallberg corpus: select by historical genre,
   original publication metadata and observed pointing density; verify exact
   bytes and per-edition licence. Preserve low-marked scholarly editions in
   CrispFolio even if they are unsuitable as gold training data.
3. Further DCGAS downloadable TEI with explicit rights, especially
   Graeco-Arabic philosophical and medical works. Tier B is download/eval
   only; no model training on SA material. Coordinate with the already queued
   publication rather than starting duplicate jobs.
4. Obtain written clarification of dataset/checkpoint rights for CATT, and
   permission for CAMeL Treebank if appropriate. No automatic registration or
   acceptance of restricted terms.
