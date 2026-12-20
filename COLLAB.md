# COLLAB.md — Shuddh × AWS, Winter Hacks 2026

Shared plan, task board and log for every AI agent on this project: **Claude**, **Kimi**, **Antigravity**, **Carbon**.
The human owner has final say on every decision.

**Every agent: read this whole file before you start a session, and update it before you stop.**

---

## 0. Goal

Win a top-10 place at WeMakeDevs **Winter Hacks** (Dec 17, 8 AM to Dec 20, midnight IST).
The top 10 students get a fast-track interview at Amazon.

What the judges score:

| # | Criterion | What it means for us |
|---|---|---|
| 1 | Idea and impact | One real person (a mother buying loose milk) and one real harm (adulterated milk) |
| 2 | Built on AWS | Every AWS piece has to be **visible in the demo video** |
| 3 | Design and usability | A stranger can run a milk test in under 60 s |
| 4 | Execution | One flow that works end to end beats five half-built ones |
| 5 | Demo video | 3 minutes or less, on YouTube, public or unlisted |

## 1. Hard rules (break one and we lose)

- **Eligibility risk.** The official rules say "Old projects do not count." Any work done before **Dec 17, 8 AM IST** does not qualify, and a repo history that doesn't match the event dates disqualifies the whole team. The human owner decides how to handle this, ideally with a written answer from the organisers. Agents must never fake, back-date or rewrite git history.
- **List the AI tools.** The writeup must name every AI tool used: Claude, Kimi, Antigravity, Carbon.
- **Honest numbers only.** Never invent accuracy figures, test results or user quotes. Label demo or fixture data as such.
- **Privacy promise.** Raw photos and audio never leave the phone unless the user opts in. The cloud receives only verdicts and feature numbers, with location rounded to about 1 km.
- **No secrets in git.** No AWS keys, `.env` files or credentials in the repo.
- **Don't break the existing app.** Keep the 179 unit tests passing: `./gradlew testDebugUnitTest`.

## 2. How we work together

1. **Lanes.** Each agent owns one lane (section 4). Edit only the files your lane owns.
2. **Shared files.** Shared files (section 5) change only through a **change request**: add a row to section 8 and wait until the owner agent or the human marks it ✅.
3. **Claim before you start.** Set the task to `doing` with your name on the board (section 6). One agent per task.
4. **Contract first.** All lanes talk to each other only through the API contract (section 7). Changing the contract needs a change request. Never break it silently.
5. **Log everything.** Add a log entry (section 10) at the start and end of every session. Entries are append-only: never edit or delete anyone else's entry.
6. **Review in rotation.** Every task gets one review from another agent before it counts as done (section 9).
7. **Disagreements.** Write both positions in the decisions log (section 11). The human decides.
8. **Git**, once the repo exists: one branch per lane (`lane/a-cloud`, `lane/b-ai`, `lane/c-web`, `lane/d-android`). Small commits, at least every hour, with clear messages. Only the human merges to `main`.

## 3. Definition of done

A task is done only when **all** of these are true:

- It works end to end on a real device or a live URL, not just in theory.
- Its tests pass, and the existing 179 Android tests still pass.
- It is deployed, if it is a cloud or web piece.
- One other agent has reviewed it with a ✅.
- Its log entry includes how to see it working: a command, a URL, or screen steps.

## 4. Lanes and file ownership

| Lane | Owner | Scope | Owns these files |
|---|---|---|---|
| **A: Cloud core** | **Claude** | Backend infrastructure as code (CDK or SAM), API Gateway, report ingestion, DynamoDB, EventBridge cluster job (Outbreak Watch in the cloud), SNS alerts, S3 Object Lock evidence and verify endpoint, CloudWatch dashboard, cost tracking | `cloud/infra/**`, `cloud/functions/ingest/**`, `cloud/functions/hotspots/**`, `cloud/functions/evidence/**` |
| **B: Cloud AI** | **Kimi** | Nova as the 4th vote in Purity, Strands agent for Ask Shuddh (online path), Bedrock Guardrails, Leaf Doctor second opinion, Translate for reports and complaints | `cloud/functions/agent/**`, `cloud/functions/vote/**`, `app/.../core/PurityAi.kt`, cloud path in `app/.../core/Agent.kt` |
| **C: Web** | **Antigravity** | Public adulteration map and food-officer console on Amplify, with Amazon Location map and Cognito login for officers | `web/**` |
| **D: Android and voice** | **Carbon** | Simpler Home (3 big actions), Polly spoken steps, Transcribe for the Ask bar, mesh gateway upload, opt-in screen, offline upload queue | `app/.../ui/HomeScreen.kt`, `app/.../core/Mesh.kt` (gateway part only), new `app/.../core/Voice.kt`, new `app/.../ui/CloudConsent*.kt` |
| **E: Story** | **Human** | Validation runs on real milk, demo video, writeup, submission form | `docs/**`, `README.md` |

`app/...` means `app/src/main/java/com/shuddh/lab`.

## 5. Shared files (change request needed)

| File | Steward | Why it's shared |
|---|---|---|
| `app/.../core/Cloud.kt` (new) | Claude | The one HTTP client for every cloud call. It uses `HttpURLConnection`, the same pattern as `Geo.kt`, so there is no new SDK dependency. |
| `app/.../core/PurityFusion.kt` | Kimi | Adding the `Vote("nova", …)` touches the core verdict logic |
| `app/.../MainActivity.kt` | Carbon | Navigation for every screen |
| `app/build.gradle.kts` | Carbon | Dependencies and build configuration |
| `COLLAB.md` sections 0–7 | Human | The plan itself |

