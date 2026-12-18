# Multilingual fiction and numbered verse checks

We compared the new rules with [9513cd6](https://github.com/fpqc/heurisplit/commit/9513cd66877f0540d26b086c39c53273829c2799) and Sentencex 0.1.39. English was outside this pass. [Rule examples](../heuristics.md) describe the conditions.

## Fiction

We reused the [ten Gutenberg collections](prose.md). [KoCoNovel](https://github.com/storidient/KoCoNovel/tree/211e57dba1ffd2b84bd9817e27e66f35ab6071d2) supplied 50 Korean works from Wikisource, grouped by work and drawn from the JSONL text files. We joined whitespace inside each document segment. We sampled two sets of 50 distinct authors from [Wolne Lektury](https://wolnelektury.pl/api/). Five foreign-language files were excluded by a Polish diacritic screen. These [supplementary titles](../titles/supplements) include literary forms beyond narrative fiction. Grouping was by work for the supplements and by author for Gutenberg. This is not a guarantee of unseen authors across providers.

| Language | Books | Input passages | Books affected | Breaks removed | Breaks added | Changes matching Sentencex |
|---|---:|---:|---:|---:|---:|---:|
| French | 1,101 | 26,268 | 546 | 1,046 | 0 | 119 |
| Korean | 50 | 873 | 18 | 35 | 0 | 35 |
| Polish | 101 | 89,959 | 8 | 179 | 1 | 1 |
| German | 700 | 16,444 | 78 | 158 | 0 | 158 |
| Dutch | 228 | 5,460 | 86 | 158 | 0 | 101 |
| Italian | 198 | 4,748 | 26 | 41 | 0 | 10 |
| Spanish | 299 | 7,162 | 19 | 39 | 0 | 5 |
| Portuguese | 109 | 2,608 | 18 | 24 | 0 | 2 |

Counts describe changed offsets. The texts lack gold sentence labels. Sentencex frequently retains a break between dialogue and its attribution, which we prefer to suppress in speech.

* **French.** Of 238 changed decisions in groups 8–10, all 30 randomly reviewed examples (seed 126) kept a reporting clause attached. The rule can still absorb an independent lowercase verb.
* **Korean.** All 21 changes inspected in groups 8–10 joined continuations, including conditional and reported speech constructions. This is a bounded prefix check. It cannot parse all possible Korean clauses.
* **Polish.** Two novels accounted for 174 of 179 suppressed breaks. Examples outside the dominant novel also showed detached attributions. The single added boundary started a new dash-led turn. Concentration makes the overall effect difficult to generalize.

The review was by one AI reviewer. These were targeted spot checks. No general error rate follows from them.

## Numbering stability

We paired each passage with and without bare inline verse numbers using the [Bible procedure](prose.md). The second sample uses the next 1,000 shuffled four-verse groups per edition where available. Each cell counts joins that changed when numbers were added.

| Language | Original before → after | Additional joins | Additional before → after | Sentencex on additional joins |
|---|---:|---:|---:|---:|
| French | 751 → 46 | 15,000 | 748 → 50 | 1,100 |
| Korean | 122 → 2 | 3,000 | 120 → 5 | 116 |
| Polish | 232 → 7 | 2,574 | 208 → 2 | 7 |

French and Korean now preserve the break **before** a short number in specific closing contexts. Polish now also recognizes a turn beginning with an attached dialogue dash when the number is absent. A stable decision can still be wrong in both versions. In particular the Korean edition has little punctuation, and most verse joins remain unsplit.

## Annotated comparison

Each cell gives extra splits / missed breaks across the ten existing UD batches. These were reused for development and regression checks. They are not fresh test sets. The pooled TTS cost fell from 7,659.4 to 7,590.7 (0.9%). Italian incurs one additional miss for attaching *rispose Santa* to the preceding exclamation, an intentional TTS preference. No new rule was adopted for Arabic or Vietnamese.

| Language | Previous | Updated | Sentencex |
|---|---:|---:|---:|
| French | 91 / 455 | 91 / 455 | 161 / 534 |
| Korean | 18 / 524 | 16 / 524 | 13 / 923 |
| Polish | 205 / 553 | 205 / 553 | 917 / 443 |
| German | 103 / 538 | 103 / 538 | 67 / 825 |
| Dutch | 243 / 2,235 | 242 / 2,235 | 336 / 2,279 |
| Italian | 243 / 1,024 | 243 / 1,025 | 354 / 1,376 |
| Spanish | 97 / 325 | 97 / 325 | 207 / 405 |
| Portuguese | 34 / 851 | 34 / 851 | 118 / 1,008 |
| Estonian | 757 / 1,591 | 753 / 1,591 | 1,668 / 2,166 |
| Belarusian | 553 / 3,565 | 536 / 3,565 | 1,225 / 3,542 |
| Russian | 166 / 769 | 160 / 769 | 1,104 / 2,891 |
| Ukrainian | 58 / 111 | 45 / 111 | 118 / 145 |
| Indonesian | 307 / 57 | 302 / 57 | 379 / 71 |
| Hindi | 55 / 65 | 35 / 65 | 315 / 81 |
| Turkish | 42 / 74 | 41 / 74 | 43 / 146 |
| Arabic | 832 / 1 | 832 / 1 | 754 / 40 |
| Vietnamese | 16 / 60 | 16 / 60 | 32 / 71 |
| Total | 3,820 / 12,798 | 3,751 / 12,799 | 7,811 / 16,946 |

## Local reproduction

Prepare UD rotations and Gutenberg/verse files as above. Keep the old benchmark installation under build/start9513. Put the upstream KoCoNovel zip (CC BY-SA 4.0) in `../heurisplit-corpus/extra/koco.zip` and the Wolne Lektury books catalogue JSON under build/polish.json. Put the first and second sets of slug-named Polish text files in extra and plmore in the sibling cache. Text stays local and remains under the respective source terms. Run from the project root with the current benchmark installed and the Sentencex adapter built.

```powershell
python tools/locale_study.py "build/start9513/*" fr ko pl de nl it es pt et be ru uk id hi tr ar vi
```

The script writes changed passages and supplementary title lists under build/locales. Availability, editions and catalogue updates can affect the counts.
