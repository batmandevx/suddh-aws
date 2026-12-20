# Shuddh: is this milk safe? Your phone checks it, AWS makes it count.

**Repo:** https://github.com/batmandevx/suddh-aws
**Live map:** https://main.d2mgym721wgl4h.amplifyapp.com
**Live verify page (sample report):** https://ihzf102fxa.execute-api.ap-south-1.amazonaws.com/dev/verify/6e3e86871d79385c37ad4df217898720c97ce9828b4ab6791216d8c1729da7fe

## The problem

Every winter, our mothers hand us a warm glass of milk, with all their love and care. But what if that glass is
harming us, and there's no way to know? In FY 2025-26, about 1 in 6 food samples tested in India (40,023 of 223,808)
failed FSSAI safety tests, and 37.3% of milk and dairy samples failed. In February 2026, 16 people in
Rajamahendravaram, Andhra Pradesh died after drinking milk contaminated with ethylene glycol. A lab test costs
₹500–2,000 and takes days, so families don't test. They buy loose milk every morning and hope.

Even when one family does find bad milk, nothing happens. Their result stays on their phone. The vendor keeps selling.
The food safety officer never hears about it, and if they did, they'd have no way to know the report is genuine.

## What we built

**On the phone (works offline):** Shuddh uses the camera, torch, speaker and microphone as lab instruments. For milk,
it measures how much light the sample scatters (fat and protein globules scatter light, water doesn't) and combines
independent opinions: a trained sensor match, a light-scattering physics model and an on-device AI model. They vote,
and the app always says how sure it is. When the checks disagree, it says "not sure, retake" instead of guessing.

**On AWS (opt-in):** the cloud turns one household's test into something that protects the street.

1. **A live community map.** Opted-in results go to API Gateway and Lambda, then DynamoDB. DynamoDB Streams re-score
   the area within seconds. An area turns red only after at least 3 unsafe tests from 2 or more sources, well above that
   area's own usual rate (a Poisson z-score), so one angry customer can't brand an honest vendor. SNS alerts officers;
   the public map runs on Amplify with Amazon Location Service.
2. **Evidence that can't be edited.** The report PDF goes to S3 with Object Lock. The upload URL is bound to the file's
   SHA-256, so a different file is refused. The QR code inside the PDF opens a public page that confirms the report is
   on record.
3. **A complaint the officer can act on.** After the user reads the full text (with a 1-tap **Amazon Translate + Comprehend** language bar supporting English, Hindi, Telugu, Tamil, Kannada, and Marathi right inside the dialog) and taps "Yes, send", SES emails the district food safety officer with the locked-report link.
4. **Fourth-opinion multimodal AI across kitchen & farm.** **Amazon Bedrock Nova Lite** casts a capped 4th vote on Purity milk photos (never overruling two agreeing physical checks) and provides an opt-in **CrispRoots Leaf Doctor 2nd opinion** (`POST /v1/leaf/opinion`) when on-device crop-disease confidence is low.
5. **An assistant with guardrails.** "Ask Shuddh" online is a **Strands Agents** Lambda using Bedrock Nova, wired directly into `AssistantScreen` with its own separate opt-in and `Agent.guard` phone-side tool validation. A **Bedrock Guardrail** blocks medical diagnoses, accusing a named vendor of a crime, prompt attacks, and raw PII.
6. **Accessible Hindi voice & packet label verification.** Right on the Verdict card, **Amazon Polly (neural voice Kajal)** reads verdicts aloud in Hindi/English (falling back to phone TTS offline). Inside **Label Lens**, **Amazon Rekognition** reads 14-digit FSSAI licence numbers off curved/wet packet photos.
7. **Officer console & offline BLE mesh relay.** A phone without internet passes an alert over Bluetooth mesh; the first online phone in range uploads it. On the live **AWS Amplify + Amazon Location** web console, officers inspect clusters (`+zσ` vs 14d baseline), verify locked PDFs inline (`GET /verify/{hash}?format=json`), log field inspections (`POST /v1/hotspots/inspect`), and print a field sampling brief.

## Where AWS fits

| Service | Role |
|---|---|
| API Gateway | HTTPS front door, API key, throttling, daily quota |
| Lambda (7 functions) | Ingest, hotspots, evidence, complaint, Nova vote, Strands agent, media |
| DynamoDB + Streams | Reports (30-day TTL, PITR); near-real-time hotspot scoring |
| SQS | Dead-letter queue for failed stream batches |
| EventBridge | 15-minute backstop run of the outbreak detector |
| SNS | Hotspot alerts |
| Bedrock (Nova Lite) | 4th vote on the photo; model behind the agent |
| Bedrock Guardrails | Safety rules for the agent |
| Strands Agents | Agent framework on Lambda |
| Polly | Hindi voice for the verdict |
| Translate + Comprehend | Complaint in the officer's language |
| Rekognition | FSSAI licence number from a packet photo |
| S3 Object Lock | Write-once report PDFs |
| SES | Complaint email to the officer |
| Amplify Hosting + Location Service | Public map |
| CloudWatch, X-Ray, Budgets | Dashboard, tracing, cost alarm |
| CloudFormation (SAM) + IAM | One template, least-privilege role per function |

The whole stack deploys with `cloud/deploy.sh dev`, and `python3 cloud/smoke.py dev` runs 12 live checks against it.

## Privacy

Nothing leaves the phone until the user joins the map, and the photo goes to Bedrock only with a second, separate
consent. Locations are rounded to about 1 km on the phone and again on the server. Vendor names are sent only as a
SHA-256 hash. Photos sent for the AI vote are not stored. Every map pin and alert is labelled as a screening result,
not a lab certificate.

## How we built it

- **App:** Kotlin and Jetpack Compose, plain `HttpURLConnection` to the API (no AWS SDK in the APK), an offline upload
  queue, and a hash-chained local history so past results can't be quietly edited.
- **Cloud:** Python 3.13 Lambdas on arm64, one SAM template deployed with the plain AWS CLI.
- **Tests:** 210+ Android unit tests, 63 cloud unit tests, 12 live end-to-end checks against the deployed stack, and web unit tests for the map and verifier.

**AI tools used:** Claude (Anthropic) via Claude Code, Kimi and Antigravity were used as coding assistants for design,
code, review and documentation. Inside the product: Amazon Bedrock Nova Lite, Bedrock Guardrails and Strands Agents
in the cloud; MediaPipe, MobileNetV2 (TFLite) and LiteRT-LM on the phone.

## Honest limits

- Phone screening is not a lab test. It catches added water reliably on a calibrated phone; detergent, starch and
  chemical contaminants like ethylene glycol need the guided chemical strip tests or a lab.
- The app's API key ships inside the APK and could be extracted. Throttling and quotas limit the damage; Cognito guest
  identities are the next step.
- SES is in sandbox mode, so complaint emails reach only verified addresses until production access is granted.
- The demo district on the map is labelled "Demo District (test data)". It is seeded by the smoke test, not real
  reports.

## What's next

A pilot with one district food safety office; Cognito guest identities; per-district DynamoDB indexes for scale; and
calibrated strip-test reading for detergent and starch.
