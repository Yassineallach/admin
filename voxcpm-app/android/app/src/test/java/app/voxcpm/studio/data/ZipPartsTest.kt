package app.voxcpm.studio.data

import org.junit.Assert.assertEquals
import org.junit.Test

class ZipPartsTest {
    private val mb = 1_000_000L

    @Test fun smallSetStaysOnePart() = assertEquals(listOf(0..2), planZipParts(listOf(mb, 2 * mb, 3 * mb)))

    @Test fun splitsKeepingEachPartUnderTheLimit() {
        val sizes = List(10) { 4 * mb } // 40 MB of 4 MB clips: 4 per part (16 MB), never 5 (20 MB)
        val parts = planZipParts(sizes)
        assertEquals(listOf(0..3, 4..7, 8..9), parts)
        parts.forEach { range -> assert(range.sumOf { sizes[it] } < ZIP_PART_LIMIT) }
    }

    @Test fun clipLargerThanTheLimitGetsItsOwnPart() =
        assertEquals(listOf(0..0, 1..1, 2..2), planZipParts(listOf(5 * mb, 25 * mb, 5 * mb)))

    @Test fun nothingToSplit() = assertEquals(emptyList<IntRange>(), planZipParts(emptyList()))
}
