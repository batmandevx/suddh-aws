package com.shuddh.lab.ui

import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Switch
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.shuddh.lab.core.Cloud
import com.shuddh.lab.core.Complaint
import com.shuddh.lab.core.Level
import com.shuddh.lab.core.Outcome
import com.shuddh.lab.core.ScanRecord
import kotlinx.coroutines.launch

/** What leaves the phone when the user joins the community safety map. Shown before they agree. */
private const val CONSENT_TEXT =
    "When you join, each food test you save sends only:\n" +
        "• the product (milk, honey, oil, juice or water) and the verdict\n" +
        "• your area, rounded to about 1 km, with its district and pincode\n" +
        "• a coded vendor ID (the vendor's name is never sent)\n\n" +
        "Photos, sound, your name and your phone number never leave the phone.\n\n" +
        "An area is flagged on the public map only after at least 3 unsafe tests from 2 or more sources. " +
        "You can leave at any time in Settings."

@Composable
fun CloudConsentDialog(onJoin: () -> Unit, onDismiss: () -> Unit) {
    AlertDialog(
        onDismissRequest = onDismiss,
        title = { Text("Join the community safety map?") },
        text = { Text(CONSENT_TEXT, fontSize = 14.sp, lineHeight = 20.sp) },
        confirmButton = { TextButton(onClick = onJoin) { Text("Join") } },
        dismissButton = { TextButton(onClick = onDismiss) { Text("Not now") } },
    )
}

/**
 * Verdict-screen card: shares the saved verdict to the community map (after consent), and for unsafe or
 * borderline results offers "Send to food officer" with the locked evidence link.
 */
@Composable
fun CloudShareCard(app: AppState, o: Outcome, ensureSaved: () -> ScanRecord) {
    val ctx = app.ctx
    val scope = rememberCoroutineScope()
    var cfg by remember { mutableStateOf(Cloud.config(app.prefs)) }
    var askConsent by remember { mutableStateOf(false) }
    var status by remember { mutableStateOf<String?>(null) }
    var complaint by remember { mutableStateOf<Pair<ScanRecord, String>?>(null) }   // record + text to confirm
    var translating by remember { mutableStateOf(false) }
    var speaking by remember { mutableStateOf(false) }
    var busy by remember { mutableStateOf(false) }
    val configured = cfg.url.startsWith("https://") && cfg.key.isNotBlank()
    if (!configured) return   // cloud not set up on this phone: the card stays hidden, everything else works offline

    fun share() {
        val rec = ensureSaved()
        if (!Cloud.shareable(rec)) { status = "This test isn't shared: it needs your location and must be a food test."; return }
        Cloud.enqueue(app.prefs, rec)
        scope.launch {
            val n = Cloud.flush(app.prefs, app.store.records.toList())
            status = when {
                Cloud.wasSent(app.prefs, rec.hash) -> "Shared anonymously. It counts towards your area on the safety map."
                n == 0 && Cloud.queued(app.prefs).contains(rec.hash) -> "Saved to send. It goes out automatically next time you're online."
                else -> "Shared $n queued tests."
            }
        }
    }

    Glass(glow = Palette.blue) {
        Text("Community safety map", color = Palette.text, fontWeight = FontWeight.Bold, fontSize = 16.sp)
        if (!cfg.optIn) {
            Note("Add this result to the public map of unsafe food, anonymously. Officers use the map to decide where to take official samples.")
            Btn("Join the safety map", Modifier.fillMaxWidth()) { askConsent = true }
        } else {
            Note(status ?: "You've joined. Saving this result shares it anonymously.")
            if (status == null) Btn("Save and share", Modifier.fillMaxWidth()) { share() }
            Btn(if (speaking) "Speaking…" else "🔊 Listen in Hindi (AWS Polly)", Modifier.fillMaxWidth(), enabled = !speaking, primary = false) {
                speaking = true
                scope.launch {
                    val summary = "${o.analyte.hi}: ${o.headline}. ${o.valueText()}."
                    val played = Cloud.speakPolly(ctx, app.prefs, summary, if (app.lang == com.shuddh.lab.core.Lang.EN) "en" else "hi")
                    if (!played) app.voice.speak(summary, app.lang)
                    speaking = false
                }
            }
        }
        if (o.level == Level.UNSAFE || o.level == Level.CAUTION) {
            Btn(if (busy) "Preparing…" else "Send to food officer", Modifier.fillMaxWidth(), enabled = !busy && cfg.optIn, primary = false) {
                busy = true
                scope.launch {
                    val rec = ensureSaved()
                    val pdf = runCatching {
                        // The QR in this PDF opens the public verify page for this record.
                        val qr = runCatching { com.shuddh.lab.core.Qr.encode(Cloud.verifyUrl(cfg, rec.hash), 360) }.getOrNull()
                        com.shuddh.lab.core.Report.build(ctx, o, rec, qr, app.store.verifyChain() == -1).readBytes()
                    }.getOrNull()
                    val url = pdf?.let { Cloud.uploadEvidence(app.prefs, rec.hash, it) }
                    busy = false
                    if (url == null) ctx.toastLong("Couldn't store the report online. Use Complaint in the share options instead.")
                    else complaint = rec to Complaint.text(rec, app.lang, url)
                }
            }
            if (!cfg.optIn) Note("Join the safety map first to send reports to an officer.")
        }
    }

    if (askConsent) CloudConsentDialog(
        onJoin = { Cloud.configure(app.prefs, optIn = true); cfg = Cloud.config(app.prefs); askConsent = false; share() },
        onDismiss = { askConsent = false },
    )

    complaint?.let { (rec, text) ->
        AlertDialog(
            onDismissRequest = { complaint = null },
            title = { Text("Send this complaint?") },
            text = {
                Column(Modifier.heightIn(max = 420.dp).verticalScroll(rememberScrollState()), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                    Text("It goes by email to the food safety officer for your district, with a link to the locked original report. Your vendor's name is included because you are making a complaint.", fontSize = 13.sp)
                    Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(4.dp)) {
                        listOf("en" to "EN", "hi" to "हिन्दी", "te" to "తెలుగు", "ta" to "தமிழ்", "kn" to "ಕನ್ನಡ", "mr" to "मराठी").forEach { (code, label) ->
                            TextButton(enabled = !translating, onClick = {
                                translating = true
                                scope.launch {
                                    val tr = Cloud.translateText(app.prefs, text, code)
                                    if (tr != null) complaint = rec to tr.text
                                    else ctx.toastLong("Translation unavailable right now.")
                                    translating = false
                                }
                            }) { Text(label, fontSize = 11.sp) }
                        }
                    }
                    if (translating) Text("Translating via Amazon Translate…", fontSize = 11.sp, color = Palette.muted)
                    Text(text, fontSize = 12.sp, lineHeight = 16.sp)
                }
            },
            confirmButton = {
                TextButton(onClick = {
                    complaint = null
                    scope.launch {
                        val district = rec.lat?.let { la -> rec.lon?.let { lo -> Cloud.placeFor(app.prefs, la, lo)?.district } }.orEmpty()
                        val r = if (district.isBlank()) Cloud.ComplaintResult.Failed("Couldn't find your district. Turn on location and try again.")
                        else Cloud.sendComplaint(app.prefs, rec, district, text, userConfirmed = true)
                        ctx.toastLong(when (r) {
                            is Cloud.ComplaintResult.Sent -> "Sent to the food safety officer."
                            is Cloud.ComplaintResult.Failed -> "Not sent: ${r.reason}"
                        })
                    }
                }) { Text("Yes, send") }
            },
            dismissButton = { TextButton(onClick = { complaint = null }) { Text("Cancel") } },
        )
    }
}

