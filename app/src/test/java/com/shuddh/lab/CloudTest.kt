package com.shuddh.lab

import com.shuddh.lab.core.Cloud
import com.shuddh.lab.core.Level
import com.shuddh.lab.core.ScanRecord
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

class CloudTest {
    private fun rec(level: Level = Level.UNSAFE, vendor: String = "Ramesh Dairy", lat: Double? = 17.001234, lon: Double? = 81.784567) =
        ScanRecord(1, 1_765_000_000_000, "Purity", "milk_water", "Milk: added water", 32.0, "%", level, "Watered",
            emptyList(), "", vendor, false, "GENESIS", "f".repeat(64), "", lat, lon)

    @Test fun reportIsPrivateAndMatchesContract() {
        val j = Cloud.reportJson(rec(), "East Godavari", 0.82, "533101")!!
        assertEquals("milk", j.getString("product"))
        assertEquals("UNSAFE", j.getString("verdict"))
        assertEquals(17.0, j.getDouble("lat"), 1e-9)
        assertEquals(81.78, j.getDouble("lon"), 1e-9)
        assertEquals(64, j.getString("vendorHash").length)
        assertFalse(j.toString().contains("Ramesh", ignoreCase = true))
        assertEquals("533101", j.getString("pincode"))
        assertEquals(32.0, j.getDouble("waterPct"), 1e-9)
    }

    @Test fun noLocationOrDistrictMeansNothingToSend() {
        assertNull(Cloud.reportJson(rec(lat = null), "East Godavari", 0.8))
        assertNull(Cloud.reportJson(rec(), " ", 0.8))
    }

    @Test fun reUploadKeepsSameId() {
        assertEquals(Cloud.reportId(rec()), Cloud.reportId(rec()))
    }

    @Test fun inconclusiveBecomesUnsure() {
        assertEquals("UNSURE", Cloud.verdict(Level.INCONCLUSIVE))
        assertEquals("SAFE", Cloud.verdict(Level.SAFE))
    }

    @Test fun vendorHashIgnoresCaseAndSpaces() {
        assertEquals(Cloud.vendorHash(" Ramesh Dairy ", "East Godavari"), Cloud.vendorHash("ramesh dairy", "east godavari"))
    }

    @Test fun nothingSentWithoutOptIn() {
        assertFalse(Cloud.ready(Cloud.Config("https://x.execute-api.ap-south-1.amazonaws.com/dev", "k", optIn = false)))
        assertFalse(Cloud.ready(Cloud.Config("http://insecure", "k", optIn = true)))
        assertTrue(Cloud.ready(Cloud.Config("https://x.execute-api.ap-south-1.amazonaws.com/dev", "k", optIn = true)))
    }

    @Test fun parsesHotspots() {
        val h = Cloud.parseHotspots("""[{"pincode":"533101","product":"milk","unsafe":3,"total":4,"z":4.24,"status":"ALERT","since":1}]""")
        assertEquals(1, h.size)
        assertEquals("ALERT", h[0].status)
        assertEquals(4.24, h[0].z, 1e-9)
    }

    @Test fun purityVoteRequestMapsOnlyMeasuredFeatures() {
        val f = mapOf("flash_r" to 0.8, "flash_g" to 0.79, "flash_b" to 0.78, "amb_r" to 0.4, "amb_g" to 0.39, "amb_b" to 0.38, "mag" to 42.0)
        val j = Cloud.purityVoteJson("jpeg-data", f, "milk", FloatArray(16) { 0.1f })!!
        val features = j.getJSONObject("features")
        assertEquals(0.8, features.getDouble("torchR"), 1e-9)
        assertEquals(0.38, features.getDouble("roomB"), 1e-9)
        assertEquals(42.0, features.getDouble("microTesla"), 1e-9)
        assertEquals(16, features.getJSONArray("echo").length())
        assertEquals("milk", j.getString("product"))
    }

    @Test fun purityVoteRequestRejectsMissingOrInvalidReadings() {
        val f = mutableMapOf("flash_r" to 0.8, "flash_g" to 0.79, "flash_b" to 0.78, "amb_r" to 0.4, "amb_g" to 0.39, "amb_b" to 0.38)
        assertNull(Cloud.purityVoteJson("", f, "milk"))
        assertNull(Cloud.purityVoteJson("jpeg", f, "invalid"))
        f.remove("flash_r")
        assertNull(Cloud.purityVoteJson("jpeg", f, "milk"))
        f["flash_r"] = Double.NaN
        assertNull(Cloud.purityVoteJson("jpeg", f, "milk"))
    }

