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

The Kotlin library uses the platform's `java.text.BreakIterator`. Results can vary with the platform and Unicode version. For an existing ICU pipeline, reuse a sentence iterator per worker with `splitter.locale`. Keep the first nonblank start, filter subsequent starts with `keep(text, offset)`, then union with `suggest(text, offset)` after spaces when `needsSuggestions` is true. Return unique ascending UTF-16 offsets. Unknown languages pass through unchanged. Chinese and Japanese rules are deferred.

Build with `./gradlew check jar :benchmark:installDist` on JDK 24. The standalone JVM library targets Java 8 and uses the Kotlin standard library. ICU4J and jsoup are benchmark dependencies only. Gradle consumers can use a composite build via `includeBuild("../heurisplit")` in settings and `implementation("io.github.fpqc:heurisplit:0.1.0-SNAPSHOT")` in the consuming module. Pin the checkout for reproducibility.

## Speed

Warm desktop JVM, JDK 24 and ICU4J 76.1. Median of nine alternating timed passes after five warmups per side, with two separate JVM launches. Each pass processes at least one million UTF-16 code units by repeating smaller samples. Both sides reuse the same profile-selected ICU iterators and consume offsets. Timings exclude I/O, EPUB parsing, iterator setup, materializing output lists, speech synthesis and device startup.

| Sample | ICU alone, ms per million | ICU + rules, ms per million |
|---|---:|---:|
| English | 7.15–7.63 | 7.76–8.58 |
| All 18 pooled | 6.27–8.37 | 8.02–9.70 |
| German | 5.77–7.42 | 6.46–9.86 |
| Russian | 6.05–7.94 | 8.74–10.75 |
| Korean | 6.19–9.55 | 12.18–15.27 |

The pooled result is roughly **103–125 million UTF-16 units per second**. Android and native-throughput measurements are still open.

## Heurisplit vs NNSplit