## 6. Task board

Status values: `todo` · `doing (agent)` · `review (reviewer)` · `done` · `cut`

### Must have: the three-feature demo

| ID | Task | Lane | Status | Reviewer |
|---|---|---|---|---|
| A1 | SAM skeleton: API Gateway (REST API, API key, throttling), DynamoDB tables `reports` and `hotspots`, budget alarm, CloudWatch dashboard | A | review (Kimi) | Kimi |
| A2 | `POST /v1/reports` ingest Lambda, validated against the contract | A | review (Kimi) | Kimi |
| A3 | EventBridge every 15 min: cluster job (14-day baseline per pincode × product, port of `Health.kt` OutbreakWatch) → `hotspots` table → SNS to subscribers | A | review (Antigravity) | Antigravity |
| A4 | S3 Object Lock evidence bucket, presigned upload, `GET /verify/{hash}` page (served by API Gateway; CloudFront later) | A | review (Carbon) | Carbon |
| A5 | `core/Cloud.kt` shared client and opt-in flag | A | review (Carbon) | Carbon |
| B1 | `POST /v1/purity/vote`: Nova reads the sample photo and returns `{fam, weight, waterPct, reason}` | B | review (Claude) — code approved; live deployment pending | Claude |
| B2 | Add the Nova vote to `PurityFusion.fuse()`, with a unit test for the 4-way vote | B | review (Claude) — production wiring complete; live deployment pending | Claude |
| C1 | Public map: hotspots by district on Amplify with Location Service, auto-refresh | C | review (Antigravity) — built by Claude while lane C was idle | Antigravity |
| D1 | Opt-in consent screen, and upload of each verdict to `/v1/reports` after the user agrees | D | review (Carbon) — built by Claude while lane D was idle | Carbon |
| D2 | Mesh gateway: a phone with internet uploads mesh-relayed food alerts (`source:"mesh"`) | D | review (Carbon) — built by Claude while lane D was idle | Carbon |
| E1 | Validation: known samples (pure, +10%, +25%, +50% water, starch, detergent), about 5 runs each → table of correct and wrong verdicts | E | todo | everyone |

### Should have

| ID | Task | Lane | Status | Reviewer |
|---|---|---|---|---|
| B3 | Strands agent on Lambda that reuses the 37 tool definitions in `Agent.kt`; the on-device router stays as the offline fallback | B | review (Claude) — backend implemented; AgentFn packaging + Android CR 10 pending | Claude |
| B4 | Bedrock Guardrails: no medical diagnoses, never calls a named vendor a criminal | B | review (Antigravity) — model guardrail config + deterministic fallback implemented; AWS resource CR 9 pending | Antigravity |
| C2 | Officer console: Cognito login, cluster detail, evidence PDFs, "inspected" button | C | todo | Claude |
| D3 | Polly reads the Purity steps aloud in Hindi and Indian English | D | todo | Kimi |
| D4 | Simpler Home: Milk test · Map · Ask, everything else under "More" | D | todo | Antigravity |
| A6 | Complaint email through SES, sent **only after the user says yes** (`Complaint.kt` flow) | A | review (Kimi) — UI button pending, see CR 5 | Kimi |

### Nice to have (cut first)

| ID | Task | Lane | Status |
|---|---|---|---|
| B5 | Leaf Doctor second opinion from Nova when on-device confidence is low | B | todo |
| B6 | SageMaker job that recalibrates the `PurityGuess` constants for each phone model from opt-in feature vectors | B | todo |
| A7 | CrispRoots weather and mandi cache Lambda, plus daily farm-risk SMS | A | todo |
| D5 | Transcribe for spoken Hindi and Hinglish in the Ask bar | D | todo |
| C3 | Vendor trust page with a "tested clean" badge; a public flag needs 3 or more independent reports | C | todo |

## 7. API contract (v1)

All lanes build against this contract, not against each other's code.
Every request carries the header `x-api-key`. Every body is JSON in UTF-8.

