package com.shuddh.lab.core

import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import android.graphics.Bitmap
import org.json.JSONArray
import org.json.JSONObject
import java.net.HttpURLConnection
import java.net.URL
import java.util.Locale
import java.util.UUID
import kotlin.math.abs
import kotlin.math.roundToLong

/**
 * The single client for the Shuddh cloud (COLLAB.md section 7, API contract v1). Every lane calls
 * the cloud only through here.
 *
 * Privacy: nothing is sent unless the user has opted in. Reports contain verdicts and numbers with
 * location rounded to ~1 km and vendor names hashed. Purity's optional cloud vote additionally sends
 * the current sample JPEG and sensor values, never the training library or scan history. The server
 * does not store the image. Uses HttpURLConnection like Geo.kt, so there is no AWS SDK dependency.
 */
object Cloud {
    /** [optIn]: share verdicts on the map. [aiOptIn]: send sample photo for cloud AI check. [askOptIn]: online Strands Ask agent. */
    data class Config(val url: String, val key: String, val optIn: Boolean, val aiOptIn: Boolean = false, val askOptIn: Boolean = false)
    data class Hotspot(val pincode: String, val product: String, val unsafe: Int, val total: Int, val z: Double, val status: String, val since: Long)
    data class PurityVote(val fam: String, val weight: Double, val waterPct: Double?, val reason: String)
    data class AgentReply(val reply: String, val toolCall: ToolCall?)
    data class Translated(val text: String, val source: String, val target: String)
    data class LabelScan(val license: String?, val lines: List<String>)
    data class LeafOpinion(val disease: String, val confidence: Double, val agreeWithPhone: Boolean, val urgency: String, val advice: String)

    private const val PREF = "cloud"

    fun config(p: Prefs): Config {
        val o = p.json(PREF) ?: JSONObject()
        return Config(
            o.optString("url").trimEnd('/'),
            o.optString("key"),
            o.optBoolean("optIn", false),
            o.optBoolean("aiOptIn", false),
            o.optBoolean("askOptIn", false),
        )
    }

    /** Set by the consent screen (lane D) or a debug intent; [url]/[key] come from the deployed stack's outputs. */
    fun configure(p: Prefs, url: String? = null, key: String? = null, optIn: Boolean? = null, aiOptIn: Boolean? = null, askOptIn: Boolean? = null) {
        val c = config(p)
        p.putJson(PREF, JSONObject().put("url", (url ?: c.url).trimEnd('/')).put("key", key ?: c.key)
            .put("optIn", optIn ?: c.optIn).put("aiOptIn", aiOptIn ?: c.aiOptIn).put("askOptIn", askOptIn ?: c.askOptIn))
    }

    fun ready(c: Config) = c.optIn && c.url.startsWith("https://") && c.key.isNotBlank()

    /** The photo leaves the phone only with this second, separate consent. */
    fun aiReady(c: Config) = c.aiOptIn && c.url.startsWith("https://") && c.key.isNotBlank()

    /** Online Strands Ask Shuddh path: text-only questions, separate consent, never sends photos or scan logs. */
    fun askReady(c: Config) = c.askOptIn && c.url.startsWith("https://") && c.key.isNotBlank()

    // ---------- Pure mapping (unit-tested) ----------

    fun product(analyteId: String): String {
        val a = analyteId.lowercase(Locale.ROOT)
        return listOf("milk", "honey", "juice", "oil", "water").firstOrNull { a.contains(it) } ?: "other"
    }

    fun verdict(level: Level) = if (level == Level.INCONCLUSIVE) "UNSURE" else level.name

    fun round2(v: Double) = (v * 100).roundToLong() / 100.0

    /** Matches the server rule: sha256(lowercase(vendor) + "|" + lowercase(district)). */
    fun vendorHash(vendor: String, district: String) =
        sha256(vendor.trim().lowercase(Locale.ROOT) + "|" + district.trim().lowercase(Locale.ROOT))

