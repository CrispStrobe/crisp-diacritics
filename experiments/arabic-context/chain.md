# Arabic name chains

The optional `restore-chain` command improved whole-word agreement on **fresh passages from previously studied editions**. These are sample counts. The same names can recur, and the samples do not establish accuracy on unseen authors or other genres.

| Source | Rows | Marked words | Before | After | Endings fixed | Words gained | Words lost |
|---|---:|---:|---:|---:|---:|---:|---:|
| Al-Ṭūsī | 79 | 3,119 | 2,054 | 2,059 | 5 | 5 | 0 |
| Hadith API | 268 | 10,026 | 7,216 | 7,463 | 252 | 247 | 0 |
| Total | 347 | 13,145 | 9,270 | 9,522 | 257 | 252 | 0 |

All 257 changes at supplied final marks agreed. The [expanded audit](chain-controls.md) later found one additional edit on a wholly unmarked word. That edit cannot be scored. Five words still differed elsewhere. No edit changed the number of marks. Whole-word comparison ignores dagger alif. Gains by collection were Bukhari 39, Muslim 43, Abu Dawud 104, Tirmidhi 8, Nasai 29 and Ibn Majah 24. Al-Ṭūsī contributed one win in volume 1 and four in volume 5. Volume 3 had no eligible rows and volume 4 only one. Keep this opt-in pending broader controls.

## Scope

Look for a reporting verb or preposition followed immediately by X بن Y or X ابن Y in one reader group. After حدثنا، حدثني، أخبرنا or أخبرني, switch a weak plain kasra on X or the marker to ḍamma. After من، عن، في، على، إلى or حتى, switch a weak plain fatḥa or ḍamma on the marker to kasra. Both lists accept a prefixed و or ف. The rule leaves Y alone and respects the retained model's margin above 20. It cannot disambiguate every use of من or parse compound names.

Before evaluation, alternating rows of the two combined training inputs showed kasra on 385/385 and 357/357 labeled markers after prepositions. Reporting verbs had much less evidence for ḍamma on the marker (5/5 and 2/3) and head (5/5 and 1/1). These counts guided the rule and are not validation results.

## Reproduction

Follow the [offline preparation instructions](README.md). The compact model SHA-256 was `992d816dfd8055bbee1157be023bcf321711af52da14aaeb1537e3a6ecd1d9ef`. Its bytes matched the first model of the [evaluation bundle](kasra.md).

```sh
node --max-old-space-size=1250 chain_eval.mjs ./cache article.bin chain-report.json
node test_real_export.mjs endings.bin --chain
node run_model.mjs restore-chain endings.bin original.txt names.txt
```

The evaluator excludes prior dialogue, baseline and kasra sample records before taking up to 1,024 evenly spaced remaining rows per input. It screens normalized duplicates and shared eight-word passages against training, model tests, those earlier samples and accepted rows in earlier inputs. Within an input, duplicates are removed but overlapping phrases can remain. The JSON includes training counts, exclusions, roles and paired scores. No new texts enter training.