    @Test fun parsesAndBoundsCloudPurityVote() {
        val v = Cloud.parsePurityVote("""{"fam":"mix","weight":0.225,"waterPct":40,"reason":"Thin and dark"}""")!!
        assertEquals("mix", v.fam)
        assertEquals(0.225, v.weight, 1e-9)
        assertEquals(40.0, v.waterPct!!, 1e-9)
        assertEquals("Thin and dark", v.reason)
    }

    @Test fun malformedCloudVoteCannotReachFusion() {
        assertNull(Cloud.parsePurityVote("not-json"))
        assertNull(Cloud.parsePurityVote("""{"fam":"mix","weight":2,"waterPct":40}"""))
        assertNull(Cloud.parsePurityVote("""{"fam":"mix","weight":0.2,"waterPct":101}"""))
    }
}

class CloudComplaintTest {
    private val r = ScanRecord(1, 1_765_000_000_000, "Purity", "milk_water", "Milk: added water", 32.0, "%", Level.UNSAFE, "Watered",
        listOf("Spectrum: thin layer shows cap"), "", "Ramesh Dairy", true, "GENESIS", "e".repeat(64), "Rajahmundry", 17.0, 81.78)

    @Test fun complaintCarriesConsentAndRecordHash() {
        val j = Cloud.complaintJson(r, " East Godavari ", "text", consent = true)
        assertTrue(j.getBoolean("consent"))
        assertEquals("e".repeat(64), j.getString("recordHash"))
        assertEquals("East Godavari", j.getString("district"))
        assertFalse(j.has("replyTo"))
    }

    @Test fun complaintTextLinksLockedReportOnlyWhenGiven() {
        val url = "https://x/dev/verify/" + "e".repeat(64)
        assertTrue(com.shuddh.lab.core.Complaint.text(r, com.shuddh.lab.core.Lang.EN, url).contains("Locked original report: $url"))
        assertTrue(com.shuddh.lab.core.Complaint.text(r, com.shuddh.lab.core.Lang.HI, url).contains(url))
        assertFalse(com.shuddh.lab.core.Complaint.text(r, com.shuddh.lab.core.Lang.EN).contains("Locked original"))
    }
}

class CloudQueueTest {
    private fun rec(analyte: String, lat: Double? = 17.0) = ScanRecord(1, 1L, "X", analyte, "a", null, "", Level.SAFE, "",
        emptyList(), "", "", false, "GENESIS", "d".repeat(64), "", lat, 81.78)

    @Test fun onlyFoodTestsWithLocationGoOnTheMap() {
        assertTrue(Cloud.shareable(rec("milk_water")))
        assertTrue(Cloud.shareable(rec("tap_water_clarity")))
        assertFalse(Cloud.shareable(rec("coconut_fill")))
        assertFalse(Cloud.shareable(rec("milk_water", lat = null)))
    }

    @Test fun placeCacheReusedWithinAboutThreeKm() {
        assertTrue(Cloud.near(17.00, 81.78, 17.02, 81.79))
        assertFalse(Cloud.near(17.00, 81.78, 17.10, 81.78))
    }
}

class CloudMeshTest {
    private fun alert(analyte: String = "Milk: added water", ref: String = "mesh:Shuddh-1234", kind: String = "alert") =
        com.shuddh.lab.core.CommunityItem(kind, "Ramesh Dairy", "Ward 4", analyte, Level.UNSAFE, "32 %", 1_765_000_000_000, 1, 1, ref)

    @Test fun meshAlertBecomesPrivateMeshReport() {
        val j = Cloud.meshReportJson(alert(), 17.001, 81.784, "East Godavari", "533101")!!
        assertEquals("mesh", j.getString("source"))
        assertEquals("milk", j.getString("product"))
        assertEquals("UNSAFE", j.getString("verdict"))
        assertEquals(0.5, j.getDouble("confidence"), 1e-9)
        assertEquals(81.78, j.getDouble("lon"), 1e-9)
        assertFalse(j.toString().contains("Ramesh", ignoreCase = true))
    }

    @Test fun twoGatewaysHearingTheSameAlertSendTheSameId() {
        assertEquals(Cloud.meshReportJson(alert(), 17.0, 81.78, "X")!!.getString("id"),
            Cloud.meshReportJson(alert(), 17.01, 81.79, "X")!!.getString("id"))
    }

    @Test fun sealsAndNonFoodAreNotRelayed() {
        assertNull(Cloud.meshReportJson(alert(kind = "seal"), 17.0, 81.78, "X"))
        assertNull(Cloud.meshReportJson(alert(analyte = "Coconut fill"), 17.0, 81.78, "X"))
        assertNull(Cloud.meshReportJson(alert(), 17.0, 81.78, ""))
    }
}

