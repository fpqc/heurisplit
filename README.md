# Heurisplit

[![Sentence parity](https://github.com/fpqc/heurisplit/actions/workflows/parity.yml/badge.svg)](https://github.com/fpqc/heurisplit/actions/workflows/parity.yml)

A fast, lightweight sentence splitter for text-to-speech, with language-specific rules built on ICU.

```text
We met St. John. Lieut. Dan waved.
[We met St. John.] [Lieut. Dan waved.]
```

Keep one paragraph intact and return offsets into its original text. The library filters ICU candidates using small language profiles. Six profiles also recover likely missing breaks. See [the rules and their limitations](heuristics.md).

## Kotlin

```kotlin
import io.github.fpqc.heurisplit.Heurisplit

val splitter = Heurisplit("en-US")
val starts = splitter.starts("We met St. John. Lieut. Dan waved.")
```

The Kotlin library uses the platform's `java.text.BreakIterator`. Results can vary with the platform and Unicode version. For an existing ICU pipeline, reuse a sentence iterator per worker with `splitter.locale`. Keep the first nonblank start, filter subsequent starts with `keep(text, offset)`, then union with `suggest(text, offset)` after spaces when `needsSuggestions` is true. Collect the unique starts in ascending UTF-16 order, including the initial start. Call `val count = splitter.compact(text, starts)` on the resulting IntArray and read its first `count` elements. The convenience method `starts` includes this pass. Unknown languages pass through unchanged. Chinese and Japanese rules are deferred.

Build with `./gradlew check jar :benchmark:installDist` on JDK 24. The standalone JVM library targets Java 8 and uses the Kotlin standard library. ICU4J and jsoup are benchmark dependencies only. Gradle consumers can use a composite build via `includeBuild("../heurisplit")` in settings and `implementation("io.github.fpqc:heurisplit:0.1.0-SNAPSHOT")` in the consuming module. Pin the checkout for reproducibility.

## Speed

PUD sample, warm desktop JVM, JDK 24 and ICU4J 76.1. Median of nine alternating timed passes after five warmups per side, with two separate JVM launches. Each pass processes at least one million UTF-16 code units by repeating smaller samples. Both sides reuse the same profile-selected ICU iterators and consume offsets. Timings exclude I/O, EPUB parsing, iterator setup, materializing output lists, speech synthesis and device startup.

| Sample | ICU alone, ms per million | ICU + rules, ms per million |
|---|---:|---:|
| English | 7.71–7.74 | 10.55–10.72 |
| All 13 pooled | 6.75–6.76 | 8.94–13.89 |
| German | 6.31–6.40 | 7.02–7.03 |
| Russian | 6.39–6.41 | 9.01 |
| Korean | 6.80–7.05 | 12.35–13.37 |

The pooled result is roughly **72–112 million UTF-16 units per second**. Android and native-throughput measurements are still open.

## Punctuation-only fragments

English now attaches isolated runs of punctuation to adjacent text without rewriting the source. The [stage-text check](benchmark/stage.md) covers 1,025 Gutenberg titles in English, French, German and Italian. The earlier speed and accuracy tables predate this change.

## Multilingual prose

[See the complete comparison](benchmark/languages.md) for fiction in eight non-English languages, paired Bible passages and all 17 non-English annotated sets. On the annotated sets the updated rules removed 69 extra splits at the cost of one additional missed break. Fiction counts measure changes, with selected examples reviewed separately.

## Ten independent fiction collections

[The Gutenberg and Bible report](benchmark/prose.md) covers **14,463 fiction books by 4,019 catalogue authors**, sampled across eight languages, plus a separate test of 89 Bible editions in 16 languages. Each fiction author belongs to one rotation. We reviewed 400 English boundary decisions with splitter identities hidden. The books lack sentence annotations, so we report reviewed interruptions separately from raw disagreements.

A follow-up expanded lowercase dialogue tags after quoted questions and exclamations. In a random review of 100 changed decisions on additional paragraphs, all 100 kept speech with its attribution. This is a targeted check of the change. The annotated benchmarks below predate this update.

## Ten batches across 18 languages

We tuned on batches 1–7, [froze the rules](https://github.com/fpqc/heurisplit/commit/b06f8e68904a2f864a7055c6fb9a69fe6183c462), then opened batches 8–10. Each cell shows **extra splits / missed breaks**. Cost counts each extra split as 1 and each miss as 0.3.

| Sample | Passages | Internal breaks | Previous (43b7f32) | Updated | Sentencex 0.1.39 |
|---|---:|---:|---:|---:|---:|
| Development | 38,302 | 135,253 | 3,246 / 9,078 | 2,749 / 9,079 | 5,532 / 12,050 |
| Held out | 16,601 | 58,573 | 1,357 / 3,897 | **1,167 / 3,898** | 2,390 / 5,166 |
| English fiction within held-out data | 117 | 139 | 7 / 3 | **5 / 3** | 4 / 17 |

Held-out cost fell from 2,526.1 to 2,336.4 (7.5%). Of 190 avoided interruptions, 75 involved query parameters and 45 involved leading numbers. The remaining 70 include mixed genres. All five residual fiction errors split speech from its attribution, including first-person dialogue. The fiction sample is too small to rank splitters reliably.

These are ten disjoint batches from **one** collection of [UD 2.16 training sets](tools/sources.json). The 20 GB limit controls cache eviction. The batches total 36.7 MB after removing annotations and filtering duplicates. We grouped up to six sentences within paragraph and document markers where available, excluded groups sharing normalized sentences with earlier samples or previously retained groups, and assigned groups by SHA-256 modulo ten. Documents and authors may span batches. Pooled results give larger datasets more weight.

For a similar run, save [English GUM train](https://raw.githubusercontent.com/UniversalDependencies/UD_English-GUM/r2.16/en_gum-ud-train.conllu) as `build/gum-train.conllu`. Build the benchmark at 43b7f32 separately. Historical exclusions depend on the local prior-sample hashes and prepared splits, so fresh totals may differ.

```powershell
python tools/corpus.py --part train --english build/gum-train.conllu
python tools/rotations.py prepare
$env:HEURISPLIT_CLASSPATH = "<previous checkout>/benchmark/build/install/benchmark/lib/*"
python tools/rotations.py baseline 1 2 3 4 5 6 7 8 9 10
Remove-Item Env:HEURISPLIT_CLASSPATH
python tools/rotations.py tuned 1 2 3 4 5 6 7 8 9 10
python tools/rotation_report.py
```

## Heurisplit vs Sentencex and NNSplit

**Cost = extra splits + 0.3 × missed breaks. Lower is better.** We [froze the rules](https://github.com/fpqc/heurisplit/commit/6ef21d19f971197e030ddc220b7b96c3e1d16a46) before fetching either sample. We used [Sentencex 0.1.39](https://docs.rs/crate/sentencex/0.1.39) with default language fallbacks and the same NNSplit models as below.

| Fresh sample | Gold breaks | Heurisplit | Sentencex | NNSplit |
|---|---:|---:|---:|---:|
| PUD, all 13 languages | 9,750 | **201.5** | 232.9 | — |
| PUD, five shared languages | 3,750 | **90.2** | 98.6 | 350.6 |
| FLORES, all 18 languages | 13,662 | **2,954.1** | 2,969.3 | — |
| FLORES, six shared languages | 4,554 | 943.3 | **911.5** | 1,214.2 |

**Sentencex won English on both fresh sets.** Neither sample represents continuous novels. No exact matches appeared against our previous local samples after case folding and whitespace normalization. The splitters' own development data could overlap these sets. Error pairs below show extra / missed. Dashes indicate missing model coverage.

### Annotated sentence test

[Parallel Universal Dependencies](https://universaldependencies.org/conll17/evaluation.html) r2.16 supplies 1,000 sentences per language. Joining consecutive groups of four yields 750 internal boundaries per language. German, English, French, Russian and Turkish have all three systems. Heurisplit made 164 extra splits and missed 125. Sentencex made 202 extra splits and missed 103. Heurisplit won six languages and reduced pooled cost by 13.5%. Sentencex won seven.

| Language | Heurisplit errors | Sentencex errors | Heurisplit cost | Sentencex cost | NNSplit cost |
|---|---:|---:|---:|---:|---:|
| Arabic | 12 / 1 | 10 / 1 | 12.3 | 10.3 | — |
| German | 34 / 20 | 21 / 23 | 40.0 | 27.9 | 37.0 |
| English | 3 / 4 | 3 / 1 | 4.2 | 3.3 | 69.4 |
| Spanish | 21 / 13 | 7 / 14 | 24.9 | 11.2 | — |
| French | 3 / 5 | 14 / 3 | 4.5 | 14.9 | 37.3 |
| Hindi | 9 / 3 | 1 / 3 | 9.9 | 1.9 | — |
| Indonesian | 15 / 10 | 10 / 11 | 18.0 | 13.3 | — |
| Italian | 4 / 7 | 20 / 9 | 6.1 | 22.7 | — |
| Korean | 7 / 1 | 4 / 4 | 7.3 | 5.2 | — |
| Polish | 24 / 10 | 38 / 20 | 27.0 | 44.0 | — |
| Portuguese | 4 / 6 | 23 / 9 | 5.8 | 25.7 | — |
| Russian | 5 / 8 | 15 / 4 | 7.4 | 16.2 | 120.7 |
| Turkish | 23 / 37 | 36 / 1 | 34.1 | 36.3 | 86.2 |

### Translation segment stress test

[FLORES-200 devtest](https://huggingface.co/datasets/DGME/FLORES-200/tree/8a8758a392e429432f6e95fcac1445550a4d3ccd/devtest) supplies 1,012 aligned translation segments per language. Groups of four yield 759 annotated joins. **Some segments contain multiple sentences.** The proxy penalizes plausible internal breaks. Sentencex won 15 of 18 languages. Gains in Estonian, Belarusian and Polish gave Heurisplit a 0.5% pooled edge. Treat that as a near tie.

<details>
<summary>All 18 FLORES results</summary>

| Language | Heurisplit errors | Sentencex errors | Heurisplit cost | Sentencex cost | NNSplit cost |
|---|---:|---:|---:|---:|---:|
| Arabic | 116 / 7 | 109 / 12 | 118.1 | 112.6 | — |
| Belarusian | 299 / 9 | 327 / 0 | 301.7 | 327.0 | — |
| German | 182 / 15 | 175 / 27 | 186.5 | 183.1 | 210.6 |
| English | 125 / 10 | 120 / 7 | 128.0 | 122.1 | 158.4 |
| Spanish | 141 / 1 | 127 / 3 | 141.3 | 127.9 | — |
| Estonian | 132 / 5 | 220 / 13 | 133.5 | 223.9 | — |
| French | 137 / 2 | 133 / 5 | 137.6 | 134.5 | 161.0 |
| Hindi | 166 / 19 | 152 / 27 | 171.7 | 160.1 | — |
| Indonesian | 160 / 18 | 148 / 21 | 165.4 | 154.3 | — |
| Italian | 132 / 11 | 130 / 5 | 135.3 | 131.5 | — |
| Korean | 179 / 8 | 157 / 14 | 181.4 | 161.2 | — |
| Dutch | 244 / 3 | 239 / 4 | 244.9 | 240.2 | — |
| Polish | 129 / 3 | 141 / 5 | 129.9 | 142.5 | — |
| Portuguese | 141 / 13 | 141 / 12 | 144.9 | 144.6 | — |
| Russian | 161 / 4 | 152 / 5 | 162.2 | 153.5 | 234.5 |
| Turkish | 183 / 25 | 182 / 5 | 190.5 | 183.5 | 246.3 |
| Ukrainian | 137 / 5 | 133 / 6 | 138.5 | 134.8 | 203.4 |
| Vietnamese | 140 / 9 | 129 / 10 | 142.7 | 132.0 | — |

</details>

### How much tuning carried over?

We chose the five profiles below after Sentencex beat the previous rules on the original UD test sets. Those development results are optimistic. Arrows compare [the prior revision](https://github.com/fpqc/heurisplit/tree/bcbdc43) with the frozen revision. On fresh PUD, the change lowered pooled cost from 215.0 to 201.5. All 13.5 points came from French.

| Language | Original UD, before → after | Sentencex on original UD | Fresh PUD, before → after |
|---|---:|---:|---:|
| Arabic | 144.0 → 142.0 | 132.3 | 12.3 → 12.3 |
| English | 41.9 → 22.4 | 32.1 | 4.2 → 4.2 |
| French | 13.8 → 9.6 | 13.6 | 18.0 → 4.5 |
| Italian | 25.3 → 18.5 | 23.4 | 6.1 → 6.1 |
| Turkish | 41.5 → 21.3 | 25.9 | 34.1 → 34.1 |

The original 18-language UD pool went from 884.1 to 831.4 against Sentencex's 1,459.5. On the smaller six-language sample below Sentencex scored 65.7. The 64 synthetic English challenge cases scored 1.2 for Heurisplit and 5.5 for Sentencex. See [heuristics.md](heuristics.md) for the changes.

### Interruptions in English prose

In the English GUM test, one of 11 extra splits and one of 38 misses touched a square-bracketed numeric citation. Six extra splits followed list numbers. Neither fresh set contained a bracketed numeric citation. On English PUD, the three Heurisplit extra breaks involved dialogue attribution, a question followed by another question, and `ca. 1600`. Sentencex split the same question pair and broke twice after `Ms.`.

The 45 fiction paragraphs from English GUM contain 78 annotated internal boundaries. Heurisplit made **0 extra splits and 8 misses**, Sentencex 1 and 16, NNSplit 6 and 9. This small subset was used during development. A short sample with zero extra breaks does not imply zero interruptions in novels.

## Heurisplit vs NNSplit

On **384 passages** from the six languages with both a Heurisplit profile and a published [NNSplit model](https://github.com/dell-research-harvard/nnsplit/tree/12d648ff9d48224c42b9e62400b934f042f77160/models), Heurisplit made 17 extra splits and missed 68 boundaries. NNSplit made 214 extra splits and missed 153. Weighted cost fell from **259.9 to 37.4** (85.6% lower). French was a tradeoff. NNSplit missed three fewer breaks, while Heurisplit avoided 16 extra splits.

Each error pair is **extra / missed**. Cost is extra + 0.3 × missed. Time is warm CPU time per million UTF-16 units, extrapolated from these short samples. Note the different units in the final two columns.

| Language | Gold breaks | NNSplit errors | Heurisplit errors | NNSplit cost | Heurisplit cost | Cost reduction | NNSplit time | Heurisplit time |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| German | 319 | 30 / 51 | 3 / 37 | 45.3 | 14.1 | 68.9% | 40.45 s | 7.43 ms |
| English | 166 | 16 / 4 | 0 / 2 | 17.2 | 0.6 | 96.5% | 27.54 s | 12.11 ms |
| French | 316 | 19 / 17 | 3 / 20 | 24.1 | 9.0 | 62.7% | 30.32 s | 9.97 ms |
| Russian | 320 | 68 / 33 | 0 / 3 | 77.9 | 0.9 | 98.8% | 43.56 s | 13.09 ms |
| Turkish | 311 | 44 / 34 | 6 / 3 | 54.2 | 6.9 | 87.3% | 24.66 s | 15.22 ms |
| Ukrainian | 165 | 37 / 14 | 5 / 3 | 41.2 | 5.9 | 85.7% | 39.45 s | 13.14 ms |

**Sample.** For each language, take prepared UD test groups with two or more sentences, sort by SHA-256 of the UTF-8 tab-delimited row, then take the first 64. Both systems receive identical text. The harness checks every gold offset against the JVM scorer. This sample overlaps our development benchmarks. It is small, domain-sensitive and not a blind test. The English row here uses a subset of GUM, separate from the synthetic challenge.

**Timing.** Windows desktop CPU, one passage at a time, excluding file I/O and model loading. The JVM runs the ICU + rules loop described above. Python uses ONNX Runtime 1.32.0 CPU, one thread, one warmup and the median of three passes, including NumPy preprocessing and offset conversion. The [NNSplit adapter](tools/compare_nnsplit.py) batches overlapping windows within each passage and uses the sentence head, five padding bytes, 500-byte windows, stride 250 and threshold 0.8. These are implementation timings. Batching many passages together, changing runtimes or running on a phone could materially change them.

**Coverage.** No matching model in the pinned release for Arabic, Belarusian, Dutch, Estonian, Hindi, Indonesian, Italian, Korean, Polish, Portuguese, Spanish or Vietnamese. Norwegian, Swedish and Chinese lack Heurisplit profiles.

To reproduce after preparing the test data below, install NumPy and `onnxruntime==1.32.0` in a separate Python environment and run `python tools/compare_nnsplit.py`. The harness verifies [model hashes](tools/nnsplit.json) and keeps weights in ignored build storage. Inference runs locally. The library and parity CI do not require these models.

## Sentence accuracy

These historical scores predate the ten-batch changes.

For speech, an interruption inside a sentence costs more than joining two sentences. **Cost = extra splits + 0.3 × missed breaks**. Lower is better. Improvement is the percentage reduction in cost relative to ICU4J 76.1 with `ss=standard`. The two count columns show ICU → Heurisplit.

| Language | Gold breaks | Extra | Missed | ICU cost | Heurisplit cost | Improvement |
|---|---:|---:|---:|---:|---:|---:|
| [Arabic](titles/ar.txt) | 82 | 146 → 142 | 0 → 0 | 146.0 | 142.0 | 2.7% |
| [Belarusian](titles/be.txt) | 575 | 66 → 53 | 139 → 141 | 107.7 | 95.3 | 11.5% |
| [German](titles/de.txt) | 814 | 33 → 7 | 149 → 113 | 77.7 | 40.9 | 47.4% |
| [English GUM](titles/en.txt) | 857 | 45 → 11 | 43 → 38 | 57.9 | 22.4 | 61.3% |
| [Spanish](titles/es.txt) | 1358 | 22 → 11 | 73 → 64 | 43.9 | 30.2 | 31.2% |
| [Estonian](titles/et.txt) | 2670 | 122 → 56 | 264 → 264 | 201.2 | 135.2 | 32.8% |
| [French](titles/fr.txt) | 346 | 7 → 3 | 30 → 22 | 16.0 | 9.6 | 40.0% |
| [Hindi](titles/hi.txt) | 1403 | 148 → 6 | 7 → 7 | 150.1 | 8.1 | 94.6% |
| [Indonesian](titles/id.txt) | 464 | 64 → 49 | 9 → 9 | 66.7 | 51.7 | 22.5% |
| [Italian](titles/it.txt) | 401 | 17 → 8 | 50 → 35 | 32.0 | 18.5 | 42.2% |
| [Korean](titles/ko.txt) | 824 | 2 → 2 | 185 → 118 | 57.5 | 37.4 | 35.0% |
| [Dutch](titles/nl.txt) | 496 | 14 → 2 | 70 → 51 | 35.0 | 17.3 | 50.6% |
| [Polish](titles/pl.txt) | 1845 | 47 → 23 | 223 → 66 | 113.9 | 42.8 | 62.4% |
| [Portuguese](titles/pt.txt) | 867 | 18 → 10 | 188 → 131 | 74.4 | 49.3 | 33.7% |
| [Russian](titles/ru.txt) | 7329 | 309 → 48 | 652 → 104 | 504.6 | 79.2 | 84.3% |
| [Turkish](titles/tr.txt) | 882 | 62 → 18 | 45 → 11 | 75.5 | 21.3 | 71.8% |
| [Ukrainian](titles/uk.txt) | 569 | 29 → 10 | 24 → 20 | 36.2 | 16.0 | 55.8% |
| [Vietnamese](titles/vi.txt) | 666 | 52 → 4 | 17 → 34 | 57.1 | 14.2 | 75.1% |
| **Pooled** | **22,448** | **1,203 → 463** | **2,168 → 1,228** | **1,853.4** | **831.4** | **55.1%** |

These are development benchmarks on the [Universal Dependencies](https://universaldependencies.org/) r2.16 test splits listed in [sources.json](tools/sources.json), with a local English GUM test file. The harness joins up to six annotated sentences with a space, respecting explicit document and paragraph breaks. Only interior boundaries count. Test scores were inspected during development, so these are not blind estimates of accuracy on novels. Pooled scores weight larger samples more heavily. Compare costs within a row. Arabic in particular includes multi-statement annotated units. Vietnamese trades more missed breaks for fewer interruptions.

Moving a break after a numeric citation and keeping bracketed initials with surnames removed 18 extra English GUM splits and recovered five starts.

Adding legal `v.` removed two extra splits without adding a miss.

The separate synthetic [64-case English challenge](benchmark/english.tsv) went from 25 extra splits and zero misses to zero extra splits and four misses. Cost fell from 25 to 1.2.

A read-only EPUB robustness run processed all 17,987 books and fixtures, covering 32,613,673 text blocks. It measures processing coverage only. The [title lists](titles/) include the inventory across all languages, including unsupported languages, and the labeled dataset names. Repeated titles can represent different editions. No book files or treebank text are bundled.

## Reproduce

From the project root, with Python 3.11+ and Java on PATH, after installing the benchmark distribution above, run these commands. Substitute a local English GUM test file.

```sh
python tools/corpus.py --english /path/to/en_gum-ud-test.conllu
python tools/corpus.py --part dev
java -cp "benchmark/build/install/benchmark/lib/*" Bench score build/test
java -cp "benchmark/build/install/benchmark/lib/*" Bench challenge benchmark/english.tsv
java -cp "benchmark/build/install/benchmark/lib/*" Speed en all de ru ko
python tools/test_corpus.py
```

Non-English downloads rotate in a dedicated sibling directory named `heurisplit-corpus` with a 20 GB ceiling. The least recently used verified payloads are evicted first. English input stays read-only. Prepared text and reports go under ignored build directories. To run your own EPUB inventory use `Corpus manifest.tsv results.tsv 6` on the same classpath. Input rows are a pool label and a local EPUB path separated by a tab. Inspect the status column for failures. Only run `python tools/titles.py manifest.tsv` on a publishable inventory.

### Side-by-side comparisons

With stable Rust and the ONNX packages above, run these after installing the benchmark distribution. The first command uses the original prepared data. The others download independent inputs under ignored build directories.

```sh
python tools/compare_sentencex.py build/test benchmark/english.tsv
python tools/holdout.py --pud
python tools/holdout.py
java -Dsamples=build/pud -cp "benchmark/build/install/benchmark/lib/*" Speed en all de ru ko
```

The comparison uses JVM reference offsets and verifies that Rust slices cover all non-whitespace text. The comparison mode records losses against ICU. The regular score gate still rejects regressions.

## Native implementations

Rust, C, Zig and Odin implement the same [C ABI](native/heurisplit.h) independently. Each accepts the host's ICU offsets and a Unicode property callback. Generate trusted, little-endian UTF-16 rule packs with `python tools/generate.py`. Load the appropriate `build/packs/<language>.bin` as aligned host-order 16-bit words. Pass null for an unsupported locale. Use only intact generator output as the pack has no runtime bounds checking.

The first word holds flags. Bit values 1 and 2 enable initials and uncased titles. Values 4, 8, 16 and 32 enable dialogue, ellipsis, Dutch quotes and Korean endings. Values 64 and 128 handle detached closing quotes. Value 256 requests plain ICU. Values 512, 1024, 2048 and 4096 enable English references, Turkish dialogue, French closers and lowercase restarts respectively. Value 8192 enables attached Polish dialogue dashes. Korean groups 8 and 9 hold two-character continuation prefixes and three-character endings before numbered text. Regenerate packs and rebuild native consumers together. Other supported profiles use standard abbreviation filtering. Apply `hs_keep` to ICU starts, and union with `hs_suggest` after ASCII spaces for profiles with any flag in mask 15932. Finally call `hs_compact(pack, text, n, starts, count)` on the sorted, unique starts including the first. Use its returned count. The optional first record (group 10) contains the punctuation set. Rebuild with current packs to enable it. See the header for callback masks.

On Windows x64, put Clang, ld.lld.exe, rustc, Zig 0.14.1 and Odin dev-2026-12 on PATH. Run these after preparing the JVM distribution and samples.

```sh
python tools/generate.py
python tools/native.py
python tools/parity.py build/dev build/test
```

For the ten-batch study all four DLLs matched Kotlin on 752,462 positions each across fixtures, the challenge and batches 8–10. In the earlier comparison all four matched on **558,672 positions each**, checking both decisions on the same candidate offsets and selected additional gaps. This tests decision parity with the Python Unicode callback on this dataset. Different ICU versions may propose different offsets.

## Public domain

Original Heurisplit code, rules, tests and documentation are dedicated to the public domain under [CC0 1.0 Universal](LICENSE). The Gradle wrapper retains its [Apache 2.0 license](gradle/Apache-2.0.txt). Third-party dependencies, catalog metadata and externally downloaded corpora retain their respective terms. See each linked [treebank](https://universaldependencies.org/#language-) for its license.
