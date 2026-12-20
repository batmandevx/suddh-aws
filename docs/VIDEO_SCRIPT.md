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

## 0:00–0:08 · Hook

**Shot:** close-up, slow motion: milk poured into a steel glass. Black screen for one second.
**On screen:** "16 people died." Then: "Andhra Pradesh, 2026. Contaminated milk."

> "Sixteen people in Andhra Pradesh died this year / after drinking milk."

## 0:08–0:30 · The winter glass

**Shot:** a mother's hands giving a warm glass of haldi doodh to a child (or your own family). Then the news
clippings section of the website, scrolling slowly.
**On screen:** "1 in 6 food samples failed safety tests · FSSAI 2025-26" and "Lab test: ₹500+, days to wait".

> "Every winter, our mothers hand us a warm glass of milk, / with so much love. / But one in six food samples
> tested in India fails safety standards. / Watered milk means children miss a third of their protein and calcium.
> Urea and detergent hurt the kidneys and liver. / And at home, there is no way to know. / A lab test costs five
> hundred rupees and takes days."

## 0:30–0:38 · Agenda

**Shot:** you holding the phone with the Shuddh home screen visible.
**On screen:** three lines appearing one by one: "1. Test it at home" · "2. Warn the street" · "3. Built on AWS".

> "This is Shuddh. / In the next two minutes: / a live test on this phone, / how one kitchen's result warns the
> whole street, / and how AWS makes it work."

## 0:38–1:15 · Live test: milk

**Shot (phone recording):** Home → the Winter kitchen check card → tap Haldi doodh → Purity → Milk → follow the
on-screen steps with the watered glass → verdict screen. Cut in a kitchen shot of the torch shining into the glass.
**On screen:** "No internet needed" while the test runs.

> "It even knows the season. / Winter kitchen check: / haldi doodh, mustard oil, paneer, honey. / I'll test this
> milk. / The torch shines into the glass and the camera measures how the light scatters. / Water doesn't scatter
> light; milk does. / Three independent checks vote, and the app says how sure it is. / This sample has about
> [say the real number] percent added water. / All of this runs on the phone, with no internet."

## 1:15–1:30 · Amazon Polly and Bedrock

**Shot:** tap "🔊 Listen in Hindi (AWS Polly)" and let two seconds of the Hindi voice play. Then show the
"Cloud AI" vote line on the verdict.

> "For people who can't read the screen, / Amazon Polly speaks the result in Hindi. / And if you allow it,
> Amazon Bedrock Nova looks at the photo as one more vote. / Capped, so it can support the phone, but never
> overrule it."

## 1:30–1:45 · More than milk

**Shot:** quick cuts, about 2 seconds each: Fruit polish on an apple, knocking a coconut for Ripeness, Grain Scan
on a plate of dal, Label Lens on a packet, the CrispRoots farm twin.
**On screen:** "Wax on fruit · Ripeness by sound · Stones in grain · FSSAI licence · Farm twin".

> "And it's more than milk. / Wax on fruit, / ripeness by sound, / stones in grain, / the FSSAI licence on a
> packet, / and a digital twin for the farmer who grows it."

## 1:45–2:15 · From one kitchen to the whole street

**Shot:** on the verdict, tap Join → the consent dialog (pause so viewers can read it) → saved. Cut to the laptop:
refresh the DynamoDB `reports` table and point at the new item. Then the website's live map with the red pin.
Then on the phone: Send to food officer → tap Telugu in the language bar → Yes, send.
**On screen:** "Location rounded to 1 km · Vendor name hashed · No photos".

> "With one tap, the result joins the community map, anonymously. / It lands in DynamoDB, / and DynamoDB Streams
> re-scores the area in seconds. / An area only turns red after three unsafe tests from different sources, / so one
> angry customer can't ruin an honest vendor. / Then, Send to food officer: / Amazon Translate writes it in the
> officer's language, / and SES emails it."

## 2:15–2:30 · Proof

**Shot:** a second phone scans the QR code on the report PDF → the verify page says "Report on record".
**On screen:** "Locked in Amazon S3 Object Lock for 30 days".

> "Every report is locked in S3 Object Lock. / Scan the QR code, / and anyone can check it was never changed."

## 2:30–2:48 · Built on AWS

**Shot:** the README architecture diagram (zoom slowly), then the terminal running `python3 cloud/smoke.py dev`
with the PASS lines scrolling, then the CloudWatch dashboard and the Bedrock Guardrails page.
**On screen:** "12 of 12 live AWS checks passing".

> "Under the hood: / API Gateway, seven Lambda functions, DynamoDB with Streams, / Bedrock with Guardrails and a
> Strands agent, / Polly, Translate, Rekognition, S3, SES, / and Amplify with Amazon Location for the map. / One
> template deploys it all, / and twelve live checks prove it works."

## 2:48–2:58 · Close

**Shot:** back to the kitchen: the glass of milk, steam rising. Then the website's final section with the download
button and QR code.
**On screen:** "Shuddh · Free on Android" and the site address.

> "It's a screening test, not a lab, / and it says so on every result. / But this winter, before you hand that
> glass to your child or your parents, / check it. / That's Shuddh."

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
