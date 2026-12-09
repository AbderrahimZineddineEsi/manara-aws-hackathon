# Jury Q&A Flashcards — Dar Al-Oud, Always Open (Team SAM)

Speak every answer in **15 seconds**: say the bold line out loud, then stop. Only add *"If they push"* if a judge asks a follow-up. Citations (`§X`) map to `docs/decisions.md`.

**Quick Links**
- **Live Store (HTTPS, 8 languages on `/product/16`):** `https://d3tpjv12mjgmtd.cloudfront.net`
- **Public Jury Repo:** `https://github.com/AbderrahimZineddineEsi/aws-manarah-hackathon-official`
- **UAE Pricing Calculator:** `https://calculator.aws/#/estimate?id=c08faf90976b8645a6999c510fe9a1a96d0c1f35`

---

## Memorize These 10 Numbers (30-Second Cheat Box)

| # | Metric | Exact Verified Fact |
|---|---|---|
| 1 | **Yearly Cost & Savings** | **`4,763–5,363 SAR/yr`** total (`~$106–$119/mo` incl. Khalid `1–2 h/mo` & DR) vs. Today **`7,980 SAR/yr`** = **33–40% savings** (`70%+` under `$400/mo` budget). AWS bill: `$92.51/mo` On-Demand (`4,163 SAR/yr`) or `3,696 SAR/yr` on 1-yr plan. |
| 2 | **Cost Guardrails** | Prod Budgets: **`$105` / `$129`** (worst-case 5 servers = `$127.49/mo`). Sandbox: **`$30`** budget (`$0.00` used at capture, `$40` freeze cap). |
| 3 | **Live RAM (`t3.micro`)** | Web-only: `394 / 916 MiB`. **All 3 Procfile processes (`web` + `notifier` + `adviser`): `465 / 916 MiB` used** (`303 MiB` free, `0` swap) — exceeds `t4g.nano` usable RAM (`~450 MiB`), proving `nano` would OOM-kill. |
| 4 | **Stop-a-Server Failover** | **Run 2:** `19 s` ALB drain / `76 s` replacement. **Run 3:** `~22 s` ALB drain, **`83/83`** `HTTP 200` on survivor, Order `#69` (`SAR 450`) placed while down (**`0` lost orders**), full 2-server recovery in **`2 min 27 s`**. |
| 5 | **Auto Scaling Load Test** | **`53,137` requests in `285.5 s` (`186.1 req/s`, `0` errors = `0.00%`)**; CPU `0.79% → 93.41%`; scaled **`2 → 3 → 2`** across all 3 AZs (`us-east-1a/1b/1c`) in `7 min 33 s`. |
| 6 | **Global Speed (`< 2.5 s`)** | Google PageSpeed Insights: **Desktop `100/100` (`LCP 0.3 s`)**, **Mobile Slow 4G `100/100` (`LCP 1.0 s`, FCP `0.9 s`, TBT `0 ms`, CLS `0`)**, Best Practices `100/100`. |
| 7 | **`99.9%` Uptime Framing** | Explicitly a **target** (an annual SLA `≤ 8.76 h/yr` cannot be proven in 2 days), backed by Multi-AZ RDS, 3-AZ ASG self-healing, `0.00%` load-test errors, and an out-of-Region CloudFront 5xx alarm in `us-east-1`. |
| 8 | **Database, DR & Cutover** | RDS `MySQL 8.4` Multi-AZ (private, encrypted, **35-day** backups + PITR), **4-hr RTO** Frankfurt DR (`$0.63/mo`), **5–15 min** `mysqldump` cutover (`16 KB` DB), **`0` lines** changed in `app.py`. |
| 9 | **GenAI & Guardrails** | `us.amazon.nova-pro-v1:0` (Plan B, 3 US Regions, zero `*` Region wildcards). **2 features:** `adviser.py` (real 5-action Arabic email) + `translate_products.py` (**210 descriptions / 8 live languages**, `0` placeholders). Guardrail **`jn74ox9yyf20`** tuned **`v1 → v3`**; MySQL denies `adviser` access to `orders`. |
| 10 | **Saudi PDPL (Art. 29)** | **Zero PII to Bedrock.** Transactional `orders` + Frankfurt DR use **unmodified SDAIA C2P SCCs** (AWS DPA) + **TRA** + checkout notice until migrating to **AWS Saudi Arabia Region** (announced for Dec 2026, 3 AZs, planned `me-central-2`, not yet GA). |

---

## 1. Architecture & Zero Code Changes

