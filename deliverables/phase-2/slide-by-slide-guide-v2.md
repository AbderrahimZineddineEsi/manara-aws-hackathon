# Dar Al-Oud, Always Open — Slide-by-Slide Presenter Guide (`Deck v2`)

**Deck:** [Dar-Al-Oud_Always-Open_Phase2_deck_v2.pdf](file:///home/zeno/Documents/work/Competitions/manara_hackathon/deliverables/phase-2/Dar-Al-Oud_Always-Open_Phase2_deck_v2.pdf) (5 slides · also pushed as the main deck in `aws-manarah-hackathon-official`)
**Purpose:** Quick visual checklist of **every card, screenshot, badge, and number** on each slide so the presenter never misses a detail while speaking to **Abu Khalid** and the judges.

> **Suggested Flow (6 min + 2 min Q&A):** Slide 1 (`0:00–0:30`) → Live Store + Stop-a-Server Demo (`0:30–2:30`) → Slide 2 (`2:30–3:15`) → Slide 3 (`3:15–4:45`) → Slide 4 (`4:45–5:30`) → Slide 5 (`5:30–6:00`). *(Slide 3 and Slide 4 can be swapped if you prefer following Brief p. 14's exact order.)*

---

## Slide 1 — Cover: *Dar Al-Oud, Always Open*

**Goal of this slide:** Hook Abu Khalid in 30 seconds — state the old pain (`18,000 SAR` lost in a 2-day Ramadan power cut + Khalid's `10 h/mo` manual USB backups) and show 4 proven headline outcomes before switching to the live demo.

| Element on Slide | What It Shows | Key Point to Mention |
|---|---|---|
| **Top-Right Live Pill** | `https://d3tpjv12mjgmtd.cloudfront.net` (green live dot) | The real store is live right now over HTTPS — not a mockup. |
| **Brand & Tagline** | `دار العود — Dar Al-Oud, Always Open` · *"without changing one line of store code"* | Zero rewrite of the existing Flask store (`dar-al-oud-store/app.py` untouched). |
| **KPI 1 — `100 / 100`** | Worldwide Speed (`0.3 s` desktop · `1.0 s` mobile Slow 4G · Google PageSpeed) | Beats the `< 2.5 s` target even on slow international mobile networks. |
| **KPI 2 — `0 Lost Orders`** | Live Server Stop (`19–22 s` auto switch · `83/83 HTTP 200` · Order `#69` mid-outage) | Stopping a live server keeps the cart intact and completes orders. |
| **KPI 3 — `53,137 req`** | Ramadan Peak Test (`0` errors / `0.00%` · auto-scaled `2 → 3 → 2` in `7 min 33 s`) | Proves the store handles Ramadan 10× rushes automatically, then shrinks to save money. |
| **KPI 4 — `33–46% Less`** | Lower Yearly Cost (`4,763–5,363 SAR/yr` On-Demand · `4,296–4,896` on 1-yr plan) | Cheaper than today's `7,980 SAR/yr` office PC from day one. |

---

## Slide 2 — Live Proof Built for Abu Khalid *(3 Proof Cards + Bottom Assurance Strip)*

**Goal of this slide:** Zero engineering clutter — show Abu Khalid **three red-annotated live AWS proofs** that his store stays fast, stays open when hardware dies, and scales for Ramadan automatically.

| Element on Slide | What It Shows | Key Point to Mention |
|---|---|---|
| **Card 1 — Worldwide Speed (`100 / 100 Mobile 4G`)** | Annotated **Google PageSpeed Insights** screenshot (`100` Perf, `100` Best Practices, `1.0 s` LCP on Slow 4G throttling, `0.9 s` FCP, `0 ms` TBT, `0` CLS) | Product photos live in private S3 behind global CloudFront edge servers near Egypt, Turkey, and Indonesia (`0.3 s` desktop / `1.0 s` Slow 4G). |
| **Card 2 — Live Server Stop (`0 Lost Orders`)** | Annotated **continuous probe terminal**: top red box = `100% HTTP 200` on surviving node `ip-10-0-47-88`; bottom red box = brand-new EC2 `ip-10-0-4-221` joining ALB at `02:24:08` | After a ~22 s ALB drain (tuned from 75 s default), surviving AZ served `83/83 HTTP 200`, **Order `#69` (`SAR 450`)** checked out mid-outage, and ASG restored 2-node capacity in **`2 min 27 s`**. |
| **Card 3 — Ramadan 10× Rush (`2 → 3 → 2 Auto`)** | Annotated **`load_test.py` terminal**: red box across all 18 windows showing `0` errors + steady `~182 req/s` & `~439 ms`; bottom red box = `53,137 HTTP 200 · 186.1 req/s` | Sustained 80-worker surge pushed CPU to `93%`, launched a 3rd server in a 3rd AZ automatically, then shut it down in **`7 min 33 s`** once calm so Abu Khalid stops paying. |
| **Bottom Strip — Item 1** | **Zero Code Changes** | Exact existing Flask store, all 30 products, and 60 past orders migrated intact. |
| **Bottom Strip — Item 2** | **2-Zone Synced Database** | Multi-AZ RDS MySQL fails over automatically at 2 AM + 35-day daily backups (replaces USB sticks). |
| **Bottom Strip — Item 3** | **Auto Photo Refresh** | Khalid uploads a photo to S3 → Lambda invalidates CloudFront automatically in `~5 s`. |
| **Bottom Strip — Item 4** | **Frankfurt Disaster Copy** | Photos (S3 CRR) + RDS backups copied to Frankfurt for **`$0.63/mo`** (`4-hour` rebuild guide). |

> **Honesty cue if asked about `99.9%` uptime:** State openly that `99.9%` is our **architecture target** (not a 12-month claim), backed live by Multi-AZ RDS, 3-AZ Auto Scaling, `19–22 s` failover, and global CloudFront outage alerting.

---

## Slide 3 — Abu Khalid's Business Case *(Financial Depth + Live Budget Guardrails)*

**Goal of this slide:** Answer every single financial question Abu Khalid or a judge could ask — yearly savings, out-of-pocket cash reality, smart payment strategy, why UAE across 4 Regions, worst-case cap, and live budget guardrails.

### Left Column — Yearly Cost Chart & Two Honesty Callouts
| Element on Slide | What It Shows | Key Point to Mention |
|---|---|---|
| **Top-Right Link** | `AWS UAE Calculator ↗` | Every number comes directly from our shareable AWS Pricing Calculator estimate (`me-central-1` + Frankfurt DR). |
| **Bar 1 — Today (`7,980 SAR/yr`)** | `1,980` (PC `1,500` + Power `480`) + `6,000` (Khalid `10 h/mo × 50 SAR`) | Current office PC baseline. Shop internet (`350 SAR/mo`) is **excluded from both sides** because the physical Madinah store keeps internet either way. |
| **Bar 2 — AWS On-Demand (`5,363` / `4,763` at 1 h/mo)** | `4,163` (AWS UAE `$91.88` + Frankfurt DR `$0.63`) + `1,200` (Khalid `2 h/mo`; `600` at `1 h/mo`) | **33–40% lower** from day one with `$0` upfront and `$0` lock-in. |
| **Bar 3 — AWS 1-Year Plan (`4,896` / `4,296` at 1 h/mo)** | `3,696` (AWS UAE 1-Yr No Upfront `$81.51` + DR `$0.63`) + `1,200` (`600` at `1 h/mo`) | **39–46% lower** once Abu Khalid commits after seeing 1 real Ramadan. |
| **Callout 1 — Removed Outage Risk** | Last Ramadan's 2-day outage lost **`~18,000 SAR`** (`~375 SAR/hr`) | Shown **separately** as protected risk — never padded into operating savings. |
| **Callout 2 — Out-of-Pocket Cash Check** | Only **`+1,716–2,183 SAR/yr`** more cash than PC + electricity | Answers *"what if Khalid's time isn't paid in cash?"* — one Ramadan outage costs **>8×** that extra cash, and Khalid gets 8–9 hours/month back. |

### Right Column — 3 Financial Strategy Boxes
| Element on Slide | What It Shows | Key Point to Mention |
|---|---|---|
| **Box 1 — Start, Then Commit (`8:1 Downside Protection`)** | **Months 1–3 On-Demand** (`$0` upfront, max **`SAR 117`** extra through Ramadan) → **Month 4+ 1-Year Plan** (`$82.14/mo`, saves **`SAR 467–651/yr`**) | Don't lock `SAR 1,452` on day one before measuring real Ramadan traffic — paying at most `SAR 117` to wait 3 months gives 8:1 downside protection. |
| **Box 2 — 4 Priced Regions (+ Saudi Roadmap)** | `US East $79.27` (far + CloudFront alarm risk) · `Bahrain $91.25` (no RDS backup copy → No DR) · **`UAE $92.51` (Chosen + Frankfurt DR)** · `AWS Saudi Arabia` (Dec 2026 Next Step) | UAE costs just `+$12.61/mo` over US East (`SAR 568/yr`) for low latency + working Frankfurt DR; Saudi Region is the next home once GA. |
| **Box 3 — What Runs 24/7 vs. Scales (`68% Under $400 Cap`)** | **`$92.51/mo`** Always-On · **`~$3/mo`** Ramadan Peaks (`$0.016/hr`) · **`$128.12/mo`** 5-Server Max Cap | Even if all 5 max servers ran non-stop all month (`$128.12`), the bill stays **68% below** the `$400/mo` ceiling. |

### Bottom Strip & Footer
| Element on Slide | What It Shows | Key Point to Mention |
|---|---|---|
| **Bottom Strip — Live AWS Budgets** | Annotated live screenshot: `$30/mo` sandbox cap, 4 Actual alerts (`20/50/80/100%`), `Healthy / OK`, **`$0.00` used** | Production alerts email Abu Khalid & Khalid at **`$105`** (~80% forecast/actual) and **`$129`** (100% ceiling, DR included) + a **15-min scaling alarm** catches spikes fast. |
| **Footer Note** | Live RAM proof (`465/916 MiB`) confirmed `t4g.micro` floor · GenAI `~25 SAR/yr` | Empirically ruled out `512 MiB` `t4g.nano` (would OOM-crash); GenAI costs less than 7 USD/yr. |

---

## Slide 4 — GenAI, Responsible AI & Saudi PDPL

**Goal of this slide:** Show two working, practical Bedrock features — both strictly controlled by Responsible AI guardrails, human-in-the-loop sign-off, and hard database-level Saudi PDPL isolation.

| Element on Slide | What It Shows | Key Point to Mention |
|---|---|---|
| **Left Card — Weekly Arabic Sales Adviser (`~25 SAR/yr`)** | Annotated real Arabic email delivered via SNS (`Nova Pro + Guardrail v3`) from starter orders (`2026-10-10..16`) with red callout on **`15%` discount cap + owner approval** | Spotted two real gift bundles (`10.5×` & `9.3×` paired buys) and 2 slow movers with a `15%` cap + margin check. **Suggests only — Abu Khalid decides; nothing changes automatically.** |
| **Right Card (Top) — 8-Language Catalog (`210 Live`)** | Annotated live `/product/16` (Ajwa Dates 1kg) showing Arabic RTL description + 8 language links (`English, العربية, Bahasa Indonesia, Melayu, Türkçe, اردو, বাংলা, Français`) | **210 human-reviewed descriptions** (`30 × 7` generated langs), `0` placeholders, **`0` edits to `app.py`**, and `0 MB` idle server RAM (on-demand CLI). |
| **Right Card (Bottom) — Bedrock Guardrail `v3` (`3/3 Blocked`)** | Annotated CloudShell output showing `dar-al-oud-guardrail (jn74ox9yyf20) v3` returning **`GUARDRAIL_INTERVENED`** on Medical claim, Fake urgency, and Customer PII | Empirically tuned `v1 → v3` on all 30 real products so authentic Arabic names (*دهن عود هندي*, *مسك الطهارة*) pass cleanly while harmful/fake/PII content is blocked. |
| **Bottom Teal Bar — Saudi PDPL** | Hard DB-layer PII isolation (**MySQL Error `1142`** on raw `orders`) + Bedrock no-training + **SDAIA SCCs + TRA** → **AWS Saudi Arabia Region** | Zero customer names or emails ever reach AI (`adviser` user can read only the de-identified `adviser_orders` view). Full Article 29 compliance today + roadmap to Saudi Region once live. |
| **Footer Note** | Planned Prod: **Claude Opus 5.5** · Live Sandbox: **Nova Pro + Guardrail `v3`** | Be upfront: sandbox used first-party Nova Pro because Anthropic Marketplace forms were blocked in sandbox. |

---

## Slide 5 — Safe by Default, Easy for Khalid, Built to Grow in Madinah *(Closing)*

**Goal of this slide:** Leave Abu Khalid and the judges with 4 crisp operational & security guarantees plus instant links to verify everything.

| Element on Slide | What It Shows | Key Point to Mention |
|---|---|---|
| **Pillar 01 — Protection (`Zero SSH · Zero 0.0.0.0/0`)** | Locked KMS-encrypted RDS, 35-day daily backups, 6 SSM `SecureString`s, direct ALB bypass blocked | Database is unreachable from the internet; zero passwords in Git; zero port 22 (audited Session Manager only). |
| **Pillar 02 — Handover & Recovery (`15-Min Move · 4-Hr DR`)** | Rehearsed 15-minute migration + rollback + Frankfurt rebuild guide (`$0.63/mo`) | Clean off-season cutover using `mysqldump` (`16 KB` DB) + full written runbook if an entire Region ever fails. |
| **Pillar 03 — Calm Operations (`4 Role-Separated Alerts`)** | Owner gets order emails (`<60 s`), weekly advice & critical outages only; Khalid works `1–2 h/mo` | Eliminates alert fatigue for Abu Khalid and saves Khalid `8–9 hours` every month. |
| **Pillar 04 — Impact (`Saudi Vision 2030`)** | Repeatable cloud blueprint for Madinah family shops serving global pilgrims | Directly supports SME digital transformation & pilgrim experience — ready for AWS Saudi Arabia Region. |
| **Closing Bar — Links** | Team SAM · Live Store (`d3tpjv12mjgmtd.cloudfront.net`) · Official Juries GitHub (`aws-manarah-hackathon-official`) · UAE Calculator | Point judges to the official GitHub repo where all PDFs, 16 annotated evidences, and deployment scripts are organized cleanly. |

---

## 5 Things Not to Mix Up on Stage (Quick Safety Check)

1. **Planned vs. Deployed Region & Model:** Planned production = **UAE (`me-central-1`) + Frankfurt DR + `t4g.micro`/`db.t4g.micro` + Claude Opus 5.5**. Live hackathon sandbox = **N. Virginia (`us-east-1`) + `t3.micro`/`db.t3.micro` + Amazon Nova Pro**.
2. **`99.9%` Uptime:** Always frame as our **architecture target** backed by live mechanisms (Multi-AZ, 3-AZ ASG, `19–22 s` failover, CloudFront alarm) — while **`< 2.5 s` speed (`0.3 s` / `1.0 s`)** and **`0` lost orders (`Order #69`)** are **proven live**.
3. **Outage Loss (`18,000 SAR`):** Never add it into yearly operating savings — keep it strictly separate as **protected risk**.
4. **Budget Alerts:** Production UAE alerts (DR included) are **`$105`** (~80% forecast/actual) and **`$129`** (100% ceiling); sandbox live budget is **`$30`** (`$0.00` used inside `$40` freeze cap).
5. **RAM Proof (`465 / 916 MiB`):** Web-only was `394 MiB`; all 3 `Procfile` processes together use **`465 MiB`** — that's why `512 MiB` `t4g.nano` was empirically ruled out!
