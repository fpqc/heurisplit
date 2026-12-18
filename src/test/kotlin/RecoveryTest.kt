package io.github.fpqc.heurisplit

import kotlin.test.*

class RecoveryTest {
    @Test fun nativeOffsetsAndFallback() {
        val korean = Heurisplit("ko-KR")
        val text = "😊 좋아요 내일도 좋아요"
        assertEquals(listOf(0, text.indexOf("내일")), korean.starts(text).toList())
        assertFalse(korean.suggest("했다 해도", 3))
        assertFalse(korean.suggest("했어요 漢字", 4))
        assertFalse(Heurisplit("ja").suggest(text, text.indexOf("내일")))
        assertTrue(Heurisplit("ru").suggest("Конец. — Далее", 7))
        assertFalse(Heurisplit("ru").suggest("Конец. — сказал", 7))
    }

    @Test fun vetoNeedsContext() {
        val en = Heurisplit("en")
        for (s in listOf("Dr. Smith", "Dr. 𐐀", "vol. IX", "Dr.\u00a0Brown"))
            assertFalse(en.keep(s, s.indexOfLast { it.isWhitespace() } + 1), s)
        for (s in listOf("Dr.\nSmith", "Dr.\u2029Smith", "Dra. Smith", "vol. Hello", "3D. Next", "like! He"))
            assertTrue(en.keep(s, s.indexOfLast { it.isWhitespace() } + 1), s)
    }
}