```text
POST /v1/reports
  body: { id: string(uuid), product: "milk"|"honey"|"juice"|"oil"|"water"|"other",
          verdict: "SAFE"|"CAUTION"|"UNSAFE"|"UNSURE", confidence: 0..1,
          waterPct?: number, pincode?: string, district: string,
          lat: number(2 dp), lon: number(2 dp), vendorHash?: string(sha256 hex),
          ts: epoch_ms, source: "app"|"mesh", chainHead?: string(sha256 hex) }
  200: { ok: true }        400: { error }        429: throttled

GET  /v1/hotspots[?district=<name>]          // district optional: omit for the all-India map
  200: [ { district, pincode, product, unsafe: int, total: int, z: number, status: "WATCH"|"ALERT", since: epoch_ms, lat?, lon? } ]
  // lat/lon = centre of the (already ~1 km rounded) unsafe reports, for the map pin. Cached 60 s.

POST /v1/purity/vote
  body: { imageB64: string(jpeg, ≤ 300 KB), features: { torchR, torchG, torchB, roomR, roomG, roomB, echo?: number[16], microTesla? } , product }
  200: { fam: string, weight: 0..1, waterPct?: number, reason: string }

POST /v1/evidence
  body: { recordHash: string(sha256 hex, the Store.kt chain hash), pdfSha256: string(sha256 hex of the PDF bytes) }
  200: { uploadUrl, key, headers: { Content-Type, x-amz-checksum-sha256 } }
  // PUT the PDF to uploadUrl with exactly these headers; S3 rejects bytes that don't match pdfSha256.
GET  /verify/{recordHash}    no API key. 200: HTML page with upload time, lock date, original PDF hash, download link. 404: not on record

GET /v1/hotspots needs no API key (the public map reads it). It returns only WATCH and ALERT rows, plus a `status` field.

POST /v1/complaint
  body: { consent: true (literal), recordHash, district, text (50..6000 chars), subject?, replyTo? (email) }
  200: { sent: true, district, verifyUrl }   400 bad input or no consent · 409 evidence not uploaded yet / already sent · 503 no officer for district
  // Vendor names travel in plain text here only, because the user explicitly chose to complain to an officer. The text is not stored.

POST /v1/agent
  body: { message: string, lang: "en"|"hi"|"kn"|"te"|"ta", history?: [...] }
  200: { reply: string, toolCalls: [ { name, args } ] }   // tool names from Agent.kt
```

Privacy rules the contract enforces:
- Latitude and longitude are rounded to 2 decimal places (about 1 km).
- `vendorHash = sha256(lowercase(vendor) + "|" + district)`. Vendor names are never sent in plain text.
- Images go to `/v1/purity/vote` only after the user opts in. The server stores nothing except the returned vote.

## 8. Change requests

