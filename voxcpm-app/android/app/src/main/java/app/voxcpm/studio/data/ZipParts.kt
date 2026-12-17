package app.voxcpm.studio.data

/** Size limit for each part of a split ZIP: a little under 20 MB, whichever way 20 MB is counted. */
const val ZIP_PART_LIMIT = 19_000_000L

/** Room for each entry's ZIP headers and directory record next to its data. */
const val ZIP_ENTRY_OVERHEAD = 200L

/**
 * Splits entries of the given sizes (bytes, in order) into consecutive parts whose total stays under
 * [limit]. An entry larger than the limit on its own gets a part to itself, since a clip can't be split.
 */
fun planZipParts(sizes: List<Long>, limit: Long = ZIP_PART_LIMIT): List<IntRange> {
    val parts = mutableListOf<IntRange>()
    var start = 0
    var total = 0L
    sizes.forEachIndexed { i, size ->
        if (i > start && total + size > limit) {
            parts += start until i
            start = i
            total = 0L
        }
        total += size
    }
    if (sizes.isNotEmpty()) parts += start until sizes.size
    return parts
}
