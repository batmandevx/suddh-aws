# Shuddh × AWS — Winter Hacks 2026 Submission & Video Narration Kit

---

## 1. Live Links & Repository (Include in Submission Form)

- **Public GitHub Repository:** https://github.com/batmandevx/suddh-aws
- **Live Public Safety Map & Officer Verifier (AWS Amplify + Amazon Location Service, `ap-south-1`):**
  https://main.d2mgym721wgl4h.amplifyapp.com
- **Live Tamper-Proof Evidence Certificate (`Amazon S3 Object Lock`, 30-day retention):**
  https://ihzf102fxa.execute-api.ap-south-1.amazonaws.com/dev/verify/6e3e86871d79385c37ad4df217898720c97ce9828b4ab6791216d8c1729da7fe
- **Live Public Hotspots Endpoint (`Amazon API Gateway` → `AWS Lambda` → `Amazon DynamoDB`):**
  https://ihzf102fxa.execute-api.ap-south-1.amazonaws.com/dev/v1/hotspots

---

## 2. Ready-to-Paste Submission Writeup

### The Problem
In February–March 2026 in Rajamahendravaram, Andhra Pradesh, 16 people died and dozens required dialysis after drinking milk from a local vendor contaminated with ethylene glycol. Across India, **37.3% of milk and dairy samples failed FSSAI standards in FY 2025–26** (over 40,000 failed food samples nationwide). Accredited lab tests cost ₹500–2,000 and take days, so families buying loose daily milk simply guess and hope—and even when one household spots bad milk, their neighbours two streets over and the district Food Safety Officer never hear about it in time. Meanwhile, a single unverified complaint should never publicly defame an honest milkman.

### What We Built
**Shuddh ("The People's Lab")** turns an ordinary Android smartphone into an offline-first food-safety screening instrument—and connects consenting households through a **privacy-preserving AWS public-health cloud in `ap-south-1` (Mumbai)**:

1. **25-Second Multi-Sensor Phone Screening + 4-Way Vote:** Using a 1–2 mm thin layer of milk in a dark bottle cap on white paper, Shuddh measures **torch lock-in reflectance** (`ON − OFF ÷ white reference` to cancel room shadows), **2–18 kHz acoustic chirp transfer functions**, and **magnetometer disturbance**, plus guided FSSAI DART tests for **detergent foam decay** and **iodine starch colour shift**. Three on-device voters (calibrated centroids, a light-scattering physics model, and a local LLM) fuse with an opt-in **4th cloud vote from Amazon Bedrock (Nova Lite)** inspecting the ROI photo directly. Nova's weight is capped (`≤ 0.45`) so cloud AI can never overrule two agreeing physical checks, and close/contradictory readings return **"Not sure — retake"** instead of guessing.
2. **Offline Bluetooth LE Mesh → AWS Gateway:** In low-signal lanes or villages, Shuddh relays compact food-safety alerts phone-to-phone over **connectionless BLE 5 advertisements** (up to 4 hops). The first opted-in phone with internet acts as an opportunistic gateway, deduplicating and uploading the alert (`source: "mesh"`) to AWS.
3. **Anti-Defamation Outbreak Clustering & Live Map:** Locations are rounded to ~1 km (`0.01°`) and vendor names are hashed (`SHA-256`) on the phone; plain vendor names are rejected by the server. **DynamoDB Streams** and a 15-minute **EventBridge** schedule score every `district × pincode × product` against its own 14-day baseline (Poisson z-score). An area turns **`ALERT`** on our **AWS Amplify + Amazon Location Service** map (and fires **Amazon SNS**) **only after ≥ 3 unsafe screenings from ≥ 2 independent sources with `z ≥ 2.0σ`**.
4. **S3 Object Lock Tamper-Proof Evidence & Multilingual Media API:** When a user chooses to report an unsafe sample, Shuddh builds an A4 PDF passport whose QR points to `/verify/{recordHash}` and uploads it via a SHA-256-checksum-bound presigned PUT into **Amazon S3 Object Lock** (30-day write-once retention), then sends the complaint via **Amazon SES** **only after explicit user confirmation**. On the backend (`POST /v1/speak`, `/v1/translate`, `/v1/label`, verified end-to-end by `cloud/smoke.py`), **Amazon Polly (`Kajal`)** synthesises Hindi spoken verdicts, **Amazon Translate + Comprehend** localise complaints into regional languages (Telugu, Tamil, Kannada, Hindi), and **Amazon Rekognition** extracts 14-digit FSSAI licences from packet photos (the phone speaks verdicts offline today; wiring those three media endpoints into the app UI is the immediate next step).
5. **Online Ask Shuddh with AWS Strands Agents & Bedrock Guardrails:** A separately consented **Strands Agents** Lambda maps natural-language questions to Shuddh's 37 phone tools (executed locally after phone-side `Agent.guard` verification) while **Amazon Bedrock Guardrails** block medical diagnoses, criminal accusations against named vendors, prompt attacks, and raw PII.

