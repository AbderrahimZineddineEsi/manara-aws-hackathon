# Report 2: what I decided on my own

Everything in the deck, the video script and the GenAI design that we did not decide together, why I chose it, and what else was possible. Updated 4 December 2026. Report 1 has the sources and calculations; `deliverables/SUBMISSION.md` has the submission steps.

## Before you submit (today, 11:59 PM Saudi time)

1. **Slide 10:** replace `[team email]` and `[public GitHub link]`, or delete them. The repo `AbderrahimZineddineEsi/manara-aws-hackathon` is **private**, so a judge would get a 404. It also contains the brief PDFs and Mazen's and Neon's reports and videos; decide whether that's fine before making it public.
2. **Slide 1:** check the team line: "Team SAM: Zineddine · Mazen · Shady · Yaseen" (your edit, with Yacine changed to Yaseen).
3. **Export the PDF** from the deck page if you edit anything (Share › Export). Otherwise `deliverables/Dar-Al-Oud_Always-Open_Phase1_deck.pdf` is the current deck, with the slide-10 placeholders still in it.
4. Record the video (`deliverables/video-script.md`, about 4:35), upload unlisted, test the link in a private window, then submit on the portal.

## What changed today, at your request

| Request | What I did |
|---|---|
| Yacine → Yaseen | Slide 1 team line. |
| Less detail on the slides | Every slide rewritten: the guide's title, one key line, then a visual with a few words. The details moved to the video script, the docs and report 1. |
| A title on each slide | The 10-slide guide's names: Team and project, Problem definition, Solution overview, Meet your customer, Migration and resilience plan, AWS architecture, Business case, Alignment with Saudi Vision 2030, Impact and results, Next steps and thank you. |
| GenAI: a weekly AI adviser that suggests discounts, packs and restocks | Designed and documented (`docs/genai-adviser.md`, `docs/decisions.md` §30, decision record row, checklist, draw.io diagram). Written: the system prompt, the answer schema, and a script that builds its weekly input from the store's data. Shown on slides 3, 4, 5, 6, 7, 8 and 10. |

---

## 1. My decisions about the AI sales adviser (please review)

