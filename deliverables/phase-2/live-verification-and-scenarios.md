# Dar Al-Oud, Always Open — Live Verification & Scenario Playback

**Team:** Team SAM | **Phase:** 2 (Build & Live Proof) | **Live Storefront:** <https://d3tpjv12mjgmtd.cloudfront.net>
**Verification Window:** December 7–9, 2026 (`us-east-1`, organizer-assigned sandbox) · **Zero edits to starter store code**
**Formatted Print/Browser Version:** [live-verification-and-scenarios.html](./live-verification-and-scenarios.html) · [live-verification-and-scenarios.pdf](./live-verification-and-scenarios.pdf)

This report documents all **10 live verification suites** executed against Team SAM's deployed AWS environment using tightly cropped, red-annotated evidence captures. All personal email addresses, secret values, and SSO usernames are omitted.

---

## Quick Navigation & Verification Overview

| ID | Scenario / Test Suite | Requirement Proved | Verified Live Result | Jump |
| :---: | :--- | :--- | :--- | :---: |
| **S1** | **Stop-a-Server Failover & Self-Healing** | Must-have #2, #4 | `~22 s` ALB drain · `83/83 HTTP 200` · Order `#69` (`SAR 450`) mid-outage · `2 min 27 s` full 2-node recovery · **`0` lost orders** | [Go to S1](#s1-stop-a-server-failover--self-healing-playback) |
| **S2** | **Ramadan Peak Auto Scaling Load Test** | Must-have #3 · Stretch #3 | **`53,137` HTTP 200 · `0` errors (`0.00%`)** · `186.1 req/s` · CPU `93.41% → 0.81%` · auto-scaled **`2 → 3 → 2`** in `7 min 33 s` | [Go to S2](#s2-ramadan-peak-auto-scaling-load-test-2--3--2) |
| **S3** | **Global Mobile Speed & HTTPS Storefront** | Must-have #1 · Should-have #1, #4 | Google PageSpeed **`100/100`** Perf & Best Practices · **`1.0 s`** Mobile Slow-4G LCP (`0.3 s` Desktop) · `0 ms` TBT · `0` CLS | [Go to S3](#s3-global-mobile-speed--https-storefront) |
| **S4** | **Origin Lock & Direct-ALB Bypass Block** | Must-have #6 · Should-have #1 | Direct ALB `curl` timed out (CF prefix list `pl-3b927c52` + `X-Origin-Verify`) · CloudFront HTTPS **`HTTP/2 200`** | [Go to S4](#s4-origin-lock--direct-alb-bypass-block) |
| **S5** | **8-Language GenAI Catalog (`210` Descriptions)** | Stretch #5 (GenAI Bonus) | `30 × 7` generated languages (`8` live on `/product/16`) · `0` placeholders · **`0` edits to `app.py`** | [Go to S5](#s5-8-language-genai-catalog-210-descriptions) |
| **S6** | **Weekly Arabic AI Sales Adviser & Guardrail `v3`** | GenAI Bonus · Responsible AI | Real 5-action Arabic email via SNS (`15%` cap + owner approval) · **3/3 adversarial probes BLOCKED** (`GUARDRAIL_INTERVENED`) | [Go to S6](#s6-weekly-arabic-ai-sales-adviser--bedrock-guardrail-v3) |
| **S7** | **RAM Headroom & Hard MySQL PDPL PII Isolation** | Must-have #6 · Saudi PDPL | Live `free -m`: **`465/916 MiB`** (`303` avail, `0` swap → rules out `t4g.nano`) · `adviser` denied `orders` (**MySQL Error `1142`**) | [Go to S7](#s7-ram-headroom--hard-mysql-pdpl-pii-isolation) |
| **S8** | **Multi-AZ Private RDS, 0-NAT VPC & Zero-SSH SGs** | Must-have #4, #5, #6 | `Multi-AZ: Yes` + KMS encryption · `3-AZ / 6 subnets / 0 NAT GW` · strict `alb-sg → app-sg → db-sg` (`0` SSH, `0` `0.0.0.0/0`) | [Go to S8](#s8-multi-az-private-rds-0-nat-vpc--zero-ssh-sgs) |
| **S9** | **Encrypted Secrets (SSM) & Least-Privilege IAM** | Must-have #6 | `6` Standard `SecureString` secrets · `dar-al-oud-eb-ec2-role` scoped strictly to `5` params & `3` SNS topics (zero `*`) | [Go to S9](#s9-encrypted-secrets-ssm--least-privilege-iam) |
| **S10** | **Alarms, SNS, Order Emails, Budgets & Photo Refresh** | Should-have #3 · Stretch #4 | `5` CloudWatch alarms (`OK`) · `4` SNS topics · Order `#70` (`SAR 875`) `<60 s` · `$30` budget (`$0.00`) · S3→Lambda invalidation (`~5 s`) | [Go to S10](#s10-alarms-role-separated-sns-orders-budgets--photo-refresh) |

---

## S1. Stop-a-Server Failover & Self-Healing Playback

**Objective:** Prove that manually stopping a live production web server does not take Dar Al-Oud offline, preserves customer shopping carts and orders, and triggers automatic EC2 replacement with zero human action.

### Event Timeline (`2026-12-09`, Local `UTC+01:00` / `UTC` noted)

| Time (`+01:00`) | Event | Verified Telemetry (`6/terminal_output.txt` & AWS ASG) |
| :--- | :--- | :--- |
| `02:20:54 – 02:21:40` | **Normal 2-Server Baseline** | 31 consecutive `HTTP 200` probes (`0.29–0.83 s`) alternating between `ip-10-0-47-88` (`us-east-1c`) and `ip-10-0-9-246` (`us-east-1a`). |
| `~02:21:40` | **Server Manually Stopped** | Operator stops `i-03ee408fea2a78724` (`ip-10-0-9-246`, `us-east-1a`) in EC2 Console. |
| `02:21:41 – 02:22:03` | **~22 s ALB Health-Check Drain** | 1 × `HTTP 502`, 1 × `HTTP 200` from surviving node, 4 × 4 s client timeouts while ALB completes consecutive health-check failure detection and drains the dead host. |
| `02:22:04 – 02:24:06` | **100% Uptime on Surviving Server** | **83/83 consecutive `HTTP 200`** responses (`0.28–0.83 s`) served cleanly by `ip-10-0-47-88` (`us-east-1c`). |
| `02:22:52` (`01:22:52Z`) | **Live Order Placed Mid-Outage** | **Order `#69`** (`1 × Cambodian Oud Oil 3ml`, **`SAR 450.00`**) committed to Multi-AZ RDS and emailed via `dar-al-oud-orders` SNS (**0 lost orders**). |
| `02:23:07 – 02:23:49` | **ASG Terminates & Launches Replacement** | ASG terminates dead `i-03ee408fea2a78724` and automatically launches `i-07ea72208aae76394` (`ip-10-0-4-221`) in `us-east-1a`. |
| `02:24:08 – 02:24:58` | **Full 2-Server Capacity Restored** | Brand-new `ip-10-0-4-221` serves first `HTTP 200` (`0.295 s`) at `02:24:08`; next 36 probes alternate across both nodes with **100% `HTTP 200`** (**2 min 27 s** full recovery). |

### Annotated Proof

![Stop-a-server continuity and new EC2 joining live ALB traffic](./evidence-assets/e04_failover_recovery_terminal.png)

![ASG Activity History showing automatic termination and replacement launch](./evidence-assets/e02_asg_elasticity_and_selfheal.png)

---

## S2. Ramadan Peak Auto Scaling Load Test (`2 → 3 → 2`)

**Objective:** Prove that sustained high concurrency triggers automatic horizontal scale-out across a 3rd Availability Zone with zero dropped requests, and automatically scales back down to 2 servers once traffic subsides.

### Telemetry & Elasticity Timeline (`deploy/load_test.py`)

- **Command:** `python3 deploy/load_test.py --url https://d3tpjv12mjgmtd.cloudfront.net --workers 80 --seconds 480`
- **Completed:** **`53,137` HTTP 200 OK** in `285.5 s` · **`0` errors (`0.00%`)** · **`186.1 req/s` avg** · **`432–452 ms` avg latency**

| Phase | Timestamp (`+01:00`) | Verified System State |
| :--- | :--- | :--- |
| **1. Baseline (2 Servers)** | Prior to `02:51` | 2 healthy `t3.micro` instances (`us-east-1a`, `us-east-1c`); baseline CPU `0.79%`. |
| **2. High CPU Alarm Breached** | `02:51:33` (`01:51:33Z`) | `AWSEBCloudwatchAlarmHigh` (`CPU > 40%` for 5 min) enters `ALARM` at **`93.41%` CPU**, setting desired capacity `2 → 3`. |
| **3. 3rd Server Running (3 AZs)** | `02:51:48 – 02:51:55` | ASG launches `i-05e189f5d45cbde52` in **`us-east-1b`** — fleet spans all 3 AZs (`1a`, `1b`, `1c`). |
| **4. Cool-Down & Low CPU Alarm** | `02:58:18` (`01:58:18Z`) | Average CPU drops to **`0.81%`** (`< 20%`); `AWSEBCloudwatchAlarmLow` sets desired capacity `3 → 2`. |
| **5. Scale-In Complete** | `02:58:24 – 02:59:06` | ASG terminates `i-04bb1a0ada19e5573`; fleet returns to 2 healthy nodes. **Full cycle: `7 min 33 s`**. |

### Annotated Proof

![Load test terminal showing 53,137 successful HTTP 200 requests and 0 errors](./evidence-assets/e03_load_test_53k.png)

*(Full `2 → 3 → 2` AWS Auto Scaling Activity History is also annotated in the top 2 rows of the ASG screenshot in **S1** above.)*

---

## S3. Global Mobile Speed & HTTPS Storefront

**Objective:** Verify unmodified Flask storefront over CloudFront HTTPS achieves `< 2.5 s` load times on throttled international mobile connections.

- **Shareable Report:** <https://pagespeed.web.dev/analysis/https-d3tpjv12mjgmtd-cloudfront-net/wy4fof14q8fvw2n3o9h6v5?form_factor=mobile>
- **Mobile Slow 4G (Moto G Power, Lighthouse 13.7.0):** Performance **`100/100`** · Best Practices **`100/100`** · SEO `91` · Accessibility `88` · **FCP `0.9 s`** · **LCP `1.0 s`** · **TBT `0 ms`** · **CLS `0`** · Speed Index `1.1 s`
- **Desktop:** Performance **`100/100`** · Best Practices **`100/100`** · **LCP `0.3 s`**

### Annotated Proof

![Google PageSpeed Insights 100/100 Mobile Slow 4G score](./evidence-assets/e05_pagespeed_mobile_100.png)

---

## S4. Origin Lock & Direct-ALB Bypass Block

**Objective:** Prove defense-in-depth origin locking so attackers cannot bypass CloudFront HTTPS by hitting the ALB DNS directly.

- **Mechanism:** `alb-sg` accepts TCP `80` solely from AWS-managed CloudFront prefix list `pl-3b927c52`, and ALB listener enforces `X-Origin-Verify` secret header (`/dar-al-oud/cloudfront-secret`) with a default `403` rule.
- **Verified Outcome:** Direct `curl` to ALB DNS times out (`curl: (28) Connection timed out after 5001 milliseconds`), while CloudFront HTTPS returns **`HTTP/2 200`**.

### Annotated Proof

![Direct ALB bypass timed out while CloudFront HTTPS succeeds with HTTP/2 200](./evidence-assets/e06_origin_lock_https.png)

---

## S5. 8-Language GenAI Catalog (`210` Descriptions)

**Objective:** Deliver Stretch Goal #5 using Amazon Bedrock (`us.amazon.nova-pro-v1:0`) + Guardrail `v3` via on-demand CLI (`deploy/translate_products.py`) without modifying `dar-al-oud-store/app.py`.

- **Coverage:** **30 products × 7 generated languages** (`ar`, `id`, `ms`, `tr`, `ur`, `bn`, `fr`) + original English = **8 languages**, **210 descriptions**, **0 placeholders**, `0 MB` idle server RAM.
- **Human-in-the-loop:** `--preview` reviewed and validated before `--apply --from-preview`; Guardrail `v3` retried `DAT-002` automatically into compliant phrasing.

*(See combined live storefront + Guardrail `v3` annotated proof in **S6** below.)*

---

## S6. Weekly Arabic AI Sales Adviser & Bedrock Guardrail `v3`

**Objective:** Prove two Responsible AI workflows grounded in real starter data (`2026-10-10..16`) with empirical Guardrail `v1 → v3` tuning and deterministic adversarial blocking.

- **Weekly Arabic Sales Adviser (`deploy/adviser.py`):** Generated 5 grounded Arabic actions (`2,424` chars, `stopReason=end_turn`) emailed via `dar-al-oud-adviser` SNS:
  1. Bundle `بخور الورد` + `مبخرة كهربائية` (`10.5×` lift)
  2. Bundle `بخور هدية` + `مسبح` (`9.3×` lift)
  3. Temporary **`15%` cap** discount on `دهن ورد طائفي` (owner approval + margin check required)
  4. Temporary **`15%` cap** discount on `صندوق خشبي منقوش` (owner approval + margin check required)
  5. Monitor `تمر مبروم` upward trend
- **Bedrock Guardrail `dar-al-oud-guardrail` (`jn74ox9yyf20`, Version `3`):** Tuned empirically (`v1 → v3`) to avoid Arabic false positives on authentic oud/musk names while blocking Harmful Content, Prompt Attacks (High), Profanity, `MedicalHealthClaims`, `FakeUrgencyOrAutoChanges`, and PII (`Email`, `Phone`, `Address`). **3/3 adversarial probes returned `GUARDRAIL_INTERVENED`.**

### Annotated Proof

![Delivered weekly Arabic AI sales adviser email with 15 percent cap](./evidence-assets/e15_arabic_ai_adviser.png)

![Live 8-language product page and Bedrock Guardrail v3 blocking 3 adversarial probes](./evidence-assets/e16_multilingual_and_guardrail.png)

---

## S7. RAM Headroom & Hard MySQL PDPL PII Isolation

**Objective:** Empirically validate server RAM sizing (`t4g.micro` vs `t4g.nano`) and prove database-enforced Saudi PDPL PII isolation over keyless Session Manager.

- **Memory Footprint (`free -m` with all 3 `Procfile` processes):** `916 MiB` total · **`465 MiB` used** · **`303 MiB` available** · `0` swap — empirically proves `512 MiB` `t4g.nano` would OOM-kill.
- **Database PII Isolation (`adviser` MySQL user):**
  - `SELECT COUNT(*) FROM adviser_orders` (de-identified view) → **`70` rows**
  - `SELECT customer_name FROM orders LIMIT 1` (raw PII table) → **MySQL Error `1142`: `SELECT command denied to user 'adviser' for table 'orders'`**

### Annotated Proof

![Live RAM headroom and MySQL 1142 PII block over Session Manager](./evidence-assets/e01_ram_and_pii_block.png)

---

## S8. Multi-AZ Private RDS, 0-NAT VPC & Zero-SSH SGs

**Objective:** Verify private Multi-AZ encrypted MySQL, 3-AZ 0-NAT VPC cost-security balance, and strict zero-SSH 3-tier security group chaining.

- **RDS (`dar-al-oud-db`):** MySQL `8.4.11`, `db.t3.micro`, **`Multi-AZ: Yes`** (Primary `us-east-1c`, Secondary `us-east-1b`), KMS encryption (`aws/rds`), 20 GiB `gp3` (autoscale to 50 GiB), 35-day backups, free Database Insights Standard, `Publicly accessible: No`.
- **VPC (`dar-al-oud-vpc`, `10.0.0.0/16`):** 3 public + 3 private subnets across 3 AZs, 1 Internet Gateway, **0 NAT Gateways** (saves `$29–$95/mo`).
- **3-Tier SG Chain (`aws ec2 describe-security-groups`):** `alb-sg` (TCP 80 from `pl-3b927c52`) → `app-sg` (TCP 80 from `alb-sg`) → `db-sg` (TCP 3306 from `app-sg`). **Zero `0.0.0.0/0` inbound, zero port `22` (SSH).**

### Annotated Proof

![RDS Multi-AZ encrypted configuration](./evidence-assets/e08_rds_multiaz_encrypted.png)

![VPC Resource Map with 6 subnets across 3 AZs and 0 NAT Gateways](./evidence-assets/e09_vpc_3az_zero_nat.png)

![CloudShell 3-tier security group audit with zero SSH](./evidence-assets/e10_zero_ssh_sg_chain.png)

---

## S9. Encrypted Secrets (SSM) & Least-Privilege IAM

**Objective:** Prove zero plaintext credentials in Git/Beanstalk and strict resource-level IAM scoping with zero wildcard (`*`) permissions.

- **SSM Parameter Store (`6` Standard `SecureString`s):** `/dar-al-oud/admin-password`, `/dar-al-oud/adviser-db-password`, `/dar-al-oud/cloudfront-secret`, `/dar-al-oud/db-password`, `/dar-al-oud/notifier-db-password`, `/dar-al-oud/secret-key`.
- **IAM Role (`dar-al-oud-eb-ec2-role`):** Inline policy `dar-al-oud-app-least-privilege` scopes `ssm:GetParameter*` to exactly **5 app secrets** (blocking `cloudfront-secret`) and `sns:Publish` to **3 app topics** (blocking `dar-al-oud-critical`).

### Annotated Proof

![Six encrypted SSM Parameter Store SecureStrings](./evidence-assets/e11_ssm_securestrings.png)

![Least-privilege EC2 IAM inline policy](./evidence-assets/e12_iam_least_privilege.png)

---

## S10. Alarms, Role-Separated SNS, Orders, Budgets & Photo Refresh

**Objective:** Verify end-to-end operational visibility, automated budget protection, real-time order notifications, and event-driven CloudFront photo refresh.

- **5 Custom CloudWatch Alarms (all `OK`):** `dar-al-oud-photo-lambda-errors`, `dar-al-oud-scaling-above-2` (15 min), `dar-al-oud-alb-5xx-errors`, `dar-al-oud-cloudfront-5xx-store-down` (`>= 75%` for 10 min), `dar-al-oud-healthy-hosts-zero` (2 min).
- **4 Role-Separated SNS Topics:** `dar-al-oud-orders`, `dar-al-oud-adviser`, `dar-al-oud-ops`, `dar-al-oud-critical`. Verified Order `#70` (`SAR 875.00`, 3 items) delivered from `Dar Al-Oud Orders <no-reply@sns.amazonaws.com>` in `< 60 s` with zero duplicates.
- **AWS Budget Guardrail:** `dar-al-oud-sandbox-budget` capped at **`$30.00/mo`** (4 Actual thresholds: `20/50/80/100%`), **`Healthy / OK`** at **`$0.00` (`0.00%`)**.
- **Event-Driven Photo Refresh:** S3 `images/` upload invokes Lambda `dar-al-oud-cloudfront-invalidate` (`803 B`, Python 3.12); two live CloudFront invalidations verified **`Completed`** in `~5 s`.

### Annotated Proof

![Five CloudWatch alarms OK and four role-separated SNS topics](./evidence-assets/e13_cloudwatch_and_sns.png)

![AWS Budgets $30 sandbox cap healthy at $0.00](./evidence-assets/e14_aws_budgets.png)

![S3 trigger wired to Lambda and two completed CloudFront invalidations](./evidence-assets/e07_s3_lambda_invalidation.png)
