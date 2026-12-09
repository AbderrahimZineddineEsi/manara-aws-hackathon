# Team SAM Handover — Dar Al-Oud, Always Open (Phase 2 Final Prep)

Public, repo-safe handover for **Team SAM** (Zineddine, Mazen, Shady, Yaseen) and any AI assistant helping Yaseen prepare for the **Manara Cloud Computing Hackathon (Al-Madinah)** final live demo and judging Q&A.

- **Official Public Juries GitHub Repo:** **`https://github.com/AbderrahimZineddineEsi/aws-manarah-hackathon-official`**
- **Private Team Workspace Repo:** `https://github.com/AbderrahimZineddineEsi/manara-aws-hackathon`
- **Live HTTPS Store (`us-east-1` sandbox):** **`https://d3tpjv12mjgmtd.cloudfront.net`**
- **Live 8-Language Product Page:** **`https://d3tpjv12mjgmtd.cloudfront.net/product/16`**
- **AWS UAE Pricing Calculator Estimate:** [`https://calculator.aws/#/estimate?id=c08faf90976b8645a6999c510fe9a1a96d0c1f35`](https://calculator.aws/#/estimate?id=c08faf90976b8645a6999c510fe9a1a96d0c1f35)

> **Quick-Start Prompt for Yaseen's AI Assistant:**
> ```text
> Read HANDOFF.md, then drill me using docs/jury-qa.md (or docs/jury-qa-ar.md) and rehearse deliverables/phase-2/demo-script-6min-ar.md
> ```

---

## 1. Complete Phase 2 Deliverables (Ready for Judging)

| Deliverable | Path / Link | Purpose |
|---|---|---|
| **Phase 2 Slide Deck `v2` (5 Slides — Abu Khalid Edition)** | `deliverables/phase-2/Dar-Al-Oud_Always-Open_Phase2_deck_v2.pdf` (source: `deliverables/phase-2/deck-source-v2/index.html`; also pushed as the main deck in `aws-manarah-hackathon-official`; v1 kept at `Dar-Al-Oud_Always-Open_Phase2_deck.pdf`) | 5 upgraded Abu Khalid slides with 3 large red-annotated live proof cards on Slide 2, full Start-Then-Commit + 4-Region Business Case on Slide 3, annotated GenAI/Guardrail v3 + MySQL `1142` PDPL on Slide 4, and verified trust badges on Slide 5 |
| **Slide-by-Slide Presenter Guides (`v2`, EN & AR)** | `deliverables/phase-2/slide-by-slide-guide-v2.md` · `deliverables/phase-2/slide-by-slide-guide-v2-ar.md` | Card-by-card breakdown of every visual, number, and callout on Slides 1–5 so the presenter never misses a detail |
| **Business Case Financial Report (4-Page PDF & HTML)** | `deliverables/phase-2/business-case.pdf` · `deliverables/phase-2/business-case.html` · [UAE Calculator Link](https://calculator.aws/#/estimate?id=c08faf90976b8645a6999c510fe9a1a96d0c1f35) | Today (`7,980 SAR/yr`) vs. AWS On-Demand (`4,763–5,363`) & 1-Yr Plan (`4,296–4,896`), 4-Region scorecard, 1–12 mo Start-Then-Commit sensitivity, what-if trade-offs, and live RAM/budget proofs |
| **Architecture Decision Record + 16 Live Evidences (8-Page PDF)** | `deliverables/phase-2/decision-record.pdf` · `deliverables/phase-2/decision-record.html` · `docs/decision-record.md` | All 22 AWS decisions cross-linked to 16 tightly cropped, red-annotated live AWS screenshots (`deliverables/phase-2/evidence-assets/`) |
| **Live Verification & Scenarios Dossier (6-Page PDF, HTML & MD)** | `deliverables/phase-2/live-verification-and-scenarios.pdf` · `deliverables/phase-2/live-verification-and-scenarios.html` · `deliverables/phase-2/live-verification-and-scenarios.md` | Clickable 10-scenario quick-jump directory (`S1–S10`) with timestamps and red-annotated proofs across failover, load test (`53,137 req`), PageSpeed (`100/100`), GenAI/Guardrails `v3`, security & cost |
| **6-Minute Live Demo & Q&A Scripts (EN & AR)** | `deliverables/phase-2/demo-script-6min.md` · `deliverables/phase-2/demo-script-6min-ar.md` | Minute-by-minute 6-minute stage demo choreography + 2-minute Q&A pitch scripts in English and Arabic |
| **Jury Q&A Flashcards (EN & AR)** | `docs/jury-qa.md` · `docs/jury-qa-ar.md` | Simplified English and Arabic Q&A flashcards covering architecture trade-offs, cost, security, PDPL, and GenAI |
| **Architecture Diagram** | `deliverables/phase-2/architecture.png` · `deliverables/phase-2/architecture.pdf` · `docs/architecture.drawio` | Deliverable UAE production + Frankfurt DR + sandbox-verified diagram |
| **DR, Cutover & Cleanup Runbook** | `docs/dr-runbook.md` | Frankfurt 4-hour RTO DR guide, 15-minute cutover guide, sandbox RDS snapshot-restore drill, and safe `id > 60` test-order cleanup script |

---

## 2. Pre-Judging Checklist & Optional Morning Bonuses

1. **Required right before judging — Clean Test Orders (`id > 60`):** Run the safe cleanup script in `docs/dr-runbook.md` Part 3 (deletes `id > 60` from `order_items`, `notified_orders`, and `orders`, restores stock, and keeps all 210 `product_descriptions` rows intact). **NEVER run `load_data.py --yes` on the live RDS instance.**
2. **Optional 10-min Bonus — RDS Snapshot Restore Drill (`docs/dr-runbook.md` §1.6):** Take a manual snapshot of `dar-al-oud-db`, restore it to a temporary `db.t3.micro`, verify row counts `(30 products, 60+ orders, 210 descriptions)`, record the elapsed restore time, and delete the temporary instance immediately (`< $0.01`).
3. **Optional 2-min Bonus — 60-Second Backup Demo Clip (Brief p. 14):** Record a quick local video of storefront browsing + 8-language switching + checkout on the presenting laptop as venue Wi-Fi insurance. (The Stop-a-Server failure test must still be run live.)
4. **Optional 1-min Polish — Slide 5 Public Contact Email:** Replace `team-sam@manara-hackathon` in `deliverables/phase-2/deck-source/index.html` with a monitored public team email if desired, then re-render with `uv run --offline --with playwright python3 deliverables/phase-2/deck-source/build_pdf.py`.

---

## 3. Project Context & Hard Constraints

- **Business scenario:** Migrate **Dar Al-Oud** (`دار العود`), a family oud, perfume, and dates shop near Al-Masjid an-Nabawi (59 of 60 orders come from abroad), from a single back-office PC with manual USB backups to AWS.
- **Stakeholders:**
  - **Abu Khalid** (52, non-technical owner): decides on cost, uptime, zero lost orders, and risk. Always lead with business impact before AWS service names.
  - **Khalid** (nephew, part-time maintainer): needs low monthly effort (1–2 hours/month), safe deploys, and technical alerts without waking Abu Khalid for routine issues.
- **Scoring weights (100 pts):** Architecture choices & trade-offs **30** (tie-breaker), Working migration **25**, Business case **15**, Security **15**, Should-have + Stretch + GenAI **10**, Presentation & Q&A **5** (hint cards cost `-2` each).
- **Hard constraints:**
  1. **Zero edits to starter store code:** `dar-al-oud-store/app.py`, `templates/`, `static/`, `store.sql`, and `load_data.py` must remain completely untouched. Configuration and sidecar deployment only.
  2. **Allowed AWS service menu only:** EC2, EC2 Auto Scaling, Elastic Beanstalk, Lightsail, Lambda, VPC (subnets, security groups), ELB, CloudFront, S3, EBS, EFS, RDS (MySQL), DynamoDB, DMS, IAM, Systems Manager (Session Manager, Parameter Store), CloudWatch, SNS, Pricing Calculator, Budgets, Cost Explorer, and Bedrock (optional bonus).
     - **Explicitly NOT allowed:** Route 53, ACM, Secrets Manager, SES, CloudFormation/CDK (direct use), API Gateway, Aurora, EventBridge, WAF, OpenSearch.
  3. **No credentials in Git:** Zero passwords, access keys, SSM values, personal emails, or private SSO URLs in code, commits, or docs.

---

## 4. Current Stage: Phase 2 Live AWS Deployment COMPLETE (Steps 1–9 Done)

### What Is Live & Verified in the Sandbox (`us-east-1`, `t3.micro`, `db.t3.micro`)

| Layer | Live Sandbox Implementation | Verified State |
|---|---|---|
| **Network & Firewalls** | Custom 3-AZ VPC (`dar-al-oud-vpc`, `10.0.0.0/16`), 3 public + 3 private subnets, `0` NAT gateways, `0` VPC endpoints. 3 tight Security Groups (`alb-sg`, `app-sg`, `db-sg`), SG-to-SG rules, **no SSH / no port 22**. | Live & verified |
| **Database** | Multi-AZ RDS MySQL `8.4.11` (`dar-al-oud-db`, `db.t3.micro`, `20 GiB gp3`, encrypted, `Publicly accessible = No`, 35-day automated backups) in private subnets. 3 least-privilege MySQL users (`store`, `notifier`, `adviser`) + PII-free `adviser_orders` SQL view. | Live; `adviser` reads `adviser_orders` and gets MySQL error `1142` (`SELECT command denied to user 'adviser' for table 'orders'`) |
| **Edge, HTTPS & Media** | Private S3 bucket (`dar-al-oud-photos-sam`, 30 JPEGs in `images/`, `Cache-Control: max-age=3600`, Versioning ON, OAC) + CloudFront HTTPS (`E12CBJC0IFDDSY`) + locked ALB (`X-Origin-Verify` secret header + CloudFront managed prefix list + default `403` rule). | Live; direct ALB access returns `403`; cookies/query strings/Basic Auth forwarded |
| **Compute & Deploy** | Elastic Beanstalk (`Dar-al-oud-sam-env`, bundle **`v3.1`**, Python 3.12 on AL2023, Min `2` / Max `5` across 3 AZs, scale up `>40%` CPU for 5 min / down `<20%`, `10 s` shallow `/health` check). 3 `Procfile` processes: `web` (5 Gunicorn workers), `notifier`, `adviser`. Secrets injected via SSM Parameter Store (`SecureString`). | Live; zero-downtime rolling deploys verified (`v1 → v2 → v3.1`) |
| **Monitoring, Alerts & Budget** | **5 CloudWatch alarms** (`healthy-hosts-zero`, `cloudfront-5xx-store-down` `>=75%` for 2×5 min, `alb-5xx-errors`, `scaling-above-2` for 15 min, `photo-lambda-errors`) + RDS Event Subscription (`availability`, `failover`, `failure`) + **4 role-separated SNS topics** (`critical`, `ops`, `orders`, `adviser`) + **`$30` sandbox budget** (Actual alerts at 20%/50%/80%/100%). | Live; order email arrives within 60 s with zero duplicates |
| **Photo Auto-Refresh** | Lambda (`dar-al-oud-cloudfront-invalidate`, outside VPC) triggered by S3 `images/` uploads to invalidate updated product photo paths on CloudFront automatically. | Live; `/images/acc-001.jpg` invalidation verified in ~5 s |
| **GenAI & Responsible AI** | **Amazon Nova Pro** (`us.amazon.nova-pro-v1:0`) + managed **Bedrock Guardrail** `dar-al-oud-guardrail` (`jn74ox9yyf20`), empirically tuned **`v1 → v3`** after catching real Arabic false positives on `دهن عود هندي` (PII Name filter) and `مسك الطهارة` (`ReligiousRewardClaims` denied topic) while retaining Harmful Content, Prompt Attack (High), Profanity, `MedicalHealthClaims`, `FakeUrgencyOrAutoChanges`, and PII (`Email`, `Phone`, `Address`). | Live; `GUARDRAIL_INTERVENED` verified on health claims, fake urgency, and customer PII |
| **GenAI Outputs** | 1) **Weekly Arabic AI Sales Adviser (`adviser.py`):** generated a real Arabic email from starter data (`2026-10-10` to `2026-10-16`) delivered via `dar-al-oud-adviser` SNS topic.<br>2) **7-Language Descriptions (`translate_products.py`):** generated, human-reviewed (`0` placeholders), and loaded **210 descriptions** (30 products × 7 languages) into RDS `product_descriptions`. | Live; 8 languages active on `/product/16` with zero edits to `app.py` |