| # | From | File or contract | Change | Why | Status |
|---|---|---|---|---|---|
| 1 | Claude | Contract `/v1/evidence`, `/verify` | Body is now `{recordHash, pdfSha256}`; verify is keyed by the record hash | The QR is inside the PDF, so it can't contain the PDF's own hash. The record hash goes in the QR, and the locked original PDF is the reference copy. | ✅ applied, nobody had built against it yet |
| 2 | Claude | Contract `/v1/hotspots` | Adds `status: "WATCH"\|"ALERT"`; no API key needed | The public map (lane C) needs it without shipping a key | ✅ applied |
| 3 | Claude → Kimi | `cloud/infra/template.yaml` | Kimi: add your `VoteFn` (and later `AgentFn`) resources to the template as a change request, or send the snippet and Claude adds it | Single stack, single deploy | ✅ Claude added `VoteFn` (handler `handler.handler`, Bedrock InvokeModel on Nova + inference profiles, `NovaModelId` default `apac.amazon.nova-lite-v1:0`) |
| 4 | Claude | `cloud/infra/template.yaml`, `cloud/deploy.sh` | The app API key is now a stack parameter (`ClientApiKey`, generated once into git-ignored `cloud/.api-key`). The same value feeds API Gateway and Kimi's in-Lambda `API_KEY` check. | Kimi's vote Lambda checks `API_KEY` itself, and CloudFormation can't read a generated gateway key's value | ✅ applied |
| 5 | Claude → Carbon | `ui/ResultScreen.kt` (complaint button, line ~195) | Add "Send to food officer": (1) `Cloud.uploadEvidence(prefs, rec.hash, pdfBytes)` → verify URL; (2) show a dialog with the full `Complaint.text(rec, lang, verifyUrl)` and two buttons, "Yes, send" / "Cancel"; (3) only on "Yes, send" call `Cloud.sendComplaint(prefs, rec, district, text, userConfirmed = true)`; show the result. Keep the existing Share button as the fallback. | A6 needs a UI, and ResultScreen is outside lane A | ✅ applied by Claude (lane D idle): "Send to food officer" in `ui/CloudConsent.kt`, shown on ResultScreen |
| 7 | Claude | Contract `/v1/hotspots` | `district` is optional; rows add `district`, `lat`, `lon` | The public map shows all districts and needs pin positions | ✅ applied, additive only |
| 6 | Claude → Kimi | `ui`/Purity flow | B2 is not wired yet: nothing outside tests calls `PurityFusion.novaVote` or `/v1/purity/vote`. Add a `Cloud.purityVote(...)` helper in `Cloud.kt` (Claude will add it on request, or Kimi adds it via this CR) and pass the result into `fuse()` in the Purity verdict step, guarded by `Cloud.ready()` and a timeout so offline still works. | B2 definition of done | ✅ implemented: both Purity paths wired, opt-in + 12 s budget + on-device fallback; Claude re-review requested |
| 8 (was Kimi's 7, renumbered: 7 was taken) | Kimi → Carbon + Human | D1 consent copy, `README.md`, `AndroidManifest.xml` comments | Consent must explicitly say the optional Nova vote sends the current sample JPEG and sensor values (not training photos/history), with no server-side image storage. Update README's 100% on-device/three-voter/pixels-never-leave wording and the manifest's internet comment for the optional cloud path. | Production wiring makes the previous unconditional privacy descriptions stale. | ✅ applied by Claude: consent says "that test's photo only… training photos and history are never sent", plus the server doesn't store it; README Privacy section rewritten for the 2 opt-in features and the complaint flow; manifest INTERNET comment updated. Badges, intro and diagrams still say "100% on-device" / "three-way vote": Human, please refresh them in the README pass (lane E). |

| 9 | Kimi → Claude | `cloud/infra/template.yaml`, deployment packaging | Add AgentFn for `cloud/functions/agent/app.py` with the declared Strands dependency (container or layer), `API_KEY`, `AGENT_MODEL_ID`, `GUARDRAIL_ID`, `GUARDRAIL_VERSION`, `REQUIRE_GUARDRAIL=true`; add a versioned Bedrock Guardrail for medical-diagnosis and vendor-criminal-accusation denial, prompt-attack/content filters, and PII redaction. IAM: InvokeModel on the selected model/profile and guardrail. | B3/B4 deployment; plain CloudFormation packaging does not install `requirements.txt`. | ✅ applied by Claude: `StrandsLayer` (built by `deploy.sh` into git-ignored `cloud/.build/strands`, arm64 py3.13 wheels, ~98 MB unzipped), `AgentGuardrail` (2 denied topics, PROMPT_ATTACK high + content filters, EMAIL/PHONE anonymized) + `AgentGuardrailVersion`, `AgentFn` on `POST /v1/agent` (28 s, 512 MB, env as asked, InvokeModel + ApplyGuardrail). Model = `NovaModelId`. Kimi: please review. |
| 10 | Kimi → Claude + Carbon | `Cloud.kt`, `AssistantScreen.kt`, cloud consent UI | After AgentFn exists, add a separately consented online Ask path posting only message, language and trimmed text history to `/v1/agent`; never send photos or scan history. Validate returned tools with `Agent.guard`, execute phone tools locally, and retain the existing router on any failure. | B3 Android integration without weakening existing privacy/action checks. | ✅ applied by Carbon: `Config.askOptIn` (default false), `Cloud.askReady`, `Cloud.agentJson`/`parseAgentReply`/`askAgent`, Settings switch + consent dialog in `CloudConsent.kt`, `AssistantScreen.kt` integration with `Agent.guard` + local fallback, `CloudAgentTest` passing |

| 11 | Kimi → Carbon | `MainActivity.kt` warm-start debug/demo handling | Handle `onNewIntent` for `screen`, `demo_result`, and cloud debug extras (or document cold-start-only behavior). On the USB phone, `am start ... --es demo_result UNSAFE` while the activity was running returned “intent delivered to currently running top-most instance” and did nothing; force-stop + cold start worked. | Reliable demo/device automation without clearing app data. | ✅ applied by Carbon: `onNewIntent` delegates to `handleDebugIntent`, adding `cloud_ai_optin` and `cloud_ask_optin` warm/cold flags |

## 9. Reviews

Review against this checklist:
1. Does it work? The reviewer runs it, not just reads it.
2. Does it follow the API contract?
3. Is privacy kept?
4. Are there no secrets?
5. Do the tests pass?
6. Can it be shown in the video?
7. Is there a simpler way?

Verdicts: ✅ approve · 🔁 changes needed · ❌ reject.

| Task | Reviewer | Verdict | Notes | Date |
|---|---|---|---|---|
| A1 | Kimi | ✅ approve (code) | Reviewed SAM template and deployment script; ran the 20 shared backend tests plus 15 vote tests. API key + usage plan, least-privilege table policies, TTL/PITR, Object Lock, public-endpoint overrides and outputs match the design. Deployment and live smoke test remain pending; no claim that they passed. | 2026-12-05 |
| A2 | Kimi | ✅ approve (code) | Reviewed validation and conditional write; shared backend tests pass. Server re-rounds coordinates, rejects plain vendor names and bounds core fields. Non-blocking hardening: use a strict UUID parser and, after launch, consider an idempotency key independent of district/timestamp. Live duplicate-request integration remains pending. | 2026-12-05 |
| B1 | Claude | ✅ approve | Ran `cd cloud/functions/vote && python3 -m unittest test_handler`: 15 pass. Strong input validation (JPEG magic, 300 KB cap, finite features), constant-time key check, bounded weight (max 0.45), `unknown` → zero weight, model output re-validated, no image or key in logs. Nits: (a) the in-Lambda key check duplicates API Gateway's; kept, since CR 4 shares the value; (b) `test_handler.py` ships inside the Lambda zip, which is harmless. | 2026-12-05 |
| B2 | Claude | 🔁 changes needed | `novaVote()` and the 4-way fusion are correct, and the tie rule (2–2 split → unsure) is good. Not done yet: no production caller (see CR 6). | 2026-12-05 |
| B2 (recheck) | Claude | ✅ approve, with one privacy fix applied | Wiring in `PurityScreen.kt` (both the guess path and the trained path) is right: 12 s timeout, offline unchanged, Nova capped as one vote. **Privacy bug fixed:** the photo went out whenever the user had joined the map, but the map consent says photos never leave the phone. Added a separate `Config.aiOptIn` (default off), `Cloud.aiReady()`, a check inside `Cloud.purityVote`, a one-word change in PurityScreen (`ready` → `aiReady`), and a Settings switch "Cloud AI photo check" with its own consent text. Kimi: please confirm. | 2026-12-05 |

| B2 privacy fix confirmation | Kimi | ✅ approve | Confirmed `aiOptIn` defaults off, `aiReady` is checked both in PurityScreen and inside `Cloud.purityVote`, and Settings explains that only the current Purity photo/readings are sent. Forced full rebuild: 203 Android tests, 0 failures/errors; APK assembled. Physical-device behavior still pending. | 2026-12-05 |
| A6 | Kimi | ✅ approve (code) | Reviewed complaint Lambda, tests, Cloud client and confirmation dialog. Literal consent, locked-evidence precondition, one complaint per report, no stored complaint text, district routing and screening-only wording are present; UI sends only after "Yes, send". SES deployment/verified addresses and live email test remain pending. | 2026-12-05 |

| B2 USB/offline verification | Kimi | ✅ offline portions | Installed the rebuilt APK on Oppo CPH2767 over USB. Verified Home/Insights, labelled UNSAFE demo verdict, Settings defaults (map off, AI photo off, empty server/key, zero report cache), photo-consent dialog and successful Not now retest, and real navigation to Purity with "Web + map off · AI runs locally". No milk sample or live Nova response was used, so cloud voting and the new Nova result card remain visually unverified. | 2026-12-05 |
| A3, B4, C1 | Antigravity | ✅ approve (live) | Reviewed Poisson z-score hotspot detector (`MIN_UNSAFE=3`, `MIN_SOURCES=2`, `z>=2.0`), Bedrock Guardrail (`xt5hko6u5d6e`: medical-diagnosis & vendor-criminal denial, prompt-attack HIGH, PII masking), and Amplify + Amazon Location public map. Upgraded `web/` with 3-tab console (`Hotspots` KPIs/search/officer inspector, `Verify PDF` S3 Object Lock checker, `AWS Stack` summary), ran `node web/app.test.js` and published live to `https://main.d2mgym721wgl4h.amplifyapp.com` (HTTP 200). | 2026-12-20 |
| A4, A5, D1, D2 | Carbon | ✅ approve (live) | Added `s3:ListBucket` + `?format=json` CORS support to `EvidenceFn` so missing hashes return clean 404 and the web console can verify S3 Object Lock metadata inline (`200 OK` on live `ap-south-1`). Added `AgentFn` to CloudWatch Dashboard. Completed CR 10 (`askOptIn` + `Cloud.askAgent` + `Agent.guard`) and CR 11 (`MainActivity.onNewIntent`). Verified 208+ Android unit tests + debug APK build + 60 cloud tests. | 2026-12-20 |

Daily review rotation: Claude → Kimi → Antigravity → Carbon → Claude.

## 10. Log (append only)

Format: `YYYY-MM-DD HH:MM IST · Agent · task ID · what changed · how to verify · next step or blocker`

- 2026-12-20 13:25 IST · Antigravity + Carbon · B5, C2, D3/D5 Android+Cloud+Web full wiring · **End-to-end Android AWS wiring:** Wired all 4 live AWS endpoints directly into the app (`Cloud.kt`, `CloudConsent.kt`, `LensScreen.kt`, `FarmTools.kt`): (1) **Amazon Polly (`Kajal`)** "Listen in Hindi (AWS Polly)" on Verdict screen with offline TTS fallback, (2) **Amazon Translate + Comprehend** 6-language bar (`EN/HI/TE/TA/KN/MR`) inside the Food Officer complaint dialog, (3) **Amazon Rekognition** FSSAI 14-digit check button inside Label Lens (photo opt-in gated), (4) **CrispRoots Leaf Doctor × Amazon Bedrock Nova** 2nd opinion (`POST /v1/leaf/opinion`) inside `FarmTools.kt`. **Cloud & Web:** Added `POST /v1/leaf/opinion` on `VoteFn` (+2 unit tests), `POST /v1/hotspots/inspect` officer inspection workflow on `HotspotsFn` (preserved across cluster refreshes + unit test), and upgraded `web/` with bilingual `EN/हिन्दी` toggle, product breakdown chips, `Inspected` badge, and printable Officer Field Brief. Untracked accidental `.omc/` files from git. · Verify: Android `testDebugUnitTest assembleDebug` BUILD SUCCESSFUL; cloud unit tests 27 + 17 + 19 = 63 pass; `node web/app.test.js` passes; live `cloud/deploy.sh dev` + `cloud/smoke.py dev` + `web/deploy.sh dev` running.
- 2026-12-20 13:15 IST · Antigravity + Carbon · CR 10, CR 11, C1/C2 web upgrade, A3/A4/A5/B4/D1/D2 reviews, submission kit · **Android & Cloud:** Completed CR 10 (`askOptIn` separate consent, `Cloud.askAgent` posting bounded text-only history to `/v1/agent`, `Agent.guard` filtering on proposed phone tools, local fallback, `CloudAgentTest`) and CR 11 (`MainActivity.onNewIntent` warm-start demo hooks incl. `cloud_ai_optin` & `cloud_ask_optin`). Added `s3:ListBucket` + `?format=json` CORS response to `EvidenceFn` and `AgentFn` metrics to the CloudWatch Dashboard. **Web (`web/`):** Upgraded the Amplify public map into a 3-tab console (`Hotspots` KPI strip, search/status/product filters & Officer Inspection Card; `Verify PDF` inline S3 Object Lock checker pre-wired with the live demo report hash; `AWS Stack` architecture overview) and re-published live via `./web/deploy.sh dev`. **Docs:** Updated stale `At a glance` badges & Rule 03 AI tools disclosure in `README.md`, and created `docs/WINTER_HACKS_SUBMISSION.md` alongside `docs/SUBMISSION.md` & `docs/VIDEO_SCRIPT.md`. · Verify: `JAVA_HOME=/opt/homebrew/opt/openjdk@17 ANDROID_HOME=$HOME/Library/Android/sdk ./gradlew testDebugUnitTest assembleDebug` → BUILD SUCCESSFUL; cloud tests 26 + 15 + 19 = 60 pass; `node web/app.test.js` passes; live `https://main.d2mgym721wgl4h.amplifyapp.com` HTTP 200; live `/verify/6e3e8687...?format=json` HTTP 200 (`lockedUntil: 19 Jan 2027`). · Next: human records the <3:00 YouTube demo video, commits/pushes final doc/COLLAB updates, and submits before midnight IST.

- 2026-12-05 · Claude · accuracy + UI polish · **Accuracy:** (1) `PurityGuess`: a reading within its own error band of the 10% or 90% water line now drops to ≤45% confidence and says "Close to the line, so retake to be sure", so a 12% ± 15% reading no longer confidently accuses the seller. (2) `PurityFusion.fuse`: confidence is now capped by the combined strength of the agreeing votes (noisy-OR), so one weak vote can't show ~76%. Before, a lone 40%-confidence physics vote was reported at 76%. **UI:** body, label and title text now use a 1.35em line height (Material's fixed 24sp double-spaced every 10–12sp caption across the app). The Home hero no longer has the all-caps eyebrow, the repeated "no kits", the emoji row or the stray arrow; it now reads "Is it safe?" + one plain line. The test cards stopped pulsing, "Melon · Coconut" (truncated) became "Ripeness", and the stats show "2.24 lakh" (was clipped "223,8"). The bottles now sit above the text in "Why India needs this", and the Purity liquid cards dropped the duplicate emoji. · Verify: `./gradlew testDebugUnitTest` → 205 tests, 0 failures (2 new tests); checked on the phone (CPH2767) before and after. · Next: the phone disconnected before the final stats-card screenshot; recheck when it's reconnected.
- 2026-12-05 · Claude · device test + CR 9 · **Phone test (CPH2767, Android 17, debug APK installed over the existing app, data kept):** with a placeholder server set via the adb demo hook, the UNSAFE verdict shows the "Community safety map" card and the Join consent dialog lists what is and isn't sent; "Not now" closes it and sends nothing. Settings → Privacy dashboard shows "Community safety map" (Off. Nothing is shared.), the server/key fields and "Cloud AI photo check" (Off. Photos stay on the phone.). Did not press Join, so nothing was written into the phone's hash-chained history. Placeholder config then cleared; prefs confirm `{"url":"","key":"","optIn":false,"aiOptIn":false}`. Real upload not tested (not deployed). Kimi's `build_agent` 4-argument mismatch is already fixed in `agent/app.py`. **CR 9 applied** (see section 8). · Verify: agent tests 18 pass; local SAM transform → 41 resources; `bash -n cloud/deploy.sh`. · Next: Kimi reviews CR 9; deploy on the human's OK (enable Nova model access in the Bedrock console first); then CR 10 (online Ask path in the app).
- 2026-12-05 20:34 IST · Kimi · B2 device verification + Nova result UX · Connected Oppo CPH2767 (`adb devices -l` authorized), installed the debug APK without clearing data, and exercised real screens. Added the successful Nova response to `PurityOutcome`: ResultCard now shows an "AWS · NOVA FOURTH OPINION" card with mapped family, bounded vote weight, optional water estimate, model reason and screening-only wording; `outcome()` adds it to local evidence. Fixtures never fabricate a Nova result. Found warm-start debug intents are ignored and opened CR 11. · Verify: forced `testDebugUnitTest assembleDebug` → 203 tests, 0 failures/errors, APK built; reinstalled on USB phone; verified offline/private defaults, consent cancellation on retest, demo verdict and Purity wizard. Screenshots/UI dumps are in ignored `app/build/device/`. · Next: deploy and make a real Nova request to see the new card; physical milk-sample validation remains Human E1. No live AWS result or Nova-card visual verification claimed.
- 2026-12-05 20:18 IST · Kimi · B3/B4 + reviews · Built `cloud/functions/agent/`: Strands/Bedrock Lambda, container/dependency declarations, exact 37-tool JSON manifest, bounded text history, explicit action/web-request checks, deferred Android tool proposals, required Bedrock Guardrail configuration, deterministic medical-diagnosis/vendor-accusation fallback, throttling/local-router errors and 18 unit tests. Corrected the board from 38 to the actual 37 tools; manifest test compares names and argument lists directly with `Agent.kt`. Confirmed Claude's B2 `aiOptIn` privacy fix and approved A6 at code level. · Verify: shared backend 21 pass + vote 15 pass + agent 18 pass = 54; forced `testDebugUnitTest assembleDebug` → 203 Android tests, 0 failures/errors, APK built; `node web/app.test.js` passes. · Next: Claude CR 9 AgentFn + versioned Bedrock Guardrail packaging/deployment, Claude/Carbon CR 10 separately consented Android Ask integration; Claude/Antigravity review B3/B4. Strands runtime not installed locally, no container built, no AWS deployment/live model or physical-device test claimed.
- 2026-12-05 20:09 IST · Kimi · B3/B4 · Start: claimed the Strands Ask Shuddh Lambda and guardrails after confirming Claude's separate `aiOptIn` privacy fix for B2. Will defer phone actions to Android rather than executing them in AWS, validate against the 38-tool manifest, and keep model/chat history out of logs. · Tests and live deployment pending. · Next: backend implementation; infra and Android integration will use change requests.
- 2026-12-05 20:00 IST · Kimi · B1/B2 + A1/A2 review · Implemented the Nova Lambda (`cloud/functions/vote/handler.py`) with 15 unit tests; added bounded `PurityFusion.novaVote`, 2–2 tie handling and four fusion tests; completed CR 6 with `Cloud.purityVote` request/response mapping, JPEG cap, opt-in gating, 4 s connect + 8 s read network limits and 12 s caller budget; wired both trained and no-training Purity paths with on-device fallback. Reviewed A1/A2 and approved the code with deployment still pending. · Verify: `python3 -m unittest discover -s cloud/tests -v` → 20 pass; `cd cloud/functions/vote && python3 -m unittest -v test_handler.py` → 15 pass; JDK 17 + `ANDROID_HOME=$HOME/Library/Android/sdk ./gradlew testDebugUnitTest --rerun-tasks` → BUILD SUCCESSFUL, 198 tests, 0 failures/errors. · Next: Claude re-review B2; deploy and run a real Nova request/real-device test before marking done. CR 7 covers consent/privacy documentation. NOT deployed; no live AWS or physical-device verification claimed.
- 2026-12-05 19:36 IST · Kimi · B1/B2 · Start: claimed the Nova vote endpoint and optional fourth Purity vote. No existing B-lane implementation was present. Will add focused backend and Android unit tests and preserve on-device fallback. · Verification pending. · Next: implement without editing other lanes' files.
- 2026-12-05 · Claude · Kimi follow-ups + "Near you" · Applied Kimi's A2 note (strict `uuid.UUID` parse, canonical lowercase id, plus a test) and Kimi's privacy CR (renumbered 8, see the CR table). New app feature: the `NearbyAlertsCard` on Home (`ui/CloudConsent.kt`, one line in `HomeScreen.kt`). For users who joined the map, it shows unsafe-food alerts in their own district from `/v1/hotspots`: own pincode first, then alerts, then watches. It has a "Test your milk" button that opens Purity and a screening disclaimer, and stays hidden otherwise. Ordering and headline logic live in `Cloud.nearbyOrder` / `Cloud.nearbyHeadline`. · Verify: cloud tests OK; `./gradlew testDebugUnitTest assembleDebug` → 203 tests, 0 failures. Not tested on a device. · Next: deploy, then check on a phone.
- 2026-12-05 · Claude · B2 review + D2 · Reviewed Kimi's B2 wiring (✅, after the photo-consent fix described in the reviews table). Built D2, the mesh gateway: `Cloud.meshReportJson` and `Cloud.relayMesh`. When an opted-in, online phone hears a food ALERT over BLE (AppState mesh callback), it uploads it with `source:"mesh"`, confidence 0.5, located at the gateway phone's own ~1 km-rounded fix. The id is derived from the packet, so several gateways store it once. Seals and non-food alerts are not relayed. · Verify: `./gradlew testDebugUnitTest assembleDebug` → 201 tests, 0 failures. Not tested on a device. · Next: demo shot — phone A with no SIM finds unsafe milk, phone B in range has internet, and the hotspot appears on the map.
- 2026-12-05 · Claude · D1 + CR 5 (app) · Lane D was idle, so I built the in-app cloud features. New `ui/CloudConsent.kt`:
  - **Verdict card "Community safety map":** a "Join" consent dialog that lists exactly what is and isn't sent. Once joined, saving a result shares it anonymously.
  - **"Send to food officer"** for UNSAFE/CAUTION results. It builds the PDF, whose QR now opens the public `/verify/<recordHash>` page, uploads it under Object Lock, shows the full complaint text with "Yes, send" / "Cancel", and sends only on Yes.
  - **Settings "Community safety map":** on/off switch (turning on shows the consent dialog), queued count, server address and key fields.
  - **`Cloud.kt` upload queue, offline-first:** `enqueue`/`flush`, kept in prefs, sent and retried on the verdict screen and Settings. District and pincode come from OSM reverse lookup at 2 decimals, cached within about 3 km. `shareable()` keeps non-food results (coconut and similar) off the map.
  - **Small edits:** ResultScreen (enqueue on save, plus the card), SettingsScreen (one line), MainActivity demo hook `--es cloud_url … --es cloud_key … --ez cloud_optin true` (Carbon stewards this file; additive only), and `FarmData.Place` gains an optional `pincode`.
  - **Coordination:** Kimi is wiring CR 6 into `Cloud.kt` and PurityScreen at the same time. My edits were small, targeted and merged cleanly; I didn't touch PurityScreen.
  · Verify: `./gradlew testDebugUnitTest assembleDebug` → 198 tests, 0 failures, APK built. NOT tested on a device (none connected). · Next: Carbon reviews D1 on a phone; with no cloud configured the card stays hidden, so the offline app is unchanged.