class CloudNearbyTest {
    private fun h(pin: String, status: String, z: Double) = Cloud.Hotspot(pin, "milk", 3, 4, z, status, 1)

    @Test fun ownPincodeFirstThenAlerts() {
        val order = Cloud.nearbyOrder(listOf(h("1", "WATCH", 9.0), h("2", "ALERT", 3.0), h("3", "WATCH", 1.0)), "3")
        assertEquals(listOf("3", "2", "1"), order.map { it.pincode })
    }

    @Test fun headlines() {
        assertEquals("No unsafe food reported in Pune in the last 3 days.", Cloud.nearbyHeadline(emptyList(), "Pune"))
        assertEquals("1 area in Pune to watch.", Cloud.nearbyHeadline(listOf(h("1", "WATCH", 1.0)), "Pune"))
        assertEquals("2 areas in Pune with unsafe food reports.", Cloud.nearbyHeadline(listOf(h("1", "ALERT", 1.0), h("2", "ALERT", 1.0)), "Pune"))
    }
}

class CloudAgentTest {
    @Test fun askOptInIsSeparateFromMapAndPhotoOptIn() {
        val base = Cloud.Config("https://x.execute-api.ap-south-1.amazonaws.com/dev", "k", optIn = true, aiOptIn = true, askOptIn = false)
        assertFalse(Cloud.askReady(base))
        assertTrue(Cloud.askReady(base.copy(askOptIn = true)))
    }

    @Test fun agentJsonBoundsHistoryToSixTextTurns() {
        val hist = (1..9).map { (it % 2 == 1) to "Turn $it" } + listOf(true to "   ")
        val j = Cloud.agentJson("  How to check milk? ", com.shuddh.lab.core.Lang.HI, hist)!!
        assertEquals("How to check milk?", j.getString("message"))
        assertEquals("hi", j.getString("lang"))
        assertEquals(6, j.getJSONArray("history").length())
        assertEquals("Turn 4", j.getJSONArray("history").getJSONObject(0).getString("text"))
    }

    @Test fun parseAgentReplyRunsPhoneGuardOnProposedTools() {
        // Authorized tool call passes guard
        val ok = Cloud.parseAgentReply("""{"reply":"","toolCalls":[{"name":"open_instrument","args":{"name":"purity","extra":"ignored"}}]}""", "check my milk")!!
        assertEquals("open_instrument", ok.toolCall!!.name)
        assertEquals(mapOf("name" to "purity"), ok.toolCall!!.args)

        // Unauthorized action tool (e.g. call phone without user asking to call) is blocked by Agent.guard
        val blocked = Cloud.parseAgentReply("""{"reply":"","toolCalls":[{"name":"call","args":{"number":"100"}}]}""", "what is starch?")!!
        assertFalse(blocked.toolCall?.name == "call")

        // Direct text reply with no tool call
        val direct = Cloud.parseAgentReply("""{"reply":"Boil milk before drinking.","toolCalls":[]}""", "is loose milk safe?")!!
        assertEquals("Boil milk before drinking.", direct.reply)
        assertNull(direct.toolCall)
    }
}

class CloudMediaAndLeafTest {
    @Test fun speakAndTranslateValidateInputs() {
        assertEquals("hi", Cloud.speakJson("नमस्ते", "hi")!!.getString("lang"))
        assertNull(Cloud.speakJson("   ", "hi"))
        assertEquals("te", Cloud.translateJson("Unsafe milk", "te")!!.getString("target"))
        assertNull(Cloud.translateJson("Unsafe milk", "xx"))
        val tr = Cloud.parseTranslated("""{"text":"సురక్షితం కాదు","source":"en","target":"te"}""")!!
        assertEquals("en", tr.source)
        assertEquals("te", tr.target)
    }

    @Test fun parsesRekognitionLabelAndLeafNovaOpinion() {
        val lbl = Cloud.parseLabelScan("""{"license":"10021011000452","lines":["FSSAI 10021011000452","BEST BEFORE"]}""")!!
        assertEquals("10021011000452", lbl.license)
        assertEquals(2, lbl.lines.size)

        val req = Cloud.leafOpinionJson("jpeg-b64", listOf("Tomato: Early blight (62%)"), 28)!!
        assertEquals(28, req.getInt("damagePct"))
        val op = Cloud.parseLeafOpinion("""{"disease":"Tomato Early Blight","confidence":0.84,"agreeWithPhone":true,"urgency":"HIGH","advice":"Remove lower infected leaves and spray copper oxychloride."}""")!!
        assertEquals("Tomato Early Blight", op.disease)
        assertTrue(op.agreeWithPhone)
        assertEquals("HIGH", op.urgency)
    }
}