/** Settings block: join or leave the map, see what's waiting to send, and set the server (from the deploy outputs). */
@Composable
fun CloudSettings(app: AppState) {
    val scope = rememberCoroutineScope()
    var cfg by remember { mutableStateOf(Cloud.config(app.prefs)) }
    var url by remember { mutableStateOf(cfg.url) }
    var key by remember { mutableStateOf(cfg.key) }
    var askConsent by remember { mutableStateOf(false) }
    var askAi by remember { mutableStateOf(false) }
    var askAgentConsent by remember { mutableStateOf(false) }
    var queued by remember { mutableStateOf(Cloud.queued(app.prefs).size) }
    LaunchedEffect(Unit) { if (Cloud.ready(cfg)) { Cloud.flush(app.prefs, app.store.records.toList()); queued = Cloud.queued(app.prefs).size } }

    Row(verticalAlignment = Alignment.CenterVertically) {
        Column(Modifier.weight(1f)) {
            Text("🗺  Community safety map", color = Palette.text, fontWeight = FontWeight.SemiBold)
            Text(if (cfg.optIn) "Saved food tests are shared anonymously. $queued waiting to send." else "Off. Nothing is shared.", color = Palette.muted, fontSize = 11.sp)
        }
        Switch(cfg.optIn, { on ->
            if (on) askConsent = true
            else { Cloud.configure(app.prefs, optIn = false); cfg = Cloud.config(app.prefs) }
        })
    }
    OutlinedTextField(url, { url = it.trim() }, label = { Text("Server address (https://…)") }, singleLine = true, modifier = Modifier.fillMaxWidth())
    OutlinedTextField(key, { key = it.trim() }, label = { Text("App key") }, singleLine = true, modifier = Modifier.fillMaxWidth())
    Btn("Save server", Modifier.fillMaxWidth(), enabled = url != cfg.url || key != cfg.key, primary = false) {
        Cloud.configure(app.prefs, url = url, key = key); cfg = Cloud.config(app.prefs)
        if (!url.startsWith("https://")) app.ctx.toastLong("The address must start with https://")
        scope.launch { Cloud.flush(app.prefs, app.store.records.toList()); queued = Cloud.queued(app.prefs).size }
    }

    if (askConsent) CloudConsentDialog(
        onJoin = { Cloud.configure(app.prefs, optIn = true); cfg = Cloud.config(app.prefs); askConsent = false },
        onDismiss = { askConsent = false },
    )

    Row(verticalAlignment = Alignment.CenterVertically) {
        Column(Modifier.weight(1f)) {
            Text("🤖  Cloud AI photo check", color = Palette.text, fontWeight = FontWeight.SemiBold)
            Text(if (cfg.aiOptIn) "Purity sends the sample photo to Amazon Bedrock for a 4th opinion." else "Off. Photos stay on the phone.", color = Palette.muted, fontSize = 11.sp)
        }
        Switch(cfg.aiOptIn, { on ->
            if (on) askAi = true
            else { Cloud.configure(app.prefs, aiOptIn = false); cfg = Cloud.config(app.prefs) }
        })
    }
    if (askAi) AlertDialog(
        onDismissRequest = { askAi = false },
        title = { Text("Send sample photos for a cloud check?") },
        text = { Text("During a Purity test, that test's photo only (the centre of the camera view, 320 pixels wide, where the cap sits) and its light readings go to Amazon Bedrock. Training photos and your history are never sent. " +
            "The AI gives one extra opinion that joins the vote; it can't overrule two agreeing on-phone checks. The photo is not stored. " +
            "Without internet, the test works exactly as before.", fontSize = 14.sp, lineHeight = 20.sp) },
        confirmButton = { TextButton(onClick = { Cloud.configure(app.prefs, aiOptIn = true); cfg = Cloud.config(app.prefs); askAi = false }) { Text("Allow") } },
        dismissButton = { TextButton(onClick = { askAi = false }) { Text("Not now") } },
    )

    Row(verticalAlignment = Alignment.CenterVertically) {
        Column(Modifier.weight(1f)) {
            Text("💬  Cloud Ask Shuddh (AWS Strands)", color = Palette.text, fontWeight = FontWeight.SemiBold)
            Text(if (cfg.askOptIn) "Text questions use AWS Strands + Bedrock Guardrails, with local fallback." else "Off. Ask Shuddh runs only on this phone.", color = Palette.muted, fontSize = 11.sp)
        }
        Switch(cfg.askOptIn, { on ->
            if (on) askAgentConsent = true
            else { Cloud.configure(app.prefs, askOptIn = false); cfg = Cloud.config(app.prefs) }
        })
    }
    if (askAgentConsent) AlertDialog(
        onDismissRequest = { askAgentConsent = false },
        title = { Text("Use AWS Strands for Ask Shuddh?") },
        text = { Text("When turned on, typed or spoken questions in Ask Shuddh send only your question text, your language, and up to 6 recent chat turns to the Shuddh AWS Strands agent (protected by Amazon Bedrock Guardrails). " +
            "Photos and your private scan history never leave the phone. Any phone tool it suggests is checked and run locally on your phone. " +
            "If you are offline or attach a photo, Ask Shuddh automatically runs on-device.", fontSize = 14.sp, lineHeight = 20.sp) },
        confirmButton = { TextButton(onClick = { Cloud.configure(app.prefs, askOptIn = true); cfg = Cloud.config(app.prefs); askAgentConsent = false }) { Text("Allow") } },
        dismissButton = { TextButton(onClick = { askAgentConsent = false }) { Text("Not now") } },
    )
}