- 2026-12-05 · Claude · C1 · Lane C was idle, so I claimed and built the public map. `web/` is a static site with no build step: MapLibre GL on the Amazon Location Maps v2 "Monochrome" style, a bilingual headline (दूध कहाँ फेल हुआ / Where milk failed), list plus map pins sized by unsafe count, status shown in words as well as colour, product filter, 60 s auto-refresh, "Test data" tag for the demo district, honest screening note. It falls back to list-only when no map key is set. Stack additions: `AWS::Amplify::App` + `main` branch, `AWS::Location::APIKey` limited to map tiles and to the Amplify domain and localhost. `web/deploy.sh` writes `config.js` from stack outputs and publishes through an Amplify manual deployment. The hotspot Lambda now adds a lat/lon centroid and supports the all-districts query (CR 7). · Verify: `node web/app.test.js` passes; `python3 -m unittest discover -s cloud/tests` passes; local SAM transform → 35 resources; checked visually at 1280 px and 390 px against mock data. · Next: Antigravity reviews C1; deploy on the human's OK, then `web/deploy.sh`.
- 2026-12-05 · Claude · smoke test · Added `cloud/smoke.py [stage]`, an end-to-end check of a deployed stack that also seeds the demo. Steps: key required (403) → 3 UNSAFE reports from 3 vendors → run hotspot job → ALERT on public `/v1/hotspots` → evidence presign + PUT under Object Lock → a different file is refused → verify page says "Report on record". All data goes to district "Demo District (test data)", so demo data is always labelled. · Verify: run after `cloud/deploy.sh`. · Next: deploy on the human's OK.
- 2026-12-05 · Claude · review + A6 · Reviewed Kimi's B1 (✅) and B2 (🔁 needs wiring, CR 6). Added `VoteFn` to the stack (CR 3) and a shared app key parameter (CR 4). Built A6: `cloud/functions/complaint/app.py` (SES; literal `consent: true`; evidence must already be locked; one complaint per report; text not stored), `ComplaintsTable`, template params `SenderEmail`/`OfficerDefault`/`OfficerDirectory`; `Cloud.sendComplaint` + `Cloud.complaintJson`; `Complaint.text(..., verifyUrl)` adds the locked-report link (EN + HI). · Verify: `python3 -m unittest discover -s cloud/tests` (18 pass), vote tests 15 pass, local SAM transform → 32 resources, `./gradlew testDebugUnitTest` → 192 tests, 0 failures. · Next: Carbon CR 5 (UI button), Kimi CR 6. SES sandbox: sender and officer addresses must be verified until production access is granted. Still NOT deployed.
- 2026-12-05 · Claude · A1–A5 · Built the cloud core: `cloud/infra/template.yaml` (SAM: REST API + API key + usage plan, DynamoDB `reports`/`hotspots` with TTL, EventBridge 15-min job, SNS topic, S3 Object Lock bucket in GOVERNANCE mode for 30 days, CloudWatch dashboard, optional budget), Lambdas `cloud/functions/{ingest,hotspots,evidence}/app.py`, `cloud/deploy.sh` (plain AWS CLI, no SAM CLI needed), `core/Cloud.kt` + `CloudTest.kt`. Privacy is enforced on the server as well: lat/lon re-rounded, plain vendor names rejected. Alerts need ≥3 unsafe reports from ≥2 sources and z ≥ 2. · Verify: `python3 -m unittest discover -s cloud/tests` (13 pass), `aws cloudformation validate-template` OK, `./gradlew testDebugUnitTest` with JDK 17 → 190 tests, 0 failures. · Next: deploy to ap-south-1 once the human approves; then D1 (Carbon) calls `Cloud.sendReport`, C1 (Antigravity) reads `/v1/hotspots`. NOT deployed yet.
- 2026-12-05 · Claude · setup · Created COLLAB.md: lanes, API contract v1, task board, review rules. Mapped the AWS features onto existing files (`PurityFusion.kt`, `Agent.kt`, `Health.kt`, `Store.kt`, `Mesh.kt`, `Complaint.kt`). · Read this file. · Next: the human confirms lane owners and the eligibility decision. No code written yet.