    /** Stable id from the record's chain hash, so a re-upload (e.g. via the mesh) is stored once. */
    fun reportId(rec: ScanRecord): String = UUID.nameUUIDFromBytes(rec.hash.toByteArray()).toString()

    fun reportJson(rec: ScanRecord, district: String, confidence: Double, pincode: String = "", source: String = "app"): JSONObject? {
        val lat = rec.lat ?: return null
        val lon = rec.lon ?: return null
        if (district.isBlank()) return null
        return JSONObject()
            .put("id", reportId(rec))
            .put("product", product(rec.analyteId))
            .put("verdict", verdict(rec.level))
            .put("confidence", confidence.coerceIn(0.0, 1.0))
            .put("lat", round2(lat)).put("lon", round2(lon))
            .put("ts", rec.time)
            .put("district", district.trim())
            .put("source", source)
            .put("chainHead", rec.hash)
            .apply {
                if (pincode.matches(Regex("\\d{6}"))) put("pincode", pincode)
                if (rec.vendor.isNotBlank()) put("vendorHash", vendorHash(rec.vendor, district))
                if (rec.unit == "%" && rec.value != null && product(rec.analyteId) == "milk") put("waterPct", rec.value)
            }
    }

    fun purityVoteJson(imageB64: String, f: Map<String, Double>, product: String, echoBands: FloatArray? = null): JSONObject? {
        if (imageB64.isBlank() || product !in setOf("milk", "honey", "juice", "oil", "water", "other")) return null
        val keys = mapOf("torchR" to "flash_r", "torchG" to "flash_g", "torchB" to "flash_b", "roomR" to "amb_r", "roomG" to "amb_g", "roomB" to "amb_b")
        val features = JSONObject()
        for ((wire, local) in keys) {
            val value = f[local]
            if (value == null || !value.isFinite() || value !in 0.0..5.0) return null
            features.put(wire, value)
        }
        echoBands?.takeIf { it.size == 16 && it.all { it.isFinite() } }?.let { bands ->
            features.put("echo", JSONArray().apply { bands.forEach { put(it.toDouble()) } })
        }
        f["mag"]?.takeIf { it.isFinite() && abs(it) <= 10_000.0 }?.let { features.put("microTesla", it) }
        return JSONObject().put("imageB64", imageB64).put("features", features).put("product", product)
    }

    fun parsePurityVote(body: String): PurityVote? = runCatching {
        val o = JSONObject(body)
        val fam = o.getString("fam")
        val weight = o.getDouble("weight")
        if (fam.isBlank() || !weight.isFinite() || weight !in 0.0..1.0) return null
        val water = if (o.has("waterPct") && !o.isNull("waterPct")) o.getDouble("waterPct") else null
        if (water != null && (!water.isFinite() || water !in 0.0..100.0)) return null
        PurityVote(fam, weight, water, o.optString("reason").take(240))
    }.getOrNull()

    /** Builds the text-only POST /v1/agent request (CR 10). Never includes photos or local scan records. */
    fun agentJson(message: String, lang: Lang, history: List<Pair<Boolean, String>> = emptyList()): JSONObject? {
        val msg = message.trim().take(2000)
        if (msg.isBlank()) return null
        val code = lang.name.lowercase(Locale.ROOT)
        if (code !in setOf("en", "hi", "kn", "te", "ta")) return null
        val turns = JSONArray()
        history.mapNotNull { (isUser, text) ->
            val clean = text.trim().take(1000)
            if (clean.isBlank()) null else JSONObject().put("role", if (isUser) "user" else "assistant").put("text", clean)
        }.takeLast(6).forEach { turns.put(it) }
        return JSONObject().put("message", msg).put("lang", code).put("history", turns)
    }

