# Jury Q&A Preparation Guide — Dar Al-Oud, Always Open (Team SAM)

Speak every answer in **15–30 seconds**. Lead with the direct conclusion, give the measured number or business reason, and stop. Citations (`§X`) point to `docs/decisions.md` for deeper reference.

---

## 60-Second Cheat Sheet (Numbers & Facts to Memorize)

| Topic | Verified Number / Fact |
|---|---|
| **Live Store URL** | `https://d3tpjv12mjgmtd.cloudfront.net` (8 languages live on `/product/16`; `0` lines changed in `app.py`) |
| **Production Target vs. Sandbox** | **Production:** UAE (`me-central-1`) + Frankfurt (`eu-central-1`) DR on `t4g.micro` / `db.t4g.micro`, migrating to **AWS Saudi Arabia Region** (announced for Dec 2026, 3 AZs, planned `me-central-2`, not yet live) once open. **Sandbox:** locked to `us-east-1`, `t3.micro`, `db.t3.micro`, $50 cap / $40 freeze, IAM users & OpenSearch blocked. |
| **Production Cost (UAE + DR)** | **AWS bill:** `$92.51/mo` On-Demand (`$91.88` UAE + `$0.63` Frankfurt DR = `4,163 SAR/yr`), dropping to `$78.05–$82.14/mo` on 1-yr plan. **All-in with Khalid's time (`600–1,200 SAR/yr`):** `~$106–$119/mo` average (`4,763–5,363 SAR/yr`, **33–40% cheaper** than today's `7,980 SAR/yr` and **70%+ under** the `$400/mo` budget). Worst-case 5 servers all month: `$127.49/mo`. |
| **Downtime Risk** | Last Ramadan: 2 days offline ≈ `18,000 SAR` (`~375 SAR/hr` peak). Shown as removed risk, never inflated as a yearly saving. |
| **Measured RAM (`t3.micro`)** | `free -m` on live AL2023 Python 3.12 with 5 Gunicorn workers: **`394 MiB` used / `916 MiB` total** (`373 MiB` available, `0` swap). Proves 512 MiB `nano` is unsafe. |
| **Live Failover (Stop-a-Server)** | **Run 1:** `31 s` ALB drain. **Run 2:** **`19 s` ALB drain**, **`76 s` (`1 min 16 s`)** full Auto Scaling EC2 replacement. Cart survived server switch (`SECRET_KEY` in Parameter Store); checkout succeeded with **0 lost orders**. |
| **Live Auto Scaling Load Test** | Pushed CPU > 40% for 5 min → scaled **`2 → 3 → 2`** automatically (`min 2 / max 5`, scale up > 40%, down < 20%, 360 s cooldown). |
| **Live Page Speed (`< 2.5 s` target)** | Google PageSpeed Insights (8 Dec 2026): **Desktop `100/100` (`LCP 0.3 s`)**, **Mobile 4G `100/100` (`LCP 1.3 s`)**, Best Practices `100/100`. |
| **Database & Backups** | RDS MySQL `8.4` Multi-AZ (`db.t3.micro` sandbox / `db.t4g.micro` prod), private subnets only, `Publicly accessible = No`, encrypted at rest, **35-day** automated backups + PITR, **4-hour DR RTO** in Frankfurt (`$0.63/mo`). |
| **Migration Strategy** | **Replatform** (7 Rs). One-off `mysqldump` + load (`16 KB` DB loads in seconds); **5–15 min** off-season cutover with lowered DNS TTL and static "We're moving" page. |
| **Alarms & Notifications** | **5 CloudWatch Alarms** (`healthy-hosts-zero`, `cloudfront-5xx-store-down`, `alb-5xx-errors`, `scaling-above-2`, `photo-lambda-errors`) + **1 RDS Event Subscription** (`failover`, `failure`, `availability`) + **AWS Budgets** (`$104` / `$128` prod; `$30` sandbox) across **4 SNS topics** (`critical`, `ops`, `orders`, `adviser`). |
| **Security & Least Privilege** | **0 SSH keys / port 22 closed** (Session Manager only). **3 MySQL users** (`store`, `notifier`, `adviser` — `adviser` locked to PII-free `adviser_orders` view). **6 `SecureString` parameters** in Parameter Store. ALB locked by CloudFront prefix list + `X-Origin-Verify` header; S3 private via CloudFront OAC. |
| **Photo Refresh & Order Emails** | S3 `images/` upload triggers Lambda → CloudFront invalidation in **~5 s** (1-yr edge / 1-hr browser cache). `notifier.py` Procfile sidecar emails `dar-al-oud-orders` within **60 s**; `notified_orders` PK prevents duplicates; orders `1–60` pre-seeded. |
| **GenAI & Responsible AI** | **2 Bedrock features:** (1) Weekly Arabic Sales Adviser (`adviser.py`, real email generated from starter data `2026-10-10`–`2026-10-16`: 5 grounded actions, `10.5×`/`9.3×` bundles, `15%` time-limited discounts, margin reminder) + (2) 7-language product descriptions (`translate_products.py`, human-in-the-loop CLI, **210 descriptions** across `ar, id, ms, tr, ur, bn, fr`, `0` placeholders). Model: **`us.amazon.nova-pro-v1:0`** (Plan B). Guardrail **`dar-al-oud-guardrail` (`jn74ox9yyf20`)** tuned empirically **`v1 → v3`**. |
| **Saudi PDPL (Art. 29 + SDAIA)** | **Zero PII to Bedrock** (`adviser_orders` SQL view + public catalog + Guardrail + no Bedrock retention/training). Transactional `orders`, `notifier.py`, and Frankfurt DR cross borders today → production go-live uses **unmodified SDAIA C2P SCCs** via AWS DPA + **Transfer Risk Assessment (TRA)** + checkout privacy notice, migrating to **AWS Saudi Region** once live. |

