# Architecture decision record: Dar Al-Oud on AWS

One row per AWS service we use: the need it meets, why we chose it, and the alternative we rejected. Numbers are USD per month for the production Middle East (UAE) Region (`me-central-1`) + Frankfurt (`eu-central-1`) DR unless marked (`4,763–5,363 SAR/yr` total including DR and ops time, ~`$106–$119/mo` average; UAE Pricing Calculator estimate: [https://calculator.aws/#/estimate?id=c08faf90976b8645a6999c510fe9a1a96d0c1f35](https://calculator.aws/#/estimate?id=c08faf90976b8645a6999c510fe9a1a96d0c1f35)); section numbers in brackets refer to `docs/decisions.md`. The Phase 2 live build ran in organizer-required sandbox `us-east-1` (`https://d3tpjv12mjgmtd.cloudfront.net`, account `7243-2388-1138`) using documented fallbacks (`t3.micro`, `db.t3.micro`, `us.amazon.nova-pro-v1:0`) due to sandbox limits (`us-east-1` only, `t3.micro`/`db.t3.micro` only, OpenSearch blocked, IAM users blocked, `$50` cap / `$40` freeze).

> **Visual Proof:** Jump directly to the **[Evidences](#evidences)** section below for **16 tightly cropped, red-annotated live AWS proofs (E1–E16)** mapped directly to decisions `#1–#22`.

| # | Need | Service chosen | Why | Alternative rejected, and why | Evidence |
|---|---|---|---|---|---|
| 1 | Run the Flask store without hand-building servers, with safe updates | AWS Elastic Beanstalk | Rolling deploys and one-click rollback are built in, and one page shows health, logs and deploys for a small team. Zero-downtime deploys verified live (`v1 → v2 → v3.1`) running 3 `Procfile` processes (`web`, `notifier`, `adviser`). (§1) | EC2 + Auto Scaling built by hand: one mistake in the startup script means new servers boot but serve nothing, exactly when scaling starts. | [E2](#e2-auto-scaling-cycle-2--3--2--stop-a-server-self-heal) |
| 2 | Servers that run the store | Amazon EC2, `t4g.micro` (sandbox: `t3.micro`) | Local baseline ~104 MB app RAM and ~2 ms CPU/request (peak ~40× below baseline). Live sandbox `t3.micro` (`free -m`, AL2023 Python 3.12, 5 Gunicorn workers) measured `394 MiB` web-only and **`465 MiB` used / `916 MiB` total** (`303 MiB` available, `0` swap) with all 3 `Procfile` processes running. EC2 plus disks is `$16.44/mo` for 2 servers (UAE). (§10, §13, §18, §27.6, §27.8) | `t3.micro` in production: ~18% dearer (US East price), used as the documented sandbox fallback. `t4g.nano` (`512 MiB`, ~450 MiB usable): empirically ruled out by the live `465 MiB` measurement — would OOM-kill under load. Bigger sizes double always-on cost needlessly. | [E1](#e1-live-ram-headroom-465916-mib--mysql-1142-pii-block) |
| 3 | Add servers when busy, remove them after, replace dead ones | EC2 Auto Scaling (run by Beanstalk) | Minimum 2 servers across AZs survive one failure; maximum 5 gives ~5× estimated peak and caps the bill. Scale up above 40% CPU for 5 min, down below 20%. Verified live: stop-a-server Run 3 recovered full 2-node traffic in **`2 min 27 s`** (Run 2 replacement in `76 s`) with `0` lost orders (Order `#69` mid-outage); load test (`deploy/load_test.py`) served **`53,137` requests with `0` errors (`186.1 req/s`)** and auto-scaled **`2 → 3 → 2`** in `7 min 33 s`. (§8, §15, §27.5, §32) | A scheduled Ramadan increase: the 2 servers already exceed the estimated peak, and dates move every year, so a forgotten update fails silently. A minimum of 3 adds ~50% to always-on app cost. | [E2](#e2-auto-scaling-cycle-2--3--2--stop-a-server-self-heal), [E3](#e3-ramadan-peak-load-test-53137-req--0-errors--1861-reqs), [E4](#e4-stop-a-server-continuity--2-node-traffic-recovery) |
| 4 | One public entry that spreads requests and skips dead servers | Elastic Load Balancing (Application Load Balancer) | Checks `/health` every `10 s` (2 failures) and stops routing to dead servers — verified live at **`19–22 s` ALB drain** with **`83/83` consecutive `HTTP 200`** on the surviving server. Accepts only CloudFront (managed prefix list `pl-3b927c52` + `X-Origin-Verify` secret header; direct ALB access blocked). `$20.63/mo` (UAE). (§4, §17, §20, §32) | A health check that also tests the database: a 1–2 minute database failover would make every server look dead and get them all replaced, turning a short pause into a long outage. | [E3](#e3-ramadan-peak-load-test-53137-req--0-errors--1861-reqs), [E4](#e4-stop-a-server-continuity--2-node-traffic-recovery), [E6](#e6-origin-lock--https-enforcement-direct-alb-blocked), [E10](#e10-zero-ssh-3-tier-security-group-chain) |
| 5 | HTTPS and fast pages and photos for customers abroad | Amazon CloudFront (`E12CBJC0IFDDSY`) | Provides HTTPS with Amazon's built-in certificate (`https://d3tpjv12mjgmtd.cloudfront.net`) and caches photos for 1 year (`dar-al-oud-photos-1yr`) near customers in Egypt, Turkey, and Indonesia; pages use `CachingDisabled` + `AllViewer`. Verified Google PageSpeed Insights: **Desktop `100/100` (`LCP 0.3 s`)**, **Mobile Slow 4G `100/100` (`LCP 1.0 s`, FCP `0.9 s`, TBT `0 ms`, CLS `0`)**, Best Practices `100/100`. `~$1.45/mo`, likely `$0` inside free allowance. (§2, §4, §26, §32) | The load balancer alone: its Amazon address cannot get a trusted certificate, so customers would see a browser security warning. | [E5](#e5-global-mobile-performance-100100--10-s-slow-4g-lcp), [E6](#e6-origin-lock--https-enforcement-direct-alb-blocked) |
| 6 | Keep product photos safe, off the servers | Amazon S3 | Servers never touch photos, so a photo problem cannot stop orders, and Khalid adds photos by uploading in the console. Bucket stays private (Block Public Access ON, CloudFront OAC only) with `Cache-Control: max-age=3600`. `~$0.03/mo`. (§2) | EFS shared drive: every new server must mount it, and a failed mount shows broken images while the health check still passes, most likely during a Ramadan scale-up. | [E5](#e5-global-mobile-performance-100100--10-s-slow-4g-lcp), [E7](#e7-auto-photo-cache-refresh-s3--lambda--cloudfront) |
| 7 | Photos replaced under the same name show up quickly | AWS Lambda (`dar-al-oud-cloudfront-invalidate`) | Verified live: an S3 `images/` upload automatically creates a CloudFront invalidation within **~5 s** (2 live invalidations verified `Completed`), with error alarm `dar-al-oud-photo-lambda-errors` active. Khalid has no step to forget, so the 1-year edge cache is safe at ~$0 cost. (§22, §32) | Manual cache clearing with a long cache: a forgotten step leaves the old photo up to a year. A 1-hour edge cache avoids that but slows photos abroad. | [E7](#e7-auto-photo-cache-refresh-s3--lambda--cloudfront), [E13](#e13-5-cloudwatch-alarms-ok--4-role-separated-sns-topics) |
| 8 | A database that survives a data-centre failure and loses no confirmed order | Amazon RDS for MySQL, `db.t4g.micro` Multi-AZ (sandbox: `db.t3.micro`, MySQL 8.4) | Synchronous standby in another zone (`Multi-AZ: Yes`, secondary `us-east-1b`) takes over automatically, so nobody must act at 2 AM. Automated backups kept 35 days; KMS encryption at rest enabled; Database Insights Standard (free); private subnets only. `$33.84/mo` with storage (UAE). (§7, §21, §27.8) | Single zone with restore from backup: needs a person and time, so a night-time failure in Ramadan waits for Khalid and loses orders since the last restore point. A 3-instance Multi-AZ cluster pays every hour for a rare double failure and is blocked in sandbox. | [E8](#e8-multi-az-encrypted-private-rds-mysql-8411), [E10](#e10-zero-ssh-3-tier-security-group-chain) |
| 9 | A private network where only the store can reach the database | Amazon VPC: public and private subnets, security groups | Custom 3-AZ VPC (`6` subnets: 3 public + 3 private) keeps the database in private subnets, reachable only from `app-sg` on port 3306, with zero `0.0.0.0/0` inbound CIDRs and no SSH. Public app servers avoid the NAT gateway cost (`0` NAT Gateways). (§16, §17, §26) | Private app servers with a NAT gateway: $29.43/mo more with one (a single point of failure for starting servers) or $95.13/mo with three (US East prices). | [E9](#e9-3-az-vpc-topology-6-subnets--0-nat-gateways), [E10](#e10-zero-ssh-3-tier-security-group-chain) |
| 10 | A disk for each server | Amazon EBS (gp3, 8 GB per server) | The disk holds only the system and the app code, no data, so a replaced server loses nothing — proven during live stop-a-server termination and replacement. $1.55 a month for both disks (UAE). (§2, §27.8) | Keeping photos on EBS: a disk is tied to one server in one zone, so photos would be lost or split across servers. | [E2](#e2-auto-scaling-cycle-2--3--2--stop-a-server-self-heal) |
| 11 | Keep passwords and keys out of code and screens | Systems Manager Parameter Store (SecureString) | Holds all 6 credentials encrypted as `SecureString` (store/notifier/adviser DB passwords, Flask secret key, admin password, CloudFront header). They never appear on the Beanstalk settings page, saved configs, or Git, and the server role reads only 5 app parameters. (§19) | Plain Beanstalk environment properties: the password sits readable in the page Khalid uses and travels with saved configs. | [E11](#e11-6-encrypted-ssm-parameter-store-secrets-securestring) |
| 12 | Emergency access to a server without opening SSH | Systems Manager Session Manager | Keyless, IAM-logged shell access used for database setup, translation CLI runs, and live checks. Zero port 22 inbound rules across all security groups and no SSH key files for Khalid to lose. (§11, §17) | SSH or a bastion host: breaks the rule that no server is open to remote login and needs key management. | [E1](#e1-live-ram-headroom-465916-mib--mysql-1142-pii-block), [E10](#e10-zero-ssh-3-tier-security-group-chain) |
| 13 | Give each part only the access it needs | AWS IAM (roles only; IAM users blocked) | Server role (`dar-al-oud-eb-ec2-role`) reads only 5 app parameters (excluding `cloudfront-secret`), publishes only to 3 app SNS topics (excluding `critical`), and invokes only scoped Bedrock model + Guardrail `jn74ox9yyf20` ARNs across 3 US Regions; Lambda role clears only distribution `E12CBJC0IFDDSY`. (§11, §19, §22, §28, §31) | IAM users or SSH key files for Khalid: static keys can be leaked, lost, or forgotten, and IAM users are blocked in sandbox. IAM-controlled roles and Session Manager need none. | [E12](#e12-least-privilege-ec2-iam-policy-zero-wildcard-scope) |
| 14 | Know when the store is down or failing | Amazon CloudWatch (alarms and logs) | All 5 custom alarms active & `OK`: zero healthy servers, ALB 5xx errors, RDS failover events, Lambda errors (`dar-al-oud-photo-lambda-errors`), and `> 2` servers for 15 min. A CloudFront `5xxErrorRate ≥ 75%` alarm (2 × 5 min) in N. Virginia emails Khalid and Abu Khalid when most customers get errors for 10 min (DB down, bad update, or UAE Region down). `$1.23/mo` (UAE). (§20, §24, §27.4, §29) | Beanstalk email notifications for the server count: AWS states scaling events do not trigger them. | [E13](#e13-5-cloudwatch-alarms-ok--4-role-separated-sns-topics) |
| 15 | Email the right person for each problem | Amazon SNS | 4 role-separated topics live: store down and spending alerts go to Khalid and Abu Khalid (`dar-al-oud-critical`); technical alerts go to Khalid only (`dar-al-oud-ops`); new orders go to Abu Khalid (`dar-al-oud-orders`); weekly AI advice goes to both (`dar-al-oud-adviser`). `~$0.01/mo`. (§24, §28, §30) | Everything to both: Abu Khalid would get noisy technical alerts including deploy blips. Everything to Khalid only: nobody else hears of an outage if he is away. | [E13](#e13-5-cloudwatch-alarms-ok--4-role-separated-sns-topics), [E15](#e15-weekly-arabic-ai-sales-adviser-email-nova-pro--guardrail-v3) |
| 16 | Email Abu Khalid for every new order | Order notifier (`deploy/notifier.py` on `Procfile`) + Amazon SNS | Verified live: emails each new order (items, customer, total — incl. mid-failover Order `#69` and Order `#70`) to `dar-al-oud-orders` within **60 s** with zero duplicates (`notified_orders` PK) and zero past-order spam (orders 1–60 pre-seeded). `$0` extra; hourly/daily summary is a setting. (§28, §32) | Remembering only the last order number sent: an order committing after a later one is skipped forever. Log-triggered Lambda: `stderr` is not streamed by default; timed Lambda requires EventBridge (blocked). | [E13](#e13-5-cloudwatch-alarms-ok--4-role-separated-sns-topics) |
| 17 | Weekly sales advice for Abu Khalid (GenAI bonus) | Amazon Bedrock (Prod UAE: Claude Opus 5.5, Nova Pro Plan B; Sandbox: `us.amazon.nova-pro-v1:0`) + Bedrock Guardrails (`v3`), via `deploy/adviser.py` + SNS | Verified live (`v3.1`): switched cleanly to Plan B `us.amazon.nova-pro-v1:0` (first-party AWS model, zero Marketplace form) when Anthropic models required a sandbox use-case form; enforces JSON schema + strict Python validator & retry so 100% of output passes Guardrail `v3`. Delivered a real 5-action Arabic weekly email (`2026-10-10` to `2026-10-16`) with 15% discount cap and zero PII (MySQL error `1142` on `orders`). `$0` extra infra, `~SAR 25/yr`. (§30, §32) | A Lambda on a weekly timer: needs EventBridge (blocked) and inside the VPC cannot reach Bedrock without paid VPC endpoints. Letting AI modify store prices/stock directly: unsafe without owner sign-off. | [E1](#e1-live-ram-headroom-465916-mib--mysql-1142-pii-block), [E15](#e15-weekly-arabic-ai-sales-adviser-email-nova-pro--guardrail-v3), [E16](#e16-8-language-catalog-210-descriptions--guardrail-v3-33-blocked) |
| 18 | Product descriptions in 7 customer languages (Stretch #5) | Amazon Bedrock (`us.amazon.nova-pro-v1:0`) + Bedrock Guardrails (`dar-al-oud-guardrail`, `jn74ox9yyf20`, **`v3`**), via on-demand CLI (`deploy/translate_products.py`) | Verified live: empirically tuned Guardrail `v1 → v3` across all 30 real products (removed PII `Name` and `ReligiousRewardClaims` after Arabic false positives on `OUD-002` and `PRF-001`, keeping Harmful Content, Prompt Attack High, Profanity, `MedicalHealthClaims`, `FakeUrgencyOrAutoChanges`, and PII `Email`/`Phone`/`Address`; **3/3 adversarial probes blocked**). Published **210 descriptions** (`30 × 7` langs, `0` placeholders); all **8 languages** live on `/product/16` with zero edits to `app.py` and `0 MB` idle RAM. (§31, §32) | Always-on `Procfile` polling worker (auto-publishes without human sign-off and wastes ~40 MB idle RAM per server); S3-triggered VPC Lambda (needs paid Bedrock VPC endpoints and races SQL inserts); Bedrock Knowledge Base (OpenSearch Serverless is unnecessary for 30 products and blocked in sandbox). | [E16](#e16-8-language-catalog-210-descriptions--guardrail-v3-33-blocked) |
| 19 | Warn before the bill grows | AWS Budgets | Production UAE alerts against a `$129` ceiling (Frankfurt DR included): forecast or actual > **`$105`** (~80% of ceiling; normal `$92.51` incl. DR + 1 extra server) and actual > **`$129`** (100%, above `$128.12` DR-included 5-server worst case). Sandbox uses a live `$30/mo` budget (Actual alerts at 20%/50%/80%/100%, `$0.00` used) inside the `$40` freeze / `$50` cap. Alerts without actions are free. (§8, §27.4, §27.8) | Using AWS Budgets to spot a third server: that costs ~$0.34/day and budget data updates only 3 times/day, so CloudWatch alarm `dar-al-oud-scaling-above-2` handles it in 15 min instead. | [E14](#e14-aws-budget-guardrail-30mo-cap--000-spend) |
| 20 | Survive a whole-Region failure, cheaply | Second Region (Frankfurt, `eu-central-1`): S3 Cross-Region Replication and replicated RDS backups | Photos and backups are copied there, and free parts (VPC, security groups, Parameter Store secrets, Beanstalk app version) are built in advance. Khalid rebuilds from a written runbook (`docs/dr-runbook.md`) within 4 hours. `$0.63/mo` (`SAR 28/yr`). (§9, §27.3, §27.8) | A running database copy in Frankfurt: `$16.73/mo` (`SAR 753/yr`) to save up to ~2 hours in a rare event that costs ~SAR 750 once. | `docs/dr-runbook.md` |
| 21 | Where to run the store & PDPL compliance | Middle East (UAE) Region, `me-central-1` (migrate to AWS Saudi Arabia Region once GA) | Closer than US East to Saudi Arabia, Egypt, Turkey, and Indonesia, and supports RDS backup replication to Frankfurt (`+$12.61/mo` vs US East). **AWS Saudi Arabia Region** (3 AZs, `$5.3B`, planned `me-central-2`) is announced for Dec 2026 but not yet GA as of 8 Dec 2026. **Saudi PDPL Article 29:** AI layer transfers zero PII (verified MySQL error `1142` on `orders`; Bedrock no-training); transactional & Frankfurt DR layer complies via **unmodified SDAIA C2P SCCs** (AWS DPA) + documented **Transfer Risk Assessment (TRA)** + Arabic/English checkout privacy notice until migration to the Saudi Region. (§27.1, §31) | Bahrain: `$0.63/mo` cheaper, but RDS backup replication is not supported from Bahrain, breaking DR. AWS Saudi Region now: not yet generally available. | [E1](#e1-live-ram-headroom-465916-mib--mysql-1142-pii-block) |
| 22 | Choose how to pay for the always-on servers and database | AWS Pricing Calculator: On-Demand first, then a 1-year plan | Production 12-month total including Frankfurt DR (`$0.63/mo`) and Khalid's time (`SAR 600–1,200`) is **`4,763–5,363 SAR/yr`** (~`$106–$119/mo` average all-in; AWS bill `$92.51/mo` = `SAR 4,163/yr`). One to three months On-Demand through Ramadan cost at most `SAR 117` before committing. Live `free -m` (`465 MiB` / `916 MiB`) confirms `t4g.micro` as the right floor over `t4g.nano`. Shareable UAE estimate: [https://calculator.aws/#/estimate?id=c08faf90976b8645a6999c510fe9a1a96d0c1f35](https://calculator.aws/#/estimate?id=c08faf90976b8645a6999c510fe9a1a96d0c1f35). (§5, §27.2, §27.6, §27.8) | Committing on day one: ties `~$387/yr` (`SAR 1,452`) to a size before real Ramadan traffic is measured. | [E1](#e1-live-ram-headroom-465916-mib--mysql-1142-pii-block), [E14](#e14-aws-budget-guardrail-30mo-cap--000-spend) |

---

## Evidences

Tightly cropped, red-annotated live AWS proofs captured from our deployed environment (`us-east-1`, `https://d3tpjv12mjgmtd.cloudfront.net`, Dec 7–9, 2026). All personal emails, secret values, and SSO usernames are removed.

### E1. Live RAM Headroom (465/916 MiB) & MySQL 1142 PII Block
- **Related Decisions:** `#2 EC2 t4g.micro` · `#12 Session Manager` · `#17 Weekly AI Adviser` · `#21 Saudi PDPL` · `#22 Pricing`
- **What it proves:** Live `free -m` measures `465 / 916 MiB` used (`303 MiB` available, `0` swap) with all 3 `Procfile` processes running — proving a `512 MiB` `t4g.nano` would OOM. MySQL user `adviser` reads `70` de-identified rows from `adviser_orders` and is denied raw `orders` with error `1142`.

![Live RAM headroom and MySQL 1142 PII block](../deliverables/phase-2/evidence-assets/e01_ram_and_pii_block.png)

### E2. Auto Scaling Cycle (2 → 3 → 2) & Stop-a-Server Self-Heal
- **Related Decisions:** `#1 Elastic Beanstalk` · `#3 EC2 Auto Scaling` · `#10 EBS (Stateless)`
- **What it proves:** Top 2 ASG rows show full Ramadan elasticity (`2 → 3` on High CPU alarm, `3 → 2` on Low CPU alarm in `7 min 33 s`). Bottom 2 rows show automatic termination & replacement of a manually stopped EC2 instance with zero data loss.

![Auto Scaling activity history showing 2 to 3 to 2 scaling and self-healing replacement](../deliverables/phase-2/evidence-assets/e02_asg_elasticity_and_selfheal.png)

### E3. Ramadan Peak Load Test (53,137 req · 0 Errors · 186.1 req/s)
- **Related Decisions:** `#3 EC2 Auto Scaling` · `#4 ALB` · `#5 CloudFront`
- **What it proves:** 80 concurrent workers (`deploy/load_test.py`) sustained `53,137 HTTP 200` requests in `285.5 s` with `0` errors (`0.00%`) and steady `432–452 ms` latency while driving CPU to `93.41%` and scaling out across 3 AZs.

![Load test terminal proving 53,137 HTTP 200 requests and 0 errors](../deliverables/phase-2/evidence-assets/e03_load_test_53k.png)

### E4. Stop-a-Server Continuity & 2-Node Traffic Recovery
- **Related Decisions:** `#3 EC2 Auto Scaling` · `#4 ALB Health Checks`
- **What it proves:** After a ~22 s ALB drain window, surviving node `ip-10-0-47-88` served `83/83` consecutive `HTTP 200` responses (and mid-outage Order `#69`, SAR 450) before replacement node `ip-10-0-4-221` joined live traffic at `02:24:08` (`2 min 27 s` total recovery).

![Terminal probe showing 100 percent HTTP 200 on surviving node and new node joining](../deliverables/phase-2/evidence-assets/e04_failover_recovery_terminal.png)

### E5. Global Mobile Performance (100/100 · 1.0 s Slow-4G LCP)
- **Related Decisions:** `#5 Amazon CloudFront` · `#6 Amazon S3`
- **What it proves:** Google PageSpeed Insights on emulated Mobile Slow 4G scores `100/100` Performance & `100/100` Best Practices with `1.0 s` LCP (`0.3 s` Desktop), `0.9 s` FCP, `0 ms` TBT, and `0` CLS — proving `< 2.5 s` load times abroad.

![Google PageSpeed Insights 100/100 Mobile Slow 4G score](../deliverables/phase-2/evidence-assets/e05_pagespeed_mobile_100.png)

### E6. Origin Lock & HTTPS Enforcement (Direct ALB Blocked)
- **Related Decisions:** `#4 ALB Origin Lock` · `#5 CloudFront HTTPS`
- **What it proves:** Direct HTTP `curl` to the ALB DNS times out (blocked by CloudFront managed prefix list `pl-3b927c52` + `X-Origin-Verify` secret header), while CloudFront HTTPS succeeds with `HTTP/2 200`.

![Direct ALB curl timed out while CloudFront HTTPS returns HTTP/2 200](../deliverables/phase-2/evidence-assets/e06_origin_lock_https.png)

### E7. Auto Photo Cache Refresh (S3 → Lambda → CloudFront)
- **Related Decisions:** `#6 Amazon S3` · `#7 AWS Lambda`
- **What it proves:** Uploading product photos under S3 `images/` triggers `dar-al-oud-cloudfront-invalidate` automatically; two targeted CloudFront invalidations completed in ~5 s with zero manual steps.

![S3 trigger wired to Lambda and two completed CloudFront invalidations](../deliverables/phase-2/evidence-assets/e07_s3_lambda_invalidation.png)

### E8. Multi-AZ Encrypted Private RDS MySQL (8.4.11)
- **Related Decisions:** `#8 Amazon RDS for MySQL`
- **What it proves:** `Multi-AZ: Yes` (secondary `us-east-1b`), KMS encryption at rest (`aws/rds`), 20 GiB `gp3` with autoscaling to 50 GiB, and free Database Insights Standard.

![RDS MySQL configuration showing Multi-AZ Yes, KMS encryption, and Standard monitoring](../deliverables/phase-2/evidence-assets/e08_rds_multiaz_encrypted.png)

### E9. 3-AZ VPC Topology (6 Subnets · 0 NAT Gateways)
- **Related Decisions:** `#9 Amazon VPC`
- **What it proves:** 3 public + 3 private subnets across `us-east-1a/b/c` with an Internet Gateway only (**0 NAT Gateways**), keeping RDS isolated while saving `$29–$95/mo`.

![VPC resource map showing 6 subnets across 3 AZs and 0 NAT gateways](../deliverables/phase-2/evidence-assets/e09_vpc_3az_zero_nat.png)

### E10. Zero-SSH 3-Tier Security Group Chain
- **Related Decisions:** `#4 ALB` · `#8 RDS` · `#9 VPC` · `#12 Session Manager`
- **What it proves:** CloudShell audit confirms strict SG-to-SG chaining (`CloudFront pl-3b927c52 → alb-sg:80 → app-sg:80 → db-sg:3306`) with `CIDRs: []` (zero `0.0.0.0/0` inbound, zero port 22 SSH).

![CloudShell security group audit proving strict 3-tier SG chain and zero SSH](../deliverables/phase-2/evidence-assets/e10_zero_ssh_sg_chain.png)

### E11. 6 Encrypted SSM Parameter Store Secrets (SecureString)
- **Related Decisions:** `#11 SSM Parameter Store`
- **What it proves:** All 6 database, Flask, admin, and CloudFront header credentials are stored encrypted as Standard-tier `SecureString` parameters — zero secrets in code, Git, or Beanstalk console.

![SSM Parameter Store holding 6 Standard-tier SecureString secrets](../deliverables/phase-2/evidence-assets/e11_ssm_securestrings.png)

### E12. Least-Privilege EC2 IAM Policy (Zero Wildcard Scope)
- **Related Decisions:** `#13 AWS IAM`
- **What it proves:** Inline policy on `dar-al-oud-eb-ec2-role` scopes `ssm:GetParameter*` strictly to 5 app secrets (blocking `cloudfront-secret`) and `sns:Publish` strictly to 3 app topics (blocking `critical`).

![IAM inline policy scoping SSM to 5 parameters and SNS to 3 topics](../deliverables/phase-2/evidence-assets/e12_iam_least_privilege.png)

### E13. 5 CloudWatch Alarms (OK) & 4 Role-Separated SNS Topics
- **Related Decisions:** `#14 CloudWatch` · `#15 Amazon SNS` · `#16 Order Notifier`
- **What it proves:** All 5 custom operational alarms (including global CloudFront `5xx >= 75%` and `scaling-above-2`) are active & `OK`; 4 SNS topics route owner alerts vs. Khalid's technical alerts cleanly.

![Five custom CloudWatch alarms OK and four role-separated SNS topics](../deliverables/phase-2/evidence-assets/e13_cloudwatch_and_sns.png)

### E14. AWS Budget Guardrail ($30/mo Cap · $0.00 Spend)
- **Related Decisions:** `#19 AWS Budgets` · `#22 Pricing Control`
- **What it proves:** Live sandbox budget `dar-al-oud-sandbox-budget` caps spend at `$30.00/mo` with 4 Actual thresholds (`20%`, `50%`, `80%`, `100%`), status `Healthy / OK` at `$0.00 (0.00%)`.

![AWS Budgets overview showing $30 sandbox cap healthy at $0.00 used](../deliverables/phase-2/evidence-assets/e14_aws_budgets.png)

### E15. Weekly Arabic AI Sales Adviser Email (Nova Pro + Guardrail v3)
- **Related Decisions:** `#15 Amazon SNS` · `#17 Weekly AI Adviser`
- **What it proves:** Real Arabic 5-action sales email grounded in starter data (`2026-10-10..16`) delivered via `dar-al-oud-adviser` SNS with a strict `15%` discount cap, margin-check reminder, and owner-approval boundary.

![Delivered Arabic weekly AI sales adviser email with 15 percent discount cap](../deliverables/phase-2/evidence-assets/e15_arabic_ai_adviser.png)

### E16. 8-Language Catalog (210 Descriptions) & Guardrail v3 (3/3 Blocked)
- **Related Decisions:** `#17 Weekly AI Adviser` · `#18 7-Language GenAI + Guardrails`
- **What it proves:** 210 Bedrock descriptions live across 8 languages on `/product/16` with zero edits to `app.py`; empirically tuned Guardrail `v3` (`jn74ox9yyf20`) deterministically blocked `3/3` adversarial probes (`Medical claim`, `Fake urgency`, `Customer PII`).

![Live 8-language product page and Bedrock Guardrail v3 blocking 3 adversarial probes](../deliverables/phase-2/evidence-assets/e16_multilingual_and_guardrail.png)