On **384 passages** from the six languages with both a Heurisplit profile and a published [NNSplit model](https://github.com/dell-research-harvard/nnsplit/tree/12d648ff9d48224c42b9e62400b934f042f77160/models), Heurisplit made 25 extra splits and missed 82 boundaries. NNSplit made 214 extra splits and missed 153. Weighted cost fell from **259.9 to 49.6** (80.9% lower). French was a tradeoff. NNSplit missed seven fewer breaks, while Heurisplit avoided 13 extra splits.

Each error pair is **extra / missed**. Cost is extra + 0.3 × missed. Time is warm CPU time per million UTF-16 units, extrapolated from these short samples. Note the different units in the final two columns.

| Language | Gold breaks | NNSplit errors | Heurisplit errors | NNSplit cost | Heurisplit cost | Cost reduction | NNSplit time | Heurisplit time |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| German | 319 | 30 / 51 | 3 / 37 | 45.3 | 14.1 | 68.9% | 21.77 s | 7.07 ms |
| English | 166 | 16 / 4 | 2 / 2 | 17.2 | 2.6 | 84.9% | 24.25 s | 8.91 ms |
| French | 316 | 19 / 17 | 6 / 24 | 24.1 | 13.2 | 45.2% | 22.56 s | 7.15 ms |
| Russian | 320 | 68 / 33 | 0 / 3 | 77.9 | 0.9 | 98.8% | 39.10 s | 11.38 ms |
| Turkish | 311 | 44 / 34 | 9 / 13 | 54.2 | 12.9 | 76.2% | 24.28 s | 11.00 ms |
| Ukrainian | 165 | 37 / 14 | 5 / 3 | 41.2 | 5.9 | 85.7% | 37.74 s | 11.05 ms |

**Sample.** For each language, take prepared UD test groups with two or more sentences, sort by SHA-256 of the UTF-8 tab-delimited row, then take the first 64. Both systems receive identical text. The harness checks every gold offset against the JVM scorer. This sample overlaps our development benchmarks. It is small, domain-sensitive and not a blind test. The English row here uses a subset of GUM, separate from the synthetic challenge.

**Timing.** Windows desktop CPU, one passage at a time, excluding file I/O and model loading. The JVM runs the ICU + rules loop described above. Python uses ONNX Runtime 1.32.0 CPU, one thread, one warmup and the median of three passes, including NumPy preprocessing and offset conversion. The [NNSplit adapter](tools/compare_nnsplit.py) batches overlapping windows within each passage and uses the sentence head, five padding bytes, 500-byte windows, stride 250 and threshold 0.8. These are implementation timings. Batching many passages together, changing runtimes or running on a phone could materially change them.

**Coverage.** No matching model in the pinned release for Arabic, Belarusian, Dutch, Estonian, Hindi, Indonesian, Italian, Korean, Polish, Portuguese, Spanish or Vietnamese. Norwegian, Swedish and Chinese lack Heurisplit profiles.

To reproduce after preparing the test data below, install NumPy and `onnxruntime==1.32.0` in a separate Python environment and run `python tools/compare_nnsplit.py`. The harness verifies [model hashes](tools/nnsplit.json) and keeps weights in ignored build storage. Inference runs locally. The library and parity CI do not require these models.

## Sentence accuracy

For speech, an interruption inside a sentence costs more than joining two sentences. **Cost = extra splits + 0.3 × missed breaks**. Lower is better. Improvement is the percentage reduction in cost relative to ICU4J 76.1 with `ss=standard`. The two count columns show ICU → Heurisplit.

| Language | Gold breaks | Extra | Missed | ICU cost | Heurisplit cost | Improvement |
|---|---:|---:|---:|---:|---:|---:|
| [Arabic](titles/ar.txt) | 82 | 146 → 144 | 0 → 0 | 146.0 | 144.0 | 1.4% |
| [Belarusian](titles/be.txt) | 575 | 66 → 53 | 139 → 141 | 107.7 | 95.3 | 11.5% |
| [German](titles/de.txt) | 814 | 33 → 7 | 149 → 113 | 77.7 | 40.9 | 47.4% |
| [English GUM](titles/en.txt) | 857 | 45 → 29 | 43 → 43 | 57.9 | 41.9 | 27.6% |
| [Spanish](titles/es.txt) | 1358 | 22 → 11 | 73 → 64 | 43.9 | 30.2 | 31.2% |
| [Estonian](titles/et.txt) | 2670 | 122 → 56 | 264 → 264 | 201.2 | 135.2 | 32.8% |
| [French](titles/fr.txt) | 346 | 7 → 6 | 30 → 26 | 16.0 | 13.8 | 13.7% |
| [Hindi](titles/hi.txt) | 1403 | 148 → 6 | 7 → 7 | 150.1 | 8.1 | 94.6% |
| [Indonesian](titles/id.txt) | 464 | 64 → 49 | 9 → 9 | 66.7 | 51.7 | 22.5% |
| [Italian](titles/it.txt) | 401 | 17 → 10 | 50 → 51 | 32.0 | 25.3 | 20.9% |
| [Korean](titles/ko.txt) | 824 | 2 → 2 | 185 → 118 | 57.5 | 37.4 | 35.0% |
| [Dutch](titles/nl.txt) | 496 | 14 → 2 | 70 → 51 | 35.0 | 17.3 | 50.6% |
| [Polish](titles/pl.txt) | 1845 | 47 → 23 | 223 → 66 | 113.9 | 42.8 | 62.4% |
| [Portuguese](titles/pt.txt) | 867 | 18 → 10 | 188 → 131 | 74.4 | 49.3 | 33.7% |
| [Russian](titles/ru.txt) | 7329 | 309 → 48 | 652 → 104 | 504.6 | 79.2 | 84.3% |
| [Turkish](titles/tr.txt) | 882 | 62 → 28 | 45 → 45 | 75.5 | 41.5 | 45.0% |
| [Ukrainian](titles/uk.txt) | 569 | 29 → 10 | 24 → 20 | 36.2 | 16.0 | 55.8% |
| [Vietnamese](titles/vi.txt) | 666 | 52 → 4 | 17 → 34 | 57.1 | 14.2 | 75.1% |
| **Pooled** | **22,448** | **1,203 → 498** | **2,168 → 1,287** | **1,853.4** | **884.1** | **52.3%** |

These are development benchmarks on the [Universal Dependencies](https://universaldependencies.org/) r2.16 test splits listed in [sources.json](tools/sources.json), with a local English GUM test file. The harness joins up to six annotated sentences with a space, respecting explicit document and paragraph breaks. Only interior boundaries count. Test scores were inspected during development, so these are not blind estimates of accuracy on novels. Pooled scores weight larger samples more heavily. Compare costs within a row. Arabic in particular includes multi-statement annotated units. Vietnamese trades more missed breaks for fewer interruptions.

Of the 29 remaining English GUM extra splits, 17 preceded bracketed citations, six followed list numbers, two followed bracketed initials, two occurred in *Democracy Now!* and two involved conversational punctuation.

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

## Native implementations

Rust, C, Zig and Odin implement the same [C ABI](native/heurisplit.h) independently. Each accepts the host's ICU offsets and a Unicode property callback. Generate trusted, little-endian UTF-16 rule packs with `python tools/generate.py`. Load the appropriate `build/packs/<language>.bin` as aligned host-order 16-bit words. Pass null for an unsupported locale. Use only intact generator output as the pack has no runtime bounds checking.

The first word holds flags. Bit values 1 and 2 enable initials and uncased titles. Values 4, 8, 16 and 32 enable dialogue, ellipsis, Dutch quotes and Korean endings. Values 64 and 128 handle detached closing quotes. Value 256 requests plain ICU. Other supported profiles use standard abbreviation filtering. Apply `hs_keep` to ICU starts, and union with `hs_suggest` after ASCII spaces for profiles with any of bits 4–32. See the header for callback masks.

On Windows x64, put Clang, ld.lld.exe, rustc, Zig 0.14.1 and Odin dev-2026-12 on PATH. Run these after preparing the JVM distribution and samples.

```sh
python tools/generate.py
python tools/native.py
python tools/parity.py build/dev build/test
```

All four DLLs matched Kotlin on **468,659 positions each**, checking both decisions on the same candidate offsets and selected additional gaps. This tests decision parity with the Python Unicode callback on this dataset. Different ICU versions may propose different offsets.

## Public domain

Original Heurisplit code, rules, tests and documentation are dedicated to the public domain under [CC0 1.0 Universal](LICENSE). The Gradle wrapper retains its [Apache 2.0 license](gradle/Apache-2.0.txt). Third-party dependencies, catalog metadata and externally downloaded corpora retain their respective terms. See each linked [treebank](https://universaldependencies.org/#language-) for its license.