    /** Parses POST /v1/agent and passes any proposed phone tool through Agent.guard before returning it. */
    fun parseAgentReply(body: String, question: String): AgentReply? = runCatching {
        val o = JSONObject(body)
        val reply = o.optString("reply").trim().take(6000)
        val calls = o.optJSONArray("toolCalls")
        val proposed = if (calls != null && calls.length() > 0) {
            val c = calls.getJSONObject(0)
            val name = c.optString("name").trim()
            val spec = Agent.tools.firstOrNull { it.name == name && name !in setOf("general", "none") }
            spec?.let { s ->
                val allowed = s.args.split(",").map { it.trim() }.filter { it.isNotEmpty() }.toSet()
                val rawArgs = c.optJSONObject("args")
                val args = buildMap<String, String> {
                    rawArgs?.keys()?.forEach { k ->
                        if (k in allowed) put(k, rawArgs.optString(k).trim().take(500))
                    }
                }
                Agent.guard(ToolCall(name, args, body, true), question, hasImage = false)
            }
        } else null
        if (reply.isBlank() && proposed == null) null else AgentReply(reply, proposed)
    }.getOrNull()

    fun speakJson(text: String, lang: String): JSONObject? {
        val t = text.trim().take(600)
        val l = if (lang == "en") "en" else "hi"
        return if (t.isBlank()) null else JSONObject().put("text", t).put("lang", l)
    }

    fun translateJson(text: String, target: String): JSONObject? {
        val t = text.trim().take(2000)
        if (t.isBlank() || target !in setOf("en", "hi", "te", "ta", "kn", "mr", "bn", "gu", "ml", "pa")) return null
        return JSONObject().put("text", t).put("target", target)
    }

    fun parseTranslated(body: String): Translated? = runCatching {
        val o = JSONObject(body)
        val text = o.getString("text").trim()
        if (text.isBlank()) null else Translated(text, o.optString("source", "auto"), o.optString("target"))
    }.getOrNull()

    fun parseLabelScan(body: String): LabelScan? = runCatching {
        val o = JSONObject(body)
        val lic = if (o.isNull("license")) null else o.optString("license").ifBlank { null }
        val arr = o.optJSONArray("lines") ?: JSONArray()
        val lines = (0 until arr.length()).mapNotNull { arr.optString(it).takeIf { s -> s.isNotBlank() } }
        LabelScan(lic, lines)
    }.getOrNull()

    fun leafOpinionJson(imageB64: String, topGuesses: List<String>, damagePct: Int): JSONObject? {
        if (imageB64.isBlank()) return null
        return JSONObject()
            .put("imageB64", imageB64)
            .put("topGuesses", JSONArray(topGuesses.take(3)))
            .put("damagePct", damagePct.coerceIn(0, 100))
    }

    fun parseLeafOpinion(body: String): LeafOpinion? = runCatching {
        val o = JSONObject(body)
        val disease = o.getString("disease").trim().take(120)
        val conf = o.optDouble("confidence", 0.5).coerceIn(0.0, 1.0)
        if (disease.isBlank()) null else LeafOpinion(
            disease = disease,
            confidence = conf,
            agreeWithPhone = o.optBoolean("agreeWithPhone", true),
            urgency = o.optString("urgency", "MODERATE").uppercase(Locale.ROOT),
            advice = o.optString("advice").trim().take(400),
        )
    }.getOrNull()

    fun parseHotspots(body: String): List<Hotspot> {
        val arr = JSONArray(body)
        return (0 until arr.length()).map { i ->
            val o = arr.getJSONObject(i)
            Hotspot(o.getString("pincode"), o.getString("product"), o.getInt("unsafe"), o.getInt("total"),
                o.getDouble("z"), o.optString("status", "WATCH"), o.getLong("since"))
        }
    }

    fun verifyUrl(c: Config, recordHash: String) = "${c.url}/verify/$recordHash"

    /** Home card: the user's own pincode first, then alerts before watches, then strongest signal. */
    fun nearbyOrder(h: List<Hotspot>, myPincode: String): List<Hotspot> =
        h.sortedWith(compareBy<Hotspot>({ it.pincode != myPincode }, { it.status != "ALERT" }, { -it.z }))

