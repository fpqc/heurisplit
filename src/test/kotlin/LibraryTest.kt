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

    @Test fun fallback() {
        for (language in listOf("und", "zh-Hans", "ja")) {
            assertFalse(Heurisplit.supports(language))
            assertTrue(Heurisplit(language).keep("Dr. Lee", 4))
        }
    }
}