| # | Decision | Why | Alternatives |
|---|---|---|---|
| A1 | **Model: Claude Opus 5.5 on Amazon Bedrock**, called from the UAE Region through the global inference profile `global.anthropic.claude-opus-5-5` | The task is judgment over numbers (stock vs season, packs, when a discount helps) written in plain Arabic; strongest reasoning wins. Once a week, so about SAR 25 a year. Verified available from the UAE (Global only) with structured outputs. | **Sonnet 5.5**: saves about SAR 12 a year; the fallback if Opus isn't available in the sandbox. **Haiku 5.5**: cheapest, weaker reasoning. **Nova Pro**: runs inside the UAE Region, the choice if sales totals must stay there. **Fable 5.2**: about twice Opus's price. |
| A2 | **It runs as a third process on the app servers** (`adviser: python adviser.py`), like the order notifier | A Lambda on a timer needs EventBridge, which is not on the menu; a Lambda inside the VPC can't reach Bedrock without paid endpoints or NAT. The servers already reach the database, the internet and SNS. $0 extra. | A small separate server (about $8 a month); Lambda + endpoints (about $17 a month). |
| A3 | **Every Saturday at 08:00 Madinah time**, one email to Abu Khalid and Khalid, in **Arabic**, through a new SNS topic | Weekly matches how often stock is reordered; a few orders a week is too little for daily advice. Saturday morning gives time to act before the week. | Daily (too thin), monthly (too slow before Ramadan); English. All are one-line settings. |
| A4 | **At most 5 actions**, each with evidence in numbers, who does what this week, expected effect and confidence | Abu Khalid reads it on his phone in a few minutes; numbers let him check the advice. | Free-form text (harder to check). |
| A5 | **The AI only suggests.** It never changes prices, stock or products | A wrong suggestion must not change the live store unchecked. Khalid applies what Abu Khalid approves. | Automatic price changes: rejected. |
| A6 | Guardrails: discounts **at most 20%**, always with an end date and a reminder to check the margin; no pressure tactics, health or religious claims; **low confidence when fewer than 5 orders** back a point; only facts from the data | The adviser doesn't know the margins; the products are bought by pilgrims; the shop's numbers are small. | The 20% cap and the 5-order threshold are my choices. |
| A7 | **Data:** weekly totals per product (this week, 4 weeks, 12 weeks, last Ramadan, same weeks last year), pairs bought together over 26 weeks with lift, orders per country, seasons in the next 120 days, a 7-day restock lead time | Enough to see stock risk, packs and slow sellers. The windows and the lead time are my defaults; Khalid can change them. | Sending raw orders: rejected (privacy, not needed). |
| A8 | **No customer details leave the database:** the adviser's database user reads orders through a view without names, emails or addresses | Makes global routing acceptable and keeps least privilege. | Granting the orders table (the user could read names). |
| A9 | **Answer as JSON** (Bedrock structured outputs), checked by the script (products exist, discount cap, at most 5) before the email is written | Same email shape every week; broken answers are caught. | Plain text from the model (can't be checked). |
| A10 | **The example email on slide 5** was written by me from the real starter data (pack: burner + Bakhoor Rose, lift 10.5; 15% off Misbaha, none sold in 12 weeks; Ramadan check on Royal Oud Blend, 5 sold last Ramadan, 12 left) | Shows the format with real numbers. The slide footer says it's an example. To show real model output in the video, run the prompt on `genai/sample-input-2026-10-17.json` and say so. | A made-up scenario (rejected: it would look like real data). |
| A11 | **Its cost is shown beside the AWS total, not inside it** (slide 7 footer: about SAR 25 a year) | The feature is optional in the brief, and the estimate isn't from the Pricing Calculator. Inside the total, the saving's low end would round to 32% instead of 33%. | Including it in the total. |
| A12 | **Not built yet:** `adviser.py` itself (Phase 2). Ready now: the prompt, the schema, the input builder and its sample output | Phase 1 needs the design, not running code. | |

**Scoring risk (important):** the Phase 2 stretch goal #5 is worded for one specific tool: "write product descriptions in customers' languages and saves them to the database". The Phase 1 slide asks for "an idea … **such as** product descriptions", so the adviser is fine for Phase 1. For Phase 2 points, ask the organizers whether another Bedrock tool counts. Product descriptions stay in "GenAI next" on slide 10 and can reuse the same plumbing.

## 2. Earlier decisions still in the deck

| # | On the slide | Why | Notes |
|---|---|---|---|
| B1 | Project name **"Dar Al-Oud, Always Open"**, Arabic name **دار العود**, tagline about power cuts, failures and Ramadan nights (slide 1) | The owner buys "always open"; the tagline doesn't promise zero downtime. | You kept them. |
| B2 | One key line under each title | Says the slide's point in one sentence, so the slides can carry little text. | My wording on every slide. |
| B3 | **Persona: Abu Khalid**, his drawing, his goal and success, the Before / During / After journey with feelings (slide 4) | The brief says the owner must be convinced. "After" now includes the Saturday advice. | Footer says the journey is our illustration. |
| B4 | **The Frankfurt copies are included in every AWS total**: SAR 4,163 a year, saving 33–40% (`decisions.md` §27.8 has 4,135 and 33–41% without them) | They're part of the design. | **Knock-on:** our worst case becomes $128.12, above the "$128" budget alert (§27.4, §27.8) → raise it to $129. The "$104" alert now fires a little before a full extra server-month → $105 keeps its meaning. Not on any slide; `docs/decision-record.md` still says $104 / $128. |
| B5 | **Targets: 99.9% uptime and page load under 2.5 s abroad** (slide 9) | The brief names uptime and page load; we had no numbers. 99.9% allows 8.76 h a year, so even one Region failure (4 h) fits. 2.5 s is Google's "good" mark. | Targets, not measurements; page load needs a way to measure from abroad (not designed). |
| B6 | **Adoption path** dates: Dec 2026 move, Feb–Mar 2027 Ramadan measured, Mar 2027 1-year plan, yearly drill, then other shops (slide 9) | Order from §5 and §27.2; dates are mine. | Ramadan dates are projections. |
| B7 | **Phase 2 build order** (slide 10): network and database first (the Multi-AZ database takes longest to create), then photos and HTTPS, secrets and roles, Beanstalk, data and a test order, alarms and the failure test | The brief asks what we build first; must-haves first. | "Longest to create" is from experience, not measured. |
| B8 | **"AWS services to add later"**: own domain (Route 53, ACM), WAF, the Saudi Region, a rebuild template | All from `decisions.md` (§4, §8, §27.1, §9). | Private servers behind NAT was dropped from the slide for space. |
| B9 | Slide 6: diagram redrawn from `docs/architecture.drawio`, now with Amazon Bedrock; 8 short "X, not Y" lines including the adviser | Readable at slide size. | Frankfurt is outside the one-Region sandbox rule; §9 treats it as the real client's plan (organizer question still open). |
| B10 | Design: oud brown, cream, saffron gold, teal; fonts Fraunces, DM Sans, Amiri | Warm and local; fonts carry into PowerPoint. | Colours and sizes are variables at the top of `deck.css`. |
| B11 | Video follows the **English** 7-part table with a 45-second local demo | The Arabic table has no demo; still on your organizer-question list. | The script says how to reuse the 45 s if you skip the demo. |

**Taken off the slides today** (still in report 1, the docs and the video script): the monthly bill table, the cost-of-downtime card, the "who is affected" list, three of the four "second PC" reasons, the persona's typical day, the long must-have descriptions, the source notes on most slides.

## 3. Things to check that are not on the slides

1. **The live failure test (Phase 2):** requests can still reach a stopped server until the load balancer marks it unhealthy (interval × unhealthy threshold, left "to set at build" in §20). Pick short values and rehearse.
2. **Budget alert amounts:** item B4.
3. **Bedrock in the sandbox Region:** whether Opus 5.5 (or Sonnet 5.5) is enabled, the one-time model access request, the IAM resources for a global inference profile, and the structured-outputs request field.
4. **AWS Saudi Region:** slide 8 says "announced for December 2026". If it goes live before you record, you can say so; the plan doesn't change.
5. `docs/decisions.md` §27.7 still has an unconfirmed "22.9% in 2024" SME figure; the deck doesn't use it.