    fun nearbyHeadline(h: List<Hotspot>, district: String): String {
        val alerts = h.count { it.status == "ALERT" }
        return when {
            h.isEmpty() -> "No unsafe food reported in $district in the last 3 days."
            alerts == 0 -> "${h.size} area${if (h.size == 1) "" else "s"} in $district to watch."
            else -> "$alerts area${if (alerts == 1) "" else "s"} in $district with unsafe food reports."
        }
    }

    // ---------- Upload queue (offline-first) ----------

    /** Only food-safety verdicts go on the public map; coconut fill level and similar stay on the phone. */
    fun shareable(rec: ScanRecord) = product(rec.analyteId) != "other" && rec.lat != null && rec.lon != null

    private const val QUEUE = "cloud_queue"
    private const val SENT = "cloud_sent"
    private const val PLACE = "cloud_place"

    private fun hashes(p: Prefs, key: String): List<String> {
        val a = p.json(key)?.optJSONArray("h") ?: return emptyList()
        return (0 until a.length()).map { a.getString(it) }
    }
    private fun putHashes(p: Prefs, key: String, h: List<String>) = p.putJson(key, JSONObject().put("h", JSONArray(h.takeLast(200))))

    fun queued(p: Prefs) = hashes(p, QUEUE)
    fun wasSent(p: Prefs, hash: String) = hash in hashes(p, SENT)
    fun enqueue(p: Prefs, rec: ScanRecord) {
        if (!shareable(rec) || wasSent(p, rec.hash) || rec.hash in queued(p)) return
        putHashes(p, QUEUE, queued(p) + rec.hash)
    }

    /** Within ~3 km of the cached place: reuse its district and pincode instead of asking OpenStreetMap again. */
    fun near(aLat: Double, aLon: Double, bLat: Double, bLon: Double) = kotlin.math.abs(aLat - bLat) < 0.03 && kotlin.math.abs(aLon - bLon) < 0.03

    suspend fun placeFor(p: Prefs, lat: Double, lon: Double): FarmData.Place? {
        p.json(PLACE)?.let { c ->
            if (near(lat, lon, c.optDouble("lat"), c.optDouble("lon")) && c.optString("district").isNotBlank())
                return FarmData.Place("", c.getString("district"), c.optString("state"), c.optString("pincode"))
        }
        val pl = FarmData.place(round2(lat), round2(lon)) ?: return null
        if (pl.district.isNotBlank()) p.putJson(PLACE, JSONObject().put("lat", lat).put("lon", lon)
            .put("district", pl.district).put("state", pl.state).put("pincode", pl.pincode))
        return pl
    }

    // ---------- Mesh gateway (D2) ----------

    /**
     * A food alert heard over the Bluetooth mesh, as a report. Mesh packets carry no GPS, so the place is the
     * gateway phone's own (rounded) location: the alert came from within Bluetooth range, a few hundred metres.
     * The id comes from the packet, so several gateways hearing the same alert store it once.
     */
    fun meshReportJson(item: CommunityItem, lat: Double, lon: Double, district: String, pincode: String = ""): JSONObject? {
        if (item.kind != "alert" || district.isBlank()) return null
        val product = product(item.analyte.replace(' ', '_'))
        if (product == "other") return null
        val id = UUID.nameUUIDFromBytes("mesh|${item.ref}|${item.time}|${item.analyte}|${item.vendor}".toByteArray()).toString()
        return JSONObject()
            .put("id", id).put("product", product).put("verdict", verdict(item.level))
            .put("confidence", 0.5)  // relayed and unconfirmed: counts, but never more than a direct test
            .put("lat", round2(lat)).put("lon", round2(lon)).put("ts", item.time)
            .put("district", district.trim()).put("source", "mesh")
            .apply {
                if (pincode.matches(Regex("\\d{6}"))) put("pincode", pincode)
                if (item.vendor.isNotBlank()) put("vendorHash", vendorHash(item.vendor, district))
            }
    }