### Verified Live Metrics & Production Cost Summary

| Metric | Measured / Verified Value | Source / Context |
|---|---|---|
| **PageSpeed Insights (Desktop)** | Performance **`100/100`** · Best Practices **`100/100`** · **`LCP 0.3 s`** | Live test on `https://d3tpjv12mjgmtd.cloudfront.net` (`< 2.5 s` target proven) |
| **PageSpeed Insights (Mobile Slow 4G)** | Performance **`100/100`** · Best Practices **`100/100`** · **`LCP 1.0 s`** (`FCP 0.9 s`, `TBT 0 ms`, `CLS 0`) | Live [PageSpeed Mobile report](https://pagespeed.web.dev/analysis/https-d3tpjv12mjgmtd-cloudfront-net/wy4fof14q8fvw2n3o9h6v5?form_factor=mobile) (`< 2.5 s` target proven) |
| **Auto Scaling Load Test (`2 → 3 → 2`)** | **`53,137` requests in `285.5 s`** (`186.1 req/s`, **`0` errors = `0.00%`**) · CPU `0.79% → 93.41%` · full cycle **`7 min 33 s`** | `deploy/load_test.py` scaled `2 → 3` automatically above 40% CPU and shrank back to `2` once calm |
| **Stop-a-Server Failover (Runs 1–3)** | Run 1: `31 s` ALB drain · Run 2: **`19 s` ALB drain / `76 s` (`1 min 16 s`)** replacement · Run 3: **`~22 s` ALB drain**, **`83/83` consecutive `HTTP 200`**, **Order `#69` (`SAR 450`)** placed mid-outage, full 2-server recovery in **`2 min 27 s`** | **`0` lost orders proven**, shopping cart intact across server switch (full Run 3 log in `deliverables/phase-2/live-verification-and-scenarios.md`) |
| **Live Server RAM (`t3.micro`)** | Web-only baseline: `394 / 916 MiB` · **All 3 `Procfile` processes (`web` + `notifier` + `adviser`): `465 / 916 MiB` used** (`303 MiB` available, `0` swap) | `free -m` on live EC2 — empirically proves a `512 MiB` `t4g.nano` would OOM-kill |
| **MySQL Hard PII Isolation** | `adviser` reads `adviser_orders` view cleanly; direct `SELECT` on `orders` fails with MySQL error **`1142`** (`SELECT command denied to user 'adviser' for table 'orders'`) | Verified live over Session Manager |
| **Production Monthly Cost (UAE + DR)** | **`$106–$119/mo`** total (**`4,763–5,363 SAR/yr`** incl. Khalid's 1–2 h/mo) | **>70% under `$400/mo` cap**; `33–40%` below today's `7,980 SAR/yr` PC cost (raw AWS bill On-Demand: `~$92.51/mo` = `4,163 SAR/yr` incl. `$0.63/mo` Frankfurt DR; `3,696 SAR/yr` on 1-yr plan) |

### Honest Answer on `99.9%` Uptime vs. Proven Targets (Critical for Q&A)

- **Proven live right now:**
  - **`< 2.5 s` page load:** Desktop `LCP 0.3 s` and Mobile Slow 4G `LCP 1.0 s` (`100/100` on both).
  - **`0` lost orders:** Order `#69` (`SAR 450`) placed mid-outage during Run 3 with cart intact, backed by Multi-AZ synchronous RDS MySQL.
- **Target (cannot be proven in 48 hours):**
  - **`99.9%` annual uptime** (`≤ 8.76 hours/year` of downtime) cannot be mathematically measured over a 2-day hackathon. State this openly as our **operational target**, supported by proven live mechanisms: Multi-AZ synchronous RDS, 3-AZ self-healing Auto Scaling (`19–22 s` ALB drain, `83/83` consecutive `HTTP 200` on surviving AZ), `0.00%` error rate across `53,137` load-test requests, and a global CloudFront `5xxErrorRate >= 75%` alarm.

### Sandbox vs. Production Differences (Do Not Mix Up in Q&A)

| Setting | Live Sandbox (`us-east-1`) | Recommended Production (`me-central-1`) |
|---|---|---|
| **Primary Region** | US East (`us-east-1`, organizer-assigned) | UAE (`me-central-1`), closer to KSA/Egypt/Turkey/Indonesia and supports RDS backup replication to Frankfurt |
| **Saudi Region Roadmap** | N/A | **AWS Saudi Arabia Region** (announced for Dec 2026, not yet live) — target future home for full in-Kingdom data residency |
| **EC2 Instances** | `t3.micro` (sandbox restriction) | `t4g.micro` (`t3.micro` documented fallback) |
| **RDS MySQL** | `db.t3.micro` Multi-AZ, deletion protection OFF (for cleanup) | `db.t4g.micro` Multi-AZ, deletion protection ON |
| **Disaster Recovery** | Single-Region sandbox (second Region blocked); documented runbook | Frankfurt (`eu-central-1`): S3 Cross-Region Replication + replicated RDS backups (`$0.63/mo`), 4-hour rebuild target |
| **Bedrock Model** | Amazon Nova Pro (`us.amazon.nova-pro-v1:0`, unlocked first-party AWS model, no Marketplace form) | Claude Opus 5.5 (`global.anthropic.claude-opus-5-5`) or Amazon Nova Pro in-Region |
| **Budget Alerts** | `$30` monthly budget (`Actual` alerts at 20%/50%/80%/100%; account freezes at `$40`) | `$104–$105` (`Forecast`/`Actual`) and `$128–$129` (`Actual`), well below `$400/mo` cap |

---

## 5. Phase 1 Jury Feedback (J1–J10) Tracker — All 10 Addressed

| ID | Jury Feedback Item | Status | Notes |
|---|---|---|---|
| **J1** | Second AI feature: product descriptions in 7 languages (Stretch #5) | **Done** | 210 descriptions live across `ar, id, ms, tr, ur, bn, fr` (8 languages total on `/product/16`), zero `app.py` edits |
| **J2** | Bedrock Guardrails on customer-facing text **and** adviser output | **Done** | `dar-al-oud-guardrail` (`jn74ox9yyf20`) tuned `v1 → v3`; `GUARDRAIL_INTERVENED` verified live |
| **J3** | Bedrock Knowledge Base if content grows | **Done (documented)** | 30 SKUs (`~12 KB`) fit cleanly in prompt; OpenSearch Serverless vector store is blocked in sandbox and unnecessary overhead today; documented as Phase 2+ growth path |
| **J4** | Explicit Saudi PDPL note for sales/order data | **Done (documented)** | Hard MySQL PII isolation (`adviser` denied on `orders` with error `1142`), zero model-provider access, honest cross-border framing (PDPL Article 29, SDAIA SCCs + TRA), roadmap to AWS Saudi Region |
| **J5** | Rehearsed 15-minute cutover | **Done (runbook)** | Complete T+0 to T+15 cutover & rollback guide in `docs/dr-runbook.md` Part 2 (and `docs/decisions.md` §23) |
| **J6** | Live stop-a-server test | **Done & rehearsed** | Run 2: `19 s` ALB drain / `76 s` replacement; Run 3: `~22 s` drain, `83/83` `HTTP 200`, Order `#69` (`SAR 450`) mid-outage, `0` lost orders, `2 min 27 s` full recovery |
| **J7** | Region-failure DR drill | **Done (runbook + optional drill)** | Full Frankfurt 4h RTO rebuild runbook + optional 10-min single-Region sandbox RDS snapshot-restore drill in `docs/dr-runbook.md` Part 1 |
| **J8** | Real adviser email generated from starter data | **Done** | Real Arabic email from Nova Pro + Guardrail (`2026-10-10` to `2026-10-16`) delivered via SNS and shown on Slide 4 |
| **J9** | Prove 99.9%, 0 lost orders, `<2.5 s` load time live | **Done** | Proven live: Desktop `100/100` (`LCP 0.3 s`), Mobile Slow 4G `100/100` (`LCP 1.0 s`), Order `#69` placed mid-outage (`0` lost orders), `53,137` load-test requests (`0` errors). `99.9%` framed honestly as target backed by Multi-AZ + 3-AZ ASG + CloudFront 5xx alarm |
| **J10** | Fill GitHub link and team email on closing slide | **Done** | Official public juries GitHub link (`https://github.com/AbderrahimZineddineEsi/aws-manarah-hackathon-official`) live and clickable on Slide 5 (team email optional polish) |

---

## 6. Complete Repository File Map

| Path | Purpose |
|---|---|
| `HANDOFF.md` | This file — Phase 2 handover, official repo links, verified metrics, deliverables table, pre-judging checklist, and AI prep guide |
| `README.md` | Public repository overview, live URL, deliverables links, and verified architecture summary |
| `deliverables/phase-2/` | Final Phase 2 deck PDF + HTML source, 6-min demo scripts (`demo-script-6min.md` & `demo-script-6min-ar.md`), 44-screenshot `live-verification-and-scenarios.md`, `architecture.png`/`.pdf`, and `decision-record.pdf` |
| `docs/jury-qa.md` · `docs/jury-qa-ar.md` | Simplified English & Arabic Jury Q&A flashcards with verified numbers and trade-off defenses |
| `docs/decision-record.md` | Deliverable one-row-per-service architecture decision table (chosen vs. rejected + costs) |
| `docs/decisions.md` | Authoritative deep-dive log (§1–§32) for every technical, cost, security, GenAI, PDPL, and live Phase 2 verification decision |
| `docs/dr-runbook.md` | Written Frankfurt cross-Region DR runbook (4h RTO), 15-minute migration cutover guide, sandbox RDS restore drill, and safe `id > 60` test-order cleanup script |
| `docs/deployment-guide.md` | Live sandbox resource registry, Steps 1–9 build log, verification proofs, and stage failure-test choreography |
| `docs/architecture.drawio` | Editable architecture diagram source (VPC, 3 AZs, CloudFront/S3/ALB, RDS Multi-AZ, Bedrock + Guardrails, Frankfurt DR) |
| `docs/genai-adviser.md` | Full specification of the weekly AI sales adviser (SQL view, validation rules, email template, IAM, failure modes) |
| `docs/requirements-tiers.md` | Must-have, Should-have, Stretch goals, service menu rules, and scoring rubric from the brief |
| `docs/scaling-explainer.md` | Technical explanation of EC2 burstable credits vs. Auto Scaling thresholds (useful for Q&A) |
| `docs/design-decisions-checklist.md` | Compact checklist mapping each design question to its settled decision |
| `docs/aws-services.md` | Reference primer of the hackathon's allowed AWS services |
| `deploy/Procfile` | Elastic Beanstalk 3-process definition (`web`, `notifier`, `adviser`) |
| `deploy/requirements.txt` | Exact 19-package AL2023 pinned Python lockfile (`pip freeze` from live server) |
| `deploy/.ebextensions/01-environment.config` | Beanstalk environment variables and SSM Parameter Store `environmentsecrets` bindings |
| `deploy/build_bundle.sh` | Packages untouched `dar-al-oud-store/` code + `deploy/` configs/workers into `deploy/dist/dar-al-oud-<ver>.zip` |
| `deploy/init_db.py` | One-time Session Manager script to load `store.sql`, seed `notified_orders`, create `adviser_orders` view, and grant least-privilege DB users |
| `deploy/notifier.py` | Order-notification worker (PK-deduplicated `notified_orders` table → `dar-al-oud-orders` SNS topic) |
| `deploy/adviser.py` | Weekly Arabic AI sales adviser (reads `adviser_orders` view → Nova Pro + Guardrail → Python validator → `dar-al-oud-adviser` SNS topic) |
| `deploy/translate_products.py` | On-demand CLI tool (`--preview` / `--apply`) generating 7-language descriptions via Bedrock + Guardrail into `product_descriptions` |
| `deploy/load_test.py` | Multi-worker HTTP load generator used to prove `2 → 3 → 2` Auto Scaling (`53,137` requests, `0` errors) |
| `deploy/lambda/photo_refresh.py` | S3-triggered Lambda function that invalidates updated `images/*` keys in CloudFront |
| `genai/` | `adviser-system-prompt.md`, `adviser-output-schema.json`, `build_sample_input.py`, `sample-input-2026-10-17.json` |
| `pricing/` | AWS Pricing Calculator exports (`My Estimate(2).csv`, `estimates_UAE.txt`, `stage1-artifact-notes.md`, and regional comparisons) |
| `deliverables/phase-1/` | Submitted Phase 1 deck PDF (`Dar-Al-Oud_Always-Open_Phase1_deck.pdf`), `deck-source/`, `video-script.md`, `report-1-sources-and-calculations.md` |
| `dar-al-oud-store/` | Untouched starter Flask + MySQL app (`app.py`, `store.sql`, `load_data.py`, `templates/`, `static/`, `images/`) |
| `showcase/` | Interactive single-page architecture simulation (`index.html`, `page.html`) |
| `brief/` | Official hackathon problem statement PDF, agenda, and intro deck |
| `archive/` | Earlier Phase 1 drafts kept for reference only (do not cite over `docs/decisions.md`) |

---

## 7. Instructions for Yaseen's AI Assistant

### Reading Order (Read These First)
1. **`HANDOFF.md`** (this file) — official repo links, complete deliverables table, live verified metrics, sandbox vs. production split, and safety rules.
2. **`deliverables/phase-2/demo-script-6min-ar.md`** (or `demo-script-6min.md`) — 6-minute live demo choreography + 2-minute Q&A pitch.
3. **`docs/jury-qa-ar.md`** (or `docs/jury-qa.md`) — prepared judge Q&A flashcards and challenge drills.
4. **`docs/decision-record.md`** — fast one-table reference for every chosen service and rejected alternative.
5. **`docs/decisions.md`** — authoritative rationale and calculations (prioritize later sections `§27–§32` when anything conflicts with earlier sections).
6. **`deliverables/phase-2/live-verification-and-scenarios.md`** & **`docs/deployment-guide.md`** — live resource IDs, Guardrail `v1 → v3` tuning story, and timestamped test proofs.

### How to Drill Yaseen for Judging Q&A
- **Simulate real judge pressure:** Run 2-minute rapid-fire Q&A rounds. Ask follow-up "why not X?" questions (e.g., why not NAT Gateway, EFS, `t4g.nano`, Secrets Manager, EventBridge, Aurora, Bahrain, Bedrock Knowledge Base, or deep `/health` DB checks).
- **Enforce business-first answers:** Every answer should open with Abu Khalid's business outcome (cost, uptime, 0 lost orders, Khalid's hours) before naming AWS services.
- **Verify every number against this file and `docs/decisions.md`:** Never invent metrics. Keep these distinctions sharp:
  - Raw AWS UAE bill (On-Demand + DR): `~$92.51/mo` (`4,163 SAR/yr`); 1-year plan: `3,696 SAR/yr`.
  - Total annual cost including Khalid's time (`600–1,200 SAR/yr`): **`4,763–5,363 SAR/yr`** (`$106–$119/mo`) vs. today's **`7,980 SAR/yr`** (`33–40%` savings).
  - Outage cost (`375 SAR/hour` at Ramadan peak) is framed as **protected risk**, not counted as a guaranteed saving.
  - Server RAM on `t3.micro`: `465 / 916 MiB` with all 3 `Procfile` processes (`394 / 916 MiB` web-only baseline) — empirical proof that `512 MiB` `t4g.nano` would OOM-kill.
  - `99.9%` annual uptime is stated honestly as our **target** backed by proven Multi-AZ/ASG/alarm mechanisms, whereas `< 2.5 s` (`0.3 s` / `1.0 s` LCP) and `0` lost orders (Order `#69` mid-outage) are **proven live**.
- **Drill Saudi PDPL compliance accurately:** Explain data minimization (`adviser_orders` view strips `customer_name`, `email`, and address at the MySQL privilege boundary, verified with error `1142` on `orders`), zero model-provider access on Bedrock, honest cross-border disclosure under **Saudi PDPL Article 29** (relying on **SDAIA Standard Contractual Clauses (SCCs)** and a **Transfer Risk Assessment (TRA)** for UAE/Frankfurt/US processing today), and the migration path to the **AWS Saudi Arabia Region** once live.
- **Keep sandbox vs. production cleanly separated:** State clearly when quoting live sandbox tests (`us-east-1`, `t3.micro`, `db.t3.micro`, Amazon Nova Pro) vs. the recommended shop deployment (`me-central-1` UAE, `t4g.micro`, `db.t4g.micro`, Frankfurt DR, Claude Opus 5.5 or Nova Pro).
- **Keep tone plain and direct:** No analogies, no fluff, concise answers that fit inside a 2-minute Q&A window.

### Hard Safety Warnings
- **NEVER edit starter store code:** Do not touch `dar-al-oud-store/app.py`, `templates/`, `static/`, `store.sql`, or `load_data.py`.
- **NEVER commit secrets or private info:** Do not commit passwords, SSM values, `.env` files, personal teammate email addresses, or private AWS SSO portal URLs (`personal/` and `deploy/dist/` are gitignored).
- **NEVER re-run `load_data.py --yes` on the live RDS instance:** It drops and recreates tables, which **deletes all 210 `product_descriptions` rows** and wipes `notified_orders` deduplication state. To clean test orders before judging, run the safe `id > 60` cleanup script in `docs/dr-runbook.md` Part 3 instead.
- **Respect the `$40` sandbox freeze cap:** Do not enable paid add-ons such as NAT Gateways, RDS Database Insights Advanced, Enhanced Monitoring, or OpenSearch Serverless.
