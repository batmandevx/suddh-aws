# Demo video script (2:58)

Length limit is 3:00. Aim for about 140 words a minute: speak slowly and pause at each `/`.
Each block lists the shot, the on-screen text to add in editing, and the voiceover.

## Before you record (15 minutes)

1. Run `python3 cloud/smoke.py dev` so the live map shows the red demo hotspot and you have a fresh verify link.
2. Phone: install the latest APK, then in Settings → Community safety map, turn it on and enter the server address
   and the key from `cloud/.api-key`. Set brightness to full and turn on Do Not Disturb.
3. Kitchen props: a steel glass of milk, a second glass with about one-third water added, a white plate, a kitchen
   light you can switch off (Purity works best in a dim room).
4. Laptop tabs, in this order: the live site, the live map section, the verify page from the smoke output,
   CloudWatch dashboard `shuddh-dev`, DynamoDB `reports` table (Explore items), Bedrock Guardrails page,
   the README architecture diagram, a terminal ready to run the smoke test.
5. Do one full dry run of the milk test. Note the real percentage the app shows and say that number, not a guess.

Recording: phone with Android's built-in screen recorder (Quick Settings → Screen record), the laptop with any
screen recorder, kitchen shots on a second phone. Record the voiceover separately in a quiet room, holding the
phone 20 cm from your mouth.

---

## Agenda

| Time | Block | What it proves |
|---|---|---|
| 0:00 | Hook | Why it matters, in 10 seconds |
| 0:10 | The winter glass | The problem is real and in every home |
| 0:35 | Agenda | What the judges will see |
| 0:42 | Live test | It works offline on a normal phone |
| 1:20 | Careful AI | Polly, Bedrock vote, Strands agent with Guardrails |
| 1:38 | More than milk | Breadth |
| 1:50 | Kitchen to street | The AWS data flow, privacy, proof |
| 2:25 | Built on AWS | Technical depth, tested live |
| 2:45 | Close | Emotion and the ask |

About 400 words of voiceover. Pause at each `/`.

## 0:00–0:10 · Hook

**Shot:** slow-motion milk poured into a steel glass. One second of black. Then the Siasat headline.
**On screen:** "16 people died." / "Andhra Pradesh, 2026. Contaminated milk."

> "Sixteen people in Andhra Pradesh died this year / after drinking milk. / The vendor knew. / The families
> didn't. / They had no way to check."

## 0:10–0:35 · The winter glass

**Shot:** a mother's hands giving haldi doodh to a child at night. Then the website's facts row and body organs
section, scrolling.
**On screen:** "1 in 6 food samples failed · FSSAI 2025-26" / "Dairy: 37% failed" / "Lab test: ₹500+, days".

> "Every winter, our mothers hand us a warm glass of milk, / with so much love. / But one in six food samples
> tested in India fails safety standards. / For milk, more than one in three. / Watered milk robs children of
> protein and calcium. / Urea and detergent damage the kidneys and liver. / A lab test costs five hundred rupees
> and takes days. / So nobody checks."

## 0:35–0:42 · Agenda

**Shot:** you holding the phone on the Shuddh home screen.
**On screen:** "1. Test at home · 2. Warn the street · 3. Built on AWS".

> "This is Shuddh. / In two minutes: / a live test, / how one kitchen warns a whole street, / and how AWS runs
> it."

## 0:42–1:20 · Live test (airplane mode on)

**Shot (phone recording):** Home → Winter kitchen check card (hold 2 seconds) → Haldi doodh → Purity → Milk, with
the watered glass → verdict. Cut in a close-up of the torch on the glass. Show the airplane-mode icon.
**On screen:** "No internet" / "3 independent checks".

> "It knows the season: / a winter kitchen check, one tap from each test. / The torch shines into the milk, / and
> the camera measures how the light scatters. / Fat and protein scatter light. Water doesn't. / Three independent
> checks vote. / When they disagree, it asks for a retake instead of guessing. / This sample: about [say the real
> number] percent added water. / And look: airplane mode. / Every test runs on the phone. Free, no account."

## 1:20–1:38 · Careful AI (airplane mode off; cut here)

**Shot:** tap "🔊 Listen in Hindi (AWS Polly)", play 2 seconds. Show the "Cloud AI" vote line. Flash the Bedrock
Guardrails page.

> "Amazon Polly speaks the result in Hindi. / If you allow it, Amazon Bedrock Nova adds a fourth vote, / capped,
> so it can support the phone but never overrule it. / Questions go to a Strands agent behind Bedrock
> Guardrails."

## 1:38–1:50 · More than milk

**Shot:** about 2 seconds each: Fruit polish on an apple, knocking a coconut, Grain Scan on dal, Oil Check, Sensor
Lab spice check, Label Lens on a packet.

> "Wax on fruit. / Ripeness by sound. / Stones in dal. / Reused oil. / Lead in haldi. / The FSSAI licence on a
> packet."

## 1:50–2:25 · Kitchen to street

**Shot:** tap Join → consent dialog (hold so it can be read). Laptop: refresh the DynamoDB `reports` table, point
at the new item. The live map with the red pin. Phone: Send to food officer → Telugu. Second phone scans the
report QR → "Report on record".
**On screen:** "Location rounded to 1 km · Vendor name hashed · No photos" / "Locked in S3 Object Lock".

> "One result can protect a street. / With one tap, and only with consent, it's shared anonymously: / location
> rounded to a kilometre, vendor name hashed, no photos. / DynamoDB Streams re-score the area in seconds. / It
> turns red only after three unsafe tests from different sources, / so one angry customer can't ruin an honest
> seller. / SNS alerts the food officer. / Amazon Translate writes the complaint in the officer's language, / and
> the report is locked in S3 Object Lock. / Scan the QR, and anyone can prove it was never changed."

## 2:25–2:45 · Built on AWS

**Shot:** README architecture diagram, zooming along the flow. Terminal: `python3 cloud/smoke.py dev`, 12 PASS
lines. CloudWatch dashboard.
**On screen:** "1 template · 7 Lambda functions · 12/12 live checks · 271 tests".

> "One CloudFormation template: / API Gateway, seven Lambda functions, DynamoDB, EventBridge, / Bedrock with
> Guardrails, Polly, Translate, Rekognition, / S3, SES, Amplify and Amazon Location. / Twelve live checks pass end
> to end, / and two hundred seventy-one tests run on every build."

## 2:45–2:58 · Close

**Shot:** the kitchen, steam rising from the glass, a child's hands taking it. Then the website's download button
and QR code.
**On screen:** "Shuddh · Free on Android" / the site address.

> "It's a screening test, not a lab, / and it says so. / But every winter, someone who loves you hands you a glass
> of milk. / This winter, / check it first. / That's Shuddh."

---

## If something fails during recording

- **Milk verdict is unclear:** use the glass with more water, dim the room, and re-run. You can also open a saved
  result from History.
- **Polly doesn't play:** check the server address and key in Settings. If it still fails, cut the Polly line and
  show the Guardrails page for the Bedrock line instead.
- **The map pin doesn't appear:** the smoke test's demo hotspot is already red. Show that pin and say "this is a
  demo district".
- **The email doesn't send:** SES has no verified sender yet. Stop at the complaint text and the Telugu
  translation, and change the line to "and it's ready to email". Don't claim it was delivered.
- **Running long:** cut "More than milk" first (15 seconds), then the Proof block (15 seconds).

## Upload

YouTube, visibility Public or Unlisted. Title: "Shuddh: is your milk safe? A phone food-safety lab on AWS".
Check that it plays in a signed-out browser window before pasting the link into the form.