### Where AWS Fits (Deployed Live in `ap-south-1`)
- **AI & Agents:** `Amazon Bedrock (Nova Lite)`, `Amazon Bedrock Guardrails`, `Strands Agents` (open-source SDK on Lambda Layer), `Amazon Polly` (neural Hindi TTS), `Amazon Translate`, `Amazon Comprehend`, `Amazon Rekognition`.
- **Serverless Core & Trust:** `Amazon API Gateway` (REST API, API keys, usage plan throttling & daily quota), `AWS Lambda` (7 `arm64` Python 3.13 functions), `Amazon DynamoDB` + `DynamoDB Streams` (PITR + TTL), `Amazon SQS` (stream DLQ), `Amazon EventBridge`, `Amazon SNS`, `Amazon S3 Object Lock` (GOVERNANCE retention + SHA-256 checksum enforcement), `Amazon SES`.
- **Web, Geospatial & Ops:** `AWS Amplify Hosting`, `Amazon Location Service` (Maps v2 Monochrome, domain-restricted API key), `Amazon CloudWatch` (live dashboard), `AWS X-Ray` (active tracing), `AWS Budgets`, `AWS CloudFormation` (SAM template deployed via plain AWS CLI).

### Honest Limits
Shuddh produces **screening-grade estimates, not accredited laboratory certificates**; Food Safety Officers use hotspot clusters and locked reports to decide where to draw official FSSA 2006 samples. Optical milk dilution checks require a consistent 1–2 mm thin layer in a dark cap on white paper; detergent and starch require their separate guided shake/iodine checks.

### AI Coding Tools Used (Rule 03 Disclosure)
Built using **Claude**, **Kimi**, **Antigravity**, and **Carbon** for architecture review, cloud/Android/web implementation, and automated test generation (205+ Android unit tests, 59+ Python cloud unit tests, Node web tests, and 12 live `ap-south-1` smoke checks).

---

## 3. Word-for-Word 2m 45s Demo Video Narration & Shot Script

> **Rule 04 Reminder:** *"If the video does not show it, it does not count."* Keep the video **under 2:50**, upload to **YouTube (`Public` or `Unlisted`)**, and test opening the YouTube link in an **Incognito / signed-out window** before submitting!

### Pre-Recording 30-Second Setup (USB Phone + Laptop Browser)
1. **Configure your USB Android phone with the live `ap-south-1` stack** (works warm or cold thanks to `onNewIntent`):
   ```bash
   cd "/Users/ayush/Downloads/aws project/Sudh-main"
   API_KEY="$(cat cloud/.api-key)"
   adb install -r app/build/outputs/apk/debug/app-debug.apk
   adb shell am start -n com.shuddh.lab/.MainActivity \
     --es cloud_url "https://ihzf102fxa.execute-api.ap-south-1.amazonaws.com/dev" \
     --es cloud_key "$API_KEY" \
     --ez cloud_optin true \
     --ez cloud_ai_optin true \
     --ez cloud_ask_optin true
   ```
