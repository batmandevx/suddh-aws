# Extended video script (7:00)

The submission form needs the 3:00 cut in `docs/VIDEO_SCRIPT.md` (the rules cap the video at 3 minutes).
This 7-minute cut is for YouTube and the README, for judges who want the full story.
It uses the same prep checklist and the same fallbacks as the short script.

Pace: about 140 words a minute. Pause at each `/`. On-screen text goes in during editing.

## Agenda

| Time | Chapter | What it proves |
|---|---|---|
| 0:00–0:20 | 1. Hook | Why this matters, in one line |
| 0:20–1:10 | 2. The winter glass | The problem is real, common, and in your home |
| 1:10–1:25 | 3. Agenda | What the viewer will see |
| 1:25–2:45 | 4. Live test: milk | It works, on a normal phone, offline |
| 2:45–3:20 | 5. AI that is careful | Polly, Bedrock, Strands agent with Guardrails |
| 3:20–4:05 | 6. More than milk | Breadth: fruit, grain, oil, spices, labels |
| 4:05–4:30 | 7. From the farm | CrispRoots and animal health |
| 4:30–5:15 | 8. Kitchen to street | Community map on AWS |
| 5:15–5:45 | 9. The officer and the proof | Translate, SES, S3 Object Lock |
| 5:45–6:30 | 10. How AWS runs it | Architecture, privacy, cost control, tests |
| 6:30–6:45 | 11. Honest limits | Trust |
| 6:45–7:00 | 12. Close | The ask |

Add YouTube chapters with these timestamps in the description.

---

## 1. Hook (0:00–0:20)

**Shot:** slow-motion milk poured into a steel glass. Black screen. Then the Siasat and South First headlines.
**On screen:** "16 people died." / "Andhra Pradesh, 2026. Contaminated milk."

> "Sixteen people in Andhra Pradesh died this year / after drinking milk. / The vendor knew. / The families
> didn't. / They had no way to check."

## 2. The winter glass (0:20–1:10)

**Shot:** a mother's hands giving haldi doodh to a child at night. Chai at dawn. A wedding kitchen with paneer.
Then the website: facts row, winter plate, body organs section.
**On screen:** "1 in 6 food samples failed · FSSAI 2025-26" / "37% of dairy samples failed" /
"Only 1 in 20 failures led to a conviction" / "Lab test: ₹500+, days to wait".

> "In an Indian winter, milk is how families say take care of yourself. / Haldi doodh before bed. / Chai at
> dawn. / A glass for every child before school. / And winter is wedding season, when demand for milk, paneer and
> ghee peaks, / and so does the temptation to stretch it. /
> One in six food samples tested in India last year failed safety standards. / For milk and dairy, it was more
> than one in three. / And only one failure in twenty ended in a conviction. /
> What does it do to us? / Watered milk means a child misses up to a third of the protein and calcium their
> parents think they're getting. / Urea and detergent damage the kidneys and liver. / Lead in turmeric harms a
> child's brain. / Argemone oil in mustard oil can cause heart failure. /
> A lab test costs five hundred rupees and takes days. / So nobody tests. / We just trust."

## 3. Agenda (1:10–1:25)

**Shot:** you, holding the phone with the Shuddh home screen.
**On screen:** "Test at home · Careful AI · More than milk · Warn the street · Built on AWS".

> "This is Shuddh. It turns the phone already in your pocket into a food lab. / I'll show you a live test, / the
> AI that keeps it honest, / everything else it checks, / how one result warns a whole street, / and how AWS runs
> it."

## 4. Live test: milk (1:25–2:45)

**Shot (phone recording):** Home → Winter kitchen check card (hold 2 seconds) → Haldi doodh → Purity → Milk.
Test pure milk first, then the watered glass. Cut in kitchen close-ups of the torch on the glass.
**On screen:** "No internet" (show the airplane-mode icon) / "3 independent checks".

> "It knows the season. / This winter card lists the foods we lean on most, / each one tap from its test. /
> I'll start with pure milk. / The torch shines into the glass, and the camera measures how light scatters back. /
> Fat and protein scatter light. Water doesn't. / So when milk is watered, the glass goes darker and bluer. /
> Pure milk: safe. / Now the glass from the market. / Three independent checks vote: / colour, how light
> scatters, and how it spreads. / When they agree, the verdict is confident. When they don't, it asks for a
> retake, instead of guessing. /
> This one: about [say the real number] percent added water. / And look at the top of the screen: airplane mode.
> / Every test runs on the phone. No internet, no account, no cost."

## 5. AI that is careful (2:45–3:20)

**Shot:** tap "🔊 Listen in Hindi (AWS Polly)", play 3 seconds. Show the "Cloud AI" vote line.
Then Ask Shuddh: type "Is this milk safe for my 2-year-old?" and show the reply.
Then the Bedrock Guardrails page on the laptop.