    /** Uploads one mesh-heard alert if this phone joined the map and is online. Returns true when stored. */
    suspend fun relayMesh(p: Prefs, item: CommunityItem, lat: Double, lon: Double): Boolean = withContext(Dispatchers.IO) {
        val c = config(p)
        if (!ready(c) || item.kind != "alert" || !item.ref.startsWith("mesh:")) return@withContext false
        val place = placeFor(p, lat, lon) ?: return@withContext false
        val json = meshReportJson(item, lat, lon, place.district, place.pincode) ?: return@withContext false
        if (wasSent(p, json.getString("id"))) return@withContext true
        runCatching { call(c, "POST", "/v1/reports", json).first == 200 }.getOrDefault(false)
            .also { ok -> if (ok) putHashes(p, SENT, hashes(p, SENT) + json.getString("id")) }
    }

    /** Sends every queued verdict it can. Returns how many were sent. Safe to call often. */
    suspend fun flush(p: Prefs, records: List<ScanRecord>): Int {
        if (!ready(config(p))) return 0
        var sent = 0
        val left = mutableListOf<String>()
        for (h in queued(p)) {
            val rec = records.lastOrNull { it.hash == h } ?: continue  // deleted from history: drop it
            val place = placeFor(p, rec.lat ?: continue, rec.lon ?: continue)
            val conf = (if (rec.confirmed) 0.85 else 0.65)
            if (place != null && sendReport(p, rec, place.district, conf, place.pincode)) {
                putHashes(p, SENT, hashes(p, SENT) + h); sent++
            } else left += h
        }
        putHashes(p, QUEUE, left)
        return sent
    }

    sealed class ComplaintResult {
        data class Sent(val verifyUrl: String) : ComplaintResult()
        data class Failed(val reason: String) : ComplaintResult()
    }

    fun complaintJson(rec: ScanRecord, district: String, text: String, consent: Boolean, replyTo: String = ""): JSONObject =
        JSONObject().put("consent", consent).put("recordHash", rec.hash).put("district", district.trim())
            .put("subject", "Food adulteration complaint: ${rec.analyte}".take(150)).put("text", text)
            .apply { if (replyTo.isNotBlank()) put("replyTo", replyTo.trim()) }

    // ---------- Network ----------

    private fun call(c: Config, method: String, path: String, body: JSONObject? = null, connectTimeoutMs: Int = 8_000, readTimeoutMs: Int = 15_000): Pair<Int, String> {
        val conn = (URL(c.url + path).openConnection() as HttpURLConnection).apply {
            requestMethod = method; connectTimeout = connectTimeoutMs; readTimeout = readTimeoutMs
            setRequestProperty("x-api-key", c.key); setRequestProperty("Accept", "application/json")
            if (body != null) { doOutput = true; setRequestProperty("Content-Type", "application/json; charset=utf-8") }
        }
        try {
            body?.let { b -> conn.outputStream.use { it.write(b.toString().toByteArray()) } }
            val code = conn.responseCode
            val text = (if (code < 400) conn.inputStream else conn.errorStream)?.bufferedReader()?.readText().orEmpty()
            return code to text
        } finally { conn.disconnect() }
    }

    private fun jpegBase64(bitmap: Bitmap): String? {
        var maxDimension = 640
        while (maxDimension >= 160) {
            val scale = minOf(1.0, maxDimension.toDouble() / maxOf(bitmap.width, bitmap.height))
            val width = (bitmap.width * scale).toInt().coerceAtLeast(1)
            val height = (bitmap.height * scale).toInt().coerceAtLeast(1)
            val scaled = if (width == bitmap.width && height == bitmap.height) bitmap else Bitmap.createScaledBitmap(bitmap, width, height, true)
            for (quality in listOf(82, 68, 54)) {
                val out = java.io.ByteArrayOutputStream()
                if (!scaled.compress(Bitmap.CompressFormat.JPEG, quality, out)) return null
                if (out.size() <= 300 * 1024) return android.util.Base64.encodeToString(out.toByteArray(), android.util.Base64.NO_WRAP)
            }
            maxDimension /= 2
        }
        return null
    }

