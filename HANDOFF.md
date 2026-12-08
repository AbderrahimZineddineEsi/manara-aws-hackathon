# Team SAM Handover — Dar Al-Oud, Always Open (Phase 2 Final Prep)

Public, repo-safe handover for **Team SAM** (Zineddine, Mazen, Shady, Yaseen) and any AI assistant helping prepare for the **Manara Cloud Computing Hackathon (Al-Madinah)** final demo and judging Q&A.

---

## 1. Project Context & Hard Constraints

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

## 2. Current Stage: Phase 2 Live AWS Deployment COMPLETE (Steps 1–9 Done)

- **Live Store URL:** **`https://d3tpjv12mjgmtd.cloudfront.net`**
- **Multilingual Verification URL:** **`https://d3tpjv12mjgmtd.cloudfront.net/product/16`** (shows all **8 languages** live: English + Arabic, Indonesian, Malay, Turkish, Urdu, Bengali, French)

### What Is Live & Verified in the Sandbox (`us-east-1`, `t3.micro`, `db.t3.micro`)

| Layer | Live Sandbox Implementation | Verified State |
|---|---|---|
| **Network & Firewalls** | Custom 3-AZ VPC (`dar-al-oud-vpc`, `10.0.0.0/16`), 3 public + 3 private subnets, `0` NAT gateways, `0` VPC endpoints. 3 tight Security Groups (`alb-sg`, `app-sg`, `db-sg`), SG-to-SG rules, **no SSH / no port 22**. | Live & verified |
| **Database** | Multi-AZ RDS MySQL `8.4.11` (`dar-al-oud-db`, `db.t3.micro`, `20 GiB gp3`, encrypted, `Publicly accessible = No`, 35-day automated backups) in private subnets. 3 least-privilege MySQL users (`store`, `notifier`, `adviser`) + PII-free `adviser_orders` SQL view. | Live; `adviser` confirmed blocked from raw `orders` table |
| **Edge, HTTPS & Media** | Private S3 bucket (`dar-al-oud-photos-sam`, 30 JPEGs in `images/`, `Cache-Control: max-age=3600`, Versioning ON, OAC) + CloudFront HTTPS (`E12CBJC0IFDDSY`) + locked ALB (`X-Origin-Verify` secret header + CloudFront managed prefix list + default `403` rule). | Live; direct ALB access returns `403`; cookies/query strings/Basic Auth forwarded |
| **Compute & Deploy** | Elastic Beanstalk (`Dar-al-oud-sam-env`, bundle **`v3.1`**, Python 3.12 on AL2023, Min `2` / Max `5` across 3 AZs, scale up `>40%` CPU for 5 min / down `<20%`, `10 s` shallow `/health` check). 3 `Procfile` processes: `web` (5 Gunicorn workers), `notifier`, `adviser`. Secrets injected via SSM Parameter Store (`SecureString`). | Live; zero-downtime rolling deploys verified (`v1 → v2 → v3.1`) |
| **Monitoring, Alerts & Budget** | **5 CloudWatch alarms** (`healthy-hosts-zero`, `cloudfront-5xx-store-down` `>=75%` for 2×5 min, `alb-5xx-errors`, `scaling-above-2` for 15 min, `photo-lambda-errors`) + RDS Event Subscription (`availability`, `failover`, `failure`) + **4 role-separated SNS topics** (`critical`, `ops`, `orders`, `adviser`) + **`$30` sandbox budget** (Actual alerts at 20%/50%/80%/100%). | Live; order email arrives within 60 s with zero duplicates |
| **Photo Auto-Refresh** | Lambda (`dar-al-oud-cloudfront-invalidate`, outside VPC) triggered by S3 `images/` uploads to invalidate updated product photo paths on CloudFront automatically. | Live; `/images/acc-001.jpg` invalidation verified in ~5 s |
| **GenAI & Responsible AI** | **Amazon Nova Pro** (`us.amazon.nova-pro-v1:0`) + managed **Bedrock Guardrail** `dar-al-oud-guardrail` (`jn74ox9yyf20`), empirically tuned **`v1 → v3`** after catching real Arabic false positives on `دهن عود هندي` (PII Name filter) and `مسك الطهارة` (`ReligiousRewardClaims` denied topic) while retaining Harmful Content, Prompt Attack (High), Profanity, `MedicalHealthClaims`, `FakeUrgencyOrAutoChanges`, and PII (`Email`, `Phone`, `Address`). | Live; `GUARDRAIL_INTERVENED` verified on health claims, fake urgency, and customer PII |
| **GenAI Outputs** | 1) **Weekly Arabic AI Sales Adviser (`adviser.py`):** generated a real Arabic email from starter data (`2026-10-10` to `2026-10-16`) delivered via `dar-al-oud-adviser` SNS topic.<br>2) **7-Language Descriptions (`translate_products.py`):** generated, human-reviewed (`0` placeholders), and loaded **210 descriptions** (30 products × 7 languages) into RDS `product_descriptions`. | Live; 8 languages active on `/product/16` with zero edits to `app.py` |

