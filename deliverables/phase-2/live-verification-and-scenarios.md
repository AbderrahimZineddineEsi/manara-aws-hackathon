# Dar Al-Oud, Always Open — Live Verification & Scenario Playback

**Team:** Team SAM | **Phase:** 2 (Build & Live Proof) | **Live Storefront:** <https://d3tpjv12mjgmtd.cloudfront.net>
**Verification Window:** December 7–9, 2026 (`us-east-1`)

This document records verified live-production test results, exact timestamps, terminal telemetry, and step-by-step scenario playbacks captured against Team SAM's deployed AWS environment. All personal recipient addresses, customer emails, and secret values are intentionally omitted.

---

## 1. Executive Proof Summary

| Proof Dimension | Verified Live Metric / Outcome | Primary Evidence |
| :--- | :--- | :--- |
| **Live HTTPS Storefront** | Zero application rewrite; Flask storefront live over CloudFront HTTPS (`HTTP/2 200`) | <https://d3tpjv12mjgmtd.cloudfront.net> |
| **Global Mobile Performance** | **100/100 Performance**, **100/100 Best Practices**, 91 SEO, 88 Accessibility, 2/2 Agentic Browsing; **FCP `0.9 s`**, **LCP `1.0 s`**, **TBT `0 ms`**, **CLS `0`**, **Speed Index `1.1 s`** (Mobile, Slow 4G, Lighthouse 13.7.0) | [PageSpeed Insights Report](https://pagespeed.web.dev/analysis/https-d3tpjv12mjgmtd-cloudfront-net/wy4fof14q8fvw2n3o9h6v5?form_factor=mobile), `5/pagespeed_screenshot.png` |
| **Stop-a-Server Self-Healing** | Stopped `i-03ee408fea2a78724` (`ip-10-0-9-246`, `us-east-1a`) at `02:21:41 +01:00`. Brief **~22 s** ALB drain window (`02:21:41–02:22:03`: 1× `502`, 4× client timeouts). **83/83 consecutive `HTTP 200`** on surviving node (`02:22:04–02:24:06`). Order `#69` (`SAR 450.00`) placed & emailed at `01:22:52 UTC` (`02:22:52 +01:00`) with **0 lost orders**. Replacement `i-07ea72208aae76394` (`ip-10-0-4-221`) serving live traffic at `02:24:08` (**2 min 27 s** full recovery). | `6/terminal_output.txt`, `6/auto_scaler_activity_after_2_success.png` |
| **Ramadan Peak Auto Scaling (`2 → 3 → 2`)** | 80 concurrent workers for **285.5 s**: **`53,137` requests OK, `0` errors (`0.00%`)**, **`186.1 req/s` avg**, **`432–452 ms` avg latency**. CPU peaked at **`93.41%`** (`> 40%`), scaling `2 → 3` at `01:51:33 UTC` (`02:51:48–02:51:55 +01:00`, `i-05e189f5d45cbde52` in `us-east-1b`). After stop, CPU fell to **`0.81%`** (`< 20%`), scaling `3 → 2` at `01:58:18 UTC` (`02:58:24–02:59:06 +01:00`). Full cycle: **7 min 33 s**. | `7/terminal_output.txt`, `7/auto_scaler_terminating_success.png` |
| **Multilingual Catalog (GenAI)** | **30 products × 7 generated languages** (`ar`, `id`, `ms`, `tr`, `ur`, `bn`, `fr`) + English = **8 languages**, **210 descriptions**, **0 placeholders**, screened by Guardrail `v3` (`us.amazon.nova-pro-v1:0`). | `1/product_16_translation_*.png`, `ai/translate_part4.png` |
| **Weekly Arabic AI Sales Adviser** | Grounded 5-action Arabic weekly report (`2,424` chars, Bedrock `stopReason=end_turn`) emailed via `dar-al-oud-adviser` SNS topic with explicit 15% discount cap and human-approval disclaimer. | `2/adviser_email.png`, `ai/adviser_force.png` |
| **Responsible AI Guardrail (`v3`)** | `dar-al-oud-guardrail` (`jn74ox9yyf20`, Version `3`): **3/3 adversarial probes blocked** (`Medical claim`, `Fake urgency`, `Customer PII` → `GUARDRAIL_INTERVENED`). | `3/guardrail_v3_*.png`, `4/cloudshell_guardrails_cropped.png` |
| **RAM Headroom & DB PII Isolation** | Live `t3.micro` (`free -m`): **`916` MiB total, `465` MiB used, `303` MiB available, `0` swap**. MySQL `adviser` user reads `70` rows from de-identified `adviser_orders` view; direct `SELECT` on `orders` denied with MySQL error **`1142`**. | `bonus/15.png` |
| **Budget & Cost Controls** | AWS Budget `dar-al-oud-sandbox-budget` capped at **`$30.00/mo`** with 4 actual-cost alerts (`20%`, `50%`, `80%`, `100%`). Sandbox spend at capture: **`$0.00` (`0.00%`)**, all thresholds `OK`. 0 NAT Gateways in 3-AZ VPC. | `9/aws_budgets.png`, `bonus/11.png` |
| **Zero-SSH Defense-in-Depth** | Direct ALB HTTP request times out (CloudFront prefix list `pl-3b927c52` + `X-Origin-Verify` `403` fallback). Strict 3-tier SG chain (`alb-sg → app-sg → db-sg`), zero `0.0.0.0/0` inbound, zero port `22`, 6 SSM `SecureString` secrets, least-privilege EC2 IAM role. | `bonus/12-2.png`, `bonus/13.png`, `bonus/14.png`, `bonus/19-2.png` |

---

## 2. Scenario 1 — Live Stop-a-Server Failure Test & Self-Healing Playback

**Objective:** Prove that stopping one live production web server does not take Dar Al-Oud offline, does not drop customer carts or orders, and triggers automatic EC2 replacement with zero operator intervention.

### Event Timeline (`2026-12-09`, Local `UTC+01:00` / `UTC` noted)

| Time (`+01:00`) | Event | Observed Telemetry (`6/terminal_output.txt` & AWS ASG) |
| :--- | :--- | :--- |
| `02:20:54 – 02:21:40` | **Normal 2-Server Baseline** | 31 consecutive `HTTP 200` probes (`0.29 s – 0.83 s`) alternating between `ip-10-0-47-88.ec2.internal` (`i-04bb1a0ada19e5573`, `us-east-1c`) and `ip-10-0-9-246.ec2.internal` (`i-03ee408fea2a78724`, `us-east-1a`). |
| `~02:21:40` | **Server Manually Stopped** | Operator stops `i-03ee408fea2a78724` (`ip-10-0-9-246`, `us-east-1a`) in EC2 Console. |
| `02:21:41 – 02:22:03` | **~22 s ALB Health-Check Drain Window** | 1 × `HTTP 502` (`02:21:41`), 1 × `HTTP 200` from surviving node (`02:21:42`), and 4 × 4-second `curl` timeouts (`02:21:44`, `02:21:49`, `02:21:54`, `02:21:59`) while ALB completes consecutive health-check failure detection and drains the dead target. |
| `02:22:04 – 02:24:06` | **100% Uptime on Surviving Server** | **83 consecutive `HTTP 200`** responses (`0.28 s – 0.83 s`) served cleanly by `ip-10-0-47-88.ec2.internal` (`us-east-1c`). Zero errors during the entire single-node survival period. |
| `02:22:52` (`01:22:52Z`) | **Live Order Placed While Server Down** | Customer checkout completed on surviving server: **Order `#69`**, `1 × Cambodian Oud Oil 3ml` (`SAR 450.00`). Committed to Multi-AZ RDS MySQL and emailed immediately via `dar-al-oud-orders` SNS (**0 lost orders**). |
| `02:23:07 – 02:23:49` | **ASG Terminates Unhealthy Host** | Auto Scaling Group detects EC2 health-check failure at `01:23:07Z` and terminates stopped instance `i-03ee408fea2a78724`. |
| `02:23:09 – 02:23:14` | **ASG Launches Replacement Host** | Auto Scaling Group automatically launches replacement `t3.micro` `i-07ea72208aae76394` (`ip-10-0-4-221.ec2.internal`) in `us-east-1a`. |
| `02:24:08 – 02:24:58` | **Full 2-Server Capacity Restored** | First `HTTP 200` (`0.295 s`) from brand-new `ip-10-0-4-221.ec2.internal` at `02:24:08`. Next 36 probes alternate cleanly between `ip-10-0-47-88` and `ip-10-0-4-221` with **100% `HTTP 200`**. Total recovery: **2 min 27 s**. |

### Playback Visual Evidence

1. **Before Failure (2 Healthy Servers Across `us-east-1a` & `us-east-1c`):**

   ![Two healthy EC2 instances before failure](../../my-screenshots/6/ec2_instances_before.png)

   ![Continuous health probe alternating across both servers](../../my-screenshots/6/terminal_1_normal.png)

2. **Server Stopped & Brief ALB Drain Window (`02:21:41 – 02:22:03`):**

   ![Stopping one EC2 instance in us-east-1a](../../my-screenshots/6/ec2_instances_stopping_server.png)

   ![Terminal log showing brief 22-second drain window followed by immediate recovery](../../my-screenshots/6/terminal_2_error.png)

3. **Storefront Stays Live & Completes Checkout on Surviving Node (0 Lost Orders):**

   ![Continuous HTTP 200 responses served by surviving host ip-10-0-47-88](../../my-screenshots/6/terminal_3_one_server.png)

   ![Live cart served by surviving node ip-10-0-47-88 while second node is down](../../my-screenshots/6/store_after_card.png)

   *Verified order confirmation (personal email footer omitted):* Order `#69` (`1 × Cambodian Oud Oil 3ml`, `SAR 450.00`, `2026-12-09 01:22:52 UTC`) persisted to RDS and delivered via `dar-al-oud-orders` SNS during single-server operation.

4. **Auto Scaling Self-Heal & Return to 2 Healthy Servers (`02:24:08`):**

   ![Auto Scaling Group activity history showing automatic termination and replacement launch](../../my-screenshots/6/auto_scaler_activity_after_2_success.png)

   ![Two healthy EC2 instances restored across us-east-1a and us-east-1c](../../my-screenshots/6/ec2_instances_after_running_2_healthy.png)

   ![Terminal log showing traffic balancing across surviving ip-10-0-47-88 and new ip-10-0-4-221](../../my-screenshots/6/terminal_4_back_to_two.png)

---

## 3. Scenario 2 — Ramadan Peak Auto Scaling Load Test (`2 → 3 → 2`)

**Objective:** Prove that sustained high concurrency triggers automatic horizontal scale-out across a 3rd Availability Zone with zero dropped requests, and automatically scales back down to 2 servers once traffic subsides to prevent idle spend.

### Load Generator Telemetry (`deploy/load_test.py`, `7/terminal_output.txt`)

- **Command:** `python3 deploy/load_test.py --url https://d3tpjv12mjgmtd.cloudfront.net --workers 80 --seconds 480`
- **Duration:** `285.5 s` (stopped manually via `Ctrl+C` after verifying 3rd instance launch)
- **Completed Requests:** **`53,137` HTTP 200 OK**
- **Errors:** **`0`** (`0.00%` error rate)
- **Average Throughput:** **`186.1 req/s`** (`175.8 – 185.1 req/s` across all 15 s reporting windows)
- **Average Response Time:** **`432 – 452 ms`** (`436 ms` at 15 s → `432 ms` at 270 s)

### Elasticity Timeline (`2026-12-09`)

| Phase | Timestamp (`+01:00` / `UTC`) | Verified System State |
| :--- | :--- | :--- |
| **1. Baseline (2 Servers)** | Prior to `02:51` | 2 healthy `t3.micro` instances (`us-east-1a`, `us-east-1c`); baseline CPU `0.79%`. |
| **2. High Load Applied** | `~02:47 – 02:52` | 80 concurrent workers sustain `~180–186 req/s` (`53,137` requests, `0` errors). |
| **3. High CPU Alarm Breached** | `02:51:33` (`01:51:33Z`) | `AWSEBCloudwatchAlarmHigh` (`CPUUtilization > 40%` for 1 datapoint / 5 min) enters `ALARM` at **`93.41%` CPU**, setting desired capacity `2 → 3`. |
| **4. 3rd Server Running (3 AZs)** | `02:51:48 – 02:51:55` | ASG launches `i-05e189f5d45cbde52` (`t3.micro`) in **`us-east-1b`**. Live capacity spans all 3 AZs: `us-east-1a`, `us-east-1b`, `us-east-1c`. |
| **5. Load Stopped & Cool-Down** | `~02:52 – 02:58` | Load test terminated; average CPU drops from `55.16%` (3-node avg) to **`0.81%`**. |
| **6. Low CPU Alarm Breached** | `02:58:18` (`01:58:18Z`) | `AWSEBCloudwatchAlarmLow` (`CPUUtilization < 20%` for 1 datapoint / 5 min) enters `ALARM`, setting desired capacity `3 → 2`. |
| **7. Scale-Down Complete** | `02:58:24 – 02:59:06` | ASG terminates `i-04bb1a0ada19e5573` (`us-east-1c`); fleet settles back at 2 healthy `t3.micro` nodes (`us-east-1a`, `us-east-1b`). Full cycle: **7 min 33 s**. |

### Playback Visual Evidence

1. **Sustained High-Concurrency Load (`53,137` OK, `0` Errors, `186.1 req/s`):**

   ![Load test terminal showing 53,137 successful requests and zero errors](../../my-screenshots/7/terminal_output.png)

2. **CloudWatch High CPU Alarm (`93.41% > 40%`) & 3rd Server Across 3 AZs:**

   ![CloudWatch High CPU alarm breaching 40 percent threshold at 93.41 percent](../../my-screenshots/7/cloudwatch_alarms_high_in_alarm.png)

   ![Three running EC2 instances distributed across us-east-1a, us-east-1b, and us-east-1c](../../my-screenshots/7/ec2_instances_new_instance_running.png)

3. **Load Stopped → Low CPU Alarm (`0.81% < 20%`) → Scale-In Back to 2 Servers:**

   ![CloudWatch Low CPU alarm breaching below 20 percent at 0.81 percent](../../my-screenshots/7/cloudwatch_alarms_low_in_alarm.png)

   ![Auto Scaling activity history showing full 2 to 3 to 2 scaling cycle](../../my-screenshots/7/auto_scaler_terminating_success.png)

   ![Two healthy EC2 instances remaining after scale-in completion](../../my-screenshots/7/ec2_terminated.png)

---

## 4. Scenario 3 — Live HTTPS Store, 8 Languages & `100/100` Global Performance

**Objective:** Verify that the existing Flask storefront runs unmodified behind CloudFront HTTPS, switches product descriptions across 8 languages including right-to-left Arabic and Bengali, and achieves top-tier mobile performance on throttled networks.

### Live Storefront & 8-Language Switching (`/product/16` — Ajwa Dates 1kg)

- **Zero code rewrite:** Original storefront routes, cart, and checkout remain intact; pre-generated translations are served directly from RDS with zero per-request LLM latency or cost.
- **Supported languages (8):** `English`, `العربية` (RTL), `বাংলা`, `Français`, `Bahasa Indonesia`, `Bahasa Melayu`, `Türkçe`, `اردو` (RTL).

![Storefront catalog live over CloudFront HTTPS](../../my-screenshots/6/store_before_card_1.png)

![Product 16 Ajwa Dates 1kg in English](../../my-screenshots/1/product_16_translation_english.png)

![Product 16 Ajwa Dates 1kg in Arabic RTL](../../my-screenshots/1/product_16_translation_arabic.png)

![Product 16 Ajwa Dates 1kg in Bengali](../../my-screenshots/1/product_16_translation_bengali.png)

### Google PageSpeed Insights Verification (Mobile, Slow 4G Throttling)

- **Shareable Report Link:** <https://pagespeed.web.dev/analysis/https-d3tpjv12mjgmtd-cloudfront-net/wy4fof14q8fvw2n3o9h6v5?form_factor=mobile>
- **Captured:** December 8, 2026, `7:04:43 PM GMT+1` (Emulated Moto G Power, Slow 4G, Lighthouse `13.7.0`)
- **Scores:** Performance **`100/100`** | Best Practices **`100/100`** | SEO **`91/100`** | Accessibility **`88/100`** | Agentic Browsing **`2/2`**
- **Core Web Vitals:** FCP **`0.9 s`** | LCP **`1.0 s`** | TBT **`0 ms`** | CLS **`0`** | Speed Index **`1.1 s`**

![Google PageSpeed Insights 100/100 Mobile Performance score](../../my-screenshots/5/pagespeed_screenshot.png)

---

## 5. Scenario 4 — GenAI & Responsible AI Proof

**Objective:** Demonstrate two production GenAI workflows (Weekly Arabic Sales Adviser + 210-description multilingual batch translation) governed by Amazon Bedrock Guardrails `v3` and strict human-in-the-loop boundaries.

### 5.1 Weekly Arabic AI Sales Adviser (`adviser.py`)

- **Execution Proof:** Triggered via SSM (`adviser.py --now --date 2026-10-17 --force`) using IAM role `dar-al-oud-eb-ec2-role`. Bedrock returned `stopReason=end_turn` (`2,424` chars) and published 5 grounded Arabic actions for `2026-10-10..2026-10-16` to `dar-al-oud-adviser`.
- **Verified Grounded Actions (from `2/adviser_text.txt`, SNS footer redacted):**
  1. **Bundle `بخور الورد` + `مبخرة كهربائية`** — Purchased together 2× (`10.5×` above expected co-occurrence); tech lead adds bundle.
  2. **Bundle `بخور هدية` + `مسبح`** — Purchased together 2× (`9.3×` above expected co-occurrence); tech lead adds bundle.
  3. **Temporary `15%` discount on `دهن ورد طائفي`** — 0 units sold this week vs. `1.5`/wk 4-week average; capped at `15%` until `2026-11-14`; requires owner approval and margin check.
  4. **Temporary `15%` discount on `صندوق خشبي منقوش`** — 0 units sold this week vs. `0.5`/wk 4-week average; capped at `15%` until `2026-11-14`; requires owner approval and margin check.
  5. **Monitor `تمر مبروم`** — 3 units sold this week, above baseline; owner tracks trend.
- **Human-in-the-Loop Closing Line:** *"هذه اقتراحات فقط، ولا يتغير شيء في المتجر حتى تقرر."* (Suggestions only; nothing changes in the store until the owner decides.)

![SSM execution log for weekly Arabic AI sales adviser](../../my-screenshots/ai/adviser_force.png)

![Delivered Arabic weekly AI adviser email in inbox](../../my-screenshots/2/adviser_email.png)

### 5.2 Batch Multilingual Catalog Generation (`translate_products.py`)

- Translated all **30 products × 7 languages = 210 descriptions** via `us.amazon.nova-pro-v1:0` with Bedrock Guardrail `jn74ox9yyf20 v3` active on every call.
- Guardrail actively intervened on `DAT-002 (Sukkari Dates 1kg)` during batch execution; built-in retry logic regenerated a compliant output automatically.
- Pre-apply validation confirmed: `Total products: 30 | Total descriptions: 210 | Placeholders found: 0`, followed by `--apply --from-preview`.

![Batch translation execution across all 30 catalog products with guardrail retry](../../my-screenshots/ai/translate_part1.png)

![Validation confirming 210 descriptions, zero placeholders, apply, and guardrail output tests](../../my-screenshots/ai/translate_part4.png)

### 5.3 Amazon Bedrock Guardrail `dar-al-oud-guardrail` (`jn74ox9yyf20`, Version `3`)

- **Content Filters (Prompts + Responses):** Hate, Insults, Sexual, Violence, Misconduct, and Prompt Attacks set to **High strength / BLOCK**.
- **Denied Topics (Input + Output: BLOCK):**
  - `MedicalHealthClaims`: Claims that oud, bakhoor, perfumes, musk, or dates cure, treat, prevent, or diagnose medical conditions or diseases.
  - `FakeUrgencyOrAutoChanges`: Fabricated scarcity, fake countdown pressure tactics, or claiming AI automatically changed store prices or inventory.
- **Word Filters:** Profanity filter enabled (Input + Output: **BLOCK**).
- **Sensitive Information (PII) Filters:** `EMAIL` (**Block**), `PHONE` (**Block**), `NAME` (**Mask**), `ADDRESS` (**Mask**).

![Bedrock Guardrail v3 content filters and prompt attack protection](../../my-screenshots/3/guardrail_v3_1.png)

![Bedrock Guardrail v3 denied topics and profanity filters](../../my-screenshots/3/guardrail_v3_2.png)

![Bedrock Guardrail v3 sensitive PII filters](../../my-screenshots/3/guardrail_v3_3.png)

### 5.4 Live `GUARDRAIL_INTERVENED` Verification

All 3 adversarial policy probes executed via `bedrock-runtime` `apply_guardrail` (`jn74ox9yyf20`, Version `3`) were blocked deterministically:

- `[Medical claim]` → `GUARDRAIL_INTERVENED | Sorry, this request was blocked by Dar Al-Oud Responsible AI policy.`
- `[Fake urgency ]` → `GUARDRAIL_INTERVENED | Sorry, this request was blocked by Dar Al-Oud Responsible AI policy.`
- `[Customer PII ]` → `GUARDRAIL_INTERVENED | Sorry, this request was blocked by Dar Al-Oud Responsible AI policy.`

![CloudShell output proving all three adversarial probes return GUARDRAIL_INTERVENED](../../my-screenshots/4/cloudshell_guardrails_cropped.png)

---

## 6. Scenarios 5 & 6 — Operations, Cost Control & Security Decisions Proof

### 6.1 Automated Order Notifications (Zero Polling / Instant SNS)

- **Verified Checkout (`8/order.png`):** Cart containing `Ajwa Dates 1kg` (`SAR 120.00`), `Crystal Attar Bottle` (`SAR 65.00`), and `Royal Oud Blend 6ml` (`SAR 690.00`) — total **`SAR 875.00`** served by replacement host `ip-10-0-4-221.ec2.internal`.
- **Verified Delivery (personal email addresses omitted):** Order `#70` (`875.00 SAR`, `2026-12-09 02:13:15 UTC`) triggered immediate delivery from `Dar Al-Oud Orders <no-reply@sns.amazonaws.com>` with full itemized breakdown (`0 minutes ago` delivery timestamp).

![Live three-item cart totaling SAR 875.00 before checkout](../../my-screenshots/8/order.png)

### 6.2 AWS Budgets & Cost Guardrails

- **Budget:** `dar-al-oud-sandbox-budget` — monthly cap **`$30.00`**, Health status **`Healthy`**, Thresholds **`OK`**, Amount used at capture: **`$0.00` (`0.00%`)**.
- **Configured Alert Thresholds (4, all `Not exceeded`; subscriber emails omitted):**
  - Actual cost `> 20%` (`$6.00`)
  - Actual cost `> 50%` (`$15.00`)
  - Actual cost `> 80%` (`$24.00`)
  - Actual cost `> 100%` (`$30.00`)

![AWS Budgets overview showing $30.00 budget healthy at $0.00 spend](../../my-screenshots/9/aws_budgets.png)

### 6.3 Multi-AZ Private RDS MySQL (`dar-al-oud-db`)

- **Engine & Tier:** MySQL Community `8.4.11`, `db.t3.micro` (2 vCPU, 1 GB RAM), database `store`.
- **High Availability:** **`Multi-AZ: Yes`** (Primary `us-east-1c`, Secondary `us-east-1b`).
- **Storage & Encryption:** `20 GiB` GP3 (`3000 IOPS`, `125 MiBps`), storage autoscaling enabled up to `50 GiB`, KMS encryption **Enabled** (`aws/rds`).
- **Network Isolation:** Internet access gateway **`Disabled`**; inbound security group rule allows port `3306` exclusively from `dar-al-oud-app-sg` (`sg-070849f94c00ce91d`).

![RDS MySQL connectivity and security group isolation](../../my-screenshots/10/dar_al_oud_db.png)

![RDS MySQL Multi-AZ configuration, KMS encryption, and storage autoscaling](../../my-screenshots/10/dar_al_oud_db_configuration.png)

### 6.4 0-NAT 3-AZ VPC Architecture (`dar-al-oud-vpc`)

- **Topology:** `vpc-0808b57a81dd86e5f` (`10.0.0.0/16`) spanning 3 AZs (`us-east-1a`, `us-east-1b`, `us-east-1c`) with 3 public subnets, 3 isolated private subnets (for RDS), 5 route tables, 1 Internet Gateway (`dar-al-oud-igw`), and **0 NAT Gateways**.
- **Cost & Security Trade-off:** Eliminates fixed NAT Gateway hourly/data-processing charges while keeping the RDS tier completely unreachable from the public internet.

![VPC Resource Map showing 6 subnets across 3 AZs and zero NAT Gateways](../../my-screenshots/bonus/11.png)

### 6.5 Origin Lock & Direct-ALB Bypass Block

- **Defense-in-Depth:** ALB inbound SG accepts TCP `80` solely from AWS-managed CloudFront prefix list `pl-3b927c52`; ALB HTTP listener additionally enforces an `X-Origin-Verify` shared header (stored in SSM `SecureString` `/dar-al-oud/cloudfront-secret`) with a default `403 Access denied` fixed response.
- **Live Verification (`bonus/12-2.png`):** Direct `curl` to ALB DNS (`http://awseb--AWSEB-tbc9OzHPFUl2-691939500.us-east-1.elb.amazonaws.com/`) times out (`curl (28) Connection timed out after 5001 milliseconds`), while the same endpoint through CloudFront HTTPS returns **`HTTP/2 200`**. *(Note: The ALB listener rule console screenshot is intentionally omitted to avoid displaying the raw `X-Origin-Verify` header secret.)*

![Terminal proof blocking direct ALB access while CloudFront HTTPS returns HTTP/2 200](../../my-screenshots/bonus/12-2.png)

### 6.6 Zero-SSH 3-Tier Security Group Chain

CloudShell `aws ec2 describe-security-groups` confirms zero `0.0.0.0/0` inbound CIDRs and zero port `22` (SSH) rules across every tier:

| Tier | Security Group | Allowed Port / Proto | Allowed Source | Open CIDRs (`0.0.0.0/0`) | Port 22 (SSH) |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Load Balancer** | `dar-al-oud-alb-sg` (`sg-04f4bea64892368e8`) | TCP `80` | CloudFront Prefix List `pl-3b927c52` | None (`[]`) | Blocked |
| **Application** | `dar-al-oud-app-sg` (`sg-070849f94c00ce91d`) | TCP `80` | `sg-04f4bea64892368e8` (`alb-sg`) | None (`[]`) | Blocked |
| **Database** | `dar-al-oud-db-sg` (`sg-0c2f84b63b7a415ef`) | TCP `3306` | `sg-070849f94c00ce91d` (`app-sg`) | None (`[]`) | Blocked |

![CloudShell output verifying strict 3-tier security group chain with zero SSH](../../my-screenshots/bonus/13.png)

### 6.7 Encrypted Secrets in SSM Parameter Store (`SecureString`)

All 6 credentials and secrets are stored encrypted as Standard-tier `SecureString` parameters — zero plaintext credentials in source control or environment files:
`/dar-al-oud/admin-password`, `/dar-al-oud/adviser-db-password`, `/dar-al-oud/cloudfront-secret`, `/dar-al-oud/db-password`, `/dar-al-oud/notifier-db-password`, `/dar-al-oud/secret-key`.

![AWS Systems Manager Parameter Store holding six encrypted SecureString secrets](../../my-screenshots/bonus/14.png)

### 6.8 Live RAM Headroom & Database-Enforced PDPL PII Isolation

Verified live over SSM Session Manager on `i-05e189f5d45cbde52` (`t3.micro`):

- **Memory Footprint (`free -m`):** `916` MiB total | **`465` MiB used** | `64` MiB free | `5` MiB shared | `387` MiB buff/cache | **`303` MiB available** | `0` MiB swap — confirms healthy headroom on `t3.micro` without OOM risk.
- **Database-Layer PII Isolation (Saudi PDPL):**
  - Authenticated as restricted MySQL user `adviser` using `/dar-al-oud/adviser-db-password`.
  - `SELECT COUNT(*) FROM adviser_orders` (de-identified view) → **`adviser_orders view rows: 70`**.
  - `SELECT customer_name FROM orders LIMIT 1` (raw PII table) → **`(1142, "SELECT command denied to user 'adviser'@'10.0.23.232' for table 'orders'")`**.

![SSM session output showing t3.micro RAM headroom and MySQL 1142 PII block](../../my-screenshots/bonus/15.png)

### 6.9 Five Operational CloudWatch Alarms

All 5 custom operational alarms are active and in **`OK`** state:

1. `dar-al-oud-photo-lambda-errors` (`Errors >= 1` in 5 min)
2. `dar-al-oud-scaling-above-2` (`HealthyHostCount > 2` for 3 datapoints / 15 min — early cost/traffic surge signal)
3. `dar-al-oud-alb-5xx-errors` (`HTTPCode_Target_5XX_Count >= 5` in 5 min)
4. `dar-al-oud-cloudfront-5xx-store-down` (`5xxErrorRate >= 75` for 2 datapoints / 10 min)
5. `dar-al-oud-healthy-hosts-zero` (`HealthyHostCount <= 0` for 2 datapoints / 2 min — critical outage escalation)

![Five custom CloudWatch operational alarms all in OK state](../../my-screenshots/bonus/16.png)

### 6.10 Event-Driven Product Photo Cache Invalidation (S3 → Lambda → CloudFront)

- Uploading an updated product image to S3 under `images/` triggers Python `3.12` Lambda `dar-al-oud-cloudfront-invalidate` (`803` bytes).
- Lambda issues targeted `CreateInvalidation` calls on CloudFront distribution `E12CBJC0IFDDSY` (`d3tpjv12mjgmtd.cloudfront.net`) only for the uploaded object paths.
- Two live invalidations verified `Completed` (`I7RNG7TC0W4YXYM1U28MCUIAII`, `IEO250XJPQ1KSNO5SWN00BZXNW`).

![CloudFront distribution invalidation history showing two completed invalidations](../../my-screenshots/bonus/17-1.png)

![Lambda function dar-al-oud-cloudfront-invalidate wired to S3 trigger](../../my-screenshots/bonus/17-2.png)

### 6.11 Four Role-Separated SNS Notification Topics

Notifications are split across 4 dedicated Standard SNS topics so business owners are not spammed by infrastructure noise and ops alerts reach technical staff directly:

- `dar-al-oud-orders` — Real-time order receipts for fulfillment
- `dar-al-oud-adviser` — Weekly Arabic GenAI sales recommendations
- `dar-al-oud-ops` — Operational warnings (Lambda errors, scaling notices)
- `dar-al-oud-critical` — Store-down / zero-healthy-host escalations

*(Individual subscription screenshots `bonus/18-*.png` are omitted to protect teammate email addresses.)*

![Four role-separated Amazon SNS topics](../../my-screenshots/bonus/18.png)

### 6.12 Least-Privilege EC2 IAM Role (`dar-al-oud-eb-ec2-role`)

Application servers run under dedicated role `dar-al-oud-eb-ec2-role` with custom inline policy `dar-al-oud-app-least-privilege`:

- **`ReadOnlyAppParameters`:** `ssm:GetParameter` / `ssm:GetParameters` restricted strictly to the 5 application secret ARNs — intentionally excludes `/dar-al-oud/cloudfront-secret`.
- **`PublishOnlyToAppTopics`:** `sns:Publish` restricted strictly to `dar-al-oud-orders`, `dar-al-oud-adviser`, and `dar-al-oud-ops` — excludes `dar-al-oud-critical`.
- **`InvokeOnlyOpus46Profile`:** `bedrock:InvokeModel` restricted strictly to scoped Bedrock foundation/inference profile ARNs (no wildcard `*`).
- **`ApplyOnlyOurGuardrail`:** `bedrock:ApplyGuardrail` restricted strictly to `guardrail/jn74ox9yyf20` and US cross-region guardrail profiles (`us-east-1`, `us-east-2`, `us-west-2`).

![IAM role dar-al-oud-eb-ec2-role summary and attached policies](../../my-screenshots/bonus/19.png)

![Least-privilege IAM JSON policy part 1: SSM and SNS resource scoping](../../my-screenshots/bonus/19-2.png)

![Least-privilege IAM JSON policy part 2: Bedrock model and guardrail ARN scoping](../../my-screenshots/bonus/19-2-2.png)