2. **Open 3 browser tabs on your laptop ready to cut to:**
   - **Tab 1 (Live Amplify Public Map & S3 Verifier):** `https://main.d2mgym721wgl4h.amplifyapp.com`
   - **Tab 2 (Live S3 Object Lock Certificate):** `https://ihzf102fxa.execute-api.ap-south-1.amazonaws.com/dev/verify/6e3e86871d79385c37ad4df217898720c97ce9828b4ab6791216d8c1729da7fe`
   - **Tab 3 (AWS Console — CloudWatch Dashboard & Lambda / Bedrock Guardrails in `ap-south-1`):** `https://console.aws.amazon.com/cloudwatch/home?region=ap-south-1#dashboards:name=shuddh-dev`

---

### Spoken Narration + Exact Visual Shots (Total: `2:45`)

#### `0:00 – 0:20` · Hook & Real-World Stakes (20s)
- **On Screen:** News headline of the Feb 2026 Rajamahendravaram milk adulteration tragedy + FSSAI 37.3% dairy failure stat → cut to holding a glass/cap of loose morning milk next to the phone running Shuddh.
- **Narration:**
  > *"Early this year in Andhra Pradesh, sixteen people lost their lives after drinking contaminated milk from one local dairy. Across India, thirty-seven percent of dairy samples fail FSSAI standards—yet lab tests cost up to two thousand rupees and take days. We built **Shuddh** on **AWS** so any family can screen milk in twenty-five seconds, and warn an entire district before tragedy spreads."*

#### `0:20 – 1:05` · Ask Shuddh (`Strands Agents` + `Bedrock Guardrails`) → Live Purity Scan + `Bedrock Nova` 4th Vote (45s)
- **On Screen:**
  1. Tap **Ask Shuddh** on the phone and type/say: *"My milk tastes weird and looks thin."* Show the **`AWS Strands · Nova`** badge routing to `open_instrument(purity)` (protected by **Amazon Bedrock Guardrails**).
  2. Place a 1–2 mm layer of diluted milk in a dark cap on white paper. Run **Purity**: show the live aiming ring → torch lock-in spectrum (`ON − OFF`) → 2–18 kHz acoustic echo → magnetometer check.
  3. Land on the **Verdict Screen**: point to the **`AWS · NOVA FOURTH OPINION`** card fused with the 3 on-device voters (and the phone speaking the verdict aloud).
- **Narration:**
  > *"We start in Ask Shuddh, powered online by **AWS Strands Agents** and **Amazon Bedrock Guardrails**, which routes our symptom straight to the Purity test while keeping phone actions guarded locally. Using a thin two-millimetre milk layer in a dark cap on white paper, the phone cancels room shadows with torch lock-in reflectance and runs an acoustic chirp check. Because we opted into Cloud AI, **Amazon Bedrock Nova Lite** inspects the sample photo as an independent fourth voter—capped so AI can never overrule two agreeing physical checks."*

