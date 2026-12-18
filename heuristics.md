# Sentence rules

These regexes illustrate local contexts. The code uses bounded scans and literal word sets from [rules.json](rules.json). A match usually suppresses an ICU break. Additions are identified below. Offsets refer to the original UTF-16 paragraph.

## Shared decisions

[Sentencex](https://docs.rs/crate/sentencex/0.1.39) informed the review of enclosure punctuation, lists and titles. The rules here use independent, bounded checks over ICU candidates.

* Avoid splitting inside `\?[A-Za-z0-9_]{1,32}=` or just before the closing parenthesis in `[!?.]\)`. Keep `(!)`, `(?)` and `(...)` with their context. For `[...]` preserve a break before a capital.
* Treat `^[0-9]{1,2}\. +` as a list prefix. A standalone numeric answer at the start of a paragraph can lose a break.

* Keep hard line boundaries. Look back through at most 15 letters, combining marks and periods. Look ahead through at most 32 word characters.
* Titles require an uppercase next letter, or a letter in a profile with uncased matching. References take a decimal digit or a word composed of uppercase Roman numerals.
* Initials follow `(?:\p{Lu}\.)+ +(?=\p{Lu})` in opted-in profiles. Avoid treating a suffix after a digit like the D in `3D.` as an initial.
* Quoted questions and exclamations can run into an attribution such as `“Stop!” he cried.`. Only listed attribution words qualify.
* Added dialogue starts use `[.!?…] (?=[–—-] \p{Lu})` in Russian, Polish and Estonian. Additions currently require a single ASCII space. Keep the union of retained ICU starts and suggestions, sorted and deduplicated.
* German, French, Spanish, Portuguese and Russian use ordinary ICU sentence candidates because the standard abbreviation filter suppressed real breaks on development data. All other supported profiles request `ss=standard`.
* A lower weighted cost can still mean more missed breaks. Review the two counts separately, especially with names, numbered lists, dialogue, abbreviations at sentence ends and scholarly references.

## English

After sorting retained and suggested starts, compact spans made entirely of the marks listed in the English pack. A leading pause like `"...` stays with the first spoken phrase. A stray closing mark or footnote arrow stays with the preceding sentence. A whole line of symbols stays intact. Hard line breaks reset the grouping. This preserves source offsets and leaves separate sentences intact even in `Stop! ――! Why?`. The mark list deliberately excludes letters, digits and most symbols, including emoji. Consumers that only call `keep` and `suggest` must also call `compact` to get this behavior.

After quoted questions and exclamations, match lowercase reporting verbs directly, including `[!?][”’"'] (inquired|retorted|repeated|muttered|says)\b`. The list is case-sensitive. “Returned books filled the counter” stays independent. A following lowercase verb can still start a new thought, especially in unconventional dialogue.

Keep a quoted question or exclamation with a capitalized speaker and a reporting verb, as in `[!?]” \p{Lu}\p{L}* (said|asked|cried)\b`. Preserve the break before an independent action like “Pete nodded.” Other examples in the new packs include German `St. Gallen`, Dutch `Drs. Jansen` and Hindi spelled-out initials such as `बी. सी.`.

Move a proposed break before a short numeric reference to the far side of it, as in `[.!?] \[\d{1,3}\] (?=\p{Lu})`. At paragraph end the citation remains attached. Years and bracketed prose are independent. Keep a bracketed capital initial with the next name, as in `[John F.] Smith`. Ranges and multi-reference clusters remain open cases.

`(?:St|Messrs|Lieut|Dr|Supt|v)\. +(?=\p{Lu})`

Keep titles with names, including `St. John` and `Lieut. Dan`. Lowercase `v.` joins capitalized litigant names, as in `Wade v. Jacobs`. A reference such as `vol. II` needs a numeral. A sentence ending in `St.` for street can still be ambiguous.

## German

Keep `[!?] (?:rief|schrie|erwiderte)\b` with the reporting verb.

`\d\. +(?=März|Januar|Jahrhundert)`

Preserve dates and ordinals such as `3. März`. Approximate quantities like `ca. 20` use the numeric rule. Plain ICU avoids lost breaks after words such as `Parfümeur.`.

## French

After a question or exclamation, keep a lowercase reporting verb attached, as in `[!?] (?:dit|demanda|s['’]écria)\b`. Preserve the apostrophe in the French elision. A spaced closing guillemet can precede a short number and a capital, as in `[.!?]\s» (?=(?:[0-9]{1,3} )?\p{Lu})`. The new sentence begins at the number.

Attach a separated closing guillemet or straight quote to the preceding sentence in `[.!?] [»"] (?=\p{Lu})`. Recover a lowercase restart after a long word with `\p{L}{6}\. (?=[a-z])`. The minimum length protects short abbreviations, though a longer abbreviation can still split. Protect dates like `av. J.-C.`.

`(?:M|Mme|Mgr|Dr)\. +(?=\p{Lu})`

Keep `Mgr. Dupont` together. Roman numerals at the ends of sentences may look like initials.

## Spanish

Keep `[!?] (?:repuso|exclamó|contestó)\b` with speech.

`(?:Dra|Lic|Sra|Ing)\. +(?=\p{Lu})`

Keep `Lic. García` together. A dash alone is too ambiguous to add a dialogue break here.

## Italian

Keep reporting clauses such as `[!?] (?:disse|esclamò|rispose)\b`, even if an editor treats the response as a separate sentence.

Treat `att. 157` as a numeric reference. Add a break at `\p{L}{6}\. (?=[a-z])` to accommodate prose whose next sentence starts lowercase. The length restriction is a heuristic and can miss short final words.

`(?:Dott(?:\.ssa)?|Avv|Arch)\. +(?=\p{Lu})`

Protect professional titles. The numeric rule also handles `v. 1100`. Avoid guessing a new sentence at every colon in legal prose.

## Portuguese

Keep `[!?] (?:perguntou|disse|gritou)\b` with speech, including hyphenated forms like *disse-lhe*.

`(?:Exmo|Sra|Eng|Dra)\. +(?=\p{Lu})`

Keep formal salutations intact. Bosque supplies Portuguese examples without a separate Brazilian score.

## Dutch

Include older forms such as `[!?] (?:zeide|hernam|riep)\b`.

`[.!?…] +(?='')`

Keep a detached closing quote with its sentence. Add a start before double commas in traditional dialogue typography. `drs. Bakker` is a title and name.

## Polish

Keep `[!?] (?:spytała|rzekł|zawołał)\b` with the reporting clause. Recognize a new turn with no space after the dash, as in `[.!?] (?=[–—]\p{Lu})`. A lowercase continuation does not trigger the addition.

`(?:ul|im|prof)\. +(?=\p{Lu})`

Keep street names together and protect references like `ust. 3`. Add dialogue starts before a dash and an uppercase word.

## Russian

`… (?=\p{Lu})`

Add a start after an ellipsis before a capital and before dialogue dashes. Keep citations such as `табл. 2` intact. `г.` can refer to a city or year.

## Ukrainian

`(?:мал|стор|рис)\. +(?=\d)`

Keep illustration and page references together. Add a start after an ellipsis before a capital.

## Belarusian

`(?:рэж|праф|вул)\. +(?=\p{Lu})`

Protect the director credit in `рэж. Іван Іваноў` and street names. Some headings lack punctuation and cannot be inferred reliably.

## Estonian

`[.!?…] +(?=”(?:\s|$))`

Keep a detached closing quote with the previous sentence. Handle dialogue dashes and references such as `lk. 12`.

## Turkish

Recover dialogue without a space after the dash via `[.!?] [-–—](?=\p{Lu})`. Avoid splitting off a standalone leading question mark when directly attached to the following word, as in noisy text matching `(?:^|\s)\?\p{L}`.

`[!?] +(?=diye|dedim|sordu)`

Keep the reporting clause after `Neredesin? diye sordu.`. General questions still end a sentence.

## Indonesian

`(?:Drs|Dra|Ir|Jl)\. +(?=\p{Lu})`

Protect names, degrees and street prefixes. A measurement like `MHz.` might genuinely end a sentence.

## Vietnamese

`(?:tp|TP|TS|PGS\.TS)\. +(?=\p{Lu})`

Keep `tp. HCM` together. An isolated straight quote stays with preceding punctuation. This can merge a new quotation, a measured tradeoff.

## Arabic

Additional initials include و and ج before names. A conjunction following a full stop is insufficient evidence for joining statements.

`(?:د|أ\.د|بروف)\. +(?=\p{L})`

Titles take a following letter without a case test. `ص. ٣` uses a decimal digit. Some PADT units contain multiple punctuated statements. Suppressing all internal stops would distort speech.

## Hindi

`(?:एन|सी|के|पी|डॉ)\. +(?=\p{L})`

Recognize spelled initials like `एन. सी. शर्मा`, including combining marks. Leave danda boundaries to ICU.

## Korean

`(?:아요|네요|습니다|했다) (?!(?:해도|하더|한다|하여|하면))(?=[가-힣])`

Add a start after selected sentence endings before Hangul. Use the two-syllable continuation list to avoid splitting subordinate clauses and indirect speech, including `있다 하더라도`. Only selected classical endings license a break before a short number, as in `(?:나이다|니이다|소이다|리이다) (?=[0-9]{1,3} [가-힣])`. Only Hangul is targeted. No Hanja-specific handling.
