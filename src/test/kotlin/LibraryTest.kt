package io.github.fpqc.heurisplit

import kotlin.test.*

class LibraryTest {
    @Test fun exactOffsets() {
        val splitter = Heurisplit("en-GB")
        val text = "  Ask Dr. Jones 😊.   Next."
        assertEquals(listOf(2, text.indexOf("Next")), splitter.starts(text).toList())
        assertTrue(splitter.starts(" ").isEmpty())
        assertTrue(splitter.starts("").isEmpty())
        assertTrue(splitter.keep("Dr.\nLee", 4))
        assertTrue(splitter.keep("St.", 3))
    }

    @Test fun reusePerWorker() {
        val splitter = Heurisplit("en")
        val iterator = java.text.BreakIterator.getSentenceInstance(splitter.locale)
        for (text in listOf("Dr. Jones arrived. We left.", "", "  A. Smith waits.", "Next. Again.")) {
            assertContentEquals(splitter.starts(text), splitter.starts(text, iterator))
        }
    }

    @Test fun compactWithoutChangingSourceCoordinates() {
        val en = Heurisplit("en")
        fun check(text: String, expected: List<Int>, vararg input: Int) {
            val n = en.compact(text, input)
            assertEquals(expected, input.take(n))
        }
        check("...Hello. Next.", listOf(0,10), 0,3,10)
        check("What? ――! Why?", listOf(0,10), 0,6,10)
        check("Word. ↩", listOf(0), 0,6)
        check("??? & ???: “――”", listOf(0), 0,4,6)
        check("Hello. 42. 🙂", listOf(0,7,11), 0,7,11)
        check("Hello. 你好", listOf(0,7), 0,7)
        check("Hello. “Yes!”", listOf(0,7), 0,7)
        check("...\n  Word.\n...", listOf(0,6,12), 0,6,12)
        assertEquals(2, Heurisplit("fr").compact("... Oui", intArrayOf(0,4)))
        assertEquals(2, Heurisplit("und").compact("... Oui", intArrayOf(0,4)))
        assertEquals(listOf(0), en.starts("Wait. ↩").toList())
    }

    @Test fun fallback() {
        for (language in listOf("und", "zh-Hans", "ja")) {
            assertFalse(Heurisplit.supports(language))
            assertTrue(Heurisplit(language).keep("Dr. Lee", 4))
        }
    }
}
