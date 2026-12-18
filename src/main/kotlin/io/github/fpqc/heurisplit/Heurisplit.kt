package io.github.fpqc.heurisplit

import java.text.BreakIterator
import java.util.Locale

/** English-style punctuation is opt-in per language. Unknown languages keep platform boundaries. */
internal class Rules(
    titles: String = "",
    references: String = "",
    continuations: String = "",
    attributes: String = "",
    ordinals: String = "",
    bareSpeech: String = "",
    val initials: Boolean = false,
    val uncased: Boolean = false
) {
    val ordinals = words(ordinals)
    val bareSpeech = words(bareSpeech)
    val titles = words(titles)
    val references = words(references)
    val continuations = words(continuations)
    val attributes = words(attributes)

    private fun words(values: String) = values.split(' ').filter(String::isNotEmpty).toSet()
}

/** One per language. Instances are immutable and safe to share between workers. */
class Heurisplit(languageTag: String) {
    private val language = Locale.forLanguageTag(languageTag)
    private val rules = packs[language.language]
    val locale: Locale = if (rules == null) language else
        Locale.Builder().setLocale(language).setUnicodeLocaleKeyword("ss", "standard").build()

    /** Start offsets in the unmodified string, in UTF-16 code units. One paragraph per call. */
    fun starts(text: String): IntArray {
        val iterator = BreakIterator.getSentenceInstance(locale)
        iterator.setText(text)
        val result = ArrayList<Int>()
        var start = iterator.first()
        while (start != BreakIterator.DONE && start < text.length) {
            var first = start
            while (first < text.length && text[first].isWhitespace()) first++
            if (first < text.length && (result.isEmpty() || keep(text, first))) result.add(first)
            start = iterator.next()
        }
        return result.toIntArray()
    }

    /** Apply after a caller's ICU splitter, at the next non-whitespace character. */
    fun keep(text: String, next: Int): Boolean {
        val r = rules ?: return true
        if (next <= 0 || next >= text.length) return true
        var end = next
        while (end > 0 && text[end - 1].isWhitespace()) {
            if (text[end - 1] in "\r\n\u2028\u2029") return true
            end--
        }
        if (end == 0 || end == next) return true
        val last = text[end - 1]
        if (last in "”’»\"'“" && end >= 2 && text[end - 2] in "!?؟") {
            return wordAfter(text, next) !in r.attributes
        }
        if (last == '!' || last == '?') return wordAfter(text, next) !in r.bareSpeech
        if (last != '.') return true
        if (end >= 2 && text[end - 2].isDigit()) return wordAfter(text, next) !in r.ordinals
        var first = end - 1
        while (first > 0 && (text[first - 1].wordChar() || text[first - 1] == '.')) {
            if (end - first >= 16) return true
            first--
        }
        val word = text.substring(first, end - 1)
        if (word.isEmpty()) return true
        if (word in r.continuations) return false
        if (word in r.references && (text[next].isDigit() || ROMAN.matches(wordAfter(text, next)))) return false
        val cp = text.codePointAt(next)
        if (!Character.isUpperCase(cp) && !(r.uncased && Character.isLetter(cp))) return true
        if (word in r.titles) return false
        if (first > 0 && text[first-1].isDigit()) return true
        return !(r.initials && word.indices.all { if (it % 2 == 0) word[it].isUpperCase() else word[it] == '.' }
            && word.length % 2 == 1)
    }

    private fun Char.wordChar() = isLetter() || Character.getType(this) in 6..8

    private fun wordAfter(text: String, next: Int): String {
        var end = next
        while (end < text.length && end - next < 32 && text[end].wordChar()) end++
        return text.substring(next, end)
    }

    companion object {
        private val ROMAN = Regex("[IVXLCDM]+")
        const val VERSION = "0.1-experimental"
        @JvmStatic fun supports(tag: String): Boolean = Locale.forLanguageTag(tag).language in packs
    }
}