> "Not everyone can read a screen, / so Amazon Polly speaks the result in Hindi. /
> If you allow it, Amazon Bedrock Nova looks at the photo as a fourth vote. / That vote is capped. It can
> support the phone's checks, but it can never overrule them. /
> And you can ask questions in Hindi or English. / Offline, a small model on the phone answers. / Online, it's a
> Strands agent on Amazon Bedrock, behind Bedrock Guardrails, / so it won't give medical diagnoses or make things
> up about a vendor."

## 6. More than milk (3:20–4:05)

**Shot:** about 5 seconds each: Fruit polish on an apple (show the gloss reading). Knock a coconut beside the
phone (Ripeness). Grain Scan on a plate of dal with a few stones. Oil Check on frying oil. Label Lens on a packet,
showing the FSSAI number. Sensor Lab spice dye check on haldi.
**On screen:** each feature's name as it appears.

> "And it's not just milk. / Is that apple shiny because it's fresh, or because it's waxed? The flash measures the
> gloss. / Is the coconut ready? Knock it next to the phone. The microphone and motion sensor hear the ring. /
> Stones and insects in dal? The camera counts them. / How many times has this oil been fried? Its colour tells
> you when to throw it out. / Is this packet's FSSAI licence real? Label Lens reads it, on the phone, or with
> Amazon Rekognition when online. / And haldi coloured with lead chromate? The spice check flags it."

## 7. From the farm (4:05–4:30)

**Shot:** CrispRoots: the 3D farm twin, "What to grow", the yield waterfall. Then Animal health: tap symptoms,
the ranked disease list, then the camera pointed at a cow's flank for breathing rate (or a video of one).

> "Safe food starts on the farm. / CrispRoots is a digital twin of your field. It ranks crops by profit after
> risk, shows where the yield is lost, and when to sell. / For the cattle that give us milk, tap the signs you see
> for a ranked list of likely diseases, / and measure breathing rate just by pointing the camera."

## 8. Kitchen to street (4:30–5:15)

**Shot:** on the verdict, tap Join → consent dialog (hold so it can be read) → saved.
Laptop: DynamoDB `reports` table, refresh, point at the new item. The website's live map with the red pin; click
it to open the inspector panel.
**On screen:** "Location rounded to 1 km · Vendor name hashed · No photos stored".

> "One kitchen's result can protect a whole street. / With one tap, and only if you agree, the result is shared,
> anonymously. / The location is rounded to a kilometre, the vendor name becomes a code, and no photo ever leaves
> the phone. / It lands in Amazon DynamoDB in Mumbai, / and DynamoDB Streams re-scores the area within seconds. /
> An area only turns red after three unsafe tests from more than one source, well above its normal rate. / So
> one angry customer can't ruin an honest seller. / When it turns red, SNS alerts the food officer, and the map
> updates for everyone."

## 9. The officer and the proof (5:15–5:45)

**Shot:** Send to food officer → complaint text → tap Telugu → Yes, send. Then a second phone scans the PDF QR
code → verify page: "Report on record". Try uploading a different file in the smoke test output: refused.
**On screen:** "Locked in Amazon S3 Object Lock · 30 days".

> "For an unsafe result, Send to food officer writes the complaint for you. / Amazon Translate puts it in the
> officer's language, / and SES emails it. / The report itself is locked in Amazon S3 Object Lock. / Scan its QR
> code, and anyone can confirm it was never changed. / Try to swap the file, and S3 refuses."

## 10. How AWS runs it (5:45–6:30)

**Shot:** README architecture diagram, zooming along the flow. CloudWatch dashboard. X-Ray trace. Terminal:
`python3 cloud/smoke.py dev`, all 12 PASS lines. Then the test counts from the README badge.
**On screen:** "1 template · 7 Lambda functions · 12/12 live checks · 271 automated tests".

> "Here's how it runs. / The phone talks to API Gateway, with a key, throttling and a daily quota. / Seven Lambda
> functions on Graviton handle reports, hotspots, evidence, complaints, the AI vote, the agent, and media. /
> DynamoDB and Streams hold and score the reports. / EventBridge re-checks every area every fifteen minutes. /
> Bedrock, Guardrails, Polly, Translate, Comprehend and Rekognition make it speak India's languages. / S3 Object
> Lock keeps the proof. / Amplify and Amazon Location serve the public map. / CloudWatch, X-Ray and Budgets keep
> it watched and cheap. / One CloudFormation template deploys it all, / twelve live checks test it end to end,
> / and two hundred and seventy-one automated tests run on every build."

## 11. Honest limits (6:30–6:45)

**Shot:** the verdict screen's "screening, not a lab test" line. The FAQ on the website.

> "What it can't do: / it's a screening test, not a lab. Every result says how sure it is. / And no phone can
> prove a fruit is organic, so Shuddh doesn't claim to."

## 12. Close (6:45–7:00)

**Shot:** back in the kitchen. Steam rising from the glass. A child's hands taking it. Then the website's final
section: download button and QR code.
**On screen:** "Shuddh · Free on Android" / the site address.

> "Every winter, someone who loves you hands you a glass of milk. / This winter, check it first. / One minute.
> One phone. No lab. / That's Shuddh."