### Q1. Which of the 7 Rs strategy did you follow — why not Rehost or Refactor?
**Say (15 sec):** **We followed Replatform (`§10`). Refactor is ruled out because we changed `0` lines of `app.py`, and Rehost on raw EC2 leaves OS patching, MySQL backups, and failover scripting on Khalid.**
*If they push:* Replatform swaps the surrounding infrastructure for Elastic Beanstalk, Multi-AZ RDS, S3, and CloudFront purely through existing environment variables (`DB_HOST`, `IMAGE_BASE_URL`, `SECRET_KEY`).

### Q2. Why Elastic Beanstalk instead of building EC2 + Auto Scaling by hand?
**Say (15 sec):** **Beanstalk provisions the exact same EC2, Auto Scaling Group, Launch Template, and ALB at the same price, while giving Khalid rolling deploys, one-click rollback, and one health console (`§1`).**
*If they push:* We override Beanstalk's risky defaults (separate RDS, `/health` ELB checks, Parameter Store secrets) and pin all `19` live `pip freeze` packages in `deploy/requirements.txt` so every new server boots identically (`§18`).

### Q3. Why store product photos in S3 + CloudFront instead of EFS or EBS?
**Say (15 sec):** **EBS is locked to one server in one AZ, and EFS risks failed NFS mounts during Ramadan scale-ups with no simple upload UI for Khalid (`§2`). S3 + CloudFront decouples photos from app servers via `IMAGE_BASE_URL=/images`.**
*If they push:* International buyers load photos from edge caches, delivering **Desktop `LCP 0.3 s`** and **Mobile Slow 4G `LCP 1.0 s`** (`100/100` on PageSpeed Insights).

### Q4. How did you add 7 languages, order emails, and an AI adviser without touching `app.py`?
**Say (15 sec):** **`app.py` already reads `product_descriptions` and `/lang/<code>`, so `translate_products.py` activates all 8 languages externally (`§31`), while `notifier.py` and `adviser.py` run as `Procfile` sidecars alongside `web` (`§28, §30`).**
*If they push:* CloudFront routes `/images/*` directly to S3 with `IMAGE_BASE_URL=/images`, keeping `app.py` at `0` modified lines.

### Q5. Why 5 Gunicorn sync workers per server instead of 2 or threaded workers?
**Say (15 sec):** **The README's 2 workers assumed MySQL shared one laptop; with RDS separate on 2 vCPUs, `(2 × 2) + 1 = 5` sync workers prevents one slow request from blocking others (`§13`).**
*If they push:* Sync workers keep DB connection math exact (`1` worker = at most `1` DB connection), so `max 5` servers = `25` connections — well below `db.t3.micro`'s `~60` limit.

### Q6. Why put CloudFront in front of dynamic HTML pages, not just `/images/*`?
**Say (15 sec):** **ACM and Route 53 are blocked in the sandbox and `*.elb.amazonaws.com` cannot get a trusted TLS certificate, so CloudFront provides trusted HTTPS and unifies `/images/*` (S3) and dynamic pages (ALB) under one URL (`§4`).**
*If they push:* The `*` behavior enforces `CachingDisabled` + `AllViewer`, guaranteeing carts, query strings, and `/admin/orders` Basic Auth never cache or leak.

---

## 2. High Availability, Failover & Auto Scaling

### Q7. How can you prove `99.9%` uptime in a 2-day hackathon?
**Say (15 sec):** **We do not claim to mathematically prove an annual `99.9%` SLA (`≤ 8.76 h/yr`) in 48 hours — we label `99.9%` a target and prove every mechanism that achieves it.**
*If they push:* Specifically: Multi-AZ RDS automatic failover, 3-AZ Auto Scaling self-healing (`~22 s` drain, `0` lost orders), `0.00%` errors across `53,137` load-test requests, and a global CloudFront 5xx alarm in `us-east-1`.

### Q8. Walk through your live Stop-a-Server test — what happened to active customers?
**Say (15 sec):** **Our tuned ALB health check (`/health`, 10 s interval, 2 failures) drained the stopped server in `19 s` (Run 2) and `~22 s` (Run 3), while the surviving server returned `83/83` consecutive `HTTP 200`s (`§20`).**
*If they push:* Because `SECRET_KEY` lives in Parameter Store, the customer's cart cookie survived the server switch, Order `#69` (`SAR 450`) completed with **`0` lost orders**, and Auto Scaling restored 2 full servers in `76 s` (Run 2) / `2 min 27 s` (Run 3).