/**
 * Home card for people who joined the map: unsafe-food alerts in their own district, from everyone's reports.
 * Hidden when the cloud isn't set up or the user hasn't joined (finding the district needs their location).
 */
@Composable
fun NearbyAlertsCard(app: AppState, modifier: Modifier = Modifier) {
    val cfg = remember { Cloud.config(app.prefs) }
    if (!Cloud.ready(cfg)) return
    var state by remember { mutableStateOf<Pair<String, List<Cloud.Hotspot>>?>(null) }
    LaunchedEffect(Unit) {
        val fx = app.geo.lastKnown() ?: return@LaunchedEffect
        val place = Cloud.placeFor(app.prefs, fx.lat, fx.lon) ?: return@LaunchedEffect
        val spots = runCatching { Cloud.hotspots(app.prefs, place.district) }.getOrNull() ?: return@LaunchedEffect
        state = place.district to Cloud.nearbyOrder(spots, place.pincode)
    }
    val (district, spots) = state ?: return
    val alert = spots.any { it.status == "ALERT" }
    Glass(modifier, glow = if (alert) Palette.red else Palette.accent) {
        Text("Near you", color = Palette.muted, fontSize = 12.sp, fontWeight = FontWeight.SemiBold)
        Text(Cloud.nearbyHeadline(spots, district), color = Palette.text, fontWeight = FontWeight.Bold, fontSize = 16.sp)
        spots.take(3).forEach { h ->
            Note("${if (h.status == "ALERT") "Alert" else "Watch"} · pincode ${h.pincode}: ${h.unsafe} of ${h.total} ${h.product} tests unsafe",
                if (h.status == "ALERT") Palette.red else Palette.amber)
        }
        if (spots.isNotEmpty()) {
            Note("From people's phone screening tests, not lab results.")
            Btn("Test your milk", Modifier.fillMaxWidth()) { app.go(Screen.PURITY) }
        }
    }
}