### Verified Live Metrics & Production Cost Summary

| Metric | Measured / Verified Value | Source / Context |
|---|---|---|
| **Server Memory (`t3.micro`)** | **`394 MiB`** used / **`916 MiB`** total (`373 MiB` available, `0` swap) | `free -m` on live EC2 running Beanstalk + 5 Gunicorn workers + `notifier` + `adviser` |
| **Stop-a-Server Failover (Run 1)** | **`31 s`** ALB drain | 3 ALB nodes × `2 × 10 s` failed checks; surviving AZ served `HTTP 200` throughout |
| **Stop-a-Server Failover (Run 2)** | **`19 s`** ALB drain · **`76 s` (`1 min 16 s`)** full Auto Scaling EC2 replacement | **`0` lost orders**, shopping cart intact across server switch |
| **Auto Scaling Load Test** | **`2 → 3 → 2`** EC2 instances automatically | `deploy/load_test.py` pushed CPU `>40%` for 5 min, then scaled back after stop |
| **PageSpeed Insights (Desktop)** | Performance **`100/100`** · Best Practices **`100/100`** · **`LCP 0.3 s`** | Live test on `https://d3tpjv12mjgmtd.cloudfront.net` (target `< 2.5 s`) |
| **PageSpeed Insights (Mobile 4G)** | Performance **`100/100`** · Best Practices **`100/100`** · **`LCP 1.3 s`** | Throttled 4G live test (`FCP 0.9 s`, `TBT 0 ms`, `CLS 0`) |
| **Production Monthly Cost (UAE + DR)** | **`$106–$119/mo`** total (**`4,763–5,363 SAR/yr`** incl. Khalid's 1–2 h/mo) | **>70% under `$400/mo` cap**; 33–40% below today's `7,980 SAR/yr` PC cost (raw AWS bill On-Demand: `~$92.51/mo` = `4,163 SAR/yr` incl. `$0.63/mo` Frankfurt DR; `3,696 SAR/yr` on 1-yr plan) |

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

## 3. Phase 1 Jury Feedback (J1–J10) & Remaining Pre-Judging Checklist

| ID | Jury Feedback Item | Status | Notes |
|---|---|---|---|
| **J1** | Second AI feature: product descriptions in 7 languages (Stretch #5) | **Done** | 210 descriptions live across `ar, id, ms, tr, ur, bn, fr` (8 languages total on `/product/16`), zero `app.py` edits |
| **J2** | Bedrock Guardrails on customer-facing text **and** adviser output | **Done** | `dar-al-oud-guardrail` (`jn74ox9yyf20`) tuned `v1 → v3`; `GUARDRAIL_INTERVENED` verified live |
| **J3** | Bedrock Knowledge Base if content grows | **Done (documented)** | 30 SKUs (`~12 KB`) fit cleanly in prompt; OpenSearch Serverless vector store is blocked in sandbox and unnecessary overhead today; documented as Phase 2+ growth path |
| **J4** | Explicit Saudi PDPL note for sales/order data | **Done (documented)** | PII-free `adviser_orders` view, zero model-provider access, honest cross-border framing (PDPL Article 29, SDAIA Standard Contractual Clauses + Transfer Risk Assessment), roadmap to AWS Saudi Region |
| **J5** | Rehearsed 15-minute cutover | **Remaining (drill/slides)** | Dump-and-load plan in `docs/decisions.md` §23; run timed dry-run and add timing to slides |
| **J6** | Live stop-a-server test | **Done & rehearsed** | Measured `19 s` ALB drain / `76 s` replacement / `0` lost orders; stage choreography ready in `docs/deployment-guide.md` Step 7 |
| **J7** | Region-failure DR drill | **Remaining** | Single-Region sandbox blocks a second Region; write the Frankfurt DR runbook + run an optional in-Region RDS PITR/snapshot restore drill |
| **J8** | Real adviser email generated from starter data | **Done** | Real Arabic email from Nova Pro + Guardrail (`2026-10-10` to `2026-10-16`) delivered via SNS; capture screenshot for slides |
| **J9** | Prove 99.9%, 0 lost orders, `<2.5 s` load time live | **Done** | PageSpeed Desktop `100/100` (`LCP 0.3 s`), Mobile 4G `100/100` (`LCP 1.3 s`); stop-a-server `0` lost orders; `99.9%` stated honestly as target backed by Multi-AZ + 3-AZ ASG + CloudFront 5xx alarm |
| **J10** | Fill GitHub link and team email on closing slide | **Remaining** | Add public GitHub repository URL and team contact email on Phase 2 closing slide |

### Remaining Tasks Before Judging Day
1. **DR runbook & optional RDS restore drill** (J7) + timed **cutover rehearsal** (J5).
2. **Clean up test orders (`id > 60`)** in RDS before judging so the live store starts cleanly with the 60 starter orders.
3. **Screenshots & Phase 2 pitch deck + script:** capture storefront, `/product/16` language switcher, real Arabic adviser email, PageSpeed `100/100`, and CloudWatch `2 → 3 → 2` scaling graph.
4. **UAE Pricing Calculator share link:** generate and save the shareable UAE (`me-central-1`) estimate URL alongside `pricing/estimates_UAE.txt`.
5. **Closing slide links:** publish clean GitHub repo URL and add team email on the final slide (J10).

---

## 4. Complete Repository File Map

| Path | Purpose |
|---|---|
| `HANDOFF.md` | This file — Phase 2 live status, verified metrics, J1–J10 tracker, and AI prep instructions |
| `README.md` | Public repository overview, live URL, and architecture summary |
| `docs/jury-qa.md` | Anticipated judging Q&A bank with concise, verified answers and trade-off defenses |
| `docs/decision-record.md` | Deliverable one-row-per-service architecture decision table (chosen vs. rejected + costs) |
| `docs/decisions.md` | Authoritative deep-dive log (§1–§31) for every technical, cost, security, GenAI, and PDPL decision |
| `docs/deployment-guide.md` | Live sandbox resource registry, Steps 1–9 build log, verification proofs, and stage failure-test choreography |
| `docs/architecture.drawio` | Deliverable architecture diagram (VPC, 3 AZs, CloudFront/S3/ALB, RDS Multi-AZ, Bedrock + Guardrails, Frankfurt DR) |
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
| `deploy/load_test.py` | Multi-worker HTTP load generator used to prove `2 → 3 → 2` Auto Scaling |
| `deploy/lambda/photo_refresh.py` | S3-triggered Lambda function that invalidates updated `images/*` keys in CloudFront |
| `genai/` | `adviser-system-prompt.md`, `adviser-output-schema.json`, `build_sample_input.py`, `sample-input-2026-10-17.json` |
| `pricing/` | AWS Pricing Calculator exports (`My Estimate(2).csv`, `estimates_UAE.txt`, and regional comparisons) |
| `deliverables/phase-1/` | Submitted Phase 1 deck PDF (`Dar-Al-Oud_Always-Open_Phase1_deck.pdf`), `deck-source/`, `video-script.md`, `report-1-sources-and-calculations.md` |
| `dar-al-oud-store/` | Untouched starter Flask + MySQL app (`app.py`, `store.sql`, `load_data.py`, `templates/`, `static/`, `images/`) |
| `showcase/` | Interactive single-page architecture simulation (`index.html`, `page.html`) |
| `brief/` | Official hackathon problem statement PDF, agenda, and intro deck |
| `archive/` | Earlier Phase 1 drafts kept for reference only (do not cite over `docs/decisions.md`) |

---

## 5. Instructions for Your Teammate's AI Assistant

### Reading Order (Read These First)
1. **`HANDOFF.md`** (this file) — live state, verified metrics, sandbox vs. production split, and safety rules.
2. **`docs/jury-qa.md`** — prepared judge Q&A answers and challenge drills.
3. **`docs/decision-record.md`** — fast one-table reference for every chosen service and rejected alternative.
4. **`docs/decisions.md`** — authoritative rationale and calculations (prioritize later sections `§27–§31` when anything conflicts with earlier sections).
5. **`docs/deployment-guide.md`** — live resource IDs, Guardrail `v1 → v3` tuning story, and the 4-step live failure-test choreography.

### How to Drill the Teammate for Judging Q&A
- **Simulate real judge pressure:** Run 2-minute rapid-fire Q&A rounds. Ask follow-up "why not X?" questions (e.g., why not NAT Gateway, EFS, Secrets Manager, EventBridge, Aurora, Bahrain, Bedrock Knowledge Base, or deep `/health` DB checks).
- **Enforce business-first answers:** Every answer should open with Abu Khalid's business outcome (cost, uptime, 0 lost orders, Khalid's hours) before naming AWS services.
- **Verify every number against `docs/decisions.md`:** Never invent metrics. Keep these distinctions sharp:
  - Raw AWS UAE bill (On-Demand + DR): `~$92.51/mo` (`4,163 SAR/yr`); 1-year plan: `3,696 SAR/yr`.
  - Total annual cost including Khalid's time (`600–1,200 SAR/yr`): **`4,763–5,363 SAR/yr`** (`$106–$119/mo`) vs. today's **`7,980 SAR/yr`** (`33–40%` savings).
  - Outage cost (`375 SAR/hour` at Ramadan peak) is framed as **protected risk**, not counted as a guaranteed saving.
- **Drill Saudi PDPL compliance accurately:** Explain data minimization (`adviser_orders` view strips `customer_name`, `email`, and address at the MySQL privilege boundary), zero model-provider access on Bedrock, honest cross-border disclosure under **Saudi PDPL Article 29** (relying on **SDAIA Standard Contractual Clauses (SCCs)** and a **Transfer Risk Assessment (TRA)** for UAE/Frankfurt/US processing today), and the migration path to the **AWS Saudi Arabia Region** once live.
- **Keep sandbox vs. production cleanly separated:** State clearly when quoting live sandbox tests (`us-east-1`, `t3.micro`, `db.t3.micro`, Amazon Nova Pro) vs. the recommended shop deployment (`me-central-1` UAE, `t4g.micro`, `db.t4g.micro`, Frankfurt DR, Claude Opus 5.5 or Nova Pro).
- **Keep tone plain and direct:** No analogies, no fluff, concise answers that fit inside a 2-minute Q&A window.

### Hard Safety Warnings
- **NEVER edit starter store code:** Do not touch `dar-al-oud-store/app.py`, `templates/`, `static/`, `store.sql`, or `load_data.py`.
- **NEVER commit secrets or private info:** Do not commit passwords, SSM values, `.env` files, personal teammate email addresses, or private AWS SSO portal URLs (`personal/` and `deploy/dist/` are gitignored).
- **NEVER re-run `load_data.py --yes` on the live RDS instance:** It drops and recreates tables, which **deletes all 210 `product_descriptions` rows** and wipes `notified_orders` deduplication state. To clean test orders before judging, delete only `WHERE id > 60` (`order_items`, `notified_orders`, `orders`) instead.
- **Respect the `$40` sandbox freeze cap:** Do not enable paid add-ons such as NAT Gateways, RDS Database Insights Advanced, Enhanced Monitoring, or OpenSearch Serverless.