### Q9. Walk through your Auto Scaling load test — and why scale at `40%` CPU instead of `10×` traffic?
**Say (15 sec):** **We drove `53,137` requests in `285.5 s` (`186.1 req/s`, `0.00%` errors); CPU rose `0.79% → 93.41%`, Auto Scaling scaled `2 → 3` across all 3 AZs and back `3 → 2` automatically in `7 min 33 s`.**
*If they push:* Estimated 10× Ramadan traffic (`~1.7 req/s`) uses `< 1%` CPU on 2 servers, so scaling at `40%` up / `20%` down absorbs unexpected spikes or bots while ensuring a surviving server stays at `80%` if one dies at `40%` (`§27.5`).

### Q10. Why span 3 AZs with a minimum of 2 servers, and why cap at 5?
**Say (15 sec):** **Two always-on servers across 2 AZs already survive any server or AZ outage at 50% lower compute cost than 3, while the 3rd AZ's subnets cost `$0` and provide spare replacement capacity (`§6, §8`).**
*If they push:* Capping at `max 5` servers limits DB connections to `25` (`5 × 5` workers, safely under `db.t3.micro`'s `~60` limit) and bounds worst-case monthly AWS spend to `$127.49/mo` (`§27.8`).

### Q11. Why CPU-based scaling instead of scheduled scaling for Ramadan?
**Say (15 sec):** **Two servers already exceed estimated Ramadan peak traffic, and Ramadan shifts ~11 days earlier every year, so a manual schedule risks silent failure if Khalid forgets to update it (`§15`).**
*If they push:* Ramadan traffic ramps over an evening across multiple time zones rather than spiking in one second, so a ~5–7 minute CPU reaction time is safe.

### Q12. What happens mid-checkout if the RDS primary database fails over?
**Say (15 sec):** **Customers see the app's clean `503 "We'll be right back"` page for ~1–2 minutes while Multi-AZ promotes the synchronous standby, and zero confirmed orders are ever lost (`§7`).**
*If they push:* Checkout is a single MySQL transaction, so uncommitted orders roll back cleanly (no wrong stock deductions), the cart stays in the signed cookie, and retrying succeeds immediately because `app.py` opens a fresh DB connection per request.

---

## 3. Database, DR, Cutover & Operations

### Q13. Why RDS Multi-AZ Instance (`MySQL 8.4`, `35-day` backups) instead of Single-AZ or a 3-node Cluster?
**Say (15 sec):** **Single-AZ loses recent orders and requires manual 2 AM restores, while a 3-node Cluster needs expensive non-`t` instances and `app.py` cannot split reads across a single `DB_HOST` (`§7`).**
*If they push:* `MySQL 8.4` avoids `MySQL 8.0` Extended Support surcharges, and **35-day** PITR covers 2–4 week international shipping plus dispute windows at virtually the same cost as 7 days (`§21`).

### Q14. Why `mysqldump` instead of AWS DMS — and how does your 15-minute cutover & rollback work?
**Say (15 sec):** **The entire database is `16 KB` and loads in seconds, whereas DMS still requires a write freeze and forces opening office firewall/VPN ports and `ROW` binlogs (`§3`).**
*If they push:* After lowering DNS TTL days ahead, we serve a static "We're moving" page, load `mysqldump` via Session Manager, verify `30` products / `60` orders and pre-seed `notified_orders`, then flip DNS (`§23`) — restarting the untouched office store is an instant rollback if checks fail.

### Q15. Why UAE (`me-central-1`) + Frankfurt (`eu-central-1`) DR instead of Bahrain or US East?
**Say (15 sec):** **UAE gives low latency to Saudi Arabia, Egypt, Turkey, and Indonesia for only `$12.61/mo` more than US East, whereas Bahrain does NOT support AWS RDS automated backup replication (`§27.1`).**
*If they push:* From UAE, AWS supports RDS automated backup replication to Frankfurt, and CloudFront's `us-east-1` alarm gives us free out-of-Region outage detection (`§29`).

### Q16. Why Backup-and-Restore DR (`4-hr RTO`, `$0.63/mo`) instead of a running Read Replica — and why isn't DR live in the sandbox?
**Say (15 sec):** **A running Read Replica costs `753 SAR/yr` (`$16.73/mo`) every year just to save ~2 hours once, whereas Frankfurt backups + S3 CRR + `$0` pre-built VPC/Beanstalk scaffolding achieve `< 4 hr` RTO for `$0.63/mo` (`§9, §27.3`).**
*If they push:* Hackathon rules restrict live builds to one assigned Region (`us-east-1`) and block multi-Region IAM actions, so we enabled S3 Versioning + 35-day RDS backups live and documented the Read Replica as an optional upgrade for Abu Khalid.

### Q17. How do `notifier.py` order emails guarantee zero missed orders, zero duplicates, and zero old-order spam?
**Say (15 sec):** **Each server's `Procfile` sidecar polls every `60 s`, inserts into `notified_orders` (primary key `order_id`), publishes to `dar-al-oud-orders`, and only then commits (`§28`).**
*If they push:* MySQL's PK lock prevents duplicates across 2+ servers, rollback on SNS failure prevents missed orders, `wait_timeout = 120` clears stuck locks, and pre-seeding orders `1–60` stopped past-order spam.

### Q18. How do photo updates, 4 SNS alert topics, and shallow `/health` monitoring work together?
**Say (15 sec):** **Uploading to S3 `images/` triggers a Lambda outside the VPC that invalidates CloudFront in `~5 s` (`§22`), while 4 SNS topics separate Abu Khalid's owner alerts from Khalid's technical alerts (`§24`).**
*If they push:* `/health` stays shallow so a 2-minute Multi-AZ failover never triggers Auto Scaling replacement storms; DB and full-Region outages are caught by `alb-5xx-errors` (5 min), `rds-events` (instant), and `cloudfront-5xx-store-down` in `us-east-1` (`>= 75%` 5xx for 10 min) (`§20, §29`).

---

## 4. Security, Network Isolation & Saudi PDPL

### Q19. How do you guarantee no one on the internet can reach RDS or SSH into an app server?
**Say (15 sec):** **RDS sits in 3 private subnets (`Publicly accessible = No`) accepting TCP `3306` only from `dar-al-oud-app-sg`, while EC2 has zero SSH keys and port `22` is closed everywhere (`§16, §17`).**
*If they push:* Any admin or DB load session uses IAM-authenticated, logged **SSM Session Manager** (`§11`), and `dar-al-oud-app-sg` accepts only TCP `80` from `dar-al-oud-alb-sg`.

### Q20. Isn't putting EC2 app servers in public subnets insecure?
**Say (15 sec):** **App servers store zero customer data (RDS and S3 are private, secrets are in Parameter Store), have port `22` closed, and only accept traffic from the ALB security group (`§16`).**
*If they push:* Moving 2 servers to private subnets requires NAT Gateways (`$29.43/mo` SPOF or `$95.13/mo` across 3 AZs — more than the entire store's AWS bill), so private subnets + NAT are a documented later-stage upgrade (`§26`).

### Q21. How do you stop attackers from bypassing CloudFront to hit ALB or S3 — and what about HTTP origin or L7 bots?
**Say (15 sec):** **The ALB only allows AWS's CloudFront prefix list (`weight 55 ≤ 60`) plus a secret `X-Origin-Verify` header (returning `403` otherwise), and S3 is private via CloudFront OAC (`§4, §17`).**
*If they push:* Origin-to-ALB is HTTP only because ACM/Route 53 are blocked in the sandbox, and L7 uncached floods are mitigated by `max 5` servers + `scaling-above-2` + Budgets; production adds a custom domain + ACM `HTTPS only` origin + **AWS WAF** rate limiting.

### Q22. Why Parameter Store `SecureString` instead of Beanstalk properties or Secrets Manager?
**Say (15 sec):** **Secrets Manager is blocked on the hackathon menu, while Standard `SecureString` parameters (default AWS KMS key) are free and avoid exposing clear-text passwords on Khalid's Beanstalk console (`§19`).**
*If they push:* All 6 secrets live in Parameter Store; `.ebextensions` binds the 5 app secrets to EC2, while `cloudfront-secret` is never readable by EC2.

### Q23. How do you enforce least privilege across MySQL users and IAM roles?
**Say (15 sec):** **After setup, the RDS `admin` user is never used; we run 3 scoped MySQL users (`store`, `notifier`, `adviser`) and zero `*` Region wildcards in IAM (`§28, §30`).**
*If they push:* We verified live that MySQL rejects `adviser` reading raw customer data (`SELECT command denied to user 'adviser' for table 'orders'`), and the Photo Lambda can only invalidate distribution `E12CBJC0IFDDSY`.

### Q24. How does your architecture comply with Saudi PDPL (Article 29 + SDAIA)?
**Say (15 sec):** **Zero PII ever reaches Bedrock (`adviser_orders` SQL view + public catalog + Guardrail `v3` + no retention/training), and transactional cross-border storage is governed openly under PDPL Article 29 (`§27.1, §31`).**
*If they push:* Production go-live uses **unmodified SDAIA C2P Standard Contractual Clauses (SCCs)** via the AWS DPA, a documented **Transfer Risk Assessment (TRA)**, and a checkout privacy notice — migrating into the **AWS Saudi Arabia Region** (announced for Dec 2026, 3 AZs, planned `me-central-2`, not yet GA) once open.

---

## 5. Cost, Budgets & Business Case

### Q25. How much does Abu Khalid actually save per year?
**Say (15 sec):** **Total operating cost drops from `7,980 SAR/yr` today to `4,763–5,363 SAR/yr` (`~$106–$119/mo`) On-Demand — saving 33–40% immediately, and up to 48% on a 1-year plan (`§25, §27.8`).**
*If they push:* AWS UAE + DR is `$92.51/mo` (`4,163 SAR/yr`, or `3,696 SAR/yr` on 1-yr plan) plus Khalid's `1–2 h/mo` (`600–1,200 SAR/yr`); we exclude the shop's `4,200 SAR/yr` internet line from both sides and report last Ramadan's `18,000 SAR` outage separately as removed risk.

### Q26. Why start On-Demand for 1–3 months before committing to a 1-year Savings Plan / Reserved Instance?
**Say (15 sec):** **Waiting 3 months costs only `117 SAR` extra in UAE while avoiding a non-cancellable `1,452 SAR/yr` commitment before measuring real Ramadan traffic (`§27.2, §27.8`).**
*If they push:* Once Ramadan peak sizing is validated in production, Abu Khalid can lock in a 1-year (`3,696 SAR/yr` AWS bill) or 3-year (`3,104 SAR/yr`) plan with zero guesswork.

### Q27. Why not use `t4g.nano` (`512 MiB`) to save `$7.44/mo` (`335 SAR/yr`)?
**Say (15 sec):** **Live `free -m` on `t3.micro` measured `394 / 916 MiB` web-only and `465 / 916 MiB` with all 3 Procfile processes (`web` + `notifier` + `adviser`) running (`303 MiB` free, `0` swap) (`§27.6`).**
*If they push:* That literally exceeds a `512 MiB` `t4g.nano`'s usable RAM (`~450 MiB`), proving `nano` would OOM-kill — and a single hour of Ramadan downtime (`~375 SAR`) erases a full year of `nano` savings (`335 SAR`).

### Q28. Why are Public IPv4 charges (`$18.25/mo`) almost 20% of the AWS bill?
**Say (15 sec):** **AWS charges `$3.65/mo` per public IPv4 — 3 for the multi-AZ ALB plus 2 for our 2 app servers = `$18.25/mo` (`§26`).**
*If they push:* Removing the 2 EC2 public IPs saves `$7.30/mo` but requires NAT Gateways (`$33–$98/mo`), adding `$29–$95/mo` net.

### Q29. How do you guarantee zero bill shock — and what changes from sandbox to production?
**Say (15 sec):** **Three caps prevent surprises: `max 5` servers (`$127.49/mo` ceiling), `scaling-above-2` alert after `15 min`, and AWS Budgets at `$105` / `$129` (`$30` sandbox budget, `$0.00` used at capture, `$40` freeze) (`§27.4, §27.8`).**
*If they push:* Production keeps the exact same architecture, changing only sandbox constraints: `us-east-1` → UAE `me-central-1` + Frankfurt DR, `t3`/`db.t3` → Graviton `t4g`/`db.t4g` (~18% cheaper), custom domain + ACM `HTTPS` origin + WAF, and RDS Deletion Protection ON.

---

## 6. GenAI, Responsible AI & Guardrails

### Q30. Why build two Bedrock features instead of one?
**Say (15 sec):** **They deliver complementary value: `translate_products.py` powers `210` product descriptions across `8` live languages (`/product/16`), while `adviser.py` emails Abu Khalid 5 grounded Arabic weekly actions for `~25 SAR/yr` (`§30, §31`).**
*If they push:* On the starter dataset, `adviser.py` surfaced real `10.5×` and `9.3×` bundle pairs, `15%` time-limited slow-mover discounts with a margin reminder, and Ramadan stock alerts — all with `0` edits to `app.py`.

### Q31. Why Amazon Nova Pro (`us.amazon.nova-pro-v1:0`) instead of Claude Opus 5.5, and how do you enforce valid JSON?
**Say (15 sec):** **Anthropic's Marketplace use-case form is blocked in the sandbox, so we executed our documented Plan B: first-party `us.amazon.nova-pro-v1:0`, routing strictly within 3 US Regions with zero `*` Region wildcards (`§30`).**
*If they push:* In production UAE, Nova Pro runs in-Region in `me-central-1`; both scripts enforce strict JSON via prompt rules, markdown-fence stripping, and deterministic Python schema validation with retry, keeping 100% of text checked by Bedrock Guardrails.

### Q32. What broke during Bedrock Guardrail testing (`v1 → v3`), and what did you verify live?
**Say (15 sec):** **Guardrail `jn74ox9yyf20` `v1` hit two real Arabic false positives: PII `Name` blocked `دهن عود هندي` (`OUD-002`) and `ReligiousRewardClaims` blocked `مسك الطهارة` (`PRF-001`) (`§31`).**
*If they push:* Tuning `v1 → v3` kept Harmful Content, Prompt Attack (`High`), Profanity, `MedicalHealthClaims`, `FakeUrgencyOrAutoChanges`, and contact PII — passing all `210` translations (`0` placeholders) while returning live `GUARDRAIL_INTERVENED` on medical cures, fake urgency, and customer PII.

### Q33. Why did Nova Pro output `"medium"` confidence on 2 orders when your prompt asked for `"low"` below 5?
**Say (15 sec):** **Because LLMs treat prompts as soft guidance, which is why we never rely on prompts alone (`§30, §31`).**
*If they push:* We enforce three layers: Guardrail `v3`, deterministic Python validation (which enforces valid SKUs, `<= 20%` discount cap, future dates, `<= 5` actions, and can trivially clamp `confidence = "low"` when `orders_together < 5`), and strictly advisory output that never mutates DB prices or stock.

### Q34. Why no Bedrock Knowledge Base (RAG), and why run `translate_products.py` as an on-demand CLI?
**Say (15 sec):** **The entire catalog is 30 SKUs (`~12 KB`), which fits directly into the prompt without paying for OpenSearch Serverless (also blocked in the sandbox) (`§31`).**
*If they push:* Running `translate_products.py` as an on-demand CLI gives human-in-the-loop review (`--preview` before `--apply`), burns `0 MiB` idle RAM on `t3.micro`, and avoids paid VPC Bedrock endpoints (`~$8.83/mo/AZ`).

---

## Rapid-Fire: "Why Not X?"

| Alternative | 1-Line Reason Rejected |
|---|---|
| **Lightsail** | No Auto Scaling — fails Must-have #3 (*Ready for Ramadan*). |
| **ECS / Aurora / Secrets Manager / Route 53 / ACM / WAF / EventBridge** | Blocked on the hackathon allowed service menu; replaced cleanly with allowed equivalents (Route 53, ACM, and WAF are added at production go-live). |
| **Raw EC2 (Rehost)** | Leaves OS patching, manual MySQL backups, and custom failover scripts on Khalid. |
| **Code Rewrite (Refactor)** | Prohibited by the hackathon rule (`0` lines edited in `app.py`). |
| **EFS / EBS for Photos** | EBS is single-AZ/single-server; EFS adds boot-mount failure risk and no simple upload UI. |
| **Single-AZ RDS / 3-Node Cluster** | Single-AZ loses orders on failure; 3-node Cluster needs non-`t` instances and `app.py` cannot split reads. |
| **`MySQL 8.0`** | Past standard support — triggers RDS Extended Support hourly fees. |
| **AWS DMS** | Overkill for a `16 KB` DB, still needs a write freeze, and requires opening office firewall/VPN ports. |
| **Bahrain (`me-south-1`)** | AWS RDS automated backup replication is unsupported from Bahrain, breaking DR. |
| **Cross-Region Read Replica** | Costs `753 SAR/yr` (`$16.73/mo`) vs. `$0.63/mo` backup DR to save ~2 hours once (offered as optional upgrade). |
| **`t4g.nano` (`512 MiB`)** | Live 3-process RAM (`465 MiB`) exceeds usable `nano` RAM (`~450 MiB`) → OOM-kill risk. |
| **Private EC2 + NAT Gateways** | Adds `$29–$95/mo` net (more than the entire store's AWS bill) for servers holding zero customer data. |
| **Bedrock KB (OpenSearch RAG)** | Blocked in sandbox and unnecessary for 30 SKUs (`~12 KB`); documented Phase 2+ growth path. |