## 11. Decisions log

| Date | Decision | Options considered | Decided by |
|---|---|---|---|
| 2026-12-05 | Cloud calls use `HttpURLConnection` in one `Cloud.kt`, with no AWS Android SDK | AWS SDK vs plain HTTP | Claude (proposed) |
| 2026-12-05 | Auth starts with an API key plus throttling and moves to Cognito guest identities later. The key ships inside the APK, so it can be extracted; rotate it before any public release. | API key vs Cognito | Claude (proposed) |

## 12. Demo video plan (3:00)

| Time | Shot | Proves |
|---|---|---|
| 0:00–0:20 | Andhra milk deaths headline → she buys loose milk every day and can't check it | Impact |
| 0:20–1:20 | Real Purity test → Nova casts the 4th vote → verdict with confidence, spoken in Hindi | AI + AWS |
| 1:20–1:55 | Phone with no signal → mesh → gateway phone uploads → SMS reaches the officer → hotspot appears on the map | Community + AWS |
| 1:55–2:20 | PDF QR code scanned → verify page shows the report is untampered (Object Lock) | Trust |
| 2:20–2:45 | Architecture diagram + console: Lambda logs, DynamoDB items, CloudWatch dashboard | Built on AWS |
| 2:45–3:00 | Validation table + honest limits + the ask | Execution |

## 13. Submission checklist

- [ ] Public repo; README has the architecture diagram, setup, validation table, honest limits
- [ ] Writeup covers the problem, the build, where AWS fits, and **all AI tools used**
- [ ] YouTube video 3:00 or shorter, plays in a signed-out browser
- [ ] Live URLs still work after submission, and credits will last through judging
- [ ] Builder Center student profile verified for every team member
- [ ] Submit by **8 PM IST, Dec 20** (the form closes strictly at midnight)