---

## Section 1: Architecture & Zero-Code-Change Constraint

### Q1. Which of the 7 Rs migration strategies did you follow, and why not Rehost or Refactor?
**Answer:** We followed **Replatform** (`§10`). **Refactor** is ruled out by the hackathon rule prohibiting code rewrites (`0` lines of `app.py` were changed). **Rehost** (running Flask and MySQL manually on EC2) leaves OS patching, manual MySQL backups, and failover scripting on Khalid. Replatform swaps the surrounding infrastructure for Elastic Beanstalk, Multi-AZ RDS, S3, and CloudFront purely through existing environment variables (`DB_HOST`, `IMAGE_BASE_URL`, `SECRET_KEY`).

### Q2. Why Elastic Beanstalk instead of building EC2 + Auto Scaling by hand?
**Answer:** Under the hood, Beanstalk creates the exact same EC2 instances, Auto Scaling Group, Launch Template, and ALB at the same price (`§1`). The business difference is operational safety: rolling deployments and one-click rollback are built in, and Khalid manages health, logs, and deploys from one console page instead of maintaining fragile custom boot scripts across five separate AWS resources. We still explicitly override Beanstalk's risky defaults (separate RDS, `/health` ELB checks, Parameter Store secrets).

### Q3. Why store product photos in S3 + CloudFront instead of EFS or EBS?
**Answer:** EBS is tied to one server in one AZ, so photos would be lost or inconsistent across servers (`§2`). EFS requires every new server to mount NFS at boot; a failed mount during a Ramadan scale-up leaves `/health` passing while showing broken images, and EFS has no simple console upload for Khalid. With S3 + CloudFront via `IMAGE_BASE_URL=/images`, servers never touch photos, Khalid uploads in S3, and international buyers load images from edge caches (`LCP 0.3 s` desktop / `1.3 s` mobile 4G).

### Q4. How did you add 7 languages, order emails, and a weekly AI adviser without modifying `app.py`?
**Answer:** Three clean extension points kept `app.py` untouched (`§28, §30, §31`):
1. `app.py` already includes the `product_descriptions` table and `/lang/<code>` switcher; `translate_products.py` populates that table externally, activating all 8 languages live.
2. `notifier.py` and `adviser.py` run as separate sidecar processes declared in Elastic Beanstalk's `Procfile` alongside `web`, reading MySQL through dedicated least-privilege users.
3. CloudFront routes `/images/*` directly to S3, while `IMAGE_BASE_URL=/images` needs no code edit.

### Q5. Why 5 Gunicorn sync workers per server instead of the README's 2 workers or threaded workers?
**Answer:** The README's 2 workers assumed MySQL shared the same laptop (`§13`). On AWS, RDS is separate and each `t3.micro`/`t4g.micro` has 2 vCPUs, so `(2 × 2) + 1 = 5` sync workers prevents one slow request or worker restart from blocking others. We verified this live: `5` workers use only `394 MiB` of `916 MiB` total RAM (`373 MiB` free), and at `max 5` servers that is `25` DB connections — well below `db.t3.micro`'s `~60` connection limit. Single-threaded sync workers keep connection math exact (`1` worker = at most `1` DB connection).

### Q6. Why put CloudFront in front of the ALB for dynamic HTML pages too, not just for `/images/*`?
**Answer:** Route 53 and ACM are not on the allowed service menu, and Amazon's `*.elb.amazonaws.com` hostname cannot receive a trusted SSL certificate (`§4`). Putting CloudFront in front gives trusted HTTPS via `*.cloudfront.net` with zero domain setup, serves both `/images/*` (from S3) and dynamic pages (from ALB) under one URL, and enforces `CachingDisabled` + `AllViewer` on `*` so carts, query strings, and `/admin/orders` Basic Auth never leak or cache.

---

