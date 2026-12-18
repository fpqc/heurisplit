# Stage dialogue and punctuation regression check

Compared with Heurisplit 7cc67fb using ICU4J 76.1 on the same input blocks. Only English enables punctuation compaction. Other locales provide unchanged-output controls.

## Material

The [title lists](../titles/stage) contain one entry per Gutenberg ID. We selected English, French, German and Italian catalogue subjects containing drama or librettos, excluding bibliography and literary criticism tags. We used the [local Gutenberg collection](prose.md) and supplemented six absent librettos from the Gutenberg mirror (808, 6731, 38597, 39045, 74002, 77971). Classification is by catalogue subject, so a volume may contain several works or commentary.

We split plain text on blank lines, collapsed whitespace and skipped the outer three blocks at each end. The cue detector looks for up to three uppercase words followed by a period or colon and a space at the beginning of a block. Names on their own lines are outside this measure. Headings can match. These are candidate counts, not editorial annotations.

| Language | Drama | Libretti | Candidate cues | Breaks after cue, updated | Cue decisions changed |
|---|---:|---:|---:|---:|---:|
| English | 656 | 18 | 280,372 | 205,373 | 4 |
| French | 127 | 7 | 7,957 | 6,396 | 0 |
| German | 134 | 3 | 8,066 | 4,224 | 0 |
| Italian | 78 | 2 | 18,203 | 14,099 | 0 |

English removed 813 boundaries in total. All four changed cue decisions involved trailing symbols alone (stars, a bracketed star or a brace). No merge joined two spans containing letters or numbers. This check does not determine whether a voice should pronounce a speaker name.

## Other controls

The English GUM test, PUD and fiction subsets retained their previous boundaries. Three extra splits disappeared in the GUM training input and one in the FLORES proxy, without new misses. The Gutenberg fiction sample removed 106 boundaries, the extra dialogue sample 10, and the English Bible windows with and without numbers 50. The same letter-or-number span invariant held throughout. An unchanged count of word-bearing spans cannot establish whether every punctuation mark is spoken with the ideal cadence.
