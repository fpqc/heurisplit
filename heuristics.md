# Sentence rules

These regexes illustrate local contexts. The code uses bounded scans and literal word sets from [rules.json](rules.json). A match usually suppresses an ICU break. Additions are identified below. Offsets refer to the original UTF-16 paragraph.

## Shared decisions

* Keep hard line boundaries. Look back through at most 15 letters, combining marks and periods. Look ahead through at most 32 word characters.
* Titles require an uppercase next letter, or a letter in a profile with uncased matching. References take a decimal digit or a word composed of uppercase Roman numerals.
* Initials follow `(?:\p{Lu}\.)+ +(?=\p{Lu})` in opted-in profiles. Avoid treating a suffix after a digit like the D in `3D.` as an initial.
* Quoted questions and exclamations can run into an attribution such as `“Stop!” he cried.`. Only listed attribution words qualify.
* Added dialogue starts use `[.!?…] (?=[–—-] \p{Lu})` in Russian, Polish and Estonian. Additions currently require a single ASCII space. Keep the union of retained ICU starts and suggestions, sorted and deduplicated.
* German, French, Spanish, Portuguese and Russian use ordinary ICU sentence candidates because the standard abbreviation filter suppressed real breaks on development data. All other supported profiles request `ss=standard`.
* A lower weighted cost can still mean more missed breaks. Review the two counts separately, especially with names, numbered lists, dialogue, abbreviations at sentence ends and scholarly references.

## English

`(?:St|Messrs|Lieut|Dr|Supt|v)\. +(?=\p{Lu})`

Keep titles with names, including `St. John` and `Lieut. Dan`. Lowercase `v.` joins capitalized litigant names, as in `Wade v. Jacobs`. A reference such as `vol. II` needs a numeral. A sentence ending in `St.` for street can still be ambiguous.

## German

`\d\. +(?=März|Januar|Jahrhundert)`

Preserve dates and ordinals such as `3. März`. Approximate quantities like `ca. 20` use the numeric rule. Plain ICU avoids lost breaks after words such as `Parfümeur.`.

## French

`(?:M|Mme|Mgr|Dr)\. +(?=\p{Lu})`

Keep `Mgr. Dupont` together. Roman numerals at the ends of sentences may look like initials.

## Spanish

`(?:Dra|Lic|Sra|Ing)\. +(?=\p{Lu})`

Keep `Lic. García` together. A dash alone is too ambiguous to add a dialogue break here.

## Italian

`(?:Dott(?:\.ssa)?|Avv|Arch)\. +(?=\p{Lu})`

Protect professional titles. The numeric rule also handles `v. 1100`. Avoid guessing a new sentence at every colon in legal prose.

## Portuguese

`(?:Exmo|Sra|Eng|Dra)\. +(?=\p{Lu})`

Keep formal salutations intact. Bosque supplies Portuguese examples without a separate Brazilian score.

## Dutch

`[.!?…] +(?='')`

Keep a detached closing quote with its sentence. Add a start before double commas in traditional dialogue typography. `drs. Bakker` is a title and name.

## Polish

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

`[!?] +(?=diye|dedim|sordu)`

Keep the reporting clause after `Neredesin? diye sordu.`. General questions still end a sentence.

## Indonesian

`(?:Drs|Dra|Ir|Jl)\. +(?=\p{Lu})`

Protect names, degrees and street prefixes. A measurement like `MHz.` might genuinely end a sentence.

## Vietnamese

`(?:tp|TP|TS|PGS\.TS)\. +(?=\p{Lu})`

Keep `tp. HCM` together. An isolated straight quote stays with preceding punctuation. This can merge a new quotation, a measured tradeoff.

## Arabic

`(?:د|أ\.د|بروف)\. +(?=\p{L})`

Titles take a following letter without a case test. `ص. ٣` uses a decimal digit. Some PADT units contain multiple punctuated statements. Suppressing all internal stops would distort speech.

## Hindi

`(?:एन|सी|के|पी|डॉ)\. +(?=\p{L})`

Recognize spelled initials like `एन. सी. शर्मा`, including combining marks. Leave danda boundaries to ICU.

## Korean

`(?:아요|네요|습니다|했다) (?!해도)(?=[가-힣])`

Add a start after selected sentence endings before Hangul. Exclude `했다 해도` to avoid splitting a subordinate clause. Only Hangul is targeted. No Hanja-specific handling.
