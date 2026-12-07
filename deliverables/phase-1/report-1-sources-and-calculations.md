# Report 1: what the deck is built from

Sources, research and every calculation behind the Phase 1 deck. Written 3 December 2026.

**Where everything is**

| Item | Location |
|---|---|
| Deck, editable in the browser, exports to PDF or PowerPoint | https://claude.ai/artifact/16D9tskjfoRWJrpZJa3GZb (private to you until you share it) |
| Same deck as a PDF, rendered locally | `deliverables/Dar-Al-Oud_Always-Open_Phase1_deck.pdf` |
| Deck source files (one HTML file per slide + shared CSS) | `deliverables/deck-source/project/` |
| Video script | `deliverables/video-script.md` |
| What I decided on my own | `deliverables/report-2-new-decisions.md` |
| What to submit, and what is ready | `deliverables/SUBMISSION.md` |
| GenAI adviser: design, prompt, answer schema, sample input | `docs/genai-adviser.md`, `genai/` |

*Updated 4 Dec 2026:* the slides were redesigned (guide titles, less text) and the GenAI idea is now the weekly AI sales adviser. Sections 1.2, 3.11, 3.12 and 4 reflect that.

Labels used below: **verified** (checked against an official page or the project's calculator export), **calculated** (arithmetic on verified inputs, shown here), **estimate** (our own reasoning, from `docs/decisions.md`), **target** (a goal we set, not a measurement), **projection** (a date or figure predicted by others).

---

## 1. Sources

### 1.1 Project files

| Source | What the deck takes from it |
|---|---|
| Problem statement PDF, English pages 9–15 | The 10-slide order and what each slide must contain; the 7-part video table; must-haves, should-haves, stretch goals; today's figures (PC SAR 4,500 every 3 years, internet SAR 350/month, electricity SAR 40/month, Khalid 10 h/month at SAR 50/h, 300 and 3,000 visitors a day, 2-day outage, SAR 18,000); the three personas |
| `docs/decisions.md` §1–§29 | Every design statement. The slide-by-slide map in section 4 gives the § for each claim |
| `docs/decision-record.md` | The "key choices, and what we rejected" list on slide 6 |
| `docs/scaling-explainer.md` | "Under 1% CPU at 10×" (its §7: about 0.5% per server), the 40% / 20% thresholds |
| `My Estimate(2).csv`, `estimates_UAE.txt`, `estimates_regions_prices.txt` | All UAE prices (slide 7), Frankfurt DR prices, worst case |
| `dar-al-oud-store/store.sql` | 30 products, 60 orders, 15 countries, order hours and months (section 3.11) |
| `dar-al-oud-store/app.py`, `README.md` | The 8 languages the store already lists (`LANG_NAMES`: en, ar, id, ms, tr, ur, bn, fr), the "Served by" footer used in the demo, the 503 page, `/admin/orders` |
| `dar-al-oud-store/images/` | The four product illustrations on the cover |

### 1.2 Web research (3 December 2026)

| Claim in the deck | Source | Status |
|---|---|---|
| AWS Region in Saudi Arabia "announced for December 2026", "$5.3 billion investment" (slide 8) | [About Amazon: AWS to launch first cloud infrastructure region in Saudi Arabia by December 2026](https://www.aboutamazon.com/news/aws/aws-cloud-region-saudi-arabia); [AWS migration blog: planning a move to the Saudi Region](https://aws.amazon.com/blogs/migration-and-modernization/how-to-plan-your-migration-to-the-aws-region-in-saudi-arabia/); [Asharq Al-Awsat](https://english.aawsat.com/technology/5313287-aws-launch-first-cloud-infrastructure-region-saudi-arabia-december) | **Verified as announced.** Not confirmed live on 3 Dec. One site ([dcpulse](https://dcpulse.com/project/aws-saudi-arabia-region-launch-jan)) claims it went live in January 2026; that contradicts AWS's own dates, so I ignored it. New Regions launch with a core set of services, which is why the slide says "once it offers every service we use". |
| SMEs' share of GDP "from 20% to 35%" (slide 8) | [Monsha'at corporate strategy](https://monshaat.gov.sa/sites/default/files/2024-09/Monshaat_corporate_Strategy%20Eng%20EN_0.pdf); [Monsha'at Q4 2024 report](https://www.monshaat.gov.sa/sites/default/files/2025-03/Quarterly_Report_Q4_2024_EN.pdf) | **Verified** (target). The "22.9% in 2024" figure in `decisions.md` §27.7 could not be confirmed by any source found, so it is **not** on the slide. |
| "16.9 million Umrah pilgrims came from abroad in 2024; the goal is 30 million a year by 2030" (slide 8) | Pilgrim Experience Program 2024 report, quoted by [Saudi Gazette](https://saudigazette.com.sa/article/648579/SAUDI-ARABIA/Hajj-minister-Over-185-million-foreign-pilgrims-perform-Hajj-and-Umrah-in-2024) and [Gulf News](https://gulfnews.com/world/gulf/saudi/over-18-million-foreign-pilgrims-perform-umrah-in-2024-up-101-from-2022-1.500190141): 16.92 million foreign Umrah performers; [Arab News](https://www.arabnews.com/node/2607123/saudi-arabia) for the 30 million goal | **Verified** from news reports of the official program. GASTAT gives a slightly different count ([Argaam](https://www.argaam.com/en/article/articledetail/id/1799151): 16.80 million foreign), so "16.9 million" is the program's figure, rounded. |
| GenAI adviser model: **Claude Opus 5.5 on Bedrock**, reachable from the UAE Region only through **global cross-Region inference** (`global.anthropic.claude-opus-5-5`); structured outputs supported (slides 5, 6) | [Bedrock model card: Claude Opus 5.5](https://docs.aws.amazon.com/bedrock/latest/userguide/model-card-anthropic-claude-opus-5-5.html) | **Verified 4 Dec 2026.** Launched on Bedrock 22 Sep 2026. me-central-1: In-Region no, Geo no, Global yes. Frankfurt and N. Virginia: Geo and Global. |
| Alternatives' availability from the UAE: Sonnet 5.5 and Haiku 5.5 Global only; Amazon Nova Lite and Nova Pro **in-Region** | [Sonnet 5.5](https://docs.aws.amazon.com/bedrock/latest/userguide/model-card-anthropic-claude-sonnet-5-5.html), [Haiku 5.5](https://docs.aws.amazon.com/bedrock/latest/userguide/model-card-anthropic-claude-haiku-5-5.html), [Regional availability by model](https://docs.aws.amazon.com/bedrock/latest/userguide/models-region-compatibility.html) | **Verified 3 Dec 2026** (Nova from the first part of a very long page). |
| "Model providers have no access to customer prompts and completions" (`docs/genai-adviser.md` §8) | [Bedrock data protection](https://docs.aws.amazon.com/bedrock/latest/userguide/data-protection.html): "Model providers don't have any access to those accounts … they don't have access to Amazon Bedrock logs or to customer prompts and completions." | **Verified.** That page does not itself say Bedrock never trains on prompts; the deck doesn't claim it. |
| Adviser cost "about SAR 25 a year" (slides 5, 7) | Anthropic list price for Claude Opus 5.5: $4 per million input tokens, $20 per million output tokens (Claude API reference, cached 3 Nov 2026) | **Estimate** (section 3.12). Bedrock bills Claude through AWS Marketplace at its own price, which I did not check. |
| Ramadan 2027 "Feb to Mar 2027", Hajj "May 2027" (slide 9) | [The National](https://www.thenationalnews.com/news/uae/2026/09/09/ramadan-2027-dates-eid-al-fitr-holiday/), [Gulf News](https://gulfnews.com/uae/ramadan/when-is-ramadan-2027-the-expected-date-moon-sighting-and-eid-explained-1.500630523), [Khaleej Times](https://www.khaleejtimes.com/uae/ramadan-eid-al-fitr-eid-al-adha-2027-likely-dates) | **Projection.** Ramadan starts about 8 Feb 2027, Eid al-Fitr about 9–10 Mar; Eid al-Adha about 16–17 May 2027. Official dates depend on the moon sighting. |
| Page load target "under 2.5 s" as "Google's 'good' mark for the main content" (slide 9) | Google's Core Web Vitals: Largest Contentful Paint is "good" at 2.5 s or less | **General knowledge, not re-fetched this session.** Check web.dev/lcp if a judge asks. |

---

## 2. Exchange rate and rounding

- $1 = SAR 3.75 (the riyal's fixed peg; same rate as `decisions.md` §26).
- SAR amounts rounded to whole riyals; percentages to whole numbers, rounded to the nearest; ranges keep both ends.

---

## 3. Calculations

### 3.1 Today's yearly cost (slides 2, 3, 7, 9)

| Item | Calculation | SAR / year |
|---|---|---|
| Server PC | 4,500 ÷ 3 years | 1,500 |
| Electricity | 40 × 12 | 480 |
| Khalid's time | 10 h × 12 × SAR 50 | 6,000 |
| **Counted today** | | **7,980** |
| Internet line | 350 × 12 = 4,200 | left out of both sides (§25: the shop still needs it) |

### 3.2 AWS bill per month, UAE Region (slide 7, right-hand tables)

From the calculator export `My Estimate(2).csv` and `estimates_UAE.txt` (§27.8):

| Line | $ / month |
|---|---|
| 2 × EC2 t4g.micro ($14.89) + 2 × 8 GB gp3 disks ($1.55) | 16.44 |
| RDS MySQL db.t4g.micro Multi-AZ ($27.74) + 20 GB gp3 storage ($5.58) + 5 GB extra backup ($0.52) | 33.84 |
| Application Load Balancer | 20.63 |
| 5 public IPv4 addresses (2 servers + 3 load balancer nodes) | 18.25 |
| **Runs all year** | **89.16** |
| CloudFront 1.45 + CloudWatch 1.23 + S3 0.03 + SNS 0.01 | 2.72 |
| **Main estimate, normal month** | **91.88** |
| DR option B, Frankfurt: S3 photo copy 0.03 + replicated RDS backups 0.515 + transfer UAE→Frankfurt 0.085 | 0.63 |
| **Normal month on the slides** | **92.51** |

CloudFront is priced at pay-as-you-go ($1.45) although its permanent free allowance would make it $0; the calculator does not subtract free tiers, so the deck is slightly pessimistic (§26).

### 3.3 Yearly totals and savings (slides 3, 7, 9)

Formula: AWS SAR/year = (plan's monthly $ + 0.63) × 12 × 3.75. Total = AWS + Khalid's time on AWS (SAR 600 to 1,200, from §25: 1 to 2 h a month). Saving = (7,980 − total) ÷ 7,980.

| Plan for the always-on part | $ / month (incl. DR) | AWS SAR / year | Total SAR / year | Saving vs today |
|---|---|---|---|---|
| On-Demand | 91.88 + 0.63 = 92.51 | 4,163 | 4,763 – 5,363 | 33 – 40% |
| 1-year, no upfront: Compute Savings Plan + RDS Reserved | 81.51 + 0.63 = 82.14 | 3,696 | 4,296 – 4,896 | 39 – 46% |
| 1-year, cheapest: EC2 Instance SP + RDS all upfront ($226) | 77.42 + 0.63 = 78.05 | 3,512 | 4,112 – 4,712 | 41 – 48% |
| 3-year, cheapest: EC2 Instance SP + RDS all upfront ($479) | 68.98 + 0.63 = 69.61 | 3,132 | 3,732 – 4,332 | 46 – 53% |

Without the Frankfurt copies (the numbers in `decisions.md` §27.8) the On-Demand saving is 33–41%; with them it is 33–40%. Report 2, item 6 explains this change.

The slide-7 chart shows each AWS bar with Khalid's time at its **high** end (SAR 1,200), so the bar totals (5,363 and 4,896) are the least favourable case.

### 3.4 What a commitment saves against On-Demand (slide 7)

| Plan | Saves SAR / year | Share |
|---|---|---|
| 1-year, no upfront | 4,163 − 3,696 = 467 | 11% |
| 1-year, cheapest | 651 | 16% |
| 3-year, cheapest | 1,030 | 25% |

### 3.5 Cost of the On-Demand trial (slide 7: "at most SAR 117 extra")

From §27.8: On-Demand costs $10.37 a month more than the 1-year no-upfront plan in the UAE. 3 months × 10.37 × 3.75 = SAR 116.7 → **117**. The commitment it avoids guessing: ($12.26 + $20.00) × 12 = $387/year = SAR 1,452.

### 3.6 One extra server (slide 7: "$0.016/h")

t4g.micro $0.0102/h × 730 h = $7.45 + 8 GB disk $0.78 + one public IPv4 $3.65 = **$11.88 a month**, so $11.88 ÷ 730 = **$0.0163 per hour** while it runs.

### 3.7 Worst case (slide 7: "$128.12")

5 servers all month = $127.49 (§27.8: $91.88 + 3 extra servers $35.61) + DR $0.63 = **$128.12**.

### 3.8 Cost of downtime (slides 2, 7)

SAR 18,000 ÷ (2 days × 24 h) = **SAR 375 an hour** on peak nights (§3, §25). On ordinary days roughly a tenth of that, since traffic is a tenth (300 vs 3,000 visitors).

### 3.9 Uptime (slide 9)

- Last year: at least 48 hours down out of 8,760 → at most (8,760 − 48) ÷ 8,760 = **99.45%** ("at best" because other outages may have happened).
- Target 99.9% allows 8,760 × 0.001 = **8.76 hours** down a year. One whole-Region failure recovered within the 4-hour target still fits inside it.

### 3.10 The slide-7 chart

Bars are drawn to scale: 600 px for SAR 7,980, so 0.0752 px per riyal. Segments: 1,980 → 149 px; 6,000 → 451 px; 4,163 → 313 px; 3,696 → 278 px; 1,200 → 90 px. Colours (rust `#B4471E`, gold `#B8860B`, teal `#008C7E`) passed a colour-blindness and contrast check against the slide background; the gold is close to the 3:1 contrast floor, which is why every segment carries its number as text.

### 3.11 Starter data (slides 1, 2, 4)

From `store.sql`:

- **30 products, 60 orders**, total SAR 55,820, average order SAR 930, from 18 Feb to 15 Oct 2026.
- **15 countries:** Turkey 9, Kuwait 8, Pakistan 8, Egypt 5, Morocco 4, Bangladesh 4, Indonesia 4, United Kingdom 3, Malaysia 3, Lebanon 3, Senegal 3, India 2, Nigeria 2, Saudi Arabia 1, Jordan 1. So **59 of 60** came from abroad.
- **Hours:** orders fall in 22 of the 24 hours; **17 of 60** were placed between 00:00 and 05:59 (in the timestamps' own time zone, not stated in the file).
- **Months:** Feb 3, Mar 13, Apr 5, May 15, Jun 6, Jul 6, Aug 4, Sep 4, Oct 4. The two busiest months, March and May, are the Ramadan and Hajj months of 2026. Not on a slide; a good answer if a judge asks whether peaks are real.
- **For the adviser example on slide 5** (`genai/build_sample_input.py`, report day Saturday 17 Oct 2026, week 10–16 Oct; output in `genai/sample-input-2026-10-17.json`):
  - 39 of the 60 orders contain more than one product.
  - Strongest pair over the last 26 weeks: Bakhoor Rose (BKH-003) + electric burner (BKH-004), 2 orders together, **lift 10.5** ("10× more than chance" on the slide). Bakhoor Rose: 70 in stock, last sale 21 Jul.
  - Misbaha Prayer Beads (ACC-001): **0 sold in the last 12 weeks, 120 in stock**, last sale 28 Jun.
  - Royal Oud Blend (OUD-004): **5 sold in Ramadan 2026** (taken as 18 Feb – 19 Mar 2026), 7 in total, **12 in stock**; Ramadan 2027 starts about 16 weeks after the report day.
  - All-time (not the 26-week window) the strongest pair is Bakhoor Gift Tin + Misbaha (3 orders, lift 9.0); the slide uses the 26-week figure, as the adviser would.

### 3.12 GenAI adviser cost (slides 5 and 7: "about SAR 25 a year")

- Input per weekly run: system prompt about 2,000 tokens + the week's data about 5,000 tokens (the sample input is about 12,000 characters) = **about 7,000 tokens**.
- Output per run: the JSON answer about 1,500 tokens + thinking about 3,500 (always on for Opus 5.5, default effort medium) = **about 5,000 tokens**.
- Claude Opus 5.5 list price: 7,000 × $4/M = $0.028; 5,000 × $20/M = $0.100; **$0.128 a run**.
- 52 runs a year = $6.66 = **SAR 25 a year**. A retry or effort "high" could double it; still under SAR 50.
- Not inside the SAR 4,163 AWS total: slide 7's footer lists it as an extra, so the 33–40% saving is unchanged. With it included the low end would round to 32%.
- Price is Anthropic's list price; Bedrock's own price for Claude was not checked.

### 3.13 Khalid's time on AWS (slides 7, 9: "1 to 2 hours a month")

From §25 (provisional): alerts and the bill about 30 min a month (6 h/year); deploys and photo changes a few times a year at about 1 h each; the Region-failure practice run about 4 h a year; rare incidents 1–2 a year at about 2 h each. That is about 15–20 h a year, 1.3–1.7 h a month, inside the 1–2 h range (SAR 600–1,200).

### 3.14 Peak load (slides 3, 5: "under 1% CPU")

From §8, §10 and `docs/scaling-explainer.md` §7:

- 3,000 visitors × 10 pages = 30,000 requests a day; 20% of them in the busiest hour = 6,000 requests in one hour = **about 1.7 requests/s** for the whole store.
- At about 6 ms of CPU per request (the measured 2 ms × 3 for ARM and a network database, an assumption), that is about 10 ms of CPU per second. Shared by 2 servers with 2 vCPUs each, it is **about 0.3% average CPU per server** (the design report's model gives 0.26%; the scaling explainer rounds up to 0.5%). Either way, under 1%.
- The scale-up rule fires at 40% for 5 minutes, so it does not fire at 10×; that is intended (§27.5: the 2 always-on servers are sized to carry 10×, and the rule covers traffic far beyond the estimate).

---

## 4. Slide-by-slide source map

Slide titles follow the brief's 10-slide guide. Each slide has one key line under its title.

| Slide | Claim | Source | Label |
|---|---|---|---|
| 1 Team and project | Project name, tagline | My proposals (report 2) | new |
| 1 | Team SAM: Zineddine, Mazen, Shady, Yaseen | Your edit in the deck (Yacine → Yaseen on 4 Dec) | yours |
| 1 | 30 products, 60 orders, 15 countries | `store.sql` (3.11) | verified |
| 2 Problem definition | 2 days offline, SAR 18,000 lost | Brief | verified |
| 2 | 10× visitors in the last 10 nights | Brief (300 → 3,000 a day) | verified |
| 2 | 59/60 orders from abroad, many after midnight | 3.11 (17 of 60 between midnight and 6 AM) | verified |
| 2 | Weekly USB backup "when Khalid remembers" | Brief | verified |
| 2 | Second PC: same building and power line, manual switch at 2 AM | §9 (option E) and my wording | estimate |
| 3 Solution overview | "a third less a year" | 3.3 (33–40%) | calculated |
| 3 | Chain diagram and the 7 must-have chips | §1–§29 | decided |
| 4 Meet your customer | Abu Khalid, 52, owner, not technical, decides on cost and risk | Brief | verified |
| 4 | His goal, success, the Before / During / After journey and feelings | My illustration (report 2) | new |
| 5 Migration and resilience plan | Replatform; failure tiles; 15-minute move; daily backups kept 35 days, copied to Frankfurt | §7, §8, §9, §10 (7 Rs), §21, §23, §27.3 | decided / estimate |
| 5 | AI sales adviser: the three example points | 3.11 (adviser example) | verified data, example wording |
| 5 | Claude Opus 5.5 on Bedrock, sales totals only, about SAR 25 a year | 1.2; 3.12; §30 | verified / estimate |
| 6 AWS architecture | Diagram, including Amazon Bedrock | §1–§30; `docs/architecture.drawio` | decided |
| 6 | The 8 "X, not Y" lines | `docs/decision-record.md`; §30 for the adviser line | decided |
| 6 | NAT +$29 to $95 a month | §26 (US East prices) | verified |
| 7 Business case | 33–40% less; SAR 375 an hour | 3.3, 3.8 | calculated |
| 7 | Bars: 7,980; 4,163 + 1,200; 3,696 + 1,200 | 3.1, 3.3 | calculated |
| 7 | $89 a month all year; $3 a month with visitors; $0.016 an hour per extra server; −11% with a 1-year plan | 3.2, 3.4, 3.6 | calculated |
| 7 | AI adviser about SAR 25 a year (footer) | 3.12 | estimate |
| 8 Alignment with Saudi Vision 2030 | SME 20% → 35%; 16.9 M → 30 M Umrah pilgrims; Saudi Region announced for Dec 2026 | 1.2 | verified |
| 8 | "Cloud and AI skills stay local", "one reusable template" | My wording (report 2) | new |
| 9 Impact and results | 99.9% uptime, under 2.5 s page load | My targets (report 2); 3.9 | target |
| 9 | Minutes / 4 h recovery, 0 confirmed orders lost, −33 to −40%, 1–2 h of Khalid's time | §7, §8, §25, §27.3; 3.3, 3.13 | estimate / calculated |
| 9 | Adoption path | §5, §27.2, Ramadan 2027 projection; order and wording mine | projection |
| 10 Next steps and thank you | Phase 2 build order | Mine (report 2) | new |
| 10 | Later services; GenAI next | §4, §8, §9, §27.1, §12, §30 | decided |

---

## 5. How the deck was made, and how to edit it

- Built with the Slides artifact type: one HTML file per slide plus `deck.css` (colours and type sizes at the top as variables). Edit text directly in the browser at the link above, or edit the files in `deliverables/deck-source/project/` and ask me to republish.
- Fonts: Fraunces (headings), DM Sans (text), Amiri (the Arabic name on the cover). All are free Google fonts that travel into PowerPoint exports.
- The local PDF was rendered from the same files with headless Chromium. If you edit in the browser, export a fresh PDF from the deck page (Share › Export) rather than using the local PDF.
- Every slide was checked for overflow and text size (nothing under 24 px).
