# Gutenberg fiction and Bible verse tests

The starting rules were [f8bd48f](https://github.com/fpqc/heurisplit/commit/f8bd48fb5877b1922ff06fddcabf7f26e29222ec). These books have no reference sentence annotations. Counts of breaks and disagreements describe behavior. Only reviewed examples support error claims.

## Ten fiction collections

We downloaded 67 checksum-verified [Gutenberg Parquet files](https://huggingface.co/datasets/manu/project_gutenberg/tree/164853d214065df26a630ee1ab91a0c39e461caf/data), 14.24 GB, and joined the IDs to the [Gutenberg catalogue](https://www.gutenberg.org/ebooks/offline_catalogs.html). The 20 GB cache ceiling includes the Bible downloads and existing annotated sets. This study sampled up to 24 interior paragraphs per title. It did not split every page.

[The sampler](../tools/books.py) uses the fiction subject tag, a single named author, one edition per book, unique normalized titles per language and case-insensitive paragraph deduplication. We assigned every author to one collection by SHA-256. No book ID, normalized author key or sampled paragraph crossed collections. Different catalogue names for one author, translations, reprints and shared plots can still overlap. The filter admits some advertisements, commentary, tables and footnotes.

| Collection | Authors | Books |
|---|---:|---:|
| 1 | 390 | 1,197 |
| 2 | 398 | 1,613 |
| 3 | 397 | 1,455 |
| 4 | 404 | 1,384 |
| 5 | 409 | 1,458 |
| 6 | 422 | 1,622 |
| 7 | 390 | 1,265 |
| 8 | 403 | 1,710 |
| 9 | 416 | 1,501 |
| 10 | 390 | 1,258 |
| Total | 4,019 | 14,463 |

[Title lists](../titles/gutenberg) cover English, French, German, Spanish, Dutch, Italian, Portuguese and Polish. The sample contained 344,874 paragraphs and 19,957,372 whitespace-separated words. English accounted for 11,822 books, 282,062 paragraphs and 16,252,007 words.

## English review

Heurisplit and Sentencex 0.1.39 both broke at 406,322 offsets. Another 224,932 were unique to Heurisplit and 6,968 to Sentencex. We drew 20 shared and 10 unique to each splitter per rotation. One AI reviewer judged each gap from nearby text before revealing which system split there. Count a reporting clause as part of the quotation and allow a break before a new independent action.

| Judgment at proposed boundary | Both | Heurisplit only | Sentencex only |
|---|---:|---:|---:|
| Appropriate break | 197 | 96 | 16 |
| Detached dialogue attribution | 0 | 1 | 23 |
| Split name | 0 | 0 | 6 |
| Other interrupted prose | 1 | 1 | 7 |
| Ambiguous | 1 | 2 | 8 |
| Punctuation placement or orphan punctuation | 0 | 0 | 10 |
| Other material or malformed text | 1 | 0 | 30 |

The [review labels](prose-review.json) use zero-based indices into the shuffled audit. The three clear prose interruptions involving Heurisplit were a lowercase reporting verb, an embedded quotation and a parenthetical interjection. The sample deliberately overrepresents disagreements. Dividing mistakes by 400 would give a misleading error rate. Breaks missed by both systems are invisible here. No general accuracy or weighted loss is claimed.

## Follow-up on dialogue

A targeted scan found a recurring interruption before lowercase verbs such as *inquired*, *says*, *repeated* and *muttered*. We expanded the case-sensitive English attribution list. The [probe](../tools/dialogue_probe.py) focuses on a single space after a closing quote. In the original English sample it removed 1,828 candidate breaks across 1,511 books.

We then scanned other paragraphs from the same books, excluding exact case-insensitive matches to the initial sample. The probe found 77,815 matching paragraphs. Of the 78,369 breaks suppressed by this change across 8,550 books, Sentencex also suppressed 77,887. That agreement is a diagnostic only. One AI reviewer read the first 100 changes after shuffling with seed 1677. All 100 kept a reporting clause with its quotation. This checks whether the proposed change usually helps where it fires. It cannot establish zero false merges, overall accuracy or how many other interruptions remain.

Run `python tools/dialogue_probe.py` after preparing the fiction sample, then `python tools/dialogue_probe.py review "build/prevlib/*"` with the prior benchmark libraries in that directory and the current benchmark installed normally.

## Bible stress test

We sampled up to 1,000 groups of four consecutive verses per edition, within chapters. Each group ran as continuous text and again with bare verse numbers before each verse. [89 editions](../titles/bibles) in 16 supported languages came from [eBible](https://ebible.org/Scriptures/translations.csv), restricted to downloadable, redistributable public-domain, CC BY or CC BY-SA entries. Some cover only part of the Bible. Related editions share wording.

| Decision at verse join | Count |
|---|---:|
| Break in both | 217,859 |
| Continue in both | 44,461 |
| Break added by numbering | 837 |
| Break lost with numbering | 873 |

Numbering changed 0.65% of 264,030 joins. No breaks occurred immediately after an inserted number. Two French editions (francl and frasbl) lost 355 breaks each, including after spaced closing guillemets. Korean lost 122 and Polish gained 231. A change can help or hurt. A verse join alone is insufficient evidence of a sentence boundary. These are splitter checks on reconstructed plain text. The EPUB renderer, speech synthesis, superscripts, headings and footnotes were outside the test.

## Reproduction

Build the Java benchmark with the starting Kotlin rules and the current Prose driver. Build the locked Sentencex adapter as in the README. Run from the repository root with Python 3.12+ and DuckDB installed. The scripts read local files only. Set HEURISPLIT_CLASSPATH if using a separate benchmark build.

* Put the relevant Parquet shards in `../heurisplit-corpus/books`. Use the release above, excluding Swedish and Chinese. The local catalogue gzip SHA-256 was `66847ed72335833379699bd2c3d0ae1c1180521c43d405a7ab9b28e28e1afd8e`.
* Run `python tools/books.py path/to/catalog.gz --assemble`, then `python tools/prose.py 1 2 3 4 5 6 7 8 9 10 report`. Use a clean build/prose directory when changing inputs. Compare the audit file hash before applying any labels.
* Put eBible's translations.csv in build and each selected verse-per-line archive under `../heurisplit-corpus/bibles/<translationId>.zip`. Run `python tools/verse_probe.py`. The catalogue SHA-256 was `e3173c20a931198c6aedb359a1f97a665a4a101021ad87518a7c55b4d4b846f0`. Changing catalogues and text revisions can change the totals.