#### `1:05 – 1:45` · Offline BLE Mesh → AWS Gateway → Live `Amplify` + `Amazon Location` Outbreak Map (40s)
- **On Screen:**
  1. On the Verdict screen, tap **"Save and share"** on the *Community safety map* card (and briefly show Hive BLE Mesh radar relaying an offline phone's alert).
  2. Switch to **Tab 1 (`https://main.d2mgym721wgl4h.amplifyapp.com`)**: click the red pulsing **ALERT** pin on the **Amazon Location Service** map, showing the **Officer Inspection Card** (`12 of 12 milk tests unsafe · +17.0σ vs 14d baseline · Pincode 533101`).
- **Narration:**
  > *"Even if a villager's phone has no SIM card, Shuddh relays the alert over Bluetooth Low Energy mesh to any nearby online phone, which forwards it through **Amazon API Gateway** and **Lambda** into **DynamoDB**. Locations are rounded to one kilometre and vendor names are SHA-256 hashed. **DynamoDB Streams** and **EventBridge** score each pincode against its fourteen-day baseline—turning red on our live **AWS Amplify** and **Amazon Location Service** map, and firing **Amazon SNS**, only after at least three unsafe reports from multiple sources, protecting honest vendors from single false claims."*

#### `1:45 – 2:20` · `S3 Object Lock` Tamper-Proof PDF + `Translate` / `Rekognition` / `SES` Officer Complaint (35s)
- **On Screen:**
  1. On the phone Verdict screen, tap **"Send to food officer"** → show the confirmation dialog with the locked `/verify/` URL (**Amazon Translate** regional complaint support + **Rekognition** 14-digit FSSAI packet OCR).
  2. On **Tab 1**, click the **`Verify PDF`** tab → click **`Load demo report`** → show the green **`Report on record · S3 Object Lock · Locked until 19 Jan 2027`** card + open **Tab 2** showing the live public certificate and PDF SHA-256 checksum!
- **Narration:**
  > *"To act on an unsafe result, Shuddh generates a PDF report whose QR code links to **Amazon S3 Object Lock**. The presigned upload enforces the exact SHA-256 checksum and locks the PDF write-once for thirty days, before **Amazon SES** emails the district officer—only after the user taps confirm. Our live media API also adds **Amazon Polly** Hindi speech, **Amazon Translate** regional complaints, and **Amazon Rekognition** FSSAI packet OCR, all verified in our twelve live smoke checks. Anyone scanning the QR can verify on our Amplify console that not a single byte was altered."*

#### `2:20 – 2:45` · Live AWS Console Proof (`ap-south-1`), Tests & Honest Close (25s)
- **On Screen:**
  1. Cut to **Tab 3 (AWS Console in `ap-south-1`)**: show the **`shuddh-dev` CloudWatch Dashboard** (Lambda invocations across all 7 `arm64` functions, API Gateway p90 latency, SNS alerts), `DynamoDB` tables, and `Bedrock Guardrail` `xt5hko6u5d6e`.
  2. Flash terminal showing `205+ Android tests`, `59+ cloud unit tests`, and `cloud/smoke.py` 12/12 live `ap-south-1` checks passing + the **AWS Stack** tab on Amplify.
- **Narration:**
  > *"Everything runs live in Mumbai `ap-south-1`, deployed from a single SAM CloudFormation template with least-privilege IAM, X-Ray tracing, CloudWatch dashboards, and over two hundred and sixty automated and live smoke tests. Shuddh is honest about its limits—providing fast screening estimates, not lab certificates—giving every Indian kitchen an early warning, and food officers tamper-proof evidence to save lives."*

---

## 4. Final 5-Minute Submission Checklist (Before Midnight IST, Dec 20)

- [ ] Push final commit to `https://github.com/batmandevx/suddh-aws` (`git status` clean, zero `.api-key` or secrets committed).
- [ ] Upload `< 3:00` video to YouTube (`Unlisted` or `Public`) and **open the YouTube URL in a signed-out / Incognito browser window** to confirm playback works with audio.
- [ ] Open `https://main.d2mgym721wgl4h.amplifyapp.com` in Incognito: verify the **Hotspots** map pin loads and **`Verify PDF` → `Load demo report`** turns green (`Report on record · S3 Object Lock`).
- [ ] Confirm **AWS Builder Center** student profile (SheerID) is verified for every team member.
- [ ] Paste the Writeup + AI Tools Disclosure (`Claude, Kimi, Antigravity, Carbon`) + Repo URL + Live Amplify URL + YouTube URL into `wemakedevs.org/aws/winter/submit` and submit!