    /** Speaks text via Amazon Polly neural voice (Kajal, hi/en). Returns true if audio played, false to fall back offline. */
    suspend fun speakPolly(ctx: android.content.Context, p: Prefs, text: String, lang: String = "hi"): Boolean =
        withContext(Dispatchers.IO) {
            val c = config(p)
            if (!ready(c)) return@withContext false
            val req = speakJson(text, lang) ?: return@withContext false
            runCatching {
                val (code, body) = call(c, "POST", "/v1/speak", req, connectTimeoutMs = 4_000, readTimeoutMs = 10_000)
                if (code != 200) return@runCatching false
                val b64 = JSONObject(body).optString("audioB64")
                if (b64.isBlank()) return@runCatching false
                val mp3 = android.util.Base64.decode(b64, android.util.Base64.DEFAULT)
                val f = java.io.File(ctx.cacheDir, "polly_verdict.mp3").apply { writeBytes(mp3) }
                val mp = android.media.MediaPlayer()
                mp.setDataSource(f.absolutePath)
                mp.setOnCompletionListener { runCatching { it.release() } }
                mp.prepare()
                mp.start()
                true
            }.getOrDefault(false)
        }

    /** Translates complaint/verdict text via Amazon Translate + Comprehend auto-detect. */
    suspend fun translateText(p: Prefs, text: String, target: String): Translated? =
        withContext(Dispatchers.IO) {
            val c = config(p)
            if (!ready(c)) return@withContext null
            val req = translateJson(text, target) ?: return@withContext null
            runCatching {
                val (code, body) = call(c, "POST", "/v1/translate", req, connectTimeoutMs = 4_000, readTimeoutMs = 10_000)
                if (code == 200) parseTranslated(body) else null
            }.getOrNull()
        }

    /** Reads a 14-digit FSSAI licence off a packet photo using Amazon Rekognition (requires photo opt-in). */
    suspend fun readPacketLabel(p: Prefs, bitmap: Bitmap): LabelScan? =
        withContext(Dispatchers.IO) {
            val c = config(p)
            if (!aiReady(c)) return@withContext null
            runCatching {
                val b64 = jpegBase64(bitmap) ?: return@runCatching null
                val (code, body) = call(c, "POST", "/v1/label", JSONObject().put("imageB64", b64), connectTimeoutMs = 4_000, readTimeoutMs = 10_000)
                if (code == 200) parseLabelScan(body) else null
            }.getOrNull()
        }

    /** Optional CrispRoots Leaf Doctor 2nd opinion from Amazon Bedrock Nova (requires photo opt-in). */
    suspend fun leafOpinion(p: Prefs, bitmap: Bitmap, topGuesses: List<String>, damagePct: Int): LeafOpinion? =
        withContext(Dispatchers.IO) {
            val c = config(p)
            if (!aiReady(c)) return@withContext null
            runCatching {
                val b64 = jpegBase64(bitmap) ?: return@runCatching null
                val req = leafOpinionJson(b64, topGuesses, damagePct) ?: return@runCatching null
                val (code, body) = call(c, "POST", "/v1/leaf/opinion", req, connectTimeoutMs = 4_000, readTimeoutMs = 12_000)
                if (code == 200) parseLeafOpinion(body) else null
            }.getOrNull()
        }

    /** Optional online Strands Ask Shuddh call (CR 10). Null means off, offline, or upstream error -> local router runs. */
    suspend fun askAgent(p: Prefs, message: String, lang: Lang, history: List<Pair<Boolean, String>> = emptyList()): AgentReply? =
        withContext(Dispatchers.IO) {
            val c = config(p)
            if (!askReady(c)) return@withContext null
            runCatching {
                val json = agentJson(message, lang, history) ?: return@runCatching null
                val (code, body) = call(c, "POST", "/v1/agent", json, connectTimeoutMs = 4_000, readTimeoutMs = 12_000)
                if (code == 200) parseAgentReply(body, message) else null
            }.getOrNull()
        }

