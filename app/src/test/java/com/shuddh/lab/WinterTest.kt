package com.shuddh.lab

import com.shuddh.lab.ui.isWinter
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class WinterTest {
    @Test fun novemberToFebruaryIsWinter() {
        listOf(10, 11, 0, 1).forEach { assertTrue("month $it", isWinter(it)) }
        listOf(2, 5, 9).forEach { assertFalse("month $it", isWinter(it)) }
    }
}
