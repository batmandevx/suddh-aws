# Demo video script (2:55)

Record the phone with screen recording (Android: Quick Settings → Screen record) and the laptop with any screen
recorder. Speak slowly. Each block lists what's on screen, then what you say.

Before recording:
- Run `python3 cloud/smoke.py dev` so the map shows the red demo hotspot.
- Open these tabs: the live map, a verify page from the smoke output, the CloudWatch dashboard, the Lambda console,
  the DynamoDB `reports` table, the Bedrock Guardrails page.
- On the phone, join the community map in Settings with the live server address and key.

---

**0:00–0:20 · The glass of milk**
Screen: a mother handing a child a warm glass of milk on a winter evening (or your own kitchen), then the
FSSAI "1 in 6 failed" figure, then the Andhra news headline.

> "Every winter, our mothers hand us a warm glass of milk, with so much love. But what if that glass is making us
> sick? One in six food samples tested in India fails safety standards. Sixteen people died in Andhra Pradesh this
> year from contaminated milk. And at home, there's no way to know. A lab test costs five hundred rupees and takes
> days."

**0:20–1:00 · The phone test**
Screen: open Shuddh → Purity → Milk → place the glass → the measurement runs → verdict screen.

> "Shuddh turns the phone into a lab. The torch shines through the milk, and the camera measures how much light comes
> back. Water doesn't scatter light, milk does. Three independent checks vote, and the app tells you how sure it is.
> This sample has about thirty-five percent added water. It works with no internet at all."

Tap "🔊 Listen in Hindi" on the verdict card.

> "And for people who can't read the screen, Amazon Polly reads the result aloud in Hindi."

**1:00–1:20 · The AI second opinion**
Screen: the verdict's "Cloud AI" vote line; then the Bedrock console.

> "If you allow it, Amazon Bedrock Nova looks at the photo too. It's one extra vote, capped, so it can support the
> phone's checks but never overrule them."

**1:20–1:55 · From one kitchen to the whole street**
Screen: tap "Join" on the verdict card → consent dialog → saved. Cut to the laptop: the DynamoDB item appears, then the
live map with the red pin.

> "With one tap, the result joins the community map, anonymously. Location rounded to a kilometre, vendor name
> hashed. DynamoDB Streams re-score the area in seconds. It only turns red after three unsafe tests from different
> sources, so one angry customer can't ruin an honest vendor. SNS alerts the food officer."

**1:55–2:20 · Proof and complaint**
Screen: "Send to food officer" → full complaint text → "Yes, send". Then scan the PDF's QR code with a second phone →
the verify page says "Report on record".

Tap "Telugu" in the complaint dialog's language bar before "Yes, send".

> "Send to food officer builds a report, locks it in S3 Object Lock, translates it into the officer's language with
> Amazon Translate, and emails it through SES. The QR code
> proves the report was never changed. Try to upload a different file, and S3 refuses it."

**2:20–2:40 · Built on AWS**
Screen: the architecture diagram from the README, then the terminal running `python3 cloud/smoke.py dev` (all 12 PASS
lines, including Polly, Translate and Rekognition), then the CloudWatch dashboard and the Guardrails page.

> "Everything runs on AWS: API Gateway, seven Lambda functions, DynamoDB with Streams, Bedrock with Guardrails and a
> Strands agent, Polly, Translate, Rekognition, S3 Object Lock, SES, and an Amplify map with Amazon Location. One
> template deploys it, and twelve live checks test it."

**2:40–2:55 · Close**
Screen: back to the kitchen, the glass of milk, then the Shuddh logo and the download link.

> "It's a screening tool, not a lab, and it says so on every result. But this winter, before you hand that glass of
> milk to your child or your parents, you can check it in a minute. And if it fails, your whole street will know.
> That's Shuddh."