## Section 2: High Availability, Auto Scaling & Live Failover

### Q7. Walk us through what happens during the live Stop-a-Server test — and what did you measure?
**Answer:** When one EC2 server stops, our tuned ALB health check (`/health`, 10 s interval, 2 failures vs. AWS's 75 s default) drains it automatically (`§20`). In our two live tests on 8 Dec 2026: **Run 1 drained in `31 s`**; **Run 2 drained in `19 s`** and Auto Scaling launched a healthy replacement in **`76 s` (`1 min 16 s`)**. Because `SECRET_KEY` is shared from Parameter Store, the customer's cart cookie survived the server switch and checkout completed with **0 lost orders**.

### Q8. Why configure subnets in 3 AZs if you only run a minimum of 2 servers?
**Answer:** Subnets are free (`§6`). Running a minimum of 2 servers across 2 AZs already survives any single server or AZ failure at 50% lower always-on compute cost than running 3 (`§8`). Giving Auto Scaling and RDS subnets in a 3rd AZ costs `$0` while idle and gives AWS an extra capacity pool if one AZ fails and a second AZ is temporarily constrained during a replacement.

### Q9. If your estimated Ramadan peak is ~1.7 req/s and 1 server handles ~33 req/s, why does Auto Scaling scale at 40% CPU instead of firing at 10× traffic?
**Answer:** At 10× normal traffic (`~1.7 req/s`), each server uses `< 1%` CPU (`§27.5`). Artificially forcing servers to launch at 1.7 req/s would add idle servers that serve no real load. Instead, our 2-server floor absorbs 10× Ramadan traffic with room to spare, and the **40% up / 20% down** CPU policy protects against traffic far beyond estimates, expensive queries, or bots: if 1 of 2 servers dies at 40% CPU, the survivor doubles to 80% without falling over, and 20% down prevents flapping (`20% × 1.5 = 30% < 40%`). Our live load test proved **`2 → 3 → 2`** scaling automatically.

### Q10. Why not use scheduled scaling for Ramadan instead of CPU-based scaling?
**Answer:** Three reasons (`§15`): our 2 always-on servers already exceed estimated Ramadan peak traffic; Ramadan shifts ~11 days earlier every year, so a manual schedule risks silent failure if Khalid forgets to update it; and Ramadan demand ramps across an evening across multiple time zones rather than spiking in one second, so a ~5–7 minute CPU reaction time is completely safe.

### Q11. Why cap Auto Scaling at a maximum of 5 servers?
**Answer:** The ceiling is governed by the database and runaway protection, not just server cost (`§8`). Five servers × 5 Gunicorn workers = `25` maximum DB connections, leaving safe headroom under `db.t3.micro`'s `~60` connection limit (including extra servers during rolling deploys and the notifier/adviser sidecars). Five servers also deliver ~5× our estimated peak while capping worst-case monthly spend at `$127.49/mo` (`§27.8`).

### Q12. What happens to a customer mid-checkout if the RDS primary database fails over to its Multi-AZ standby?
**Answer:** Because every store page queries MySQL, customers see the app's clean `503 "We'll be right back"` page for ~1–2 minutes while RDS promotes the synchronous standby and updates DNS (`§7`). No confirmed order is ever lost because commits are synchronous across both AZs. Because checkout is a single MySQL transaction, any uncommitted checkout rolls back cleanly (zero wrong stock deductions), the customer's cart stays intact in their signed session cookie, and clicking "Place order" again succeeds immediately after failover because `app.py` opens a fresh DB connection per request.

---

## Section 3: Database, Backups, DR & 15-Minute Migration Cutover

### Q13. Why RDS Multi-AZ DB Instance (1 standby) instead of Single-AZ or a 3-node Multi-AZ DB Cluster?
**Answer:** Single-AZ requires manual backup restore at 2 AM and loses orders committed since the last restore point (`§7`). A 3-node Multi-AZ DB Cluster requires non-`t` classes (`m5d`+), pays for 3 instances every hour, and its readable standbys cannot help because `app.py` only has one `DB_HOST` (no read-splitting without code changes). A Multi-AZ DB Instance gives automatic failover and zero confirmed order loss at `$33.84/mo` in UAE (`$28.43/mo` in `us-east-1`).

### Q14. Why MySQL 8.4 instead of MySQL 8.0, and why 35-day backup retention?
**Answer:** MySQL 8.0 is past standard support and triggers RDS Extended Support hourly surcharges, whereas MySQL 8.4 is fully compatible with `store.sql` and carries zero Extended Support fee. We chose **35 days** — RDS's maximum retention — because international shipping to Egypt, Turkey, and Indonesia takes 2–4 weeks plus customer complaint time (`§21`). For a few megabytes of data, 35 days costs virtually the same as 7 days and covers the full discovery window with second-level point-in-time recovery.

### Q15. Why one-off `mysqldump` and load instead of AWS DMS for migrating the office database?
**Answer:** DMS shortens downtime when copying hundreds of gigabytes (`§3`). Dar Al-Oud's entire database (`store.sql`) is `16 KB` and copies in seconds. DMS still requires a write freeze before cutover (AWS explicitly warns DMS bidirectional replication has no conflict resolution, risking duplicate order IDs and double-sold stock), and would force Khalid to open firewall/VPN access into the office PC and enable `ROW` binlogs. Dump and load achieves the exact same 5–15 minute cutover with zero office-network risk.

### Q16. Walk through your exact 15-minute migration cutover and rollback plan.
**Answer:** Days before cutover, we build and rehearse the full AWS environment and lower the domain's DNS TTL to a few minutes (`§23`). In an off-season quiet window: (1) stop the office Flask store and serve a static "We're moving, back in a few minutes" HTML page so zero orders land on the old DB; (2) run `mysqldump` and load into private RDS via Session Manager; (3) verify product/order counts (`30` / `60`), photos, and `/admin/orders`, and pre-seed `notified_orders`; (4) point DNS to CloudFront. If verification fails before step 4, we simply restart the office store with zero data loss; after step 4, the untouched office DB stays as the rollback copy.

### Q17. Why UAE (`me-central-1`) + Frankfurt (`eu-central-1`) DR instead of Bahrain or US East?
**Answer:** UAE is far closer than US East to Saudi Arabia, Egypt, Turkey, and Indonesia for uncached HTML pages, costing only `$12.61/mo` (`568 SAR/yr`) more (`§27.1`). Bahrain is `$0.63/mo` cheaper, **but AWS RDS automated backup replication is not supported from Bahrain at all**, which breaks our DR plan. From UAE, AWS supports RDS automated backup replication to Frankfurt. Plus, because CloudFront alarms live in `us-east-1`, hosting in UAE gives us out-of-Region outage detection for free (`§29`).

### Q18. Why Pilot-Light / Backup-and-Restore DR (`4-hour RTO`, `$0.63/mo`) instead of a running Cross-Region Read Replica (`$16.73/mo`)?
**Answer:** In Frankfurt we keep replicated RDS automated backups, S3 Cross-Region Replication for photos, and all `$0` scaffolding pre-built (VPC, security groups, Parameter Store secrets, Beanstalk app bundle) (`§9, §27.3`). Recovery takes **~15 min notice + 1 hr wait** (to avoid unnecessary failback on brief blips) **+ 1–2 hr scripted console rebuild = under 4 hours**. A running replica saves up to ~2 hours (~`750 SAR` once at peak) but costs `753 SAR` **every year** (`$16.73/mo`). We present the replica honestly as an optional upgrade for Abu Khalid.

---

## Section 4: Security, Network Isolation & Least Privilege

### Q19. How do you guarantee no one on the internet can reach the database or SSH into an app server?
**Answer:** RDS sits in 3 private subnets with no Internet Gateway route, `Publicly accessible = No`, and `dar-al-oud-db-sg` allows TCP `3306` **only** from `dar-al-oud-app-sg` (`§16, §17`). EC2 servers launch with **no SSH key pair**, port `22` is closed on every security group, and `dar-al-oud-app-sg` accepts only TCP `80` from `dar-al-oud-alb-sg`. Any break-glass or DB load task uses **SSM Session Manager** — keyless, IAM-authenticated, and logged (`§11`).

### Q20. How do you prevent attackers from bypassing CloudFront and hitting the ALB or S3 directly?
**Answer:** Two independent layers protect the ALB (`§4, §17`): (1) `dar-al-oud-alb-sg` restricts inbound port `80` to AWS's managed prefix list `com.amazonaws.global.cloudfront.origin-facing` (weight `55 ≤ 60`), dropping direct internet scans before the ALB so we aren't billed ALB request units; (2) CloudFront injects a secret `X-Origin-Verify` header (stored in Parameter Store, not readable by EC2), and the ALB returns `403` to any request missing it, blocking other AWS accounts' CloudFront distributions. S3 keeps **Block all public access = ON** and allows `s3:GetObject` strictly from our exact CloudFront Distribution ARN via **Origin Access Control (OAC)**.

### Q21. Why store secrets in Parameter Store instead of plain Beanstalk environment properties — and why not Secrets Manager?
**Answer:** Secrets Manager is not on the hackathon allowed service menu, while Standard `SecureString` parameters with the default AWS KMS key are free (`§19`). Plain Beanstalk properties appear in clear text on the console page Khalid uses daily and travel inside saved configs. Binding all secrets (`SECRET_KEY`, `DB_PASSWORD`, `ADMIN_PASSWORD`, `NOTIFIER_DB_PASSWORD`, `ADVISER_DB_PASSWORD`) via `.ebextensions` `environmentsecrets` removes accidental leak paths and scopes `dar-al-oud-eb-ec2-role` to only the 5 app parameters (never `cloudfront-secret`).

### Q22. Explain your least-privilege database users and IAM roles.
**Answer:** RDS `admin` is used once to initialize tables and users, then never used by the running app. We created **3 scoped MySQL users**:
- `store`: `SELECT, INSERT, UPDATE, DELETE` on store tables only (no `DROP`, no ops tables).
- `notifier`: `SELECT` on orders/items/products + `SELECT, INSERT` on `notified_orders` only (`§28`).
- `adviser`: `SELECT` only on the PII-free `adviser_orders` view + products/items, and `SELECT, INSERT, UPDATE` on `adviser_reports` — MySQL itself denies raw `orders` access (`§30`).
In IAM, `dar-al-oud-eb-ec2-role` has zero `*` Region wildcards: it is restricted to our 5 SSM parameters, 3 SNS topics, Nova Pro's 3 US routing Regions, and Guardrail `jn74ox9yyf20`. The Photo Lambda role can **only** call `cloudfront:CreateInvalidation` on distribution `E12CBJC0IFDDSY`.

### Q23. Isn't CloudFront-to-ALB over plain HTTP port 80 a security gap?
**Answer:** Yes, and we state it openly (`§4`). Customer-to-CloudFront is encrypted HTTPS (`Redirect HTTP to HTTPS`). The origin hop is HTTP only because ACM and Route 53 are blocked in the sandbox, Amazon's `*.elb.amazonaws.com` hostname cannot receive a public certificate, and CloudFront rejects self-signed origin certificates. In production with Abu Khalid's custom domain and ACM, switching this hop to `HTTPS only` is a 2-minute configuration change.

### Q24. What happens during a Layer-7 bot flood targeting uncached dynamic pages?
**Answer:** CloudFront Shield Standard absorbs network/transport DDoS for free, static photo floods hit edge caches, and `max 5` servers protects RDS from connection exhaustion (`§8`). However, because AWS WAF is not on the allowed service menu, uncached HTML page floods still reach the ALB and app servers, raising ALB/CloudFront usage until our AWS Budgets and `scaling-above-2` alarms alert Khalid. In production, adding **AWS WAF rate limiting** (or CloudFront's Free flat-rate plan with 5 bundled WAF rules) closes this residual risk.

---

## Section 5: Cost, Budgets & Business Value (Abu Khalid Perspective)

### Q25. Break down the exact yearly cost comparison — how much does Abu Khalid actually save?
**Answer:** Today's setup costs **`7,980 SAR/yr`**: server PC depreciation (`1,500 SAR`) + electricity (`480 SAR`) + Khalid's maintenance (`6,000 SAR` at 10 hr/mo) (`§25, §27.8`). We exclude the `4,200 SAR/yr` internet line from both sides because the physical shop still needs it. On AWS UAE + Frankfurt DR, the AWS bill is **`4,163 SAR/yr`** On-Demand (`$92.51/mo`), dropping to **`3,512–3,696 SAR/yr`** on a 1-year plan. Adding Khalid's reduced maintenance (`1–2 hr/mo` = `600–1,200 SAR/yr`), total operating cost is **`4,763–5,363 SAR/yr` (`~$106–$119/mo`) On-Demand** — **33–40% cheaper** than today (up to **48% cheaper** after 1-year commitment) and **70%+ below** the `$400/mo` budget.

### Q26. Why recommend starting On-Demand for 1–3 months before committing to a 1-year Savings Plan / Reserved Instance?
**Answer:** Running On-Demand for 3 months in UAE costs only **`117 SAR` (`$10.37/mo`)** more than a 1-year no-upfront plan, while avoiding guessing a `1,452 SAR/yr` (`$387/yr`) non-cancellable commitment (`§27.2, §27.8`). Because a December migration runs straight through Ramadan, Abu Khalid validates real peak sizing first — and if traffic stays steady, can even evaluate a 3-year plan (`3,104 SAR/yr` AWS bill, 25% off).

### Q27. Why not use `t4g.nano` (512 MiB) to save `$7.44/mo` (`335 SAR/yr`)?
**Answer:** Our live `free -m` measurement on AL2023 Python 3.12 with 5 Gunicorn workers showed **`394 MiB` used out of `916 MiB` total** (`373 MiB` available, `0` swap) before even adding `notifier.py` and `adviser.py` (`§27.6`). A `512 MiB` `nano` (~450 MiB usable) would sit dangerously close to Linux OOM-kills under load. One hour of Ramadan downtime (`~375 SAR`) wipes out an entire year of `nano` savings (`335 SAR`).

### Q28. Why are Public IPv4 charges (`$18.25/mo`) almost 20% of your AWS bill, and why didn't you eliminate them?
**Answer:** AWS charges `$0.005/hr` (`$3.65/mo`) per public IPv4 — 3 for the multi-AZ ALB plus 2 for our 2 app servers = `$18.25/mo` (`§26`). Moving the 2 app servers to private subnets saves `$7.30/mo` in IPv4 charges, **but requires NAT Gateways** (`$33/mo` for 1 SPOF NAT, or `$98/mo` across 3 AZs), adding `$29–$95/mo` net. Paying `$7.30/mo` for 2 public IPs is the most cost-effective secure architecture at this scale.

### Q29. How do you guarantee Abu Khalid never gets a surprise AWS bill?
**Answer:** Three guardrails (`§27.4, §27.8`): (1) `max 5` servers caps worst-case compute at `$127.49/mo`; (2) **CloudWatch alarm `dar-al-oud-scaling-above-2`** emails Khalid if a 3rd server stays up for **15 minutes** (catching bugs or bots in 15 min rather than waiting hours for billing data); and (3) **AWS Budgets** emails both Abu Khalid and Khalid at **`$104`** (normal `$91.88` + 1 extra server) and **`$128`** (above worst case). In the sandbox we also set `$30` actual alerts at 20%/50%/80%/100% well before the `$40` freeze.

---

## Section 6: GenAI, Responsible AI, Guardrail Tuning & Saudi PDPL

### Q30. Why build two Bedrock features — both the Weekly Arabic Sales Adviser AND 7-Language Product Descriptions?
**Answer:** They deliver distinct, complementary business value (`§30, §31`): **7-language product descriptions** (`210` descriptions across `ar, id, ms, tr, ur, bn, fr`, live on `/product/16`) directly help international pilgrims buy in their own language and fulfill Stretch Goal #5 cleanly. The **Weekly Arabic Sales Adviser** (`adviser.py`) gives Abu Khalid recurring weekly ROI on his phone — surfacing real starter-data insights like the `10.5×` Bakhoor Rose + Electric Burner bundle, `9.3×` bundle pair, `15%` time-limited slow-mover discounts with a margin reminder, and Ramadan stock warnings for `~25 SAR/yr`.

### Q31. Why did you run Amazon Nova Pro (`us.amazon.nova-pro-v1:0`) in the sandbox instead of Claude Opus 5.5, and how do you enforce valid JSON?
**Answer:** Our Phase 1 design specified Claude Opus 5.5 with **Amazon Nova Pro as documented Plan B** (`§30`). On build day, Anthropic models required a Marketplace use-case form blocked in the sandbox, while `us.amazon.nova-pro-v1:0` is first-party AWS, unlocked immediately, routes strictly within 3 US Regions (`us-east-1/us-east-2/us-west-2`), and is available in-Region in UAE `me-central-1` for production. Because Nova Pro does not support Converse `outputConfig`, both scripts enforce the exact JSON schema via prompt rules + markdown-fence stripping + strict Python schema validation and retry — which also keeps 100% of generated assistant text checked by Bedrock Guardrails.

### Q32. Tell us about your Bedrock Guardrail tuning — what broke when you tested it on real products?
**Answer:** We deployed managed Guardrail **`dar-al-oud-guardrail` (`jn74ox9yyf20`)** and tested it empirically across all 30 real products (`§31`). Version 1 caught **two real Arabic false positives**: (1) PII `Name` blocked **`OUD-002` (`دهن عود هندي`)** because `هندي` matched a personal name; (2) `ReligiousRewardClaims` blocked **`PRF-001` (`مسك الطهارة`)** because "purity" triggered religious-merit detection. We tuned iteratively **`v1 → v3`**: keeping Harmful Content filters, Prompt Attack (`High`), Profanity, `MedicalHealthClaims`, `FakeUrgencyOrAutoChanges`, and contact PII (`Email`, `Phone`, `Address`). On `v3`, all **210 translations** passed with **`0` placeholders**, and we verified live `GUARDRAIL_INTERVENED` blocks on health cure claims, fake urgency, and customer PII.

### Q33. Why didn't you use a Bedrock Knowledge Base (RAG)?
**Answer:** Our entire catalog is 30 SKUs (`~12 KB` total JSON for the adviser, short rows for the translator), which fits cleanly inside the prompt with deterministic SQL aggregation (`§31`). A Bedrock Knowledge Base requires an OpenSearch Serverless vector store — which is both **blocked in the sandbox** and expensive, unnecessary infrastructure for 30 products. It is documented as our Phase 2+ growth path if Dar Al-Oud expands to 500+ SKUs, supplier PDFs, or customer-facing FAQ chat.

### Q34. Why run `translate_products.py` as an on-demand CLI (`Option A`) instead of a Lambda or always-on Procfile worker?
**Answer:** Three reasons (`§31`): (1) **Human-in-the-loop Responsible AI** — `--preview` lets Khalid and Abu Khalid review customer-facing translations before `--apply` writes to RDS; (2) **Zero idle RAM** on `t3.micro` (an always-on worker would burn ~40 MiB polling an empty table 99.9% of the year); and (3) a VPC Lambda would need paid Bedrock VPC endpoints (`~$8.83/mo/AZ`) and would race against SQL product inserts. If a new product isn't translated yet, `app.py` falls back safely to English.

### Q35. How does your architecture handle Saudi PDPL (Personal Data Protection Law) compliance?
**Answer:** We separate AI processing from transactional PII honestly (`§27.1, §31`):
1. **Zero PII reaches Bedrock:** `adviser.py` queries the `adviser_orders` SQL view (MySQL denies `customer_name` and `email`), `translate_products.py` reads only public catalog text, Guardrail `v3` blocks contact PII, and AWS Bedrock never stores or trains on prompts.
2. **Cross-border transparency (PDPL Article 29 + SDAIA Transfer Regulation):** Transactional `orders`, `notifier.py` emails, and Frankfurt DR backups cross Saudi borders today while hosted in UAE/Frankfurt. Therefore, production go-live uses **unmodified SDAIA Controller-to-Processor (C2P) Standard Contractual Clauses (SCCs)** via the AWS DPA, a documented **Transfer Risk Assessment (TRA)**, and a checkout privacy notice — followed by migration into the **AWS Saudi Arabia Region** (`me-central-2`, 3 AZs, announced for Dec 2026) as soon as it opens.

---

## Section 7: Operations, Stretch Goals & Sandbox vs. Production Adaptations

### Q36. How does your Order Notifier (`notifier.py`) guarantee zero missed orders, zero duplicate emails across 2+ servers, and zero past-order spam?
**Answer:** `notifier.py` runs as a `$0` Procfile sidecar on every server (no EventBridge required) and polls every 60 seconds (`§28`). It does **not** track "last order ID" (which skips slower concurrent commits during Ramadan). Instead, for each order missing from `notified_orders`, it executes `INSERT` into `notified_orders` (where `order_id` is the primary key), publishes to `dar-al-oud-orders`, and then `COMMIT`s. MySQL's PK lock ensures only one server sends each order; rolling back on SNS/server failure guarantees zero missed orders; `wait_timeout = 120` releases stuck locks if a server dies mid-send; and pre-seeding orders `1–60` before granting `notifier` privileges prevented past-order spam.

### Q37. How do photo updates work so Khalid never forgets to clear CloudFront's 1-year cache?
**Answer:** CloudFront caches `/images/*` for **1 year** (`dar-al-oud-photos-1yr`) while S3 sets `Cache-Control: max-age=3600` (1-hour browser cache) (`§22`). When Khalid uploads a replacement photo under the same filename to `dar-al-oud-photos-sam/images/`, an S3 event triggers `dar-al-oud-cloudfront-invalidate` Lambda, which creates a CloudFront invalidation within **~5 seconds** (verified live; first 1,000 paths/month free). Because the Lambda never touches RDS, it runs outside the VPC with zero NAT/endpoint cost, and `dar-al-oud-photo-lambda-errors` alerts Khalid if it ever fails.

### Q38. Why split alerts into 4 SNS topics instead of emailing everything to Abu Khalid and Khalid?
**Answer:** Alert fatigue breaks operations (`§24`). Abu Khalid only receives what requires an owner decision or emergency escalation: **`dar-al-oud-critical`** (store completely down, backup if Khalid is unreachable), **AWS Budgets**, **`dar-al-oud-orders`** (new orders), and **`dar-al-oud-adviser`** (Saturday morning advice). Technical signals — ALB 5xx, RDS failovers, `scaling-above-2`, photo Lambda errors, and adviser failures — go strictly to **`dar-al-oud-ops`** (Khalid only) so deploy noise never trains Abu Khalid to ignore real outages.

### Q39. How does your live sandbox build differ from the production UAE design — and what changes on go-live?
**Answer:** Only sandbox-enforced constraints differ; the architecture is identical:
- **Region:** `us-east-1` sandbox → UAE `me-central-1` + Frankfurt `eu-central-1` DR (then AWS Saudi Region once live).
- **Compute/DB family:** `t3.micro` / `db.t3.micro` (x86) → `t4g.micro` / `db.t4g.micro` (Graviton ARM, ~18% cheaper) via one config change.
- **Domain & Origin TLS:** `*.cloudfront.net` + HTTP origin → Abu Khalid's custom domain + ACM certificates + `HTTPS only` origin + AWS WAF rate limiting.
- **Protection flags:** RDS Deletion Protection = ON and CloudWatch Log Retention = Keep on termination.

### Q40. How do you ensure every Auto Scaling server boots with identical Python dependencies?
**Answer:** After our first deploy on AL2023 Python 3.12, we captured the exact `pip freeze` output (all 19 direct and indirect packages) from the live server and locked `deploy/requirements.txt` (`§18`). Every scaling event or replacement installs the exact same tested versions without requiring Khalid to maintain custom AMIs or rebuild OS patches.

---

## Section 8: Hard-Ball / Trap Questions

### Trap 1: *"Why didn't you deploy Frankfurt DR in the sandbox?"*
**Answer:** Two hard hackathon rules (`requirements-tiers.md`, `§9`): the brief explicitly states **"Work only in the Region your organizers assign"** (`us-east-1`), and the sandbox IAM boundary blocks multi-Region resource creation. Instead of violating the rule, we designed DR Option B fully for Abu Khalid's production UAE → Frankfurt setup (verified against AWS's RDS backup-replication matrix, priced at `$0.63/mo`, with pre-built `$0` scaffolding and a 4-hour RTO runbook) and enabled S3 Bucket Versioning + 35-day automated RDS backups in our live sandbox build so the exact production primitives are active today.

### Trap 2: *"What if CloudFront or RDS fails — doesn't your shallow `/health` hide a DB outage?"*
**Answer:** Keeping `/health` shallow is deliberate (`§20, §29`). If `/health` queried RDS, a routine 1–2 minute Multi-AZ failover would fail every server simultaneously, causing Auto Scaling to terminate and replace healthy instances and turning a 2-minute pause into a longer outage. We cover the shallow-check blind spot with **three layers**: (1) `dar-al-oud-alb-5xx-errors` alerts Khalid in 5 minutes if even one server loses DB access; (2) `dar-al-oud-rds-events` emails Khalid immediately on RDS failover/failure; and (3) **`dar-al-oud-cloudfront-5xx-store-down`** (running in `us-east-1`, outside UAE) emails both Abu Khalid and Khalid if `>= 75%` of customers get `5xx` for 10 consecutive minutes — catching DB outages, bad deploys, and full-Region failures without false alarms during self-healing failovers. If CloudFront itself had a global outage, that is an AWS-managed edge plane event beyond a single-origin store's control, covered by AWS Health.

### Trap 3: *"Why did Nova Pro say 'medium' confidence on 2 orders when your prompt told it to say 'low' below 5 orders?"*
**Answer:** Great catch — and it proves exactly why we built defense-in-depth (`§30, §31`). LLMs treat prompt instructions as soft guidance, not hard guarantees: Nova Pro accurately cited the real `10.5×` and `9.3×` bundle lifts, valid SKUs, and `15%` discount cap, yet still softened the confidence label to `"medium"` on a 2-order pair. That is why we enforce **three independent safety layers**: (1) Bedrock Guardrail `v3` at the API boundary; (2) deterministic Python post-validation (which enforces valid SKUs, `<= 20%` discount cap, future end dates, and `<= 5` actions — and trivially lets us add a 3-line deterministic clamp forcing `confidence = "low"` whenever `orders_together < 5`); and (3) **strictly advisory output** — the adviser never writes prices or stock to the database without Abu Khalid's approval.

### Trap 4: *"Isn't putting EC2 app servers in public subnets insecure?"*
**Answer:** We evaluated private app servers with NAT Gateways and priced both (`§16, §26`). A single NAT Gateway adds `$29.43/mo` net and introduces a single point of failure for booting new servers; three NAT Gateways across 3 AZs add **`$95.13/mo` — more than the entire store's AWS bill**. Our app servers hold zero customer data (RDS is strictly private, photos are in private S3, secrets are in Parameter Store), have no SSH keys, port `22` is closed everywhere, and `dar-al-oud-app-sg` accepts traffic solely from `dar-al-oud-alb-sg`. The residual risk is narrow — a misconfigured security group rule — and private subnets + NAT Gateways are our documented upgrade path once revenue justifies doubling infrastructure spend.

### Trap 5: *"Why didn't you use Lightsail, ECS, Aurora, Secrets Manager, or Route 53?"*
**Answer:** Each was ruled out either by the hackathon's allowed service menu or by concrete technical fit (`requirements-tiers.md`, `§1, §7, §19`):
- **ECS, Aurora, Secrets Manager, Route 53, ACM, WAF, EventBridge:** explicitly **blocked** (not on the hackathon allowed service menu). We substituted allowed equivalents cleanly (Elastic Beanstalk, RDS MySQL 8.4 Multi-AZ, Parameter Store `SecureString`, CloudFront built-in TLS, Procfile sidecars).
- **Lightsail:** allowed on the menu, but **rejected** because Lightsail has no Auto Scaling — it fails Must-have #3 (*Ready for Ramadan automatic scaling*).
- Even in production, RDS MySQL `db.t4g.micro` (`$33.84/mo` Multi-AZ) beats Aurora on cost for a `16 KB` shop database, while Route 53 + ACM + WAF are our exact go-live production additions for Abu Khalid's custom domain.
