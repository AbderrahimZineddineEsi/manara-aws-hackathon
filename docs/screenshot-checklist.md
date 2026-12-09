# Phase 2 Deliverables & Screenshot Evidence Checklist

> **Purpose:** Map every Phase 2 requirement from the official Problem Statement (pp. 13–15), every Phase 1 Jury Feedback item (`J1–J10`), and every major claim in `docs/decisions.md` to the exact screenshot or proof artifact to capture.  
> **Suggested folder:** Save captures as `deliverables/phase-2/screenshots/<filename>.png` (add to slides & backup proof folder).

---

## 1. Official Phase 2 Deliverables Required by the Brief (Page 14)

| # | Required Deliverable | Current Status | What Still Needs Action / Restyling |
|---|---|---|---|
| **D1** | **Live link to migrated store** | **READY** | `https://d3tpjv12mjgmtd.cloudfront.net` (clean test orders `id > 60` right before judging using `docs/dr-runbook.md` Part 3) |
| **D2** | **Architecture diagram (`.drawio` or PowerPoint)** | **READY** | `docs/architecture.drawio` updated with Bedrock Guardrails `v3`, 7-language translator, Saudi PDPL, and sandbox verified callout. **Export high-res PNG/PDF** from diagrams.net so judges can view it cleanly in slides & submission. |
| **D3** | **Architecture decision record (1 row per service)** | **READY (matches brief's exact 4 columns)** | `docs/decision-record.md` already uses the exact required columns (`Need \| Service chosen \| Why \| Alternative rejected, and why`). Optional: export a styled PDF/table for submission. |
| **D4** | **Business case: Pricing Calculator link + yearly comparison** | **READY** | Yearly numbers & On-Demand vs. 1-yr plan are finalized (`4,763–5,363 SAR/yr` vs. `7,980 SAR/yr`). Verified **UAE (`me-central-1`)** AWS Pricing Calculator share link: `https://calculator.aws/#/estimate?id=c08faf90976b8645a6999c510fe9a1a96d0c1f35` (also saved in `pricing/estimates_UAE.txt` and `pricing/stage1-artifact-notes.md`). |
| **D5** | **Deployment scripts / config in GitHub repo or zip** | **READY (needs clean public repo)** | `deploy/`, `genai/`, `docs/` are committed on private `origin/main`; create a clean public GitHub repo (excluding `archive/` and `personal/`) for the closing slide & submission. |
| **D6** | **3 to 5 presentation slides written for Abu Khalid (not engineers)** | **TO BUILD NEXT** | Build 5 ultra-clean Abu Khalid slides embedding the screenshots below, with real public GitHub URL + team email on Slide 5 (J10). *(Plus rehearse the exact 6-min demo + 2-min Q&A timing from Brief p. 14.)* |

---

## 2. Priority 1 — Must-Have Screenshots (Proving Jury Email J1–J10 & Core Claims)

Capture these **10 screenshots** first — they directly prove every point the Phase 1 jury asked to see live.

| Filename | Claim / Jury Item Proven | Exact Where to Capture | What Must Be Visible in Frame |
|---|---|---|---|
| `01-store-live-https-and-8-langs.png` | **J1, Stretch #5, Must #1, Should #1:** Live HTTPS store, 30 products, 8 languages live with zero edits to `app.py` | Browser: `https://d3tpjv12mjgmtd.cloudfront.net/product/16` (switch to **العربية** or **اردو** RTL, plus optionally a second crop in **Bahasa Indonesia**) | HTTPS padlock in address bar, product photo from S3/CloudFront, all 8 language links, RTL Arabic/Urdu description, and footer `Served by ip-10-0-...` |
| `02-real-arabic-adviser-email.png` | **J8 (Real AI adviser output):** Replaces Phase 1's hand-written example with real Nova Pro + Guardrail output from starter data | Email inbox (`Dar Al-Oud Adviser` SNS email for `2026-10-10` to `2026-10-16`) | Subject line (`دار العود: نصائح الأسبوع`), greeting `السلام عليكم أبو خالد`, all 5 real Arabic recommendations (`10.5×`/`9.3×` bundles, `15%` discount with `2026-11-14` end date + margin reminder), advisory-only footer |
| `03-bedrock-guardrail-v3-console.png` | **J2 (Responsible AI 5/5):** Managed Bedrock Guardrail `jn74ox9yyf20` `v3` | AWS Console → **Amazon Bedrock → Guardrails → `dar-al-oud-guardrail` → Version 3** | Guardrail ID `jn74ox9yyf20`, Version `3`, Harmful content + Prompt Attack High, `MedicalHealthClaims` & `FakeUrgencyOrAutoChanges` denied topics, PII (`Email`, `Phone`, `Address`) |
| `04-guardrail-intervention-proof.png` | **J2 (Live enforcement proof):** Guardrail actively blocks medical claims, fake urgency, and customer PII | Session Manager output of the 3-case `apply_guardrail(..., guardrailVersion="3")` test | All 3 cases returning `GUARDRAIL_INTERVENED` with the policy blocked message |
| `05-pagespeed-100-desktop-mobile.png` | **J9 (`< 2.5 s` abroad), Should #4:** Proves fast global load times via CloudFront + S3 | **Google PageSpeed Insights** (`https://d3tpjv12mjgmtd.cloudfront.net/`) — Desktop + Mobile tabs | **Desktop `100/100` (`LCP 0.3 s`)** and **Mobile 4G `100/100` (`LCP 1.3 s`)**, Best Practices `100/100` *(already captured — save cleanly!)* |
| `06-failover-stop-server-proof.png` | **J6, J9 (`0` lost orders), Must #2:** Live stop-a-server recovery timing (`19 s` ALB drain, `76 s` EC2 replacement) | Terminal probe log + **EC2 → Auto Scaling Groups → Activity** tab | `19 s` drain (`17:27:36 → 17:27:55`), surviving server `HTTP 200`, and ASG Activity showing `ip-10-0-23-165` launched & healthy in `76 s` |
| `07-autoscaling-load-test-2-3-2.png` | **Must #3, Stretch #3:** Ready for Ramadan — adds capacity automatically under load, removes it after | **CloudWatch → Alarms → `AWSEBCloudwatchAlarmHigh`** graph + **ASG → Activity** tab | CPU graph crossing `40%`, `Launching a new EC2 instance` (`2 → 3`), and `Terminating EC2 instance` (`3 → 2`) after load stopped |
| `08-real-order-email-notifier.png` | **Stretch #4:** Abu Khalid receives an email for every new order (`notifier.py` + SNS) | Email inbox (`Dar Al-Oud Orders` SNS email, e.g., order `#64`) | Order number, customer name, country, itemized products, SAR total — proving zero duplicates and zero old-order spam |
| `09-cost-explorer-and-budget.png` | **Must #7, Should #3, "Best Project" Proof:** Real daily AWS spend vs. `$40` cap + Budget alerts active | **AWS Cost Explorer** (Daily view, last 3–5 days, grouped by Service) + **AWS Budgets** (`dar-al-oud-sandbox-budget`) | Actual tiny daily spend (`~$2–3/day`, well under `$40` freeze) + `$30` budget with 20%/50%/80%/100% alerts active |
| `10-rds-multiaz-private-backups.png` | **Must #4, #5, #6:** Private Multi-AZ MySQL 8.4 DB with 35-day automated backups & encryption | **RDS → Databases → `dar-al-oud-db`** (Connectivity & security + Maintenance & backups + Configuration tabs) | `Multi-AZ: Yes` (Secondary AZ visible), `Publicly accessible: No`, `Automated backups: 35 days`, `Encryption: Enabled`, `db.t3.micro`, `MySQL 8.4.11` |

---

## 3. Priority 2 — Bonus Proof Screenshots (Validating Key Decisions in `docs/decisions.md`)

These screenshots turn design arguments in `docs/decisions.md` into undeniable visual proof — great to keep in a backup folder for Q&A or the architecture/security slide.

| Filename | Decision Proven (`decisions.md`) | Exact Where to Capture | What It Proves |
|---|---|---|---|
| `11-vpc-resource-map-0-nat.png` | **§6, §16 (3 AZs, 0 NAT Gateways):** Saves `$29–$95/mo` while keeping DB private | **VPC → `dar-al-oud-vpc` → Resource map** | 3 AZs (`1a/1b/1c`), 3 public subnets → IGW, 3 private subnets (isolated), **0 NAT Gateways** |
| `12-alb-lockdown-and-403-test.png` | **§4, §17 (ALB locked to CloudFront):** Direct ALB bypass blocked | **EC2 → Load Balancers → Listeners & rules** + terminal `curl http://<ALB-DNS>` | Priority 1 rule checking `X-Origin-Verify`, Default rule `Return fixed response 403`, SG using `com.amazonaws.global.cloudfront.origin-facing`, and direct `curl` returning `403` / timeout |
| `13-security-groups-no-ssh.png` | **§11, §17, Must #6:** Zero SSH (no port 22), strict SG chaining | **EC2 → Security Groups** inbound rules for `alb-sg`, `app-sg`, `db-sg` | `alb-sg` (80 from CloudFront only), `app-sg` (80 from `alb-sg` only, **no port 22**), `db-sg` (3306 from `app-sg` only) |
| `14-parameter-store-and-eb-secrets.png` | **§19, Must #6:** Zero passwords in code or plain Beanstalk settings | **Systems Manager → Parameter Store** (list of 6 `SecureString` params) | All 6 `/dar-al-oud/*` parameters typed `SecureString` with KMS encryption |
| `15-db-pii-isolation-and-ram.png` | **§10, §27.6, §30, J4 (PDPL):** `394 MiB` RAM proves why `nano` is unsafe + MySQL blocks `adviser` from raw `orders` | Session Manager running `free -m` + quick `adviser` SQL check (`SELECT customer_name FROM orders` → `Access denied`) | `394 MiB / 916 MiB` (`0` swap) + MySQL `OperationalError (1142): SELECT command denied to user 'adviser'` (hard DB-level PDPL isolation!) |
| `16-cloudwatch-alarms-and-rds-events.png` | **§20, §24, §27.4, §29, Should #3:** All 5 CloudWatch alarms + RDS event subscription | **CloudWatch → Alarms → All alarms** | All 5 custom alarms (`healthy-hosts-zero`, `cloudfront-5xx-store-down`, `alb-5xx-errors`, `scaling-above-2`, `photo-lambda-errors`) all green `OK` |
| `17-photo-lambda-cloudfront-invalidation.png` | **§22, Should #4:** Automatic S3→Lambda→CloudFront photo refresh | **CloudFront → `E12CBJC0IFDDSY` → Invalidations** tab + **Lambda → `dar-al-oud-cloudfront-invalidate`** diagram | S3 trigger → Lambda → Completed invalidation for `/images/acc-001.jpg` |
| `18-sns-role-separated-topics.png` | **§24, §28, §30:** Role-separated alerting (Abu Khalid never gets noisy ops alerts) | **Amazon SNS → Topics** list | All 4 topics (`dar-al-oud-critical`, `dar-al-oud-ops`, `dar-al-oud-orders`, `dar-al-oud-adviser`) cleanly separated |
| `19-iam-least-privilege-bedrock.png` | **§19, §31, Must #6:** Strict IAM scoping with zero `*` Region wildcards | **IAM → `dar-al-oud-eb-ec2-role` → `dar-al-oud-app-least-privilege`** JSON | Scoped strictly to 5 SSM ARNs, 3 SNS ARNs, 3 US Nova Pro ARNs, and Guardrail `jn74ox9yyf20` |
| `20-rds-restore-drill-optional.png` | **J7 (Optional 10-min bonus):** Proves automated backups restore cleanly | RDS restore event/timer + Session Manager output `(30, 60+, 210)` from `docs/dr-runbook.md` §1.6 | Proves 30 products + 60+ orders + 210 translations restore intact in `< 10 min` |

---

## 4. Quick Backup Video Note (Brief Page 14)

The Problem Statement (p. 14) says:
> *"If the live demo fails, a recorded backup video is accepted, with a small penalty, **but the failure test must be live.**"*

Record one **60-second fallback screen clip** showing:
1. Browsing `https://d3tpjv12mjgmtd.cloudfront.net`, switching languages on `/product/16` (English → Arabic → Indonesian),
2. Adding to cart, refreshing to show the footer switching between two `ip-10-0-...` servers with cart intact,
3. Checking out and showing the order confirmation + `/admin/orders`.

Keep it on your laptop purely as Wi-Fi insurance — plan to run the entire demo and Stop-a-Server test **100% live**!
