package app.voxcpm.studio.data

import okhttp3.Dns
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Assume.assumeTrue
import org.junit.Test
import java.net.InetAddress
import java.net.UnknownHostException

class FallbackDnsTest {
    private val failing = object : Dns {
        override fun lookup(hostname: String): List<InetAddress> = throw UnknownHostException("phone DNS can't find $hostname")
    }

    private fun answering(vararg ips: InetAddress) = object : Dns {
        override fun lookup(hostname: String) = ips.toList()
    }

    @Test fun trycloudflareUsesFixedAddressesWhenNothingResolves() {
        val found = FallbackDns(listOf(failing, failing)).lookup("guests-pursue-lions-wanna.trycloudflare.com")
        assertEquals(TRYCLOUDFLARE_IPS, found.map { it.hostAddress })
        assertTrue(found.all { it.hostName == "guests-pursue-lions-wanna.trycloudflare.com" })
    }

    @Test fun otherHostsStillReportNotFound() {
        try {
            FallbackDns(listOf(failing)).lookup("my-pc.example")
            throw AssertionError("expected UnknownHostException")
        } catch (e: UnknownHostException) {
            assertTrue(e.message!!.contains("my-pc.example"))
        }
    }

    @Test fun laterResolverAnswersWhenEarlierFails() {
        val ip = InetAddress.getByName("10.1.2.3")
        assertEquals(listOf(ip), FallbackDns(listOf(failing, answering(ip))).lookup("anything.example"))
    }

    /** Real lookup through the app's DNS-over-HTTPS fallback (needs network; set VOX_TEST_DOH_HOST). */
    @Test fun realDnsOverHttpsLookup() {
        val host = System.getenv("VOX_TEST_DOH_HOST") ?: ""
        assumeTrue(host.isNotEmpty())
        val found = FallbackDns(listOf(failing) + FallbackDns.DEFAULT.let { listOf(it) }).lookup(host)
        println("DoH found $host -> ${found.map { it.hostAddress }}")
        assertTrue(found.isNotEmpty())
    }
}