    /** Optional cloud fourth opinion. Null means offline, not consented, invalid, unavailable, or timed out upstream. */
    suspend fun purityVote(p: Prefs, bitmap: Bitmap, f: Map<String, Double>, product: String, echoBands: FloatArray? = null): PurityVote? =
        withContext(Dispatchers.IO) {
            val c = config(p)
            if (!aiReady(c)) return@withContext null
            runCatching {
                val json = purityVoteJson(jpegBase64(bitmap) ?: return@runCatching null, f, product, echoBands) ?: return@runCatching null
                val (code, body) = call(c, "POST", "/v1/purity/vote", json, connectTimeoutMs = 4_000, readTimeoutMs = 8_000)
                if (code == 200) parsePurityVote(body) else null
            }.getOrNull()
        }

    /** Sends one verdict if the user opted in. Returns false (and sends nothing) otherwise. */
    suspend fun sendReport(p: Prefs, rec: ScanRecord, district: String, confidence: Double, pincode: String = "", source: String = "app"): Boolean =
        withContext(Dispatchers.IO) {
            val c = config(p)
            val json = reportJson(rec, district, confidence, pincode, source)
            if (!ready(c) || json == null) return@withContext false
            runCatching { call(c, "POST", "/v1/reports", json).first == 200 }.getOrDefault(false)
        }

    suspend fun hotspots(p: Prefs, district: String): List<Hotspot> = withContext(Dispatchers.IO) {
        val c = config(p)
        val (code, body) = call(c, "GET", "/v1/hotspots?district=" + java.net.URLEncoder.encode(district.trim(), "UTF-8"))
        if (code != 200) throw IllegalStateException("hotspots HTTP $code")
        parseHotspots(body)
    }

    /**
     * Emails the complaint to the district food safety officer. Call ONLY after the user tapped
     * "Yes, send": [userConfirmed] is sent as the server's consent flag and nothing goes out without it.
     * The evidence PDF must have been uploaded with [uploadEvidence] first.
     */
    suspend fun sendComplaint(p: Prefs, rec: ScanRecord, district: String, text: String, userConfirmed: Boolean, replyTo: String = ""): ComplaintResult =
        withContext(Dispatchers.IO) {
            val c = config(p)
            if (!userConfirmed) return@withContext ComplaintResult.Failed("Not sent: you did not confirm.")
            if (!ready(c)) return@withContext ComplaintResult.Failed("Cloud is off. Use Share instead.")
            runCatching {
                val (code, body) = call(c, "POST", "/v1/complaint", complaintJson(rec, district, text, true, replyTo))
                val o = runCatching { JSONObject(body) }.getOrNull()
                if (code == 200) ComplaintResult.Sent(o?.optString("verifyUrl").orEmpty())
                else ComplaintResult.Failed(o?.optString("error")?.ifBlank { null } ?: "HTTP $code")
            }.getOrElse { ComplaintResult.Failed("No connection. Use Share instead.") }
        }

    /** Stores the report PDF in the Object Lock bucket. Returns the public verify URL for the QR, or null. */
    suspend fun uploadEvidence(p: Prefs, recordHash: String, pdf: ByteArray): String? = withContext(Dispatchers.IO) {
        val c = config(p)
        if (!ready(c)) return@withContext null
        runCatching {
            val pdfSha = java.security.MessageDigest.getInstance("SHA-256").digest(pdf).joinToString("") { "%02x".format(it) }
            val (code, body) = call(c, "POST", "/v1/evidence", JSONObject().put("recordHash", recordHash).put("pdfSha256", pdfSha))
            if (code != 200) return@runCatching null
            val o = JSONObject(body)
            val put = (URL(o.getString("uploadUrl")).openConnection() as HttpURLConnection).apply {
                requestMethod = "PUT"; doOutput = true; connectTimeout = 8_000; readTimeout = 30_000
                val h = o.getJSONObject("headers")
                h.keys().forEach { k -> setRequestProperty(k, h.getString(k)) }
            }
            try {
                put.outputStream.use { it.write(pdf) }
                if (put.responseCode == 200) verifyUrl(c, recordHash) else null
            } finally { put.disconnect() }
        }.getOrNull()
    }
}
