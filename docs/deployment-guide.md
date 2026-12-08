# Dar Al-Oud AWS Deployment Guide (Sandbox Build — `us-east-1`)

Live step-by-step build and learning guide for Team SAM's Phase 2 deployment. Every setting maps back to `docs/decisions.md` and the sandbox limits in `brief/Hackathon AWS Sign-in Guide.pdf`.

---

## Sandbox Constraints vs. Production Design

| Setting | Production Design (`docs/decisions.md`) | Sandbox Build (`Hackathon AWS Sign-in Guide.pdf`) |
|---|---|---|
| Region | UAE (`me-central-1`) + Frankfurt DR (`eu-central-1`) | **US East (N. Virginia) `us-east-1` only** |
| EC2 instance | `t4g.micro` (`t3.micro` documented fallback, §10) | **`t3.micro` only** |
| RDS database | `db.t4g.micro` Multi-AZ DB instance (`db.t3` fallback, §10) | **`db.t3.micro` Multi-AZ DB instance** (no Aurora / Multi-AZ clusters) |
| IAM | IAM roles only (§11, §19) | IAM roles only (**IAM users blocked**) |
| Spending cap | Real shop budget alerts \$104 / \$128 (§27.8) | \$50 team budget; **account frozen at \$40**; 5-day (120 h) limit |

---

## Live Resource Registry (Account `7243-2388-1138`, `us-east-1`)

| Resource | Name | ID / Endpoint | Status |
|---|---|---|---|
| Budget | `dar-al-oud-sandbox-budget` | \$30 monthly (alerts at 20%, 50%, 80%, 100% Actual) | Done |
| VPC | `dar-al-oud-vpc` | `vpc-0808b57a81dd86e5f` (`10.0.0.0/16`) | Done |
| Public Subnets | `dar-al-oud-subnet-public1/2/3` | `us-east-1a` (`10.0.0.0/20`), `1b` (`10.0.16.0/20`), `1c` (`10.0.32.0/20`) | Done |
| Private Subnets | `dar-al-oud-subnet-private1/2/3` | `us-east-1a` (`10.0.128.0/20`), `1b` (`10.0.144.0/20`), `1c` (`10.0.160.0/20`) | Done |
| ALB Security Group | `dar-al-oud-alb-sg` | `sg-04f4bea64892368e8` | Done |
| App Security Group | `dar-al-oud-app-sg` | `sg-070849f94c00ce91d` | Done |
| DB Security Group | `dar-al-oud-db-sg` | `sg-0c2f84b63b7a415ef` | Done |
| RDS Subnet Group | `dar-al-oud-db-subnets` | 3 private subnets (`us-east-1a/1b/1c`) | Done |
| RDS MySQL Instance | `dar-al-oud-db` | `dar-al-oud-db.ce1iusmoqgxh.us-east-1.rds.amazonaws.com` (Multi-AZ, Secondary `us-east-1b`, MySQL `8.4.11`) | Done |
| S3 Photos Bucket | `dar-al-oud-photos-sam` | `images/` (30 JPEGs, `Cache-Control: max-age=3600`) | Done |
| Parameter Store | `/dar-al-oud/*` (6 `SecureString` params) | `us-east-1` SSM Parameter Store (`Standard`) | Done |
| SNS Topics | `dar-al-oud-{critical,ops,orders,adviser}` | 4 Standard topics + team persona subscriptions | Done |
| IAM Roles | `aws-elasticbeanstalk-service-role`, `dar-al-oud-eb-ec2-role` | Least-privilege roles + inline policy | Done |
| Elastic Beanstalk | `dar-al-oud-sam` / `Dar-al-oud-sam-env` (`e-98cmfkzadp`) | EB: `Dar-al-oud-sam-env.eba-mfgu2p9r.us-east-1.elasticbeanstalk.com` · ALB: `awseb--AWSEB-tbc9OzHPFUl2-691939500.us-east-1.elb.amazonaws.com` | Done |
| CloudFront Distribution | `dar-al-oud-cdn` (`E12CBJC0IFDDSY`) | `https://d3tpjv12mjgmtd.cloudfront.net` (HTTPS + OAC + ALB locked down) | Done |
| Lambda (Photo Refresh) | `dar-al-oud-cloudfront-invalidate` | S3 `images/` trigger → CloudFront invalidation | Done |
| Bedrock Guardrail | `dar-al-oud-guardrail` (`jn74ox9yyf20`) | Version `1` (`us.guardrail.v1:0`, Standard tier) | Done |

---

## Step 1: Budget Alert, VPC, and Security Groups — DONE

### 1A. AWS Budgets (`dar-al-oud-sandbox-budget`)

- **What was built:** Monthly Fixed Cost Budget of **\$30** with **Actual** spend email alerts at **20% (\$6), 50% (\$15), 80% (\$24), and 100% (\$30)**, no automated actions.
- **Why (source: Should-have #3, `decisions.md §27.4`, Sign-in Guide):**
  - The sandbox freezes the whole team's account at **\$40**, and spend updates with a few hours of delay. Alerting early at \$6/\$15/\$24/\$30 gives warning before a freeze.
  - **Actual vs. Forecast:** Forecast alerts require ~5 weeks of billing history to calculate a trend (verified, §27.4), so inside a 5-day sandbox only **Actual** alerts can fire.
  - **Budget Actions left off:** Budget email alerts without automated actions are free (§27.4).

### 1B. Amazon VPC (`dar-al-oud-vpc`, `vpc-0808b57a81dd86e5f`)

- **What was built:** 1 custom VPC (`10.0.0.0/16`), **3 Availability Zones** (`us-east-1a`, `1b`, `1c`), **3 public subnets** (routed to an Internet Gateway, auto-assign public IPv4 enabled), **3 private subnets** (no route to the internet, auto-assign public IPv4 disabled), **0 NAT gateways**, **0 VPC endpoints**.
- **Key concepts explained (for Q&A):**
  - **IPv4 CIDR `10.0.0.0/16`:** A private IP address range (`10.0.0.0`–`10.0.255.255`, 65,536 addresses) carved into `/20` subnets (4,096 addresses each). These private IPs are only routable inside the VPC.
  - **Tenancy: Default vs. Dedicated:** `Default` means EC2 servers run on shared AWS physical hardware (isolated by the AWS hypervisor—standard and cheapest). `Dedicated` reserves physical servers exclusively for one AWS account (used for strict hardware-isolation compliance or per-socket software licenses, and costs dramatically more).
  - **Why 3 AZs (`decisions.md §6`):** Subnets are free. Giving Auto Scaling and RDS subnets in 3 physical data-center clusters gives AWS more capacity pools for replacements without paying for a 3rd always-on server.
  - **Public vs. Private subnets (`decisions.md §16`):** A subnet is *public* because its route table sends non-local traffic (`0.0.0.0/0`) to an **Internet Gateway (IGW)**; a *private* subnet has only the local VPC route (`10.0.0.0/16 → local`), so nothing on the internet can reach it directly.
  - **Why app servers are in public subnets with 0 NAT gateways (`decisions.md §16, §26`):** Putting app servers in private subnets still requires outbound internet access (for `pip install`, AWS Parameter Store, Session Manager, Bedrock, SNS). One NAT Gateway costs ~\$29–\$33/month extra (and is a single point of failure); three NAT Gateways cost ~\$95/month—more than the entire store's bill. Public app servers with locked security groups and no SSH keys hold zero customer data and avoid NAT cost.
  - **Auto-assign public IPv4 address:** Enabled on the 3 public subnets so any EC2 server launched by Auto Scaling automatically gets a public IPv4 address to reach the Internet Gateway; kept disabled on the 3 private subnets so RDS never receives a public IP.
  - **DNS hostnames & DNS resolution (both enabled):** Lets AWS assign private/public DNS names (like the RDS endpoint hostname) and resolve them inside the VPC. Without this, Beanstalk and RDS hostname lookups fail.

### 1C. Three Security Groups

- **What was built:**
  1. `dar-al-oud-alb-sg` (`sg-04f4bea64892368e8`): Inbound TCP `80` from `com.amazonaws.global.cloudfront.origin-facing` only.
  2. `dar-al-oud-app-sg` (`sg-070849f94c00ce91d`): Inbound TCP `80` from `dar-al-oud-alb-sg` only (no port `22`).
  3. `dar-al-oud-db-sg` (`sg-0c2f84b63b7a415ef`): Inbound TCP `3306` from `dar-al-oud-app-sg` only.
  - Outbound on all three: default (`All traffic` to `0.0.0.0/0`).
- **Key concepts explained (for Q&A):**
  - **Security groups are stateful virtual firewalls:** If an inbound request is allowed (e.g., ALB → App on port 80), the return response is allowed automatically regardless of outbound rules.
  - **SG-to-SG references (`decisions.md §17`):** Rules point to Security Group IDs instead of IP addresses. When Auto Scaling launches a new server with a new IP, it inherits `dar-al-oud-app-sg` and immediately gets ALB and RDS connectivity with zero manual rule edits.
  - **Managed Prefix List (`com.amazonaws.global.cloudfront.origin-facing`):** An AWS-maintained list of CloudFront's edge IP ranges. Verified against AWS docs: it has a **quota weight of 55** out of the default **60** inbound rules per security group, so one port-80 rule fits cleanly (55 ≤ 60). It drops non-CloudFront scans *before* the ALB so you aren't billed ALB request units (§17). In Step 5, we add a secret HTTP header so *other people's* CloudFront distributions are also rejected.
  - **Why default outbound is kept (§17):** App servers must reach HTTPS (`443`) on dynamic public IPs for AWS APIs (SSM, Parameter Store, Bedrock, SNS) and PyPI. Restricting outbound gains almost nothing and risks breaking deploys.

---

## Step 2: Amazon RDS for MySQL (`db.t3.micro`, Multi-AZ DB Instance) — DONE

> **Quick cost & settings check (10 seconds):** Click `dar-al-oud-db` → **Configuration** tab and confirm: `Instance class = db.t3.micro`, `Multi-AZ = Yes`, `Engine version = 8.4.x`, `Storage = 20 GiB gp3`, `Publicly accessible = No`. Under the **Monitoring** tab confirm `Database Insights = Standard` and `Enhanced monitoring = Disabled`. If those match, the real cost in `us-east-1` is ~\$31–\$33/month (~\$1.05/day) with zero surprise surcharges.

Start RDS now because Multi-AZ provisioning takes **10–15 minutes**. Once you click **Create database**, we will move immediately to Step 3 while RDS builds in the background.

### 2A. Create the DB Subnet Group (`dar-al-oud-db-subnets`)

**What a DB Subnet Group is:** A named list of subnets telling RDS which Availability Zones and subnets it is allowed to place the primary and standby database instances into. Putting **only** our 3 private subnets in this group guarantees RDS can never be placed in a public subnet (Must-have #6, `decisions.md §16`).

**Console steps:**
1. Top search bar → **RDS** → confirm top-right is **US East (N. Virginia)**.
2. Left menu → **Subnet groups** → **Create DB subnet group**.
3. **Name:** `dar-al-oud-db-subnets`.
4. **Description:** `Private subnets across 3 AZs for Dar Al-Oud RDS MySQL`.
5. **VPC:** select **`vpc-0808b57a81dd86e5f` (`dar-al-oud-vpc`)**.
6. Under **Add subnets**:
   - **Availability Zones:** select **`us-east-1a`**, **`us-east-1b`**, **`us-east-1c`**.
   - **Subnets:** select **ONLY the 3 private subnets** (check their CIDRs carefully!):
     - `10.0.128.0/20` (`dar-al-oud-subnet-private1-us-east-1a`)
     - `10.0.144.0/20` (`dar-al-oud-subnet-private2-us-east-1b`)
     - `10.0.160.0/20` (`dar-al-oud-subnet-private3-us-east-1c`)
   - *Double-check:* do **not** select `10.0.0.0/20`, `10.0.16.0/20`, or `10.0.32.0/20` (those are public).
7. Click **Create**.
- **Expected:** `dar-al-oud-db-subnets` shows Status `Complete` with 3 subnets in `us-east-1a`, `1b`, `1c`.

---

### 2B. Create the RDS MySQL Multi-AZ DB Instance (`dar-al-oud-db`)

Left menu → **Databases** → **Create database**. Fill each section in order:

1. **Choose a database creation method:** **Standard create**
   - *Why:* "Easy create" hides networking, security groups, backups, and monitoring defaults. Standard create lets us explicitly set every choice from `docs/decisions.md`.
2. **Engine options:**
   - Engine type: **MySQL**
   - Engine version: **MySQL 8.4.x** (latest `8.4` shown in the dropdown — **do not pick 8.0**)
   - *Why:* The starter `store.sql` is MySQL 8 compatible. MySQL 8.0 is past standard support and incurs **RDS Extended Support** hourly surcharges (verified against AWS docs), whereas MySQL 8.4 is under standard support with zero extra fee.
3. **Templates:** select **Production** (or **Dev/Test**, then ensure Multi-AZ DB instance is selected below — do **not** pick Free tier, which disables Multi-AZ).
   - *Why:* Templates only pre-fill defaults below; we still inspect and set every option below.
4. **Availability and durability:** select **Multi-AZ DB instance** *(2 instances: 1 primary + 1 standby — NOT "Multi-AZ DB cluster"!)*
   - *Why (`decisions.md §7`, Must-have #2):* Keeps a synchronous standby replica in a second AZ. Every committed order is written to both AZs before returning success (0 confirmed orders lost), and if the primary or its AZ fails, RDS automatically updates the DNS endpoint to the standby within ~1–2 minutes with no human intervention at 2 AM. Multi-AZ DB *cluster* (3 instances) is both rejected in §7 and blocked by the sandbox.
5. **Settings:**
   - **DB instance identifier:** `dar-al-oud-db`
   - **Master username:** `admin`
   - **Credentials management:** select **Self managed** (do **not** select "Managed in AWS Secrets Manager"—Secrets Manager is not on the hackathon allowed service menu!).
   - **Master password:** create a strong password (letters + numbers only, 20+ chars—avoid `@`, `/`, `"`, `'`, `\` so shell/SQL commands never trip on escaping). **Save this password locally in your own private notes—do not paste it in chat or commit it to Git.**
   - *Why:* `admin` is only for one-time schema load (`load_data.py`) and creating least-privilege app users (`store`, `notifier`, `adviser`, `translator`) in Step 6. The running Flask app will **never** use `admin` (Must-have #6).
6. **Instance configuration:**
   - Select **Burstable classes (includes t classes)** → choose **`db.t3.micro`** (2 vCPU, 1 GiB RAM).
   - *Why (`decisions.md §10`, Sign-in Guide):* Production design uses `db.t4g.micro` with `db.t3.micro` as the documented fallback; the sandbox restricts RDS to `db.t3.micro` only. Our entire catalog and order history is a few MB and fits in RAM, and peak load (~1.7 req/s) uses <1% CPU; 5 gunicorn workers × max 5 servers = 25 connections vs ~60 allowed (`max_connections` on `db.t3.micro`, verified §8).
7. **Storage:**
   - **Storage type:** **General Purpose SSD (gp3)**
   - **Allocated storage:** **`20`** GiB (minimum allowed for RDS MySQL gp3, verified against AWS docs).
   - **Storage autoscaling:** keep **Enable storage autoscaling** checked; set **Maximum storage threshold** to **`50`** GiB.
   - *Why:* 20 GiB is the lowest cost tier and already thousands of times larger than our 16 KB database. Autoscaling up to 50 GiB is a safety net against sudden log/data growth without letting storage grow unbounded.
8. **Connectivity:**
   - **Compute resource:** **Don't connect to an EC2 compute resource** (we already created explicit least-privilege security groups).
   - **Network type:** **IPv4**
   - **Virtual private cloud (VPC):** select **`dar-al-oud-vpc` (`vpc-0808b57a81dd86e5f`)**
   - **DB subnet group:** select **`dar-al-oud-db-subnets`**
   - **Public access:** **`No`** ← **CRITICAL (Must-have #6):** ensures RDS gets no public IP and cannot be reached from the internet.
   - **VPC security group (firewall):** select **Choose existing** → **remove `default`** → select **`dar-al-oud-db-sg` (`sg-0c2f84b63b7a415ef`)**.
   - **Certificate authority:** leave default (`rds-ca-rsa2048-g1`).
   - **Database port** (expand *Additional configuration* under Connectivity if shown): confirm **`3306`**.
9. **Database authentication:** **Password authentication**
   - *Why (`decisions.md §28`):* IAM DB authentication requires 300–1,000 MiB extra RAM on the DB instance (AWS docs, verified §28), which is too heavy for a 1 GiB `db.t3.micro`. Instead, we use least-privilege MySQL users with passwords stored in Parameter Store SecureString.
10. **Monitoring:** ← **CHECK THIS CAREFULLY TO PROTECT THE \$40 CAP**
    - **Database Insights:** select **Standard** (free, 7-day retention) — **do NOT select Advanced** (Advanced adds ~\$18.25/month, verified in `decisions.md §26` and AWS docs!).
    - **Enhanced monitoring:** **Unchecked / Off** (extra CloudWatch Logs charges; free basic 1-minute CloudWatch metrics are enough for our alarms).
11. **Additional configuration** (expand this section!):
    - **Initial database name:** **`store`** ← **Do not skip this!** `app.py` and `load_data.py` default to `DB_NAME=store`.
    - **DB parameter group / Option group:** leave default (`default.mysql8.4`).
    - **Backup:**
      - Check **Enable automated backups** (Must-have #5).
      - **Backup retention period:** **`35` days** (RDS maximum, `decisions.md §21` — covers 2–4 weeks of international shipping + customer complaint discovery window at negligible cost).
      - **Backup window:** No preference (or pick off-peak UTC, e.g., `01:00` UTC).
      - **Copy tags to snapshots:** checked.
    - **Encryption:** check **Enable encryption** with default **`(default) aws/rds`** KMS key.
      - *Why:* Encrypts database storage, automated backups, and standby replicas at rest using the AWS-managed key at no extra charge (strong Security / PDPL point).
    - **Log exports:** leave unchecked (avoids extra CloudWatch Logs charges; we alert via RDS Events + CloudWatch metrics).
    - **Maintenance:** keep **Enable auto minor version upgrade** checked; **Maintenance window:** No preference.
    - **Deletion protection:** **Unchecked** for the sandbox (so cleanup works smoothly; in production for Abu Khalid we would check this so nobody deletes the database by accident).
12. Check the **Estimated monthly costs** box at the bottom (should show ~\$30–\$35/month in `us-east-1` with **no** Extended Support or Database Insights Advanced line items) → click **Create database**.

- **Expected:** `dar-al-oud-db` appears in **Databases** with Status **`Creating`** (will change to `Backing-up` → `Available` in ~10–15 minutes).

---

### What to reply once you click Create database

You don't need to wait for `Available`—as soon as you click **Create database**, tell me:
1. Confirmation that `dar-al-oud-db` is **Creating** (and what monthly estimate RDS showed at the bottom).
2. Later, once it flips to **Available**, paste its **Endpoint** (`dar-al-oud-db.xxxx.us-east-1.rds.amazonaws.com`) and the **Availability Zone** + **Secondary zone** it picked.

Next up immediately (while RDS is creating): **Step 3 — S3 bucket + 30 photos, Parameter Store secrets, SNS topics, and IAM roles**.

---

## Step 3: S3 Photos, Parameter Store Secrets, SNS Topics, and IAM Roles — DONE

Do all four parts below while `dar-al-oud-db` finishes provisioning. None of these depend on RDS being `Available` yet.

---

### 3A. Amazon S3 Bucket + Upload the 30 Product Photos

- **Why (source: Must-have #4, Should-have #4, `decisions.md §2, §22`):**
  - Moving photos off EC2 servers to S3 means any EC2 server can be terminated or replaced with zero photo loss, and new Auto Scaling servers never have to mount a shared drive (why we rejected EFS).
  - Keeping the bucket **100% private** (Block all public access = ON) forces every customer through **CloudFront** using **Origin Access Control (OAC)** in Step 5, so photos are cached globally near customers in Egypt, Turkey, and Indonesia.

**Console steps:**
1. Top search bar → **S3** → click **Create bucket**.
2. **AWS Region:** `US East (N. Virginia) us-east-1`.
3. **Bucket type:** **General purpose**.
4. **Bucket name:** **`dar-al-oud-photos-sam`**
   - *What this means:* S3 bucket names must be globally unique across all AWS accounts worldwide; appending your account ID guarantees no collision.
5. **Object Ownership:** leave **ACLs disabled (recommended)**.
   - *What this means:* Modern S3 uses bucket policies (like CloudFront OAC) instead of legacy per-object Access Control Lists.
6. **Block Public Access settings:** keep **Block *all* public access** checked (all 4 boxes ticked).
   - *Why:* Customers never talk to S3 directly; CloudFront reads from S3 privately via OAC in Step 5.
7. **Bucket Versioning:** select **Enable**.
   - *What this means & why (`decisions.md §9, §22`):* Keeps old versions if Khalid accidentally overwrites a product photo, and is required for S3 Cross-Region Replication in the production Frankfurt DR plan. For 30 small JPEGs (~600 KB total), versioning costs essentially \$0.
8. **Default encryption:** leave **Server-side encryption with Amazon S3 managed keys (SSE-S3)** and **Bucket Key = Enable**.
   - *What this means:* Encrypts stored objects at rest automatically for free.
9. Click **Create bucket**.
10. **Create the `images/` folder and upload all 30 photos with browser cache headers:**
    - Open bucket `dar-al-oud-photos-sam` → click **Create folder** → Name: **`images`** → **Create folder**.
    - Click into the **`images/`** folder → click **Upload** → **Add files** → select all **30 `.jpg` files** inside your local `dar-al-oud-store/images/` folder.
    - **Before clicking Upload**, scroll down and expand **Properties** → scroll to **Metadata** → click **Add metadata**:
      - **Type:** `System defined`
      - **Key:** `Cache-Control`
      - **Value:** `max-age=3600`
    - *Why (`decisions.md §22`):* Tells customers' **browsers** to cache each photo for **1 hour (3,600 seconds)**, while CloudFront caches it at the edge for **1 year** (cleared automatically by our S3-triggered Lambda when Khalid replaces a photo). Returning visitors see an updated photo within 1 hour instead of waiting a year.
    - Click **Upload**.
- **Expected:** Inside `dar-al-oud-photos-sam/images/`, you see **30 objects** (`acc-001.jpg` … `prf-005.jpg`). Clicking any one → **Properties → Metadata** shows `Cache-Control: max-age=3600`.

---

### 3B. Systems Manager Parameter Store (6 `SecureString` Secrets)

- **Why (source: Must-have #6, `decisions.md §19, §28, §30`):**
  - No passwords or keys may appear in code, Git, Beanstalk settings screenshots, or saved configs.
  - AWS Secrets Manager is **not** on the hackathon allowed service menu; **Systems Manager Parameter Store** is allowed and **Standard `SecureString` parameters with AWS's default KMS key are free**.
  - Elastic Beanstalk fetches these parameters securely at server startup using `aws:elasticbeanstalk:application:environmentsecrets` (verified against AWS docs).

**Before clicking in Console — generate 6 fresh random values locally:**
Run this in your local terminal (it saves them into `personal/sandbox-secrets.txt`, which is gitignored and never pushed to GitHub):

```bash
python3 -c '
import secrets
names = ["secret-key", "db-password", "admin-password", "notifier-db-password", "adviser-db-password", "cloudfront-secret"]
lines = [f"/dar-al-oud/{n} = {secrets.token_urlsafe(24)}" for n in names]
open("personal/sandbox-secrets.txt", "w").write("\n".join(lines) + "\n")
print("\n".join(lines))
'
```
*(Tip: for the 3 MySQL passwords — `db-password`, `notifier-db-password`, `adviser-db-password` — `token_urlsafe` only uses letters, digits, `-`, and `_`, which are completely safe in SQL and shell commands.)*

**Console steps:**
1. Top search bar → **Systems Manager** → left menu under *Application Tools* click **Parameter Store** → **Create parameter**.
2. Create these **6 parameters** one by one. For **every** parameter use:
   - **Tier:** `Standard` *(free; up to 10,000 parameters per Region)*
   - **Type:** **`SecureString`** *(encrypts the value using AWS KMS so it is masked in the console and decrypted only by authorized IAM roles)*
   - **KMS key source:** `My current account` · **KMS Key ID:** leave default **`alias/aws/ssm`** *(AWS-managed key, free — avoids needing a \$1/month customer-managed KMS key)*
   - **Data type:** `text`

| # | Exact Parameter Name | What it is used for |
|---|---|---|
| 1 | `/dar-al-oud/secret-key` | Flask `SECRET_KEY` — signs the customer's cart cookie; **must be identical on every EC2 server** or carts vanish when the ALB routes a user to the other server (`app.py:25-30`, §19) |
| 2 | `/dar-al-oud/db-password` | Password for least-privilege MySQL user `store` (`SELECT, INSERT, UPDATE, DELETE` only, Must-have #6) |
| 3 | `/dar-al-oud/admin-password` | Basic Auth password for `/admin/orders` (`app.py:50`, §19) |
| 4 | `/dar-al-oud/notifier-db-password` | Password for least-privilege MySQL user `notifier` (reads orders, writes only `notified_orders`, §28) |
| 5 | `/dar-al-oud/adviser-db-password` | Password for least-privilege MySQL user `adviser` (reads `adviser_orders` view without customer names/emails, writes only `adviser_reports`, §30) |
| 6 | `/dar-al-oud/cloudfront-secret` | Secret value CloudFront attaches as header `X-Origin-Verify` on every request to the ALB (§4, §17). *Not granted to EC2 instances.* |

- **Expected:** All 6 parameters listed in Parameter Store under `/dar-al-oud/...` with Type `SecureString` and Tier `Standard`.

---

### 3C. Amazon SNS (4 Standard Topics + Confirmed Email Subscriptions)

- **Why (source: Should-have #3, Stretch #4, `decisions.md §24, §28, §30`):**
  - Separating topics routes the right alert to the right person: Abu Khalid only receives business-critical emergencies, new orders, and Saturday sales advice—never noisy technical deploy alerts that would train him to ignore emails (§24).
  - **Why Standard (not FIFO):** SNS **FIFO** topics only deliver to SQS queues, never to Email endpoints. Email alerts require **Standard** topics.

**Console steps:**
1. Top search bar → **Simple Notification Service (SNS)** → left menu **Topics** → **Create topic**.
2. Create these **4 Standard topics** (keep all other settings at default):

| # | Exact Topic Name | Who subscribes (real shop) | Purpose |
|---|---|---|---|
| 1 | `dar-al-oud-critical` | **Abu Khalid + Khalid** | Store completely down (`HealthyHostCount = 0`, CloudFront `5xxErrorRate ≥ 75%`, §24, §29) |
| 2 | `dar-al-oud-ops` | **Khalid only** | Technical alerts: Beanstalk health, in-Region 5xx, RDS failover events, photo Lambda errors, `> 2` servers, adviser run failures (§24, §27.4) |
| 3 | `dar-al-oud-orders` | **Abu Khalid** | New order email within 1 minute of checkout (Stretch #4, §28) |
| 4 | `dar-al-oud-adviser` | **Abu Khalid + Khalid** | Saturday 08:00 Riyadh weekly Arabic AI sales advice (§30) |

3. **Subscribe your email to all 4 topics** (optionally add a teammate's email on `critical`, `orders`, and `adviser` to represent Abu Khalid during the demo):
   - Open each topic → click **Create subscription**.
   - **Protocol:** `Email`
   - **Endpoint:** your email address → **Create subscription**.
4. **Confirm all 4 emails immediately:** Open your inbox (check Spam/Promotions if needed) and click **Confirm subscription** on all 4 AWS SNS emails.
- **Expected:** Every subscription under all 4 topics changes from `Pending confirmation` to **`Confirmed`** (AWS SNS will **not** send messages to unconfirmed emails, §28).

---

### 3D. AWS IAM (2 Least-Privilege Roles for Elastic Beanstalk)

- **Why (source: Must-have #6, `decisions.md §1, §11, §19, §28, §30`, Sign-in Guide):**
  - IAM **users** and static access keys are both prohibited by the brief and blocked by the sandbox. AWS services and EC2 servers authenticate using temporary rotating credentials via **IAM Roles**.
  - Elastic Beanstalk needs **two distinct roles** (verified against AWS docs):
    1. **Service role** — assumed by the *Elastic Beanstalk service* itself to monitor health and manage EC2/ASG/ALB updates on your behalf.
    2. **Instance profile role** — attached to the *EC2 app servers* so your app, Session Manager agent, order notifier, and AI adviser can access **only** the exact AWS resources they need.

**Console steps:** Top search bar → **IAM** → left menu **Roles**.

#### Role 1: Beanstalk Service Role (`aws-elasticbeanstalk-service-role`)
First search `aws-elasticbeanstalk-service-role` in the Roles list:
- **If it already exists:** open it and verify it has `AWSElasticBeanstalkEnhancedHealth` and `AWSElasticBeanstalkManagedUpdatesCustomerRolePolicy` attached (if so, skip creating it).
- **If it does NOT exist:**
  1. Click **Create role**.
  2. **Trusted entity type:** `AWS service` → **Service or use case:** type/select **Elastic Beanstalk** → choose **Elastic Beanstalk - Environment** → **Next**.
  3. **Permissions policies:** search and check BOTH:
     - `AWSElasticBeanstalkEnhancedHealth`
     - `AWSElasticBeanstalkManagedUpdatesCustomerRolePolicy`
     Click **Next**.
  4. **Role name:** **`aws-elasticbeanstalk-service-role`** → **Create role**.

#### Role 2: App Server Instance Profile Role (`dar-al-oud-eb-ec2-role`)
1. Click **Create role**.
2. **Trusted entity type:** `AWS service` → **Use case:** **EC2** → **Next**.
   - *Note:* When you create an EC2 role in the IAM Console, AWS automatically creates a matching **Instance Profile** with the exact same name (`dar-al-oud-eb-ec2-role`) so Elastic Beanstalk can attach it to EC2 servers.
3. **Permissions policies:** search and check BOTH:
   - **`AWSElasticBeanstalkWebTier`** *(allows Beanstalk agent on EC2 to stream logs and pull deploy bundles from Beanstalk's S3 bucket)*
   - **`AmazonSSMManagedInstanceCore`** *(enables **Session Manager** — keyless, IAM-logged shell access with port 22 closed, `decisions.md §11`)*
   Click **Next**.
4. **Role name:** **`dar-al-oud-eb-ec2-role`** · Description: `Least-privilege EC2 role for Dar Al-Oud app servers` → **Create role**.
5. **Add the tight least-privilege inline policy** (so servers can read **only** our 5 app secrets—not `cloudfront-secret`—and publish **only** to our 3 app SNS topics):
   - Open **`dar-al-oud-eb-ec2-role`** → **Permissions** tab → **Add permissions** → **Create inline policy**.
   - Switch the editor tab from *Visual* to **JSON**, paste this exact policy:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Sid": "ReadOnlyAppParameters",
      "Effect": "Allow",
      "Action": [
        "ssm:GetParameter",
        "ssm:GetParameters"
      ],
      "Resource": [
        "arn:aws:ssm:us-east-1:724323881138:parameter/dar-al-oud/secret-key",
        "arn:aws:ssm:us-east-1:724323881138:parameter/dar-al-oud/db-password",
        "arn:aws:ssm:us-east-1:724323881138:parameter/dar-al-oud/admin-password",
        "arn:aws:ssm:us-east-1:724323881138:parameter/dar-al-oud/notifier-db-password",
        "arn:aws:ssm:us-east-1:724323881138:parameter/dar-al-oud/adviser-db-password"
      ]
    },
    {
      "Sid": "PublishOnlyToAppTopics",
      "Effect": "Allow",
      "Action": "sns:Publish",
      "Resource": [
        "arn:aws:sns:us-east-1:724323881138:dar-al-oud-orders",
        "arn:aws:sns:us-east-1:724323881138:dar-al-oud-adviser",
        "arn:aws:sns:us-east-1:724323881138:dar-al-oud-ops"
      ]
    }
  ]
}
```

   - Click **Next** → Policy name: **`dar-al-oud-app-least-privilege`** → **Create policy**.
   - *(We will add tight `bedrock:InvokeModel` and Guardrail permissions in Step 9 once we confirm the exact Bedrock model/guardrail ARNs in `us-east-1`.)*

---

### What to reply when Step 3 is done

1. Confirm **3A** (S3 bucket + 30 photos uploaded with `Cache-Control: max-age=3600`), **3B** (6 `SecureString` parameters created), **3C** (all 4 SNS subscriptions show `Confirmed`), and **3D** (both IAM roles created).
2. Check **RDS → Databases → `dar-al-oud-db`**: if it is now **`Available`**, paste back its **Endpoint** (`dar-al-oud-db.xxxx.us-east-1.rds.amazonaws.com`) and its **Primary AZ / Secondary AZ** (and confirm the 10-second Configuration/Monitoring check passed).

Next up: **Step 4 — Prepare the Beanstalk deploy bundle (`Procfile`, pinned `requirements.txt`, `.ebextensions` secrets config) and deploy the Flask store on Elastic Beanstalk (`t3.micro`, min 2 / max 5)**.

---

## Step 4: Deploy the Flask Store on AWS Elastic Beanstalk — DONE

### What I already built locally for you (`deploy/`)

Zero lines of `dar-al-oud-store/app.py` were touched (brief rule: *no rewrite*). All deployment config lives cleanly in `deploy/` and was packaged into **`deploy/dist/dar-al-oud-v1.zip`** (15.8 KB, zero secrets, zero `.env`/`.venv`):

| File inside bundle | What it does (source) |
|---|---|
| `Procfile` | Runs `web: gunicorn --bind :8000 --workers 5 app:app` (`decisions.md §13` — `(2 × 2 vCPU) + 1 = 5` sync workers, ~190 MB RAM of 1 GB, max 25 DB connections of ~60). |
| `requirements.txt` | The 4 store packages (`Flask`, `PyMySQL`, `cryptography`, `gunicorn`) + `boto3`. Once deployed, we'll run `pip freeze` on the live AL2023 server in Step 6 to lock every indirect package for that exact platform (`decisions.md §18`). |
| `.ebextensions/01-environment.config` | Sets non-secret env vars (`PORT=8000`, `DB_HOST`, `DB_PORT`, `DB_USER=store`, `DB_NAME=store`, `IMAGE_BASE_URL=/images`), binds `SECRET_KEY` / `DB_PASSWORD` / `ADMIN_PASSWORD` to our **Parameter Store `SecureString` ARNs** (resolved securely at boot, `decisions.md §19`), and tunes ALB health checks to `/health` every **10 s** (2 failures → unhealthy in ~10–20 s instead of the 75 s default, `decisions.md §20`). |
| `app.py`, `templates/`, `static/`, `load_data.py`, `store.sql` | Untouched starter files (`load_data.py` + `store.sql` included so Step 6 DB loading via Session Manager is one command). `images/` is excluded because CloudFront serves `/images/*` directly from S3. |

> **Why `IMAGE_BASE_URL=/images` works with zero changes:** When a browser loads `https://<cloudfront-domain>/`, `<img src="/images/oud-001.jpg">` requests `https://<cloudfront-domain>/images/oud-001.jpg`, which CloudFront routes to S3 key `images/oud-001.jpg` (Step 5). No hardcoded CloudFront domain needed in app config.

---

### Console steps: Create the Elastic Beanstalk Environment

> **UI note:** If AWS opens the simplified single-page Create Environment UI (no Presets / no 6-step Next wizard), click the banner toggle to **switch to the legacy/classic 6-step workflow** so VPC, IAM profile, and scaling screens are all visible.

Top search bar → **Elastic Beanstalk** → confirm top-right is **US East (N. Virginia)** → click **Create application** (or **Create environment**). Follow the 6 wizard screens carefully:

#### Wizard Step 1 — Configure environment (top to bottom)
1. **Environment tier:** select **Web server environment** *(handles HTTP traffic behind a load balancer; Worker environment is for SQS queue workers)*.
2. **Application information:**
   - **Application name:** **`dar-al-oud-app`** *(the parent project container in Beanstalk)*.
3. **Environment information:**
   - **Environment name:** **`Dar-al-oud-app-env`**
   - **Domain (optional):** leave **blank** *(AWS auto-generates a unique `*.us-east-1.elasticbeanstalk.com` URL; customers will use CloudFront's HTTPS URL in Step 5 anyway)*.
   - **Environment description (optional):** leave blank or type `Dar Al-Oud Flask store`.
4. **Platform:**
   - **Platform type:** **Managed platform** *(AWS manages OS, Nginx, and Python patching—Replatform, `decisions.md §10`)*.
   - **Platform:** **`Python`**
   - **Platform branch:** **`Python 3.12 running on 64bit Amazon Linux 2023`** *(or `Python 3.13` AL2023; avoid 3.14 if listed so pre-built wheels install cleanly)*.
   - **Platform version:** leave the default **(Recommended)** value.
5. **Application code:**
   - Select **Upload your code** *(not Sample application)*.
   - **Version label:** **`v1`** *(Beanstalk saves each version for 1-click rollback, `decisions.md §1`)*.
   - **Source code origin:** select **Local file** → click **Choose file** → open `deploy/dist/dar-al-oud-v1.zip` → wait until the green **File successfully uploaded** message appears.
6. **Presets:** select **High availability** *(turns on Load balancer + Auto Scaling; do **not** pick Single instance / Free tier eligible)*.
7. Click **Next**.

#### Wizard Step 2 — Configure service access
1. **Service role:** **Use an existing service role** → select **`aws-elasticbeanstalk-service-role`**.
2. **EC2 key pair:** **leave EMPTY (none selected)** ← **CRITICAL (Must-have #6, `decisions.md §11`):** no SSH key pair means nobody can SSH in; we use Session Manager only.
3. **EC2 instance profile:** select **`dar-al-oud-eb-ec2-role`**.
4. Click **Next**.

#### Wizard Step 3 — Set up networking, database, and tags
1. **VPC:** select **`vpc-0808b57a81dd86e5f` (`dar-al-oud-vpc`)**.
2. **Instance settings:**
   - **Public IP address:** check **Activated** *(so EC2 servers in public subnets can reach AWS APIs and PyPI via the Internet Gateway without a NAT gateway, `decisions.md §16`)*.
   - **Instance subnets:** check **ALL 3 public subnets ONLY** (`10.0.0.0/20`, `10.0.16.0/20`, `10.0.32.0/20`). Do **not** check the private `128/144/160` subnets.
3. **Database:** keep **Enable database** **OFF / unchecked**!
   - *Why (`decisions.md §1`):* If Beanstalk creates a database, deleting the Beanstalk environment deletes your database. Our Multi-AZ RDS (`dar-al-oud-db`) is independent.
4. Click **Next**.

#### Wizard Step 4 — Configure instance traffic and scaling
1. **Instances:**
   - **Root volume type:** **General Purpose 3 (SSD)** (`gp3`), Size: **`10`** GB (AL2023 minimum; `IMDSv1: Disabled` enforces IMDSv2 by default for stronger EC2 metadata security).
   - **EC2 security groups:** check **`dar-al-oud-app-sg` (`sg-070849f94c00ce91d`)** *(grants EC2 servers outbound access into `dar-al-oud-db-sg` on port 3306!)*.
2. **Capacity:**
   - **Environment type:** **Load balanced**
   - **Instances:** Min **`2`**, Max **`5`** (`decisions.md §8`: 2 survives any 1 server/AZ failure; 5 caps bill and stays well under RDS's ~60 connection limit).
   - **Fleet composition:** **On-Demand instances**
   - **Architecture:** **`x86_64`** *(required for `t3.micro`)*.
   - **Instance types:** **`t3.micro` ONLY** ← **Remove `t3.small` or any other type Beanstalk pre-selects!** (The sandbox blocks every EC2 type except `t3.micro`.)
   - **Availability Zones dropdown:** stays greyed out/locked in a custom VPC—the 3 public subnets chosen in Step 3 already define the 3 AZs (`us-east-1a`, `1b`, `1c`).
3. **Scaling triggers:** (`decisions.md §27.5`)
   - **Metric:** `CPUUtilization` · **Statistic:** `Average` · **Unit:** `Percent`
   - **Period:** `5` min · **Breach duration:** `5` min
   - **Upper threshold:** `40` · **Scale up increment:** `1`
   - **Lower threshold:** `20` · **Scale down increment:** `-1`
   - *Why 40% / 20%:* If 1 of 2 servers dies, the survivor's CPU doubles (40% → 80%, still responsive). Scaling down below 20% prevents flapping when dropping from 3 → 2 servers (20% × 1.5 = 30% < 40%).
4. **Load balancer network settings:**
   - **Visibility:** **Public**
   - **Load balancer subnets:** check **ALL 3 public subnets ONLY** (`10.0.0.0/20`, `10.0.16.0/20`, `10.0.32.0/20`).
5. **Load balancer type:** **Application Load Balancer** → **Dedicated**.
   - *(Note: We let Beanstalk create the ALB first so we can verify `/health` directly right now; in Step 5 we attach CloudFront, lock the ALB's security group to `dar-al-oud-alb-sg`, and add the secret-header rule so direct traffic is blocked.)*
6. **Listeners & Processes:** keep **Listener port `80`** (`HTTP → default`). The **Processes** list starts empty (it only shows manual overrides; our `.ebextensions/01-environment.config` configures the built-in `default` process to `/health`, interval `10`, timeout `5`, thresholds `2/2`).
7. Click **Next**.

#### Wizard Step 5 — Configure updates, monitoring, and logging
1. **Health reporting:** **Enhanced** (default).
2. **Email notifications:** leave empty *(we alert through CloudWatch + SNS so Abu Khalid doesn't get deploy noise, `decisions.md §24`)*.
3. **Rolling updates and deployments:**
   - **Deployment policy:** **`Rolling`** (or `Rolling with additional batch`), Batch size **`Fixed` = `1`** (or `50%`) — keeps at least 1 server taking orders during deploys (`decisions.md §1`).
4. **Platform software → Environment properties:** **leave Beanstalk's pre-filled `PYTHONPATH` untouched** (do not delete it—Beanstalk uses it to find its Python venv); do not add new properties here (already set in `.ebextensions/01-environment.config`, keeping secrets out of plain environment properties, `decisions.md §19`).
5. **Instance log streaming to CloudWatch Logs:** check **Activated**, Retention **`7` days**, Lifecycle on environment termination: **`Delete`** for the sandbox *(in production for Abu Khalid, pick **`Keep`** for audit/post-mortem history; backs up our logs-first workflow, `decisions.md §11`, and is priced in `§26`)*.
6. Click **Next**.

#### Wizard Step 6 — Review & Submit
Do a 10-second check before clicking **Submit**:
- Instance types = **`t3.micro` only** (`x86_64`), Min `2` / Max `5`
- EC2 key pair = **None**
- Database = **Not enabled**
- Instance subnets & ALB subnets = **3 public subnets** (`10.0.0.0/20`, `10.0.16.0/20`, `10.0.32.0/20`)
- EC2 security group includes **`dar-al-oud-app-sg`**
- Instance profile = **`dar-al-oud-eb-ec2-role`**

Click **Submit** (provisioning takes ~4–6 minutes).

---

### Post-Deploy Checks (once `dar-al-oud-prod` turns Green `Ok`)

1. **Test `/health` on both servers:** Open `http://<your-eb-domain>/health` in your browser and refresh 4–5 times.
   - **Expected:** JSON `{"server": "ip-10-0-...", "status": "ok"}`, and the `ip-10-0-...` hostname alternates between your **2 EC2 servers**!
   - *(Note: Opening `/` right now will show the store's clean 503 "We'll be right back" page—that's expected because we haven't created the `store` MySQL user or loaded `store.sql` yet; that's Step 6!)*
2. **Verify `SECRET_KEY` injected from Parameter Store (`decisions.md §19`):**
   - In Elastic Beanstalk → `dar-al-oud-prod` → left menu **Logs** → **Request logs → Last 100 lines** → **Download**.
   - Search for `SECRET_KEY is not set` in `web.stdout.log` / `eb-engine.log`. **Expected:** **0 matches** (proving `environmentsecrets` fetched `/dar-al-oud/secret-key` cleanly).
3. **Enable ELB health checks on the Auto Scaling Group (`decisions.md §1, §20`):**
   - Search **EC2** → left menu **Auto Scaling Groups** → click the ASG created by Beanstalk (`awseb-e-...`) → **Details** tab → **Health checks → Edit** → check **Turn on Elastic Load Balancing health checks** → **Update**.
   - *Why:* By default ASG only checks whether the EC2 VM is powered on (`EC2` health check). Turning on `ELB` health checks tells ASG to automatically terminate and replace an instance if Gunicorn/Nginx crashes while the VM is still running.
4. **Copy the ALB DNS name (needed for Step 5 CloudFront):**
   - EC2 left menu → **Load Balancers** → click the Beanstalk ALB (`awseb-AWSEB-...`) → copy its **DNS name** (`awseb-AWSEB-....us-east-1.elb.amazonaws.com`).

### What to paste back when Step 4 is done
1. Confirmation that `dar-al-oud-prod` is **Green (`Ok`)** and `/health` alternates between 2 server IPs.
2. Confirmation that `SECRET_KEY is not set` does **not** appear in logs, and ASG **ELB health checks** are turned on.
3. The **ALB DNS name** (`awseb-...us-east-1.elb.amazonaws.com`) and the **Elastic Beanstalk Domain**.

Next up: **Step 5 — CloudFront (HTTPS, `/images/*` → S3 via OAC, default → ALB + secret header, and locking the ALB down)**.

---

## Step 5: Amazon CloudFront (HTTPS, Fast Photos via S3 OAC, and ALB Lockdown) — DONE

Do this right after finishing the 4 Post-Deploy Checks at the end of Step 4.

### CloudFront Concepts & Policies Explained (for Q&A)

- **Two separate protocol hops (`decisions.md §4`):**
  1. **Viewer → CloudFront (`Viewer protocol policy = Redirect HTTP to HTTPS`):** Encrypted **HTTPS** using CloudFront's built-in trusted SSL certificate for `*.cloudfront.net` (satisfies Should-have #1 without Route 53 or ACM).
  2. **CloudFront → ALB (`Origin protocol policy = HTTP only`, port 80):** Plain HTTP on the internal origin hop because ACM and Route 53 are not on the allowed service menu, Amazon's `*.elb.amazonaws.com` hostname cannot get a trusted certificate, and CloudFront refuses self-signed origin certificates. In production with Abu Khalid's own domain + ACM, this hop switches to `HTTPS only`.
- **Cache Policy vs. Origin Request Policy (why there are two separate dropdowns):**
  - **Cache Policy** decides *whether and how long* CloudFront stores a copy at edge locations:
    - **`CachingDisabled`** (on `*` dynamic Flask pages): `TTL = 0`—CloudFront never stores HTML pages, preventing Customer B from seeing Customer A's cart, stale stock counts, or `/admin/orders`.
    - **`dar-al-oud-photos-1yr`** (custom policy on `/images/*`): sets `Minimum TTL = 31536000` (1 year), forcing CloudFront edge locations to cache product photos for 1 year even though S3 sends `Cache-Control: max-age=3600` (which still limits *browsers* to 1 hour, `decisions.md §22`). Built-in `CachingOptimized` has `Min TTL = 1` and would only cache at the edge for 1 hour.
  - **Origin Request Policy** decides *which parts of the customer's request* CloudFront forwards to your origin (by default CloudFront strips cookies, query strings, and headers!):
    - **`AllViewer`** (on `*` ALB): forwards all cookies (Flask `session` for cart, `/lang/<code>`, and `/order/<id>`), all query strings (`/?category=Dates`), `Host`, and `Authorization` (required for `/admin/orders` Basic Auth—custom policies cannot even forward `Authorization`, verified against AWS docs). Without `AllViewer`, carts, category filtering, and admin login all break.
    - **`None`** (on `/images/*` S3): static images only need the file path, never cookies or auth headers.
- **Origin Access Control (OAC):** Signs every CloudFront → S3 request with AWS SigV4 so S3 keeps **Block all public access = ON** while its Bucket Policy permits `s3:GetObject` **only** from our specific CloudFront Distribution ARN.
- **Origin Shield = No & WAF = Off:** Origin Shield adds per-request fees we don't need for 30 photos; AWS WAF is not on the hackathon's allowed service menu and adds monthly cost (`decisions.md §8`).
- **Two-layer ALB protection (`decisions.md §17`):** `dar-al-oud-alb-sg` (CloudFront managed prefix list) drops direct internet scans *before* the ALB (unbilled); custom header `X-Origin-Verify` + ALB default `403` rule blocks *other AWS accounts'* CloudFront distributions from hitting our ALB DNS.

---

### 5A. Create the 1-Year Photo Cache Policy (`dar-al-oud-photos-1yr`)

1. Top search bar → **CloudFront** → left menu **Policies** → **Cache** tab → **Create cache policy**.
2. **Name:** **`dar-al-oud-photos-1yr`**
3. **Description:** `1-year edge cache for product photos while browsers follow S3 max-age=3600`
4. **TTL settings:** **Minimum TTL:** **`31536000`**, **Maximum TTL:** **`31536000`**, **Default TTL:** **`31536000`**.
5. **Cache key settings:** leave Headers = `None`, Query strings = `None`, Cookies = `None`; keep **Gzip** and **Brotli** checked → click **Create**.

---

### 5B. Create the CloudFront Distribution (6-Step Console Wizard)

Left menu → **Distributions** → **Create distribution**:

1. **Step 1 — Choose a plan:** select **Pay as you go** *(includes CloudFront's permanent free tier of 1 TB + 10M requests/month = \$0 here; avoids Pro's \$15/mo and unverified flat-rate invalidation limits, `decisions.md §26`)*.
2. **Step 2 — Get started:**
   - **Distribution name:** **`dar-al-oud-cdn`**
   - **Description:** `Dar Al-Oud HTTPS and photo CDN`
   - **Distribution type:** **Single website configuration**
   - **Route 53 managed domain:** leave **blank** *(Route 53 not allowed)* → click **Next**.
3. **Step 3 — Specify origin:**
   - **Origin type:** **Elastic Load Balancer**
   - **Origin:** `awseb--AWSEB-tbc9OzHPFUl2-691939500.us-east-1.elb.amazonaws.com` · **Origin path:** empty.
   - **Origin settings → Customize origin settings:**
     - **Add custom header:** Name **`X-Origin-Verify`**, Value = your `/dar-al-oud/cloudfront-secret` value from `personal/sandbox-secrets.txt`.
     - **Enable Origin Shield:** **`No`**.
     - **Protocol:** **`HTTP only`**, Port **`80`**, IPv4 only.
   - **Cache settings → Customize cache settings:**
     - **Viewer protocol policy:** **`Redirect HTTP to HTTPS`**.
     - **Allowed HTTP methods:** **`GET, HEAD, OPTIONS, PUT, POST, PATCH, DELETE`**.
     - **Cache policy:** **`CachingDisabled`**.
     - **Origin request policy:** **`AllViewer`**.
     - **Response headers policy:** leave empty → click **Next**.
4. **Step 4 — Enable security:** select **Do not enable security protections (WAF off)** → click **Next**.
5. **Step 5 — Get TLS certificate:** keep default CloudFront certificate (`*.cloudfront.net`) → click **Next**.
6. **Step 6 — Review and create:** click **Create distribution**.

---

### 5C. Add the S3 Origin (with OAC) and `/images/*` Behavior

Inside your newly created distribution:

1. **Add the S3 Origin:** open the **Origins** tab → **Create origin**:
   - **Origin domain:** select **`dar-al-oud-photos-sam.s3.us-east-1.amazonaws.com`**.
   - **Origin path:** leave **empty** *(so browser request `/images/oud-001.jpg` fetches S3 key `images/oud-001.jpg`)*.
   - **Origin access:** select **Origin access control settings (recommended)** → click **Create new OAC** → keep defaults (`Sign requests`, Origin type `S3`) → **Create** → select the new OAC.
   - Click **Create origin**.
2. **Update the S3 Bucket Policy (private access for CloudFront only):**
   - Click **Copy policy** on the yellow banner CloudFront shows at the top.
   - Open **S3** (new tab) → **`dar-al-oud-photos-sam`** → **Permissions** tab → **Bucket policy → Edit** → paste the copied JSON → **Save changes**.
   - *What this does:* Lets **only** your exact CloudFront Distribution ARN read objects (`s3:GetObject`) while **Block all public access** stays ON.
3. **Add the `/images/*` Cache Behavior:** back in CloudFront → **Behaviors** tab → **Create behavior**:
   - **Path pattern:** **`/images/*`**
   - **Origin and origin groups:** select **`dar-al-oud-photos-sam.s3.us-east-1.amazonaws.com`**.
   - **Viewer protocol policy:** **`Redirect HTTP to HTTPS`**.
   - **Allowed HTTP methods:** **`GET, HEAD`**.
   - **Cache policy:** select **`dar-al-oud-photos-1yr`**.
   - **Origin request policy:** leave **None**.
   - Click **Create behavior**.

---

### 5D. Test CloudFront Over HTTPS (Before Locking the ALB)

Wait ~3–5 minutes until the distribution's **Last modified** changes from `Deploying` to a date/time, then copy its **Distribution domain name** (`https://d....cloudfront.net`) and test both URLs:

1. Open `https://<your-cf-domain>/health` → **Expected:** `{"server": "ip-10-0-...", "status": "ok"}` with an HTTPS padlock.
2. Open `https://<your-cf-domain>/images/oud-001.jpg` → **Expected:** the Cambodian Oud Oil image loads over HTTPS! *(Optional check: press F12 → Network → reload once → response headers show `cache-control: max-age=3600` and `x-cache: Hit from cloudfront`.)*

---

### 5E. Lock Down the ALB (Secret Header + CloudFront-Only Security Group)

Only do 5E once **5D passes**!

1. **Add the `X-Origin-Verify` ALB Listener Rule:**
   - Open **EC2 → Load Balancers** → select your Beanstalk ALB (`awseb-AWSEB-...`) → **Listeners and rules** tab → click **`HTTP:80`**.
   - Click **Add rule** (to allow CloudFront):
     - **Condition:** Add condition → **HTTP header** → Name: **`X-Origin-Verify`**, Value: your exact `/dar-al-oud/cloudfront-secret` value → **Confirm** → **Next**.
     - **Action:** **Forward to target groups** → select the Beanstalk target group (`awseb-AWSEB-...`) → **Next**.
     - **Priority:** **`1`** → **Next** → **Create**.
   - Now edit the **`Default` (last) rule** (to reject everyone without the secret header):
     - Select the `Default` rule → **Actions → Edit rule** → change Action to **Return fixed response** → Response code **`403`**, Content-Type **`text/plain`**, Response body **`Access denied`** → **Save changes**.
2. **Swap the ALB Security Group to `dar-al-oud-alb-sg` ONLY:**
   - First, quick sanity check in **EC2 → Instances** → click one of your 2 running `t3.micro` instances → **Security** tab → confirm **`dar-al-oud-app-sg` (`sg-070849f94c00ce91d`)** is listed.
   - Back in **EC2 → Load Balancers** → select your Beanstalk ALB → **Security** tab → **Edit security groups**:
     - Select **`dar-al-oud-alb-sg` (`sg-04f4bea64892368e8`)**.
     - **Remove** Beanstalk's auto-created `awseb-e-98cmfkzadp-...-AWSEBLoadBalancerSecurityGroup` (which allowed `0.0.0.0/0`).
     - Click **Save changes**.
3. **Verify lockdown:**
   - Open `http://Dar-al-oud-sam-env.eba-mfgu2p9r.us-east-1.elasticbeanstalk.com/health` directly → **Expected:** blocked / times out (direct ALB bypass is impossible!).
   - Open `https://<your-cf-domain>/health` → **Expected:** still returns `{"status": "ok", ...}`!
   - Confirm Elastic Beanstalk **Health** stays **Green (`Ok`)** after 30 seconds.

### What to paste back when Step 5 is done
1. Your **CloudFront Distribution Domain** (`https://d....cloudfront.net`) and **Distribution ID** (`E...` — needed for the Step 8 photo-refresh Lambda and Step 7 CloudFront alarm!).
2. Confirmation that `https://<cf-domain>/health` and `https://<cf-domain>/images/oud-001.jpg` both work, direct Beanstalk HTTP URL is blocked, and Beanstalk health stays **Green (`Ok`)**.

Next up: **Step 6 — Connect via Session Manager, load `store.sql`, create least-privilege MySQL users (`store`, `notifier`, `adviser`), and verify the live store!**

---

## Step 6: Load Database via Session Manager & Verify Live Store — DONE

- **Verified live measurements (`t3.micro`, AL2023, 5 Gunicorn workers):**
  - `free -m`: **`394 MiB` used** / `916 MiB` total (`373 MiB` available, `0` swap). *Validates `decisions.md §27.6`: a 512 MiB `nano` (~450 MiB usable) would sit dangerously close to OOM-kill once OS + Beanstalk + 5 workers + notifier + adviser run together.*
  - Exact AL2023 Python 3.12 `pip freeze` (19 packages) saved to `deploy/requirements.txt` (`decisions.md §18`).
  - Live HTTPS store verified on `https://d3tpjv12mjgmtd.cloudfront.net`: 30 products, 60 orders, category filter, cart surviving server switches, checkout, and `/admin/orders` Basic Auth.

Do this right after **5E** (ALB lockdown) passes!

### Why we load the database this way (`decisions.md §3, §11, §17, §28, §30`)
- **Zero SSH / zero public DB:** Because `dar-al-oud-db` is in private subnets with `Publicly accessible = No` and `dar-al-oud-db-sg` allows port `3306` **only** from `dar-al-oud-app-sg`, you cannot connect from your laptop. Instead, we open a keyless, IAM-logged **Systems Manager Session Manager** shell on one of our running EC2 app servers and load `store.sql` from inside the VPC (Must-have #6).
- **Least-privilege MySQL users:** `admin` is used *once* to create tables and users, then never used by the running app:
  - **`store`:** `SELECT, INSERT, UPDATE, DELETE` on `products`, `orders`, `order_items`, `product_descriptions` only (cannot `DROP` tables or read ops tables).
  - **`notifier`:** `SELECT` on `orders`/`order_items`/`products` + `SELECT, INSERT` on `notified_orders` only. We **seed `notified_orders` with the 60 existing orders before granting `notifier`**, so past orders are never emailed (`decisions.md §28`).
  - **`adviser`:** `SELECT` on the `adviser_orders` **view** (excludes `customer_name` and `email`!) + `order_items`/`products` + `SELECT, INSERT, UPDATE` on `adviser_reports` only. Even if `adviser.py` had a bug, MySQL itself blocks it from reading customer PII (`decisions.md §30`).
- **Zero passwords in shell history:** Our script fetches the 3 app passwords straight from **Parameter Store** via the server's IAM role (`dar-al-oud-eb-ec2-role`) and prompts for the RDS `admin` password silently via `getpass`.

---

### 6A. Open a Session Manager Shell on One EC2 Server

1. Open **EC2 → Instances** → tick ONE running `Dar-al-oud-sam-env` instance (`ip-10-0-...`).
2. Click **Connect** (top right) → select the **Session Manager** tab → click **Connect**.
   - *Expected:* A browser terminal opens as `ssm-user` with zero SSH keys and port 22 closed!

---

### 6B. Load `store.sql`, Create Least-Privilege Users & Verify Isolation

Inside the Session Manager browser terminal, paste this block (it runs `load_data.py --yes`, seeds `notified_orders`, creates `adviser_orders` view + `adviser_reports` + the 3 least-privilege MySQL users from Parameter Store, and verifies isolation):

```bash
cd /var/app/current
VENV_PY=$(ls -d /var/app/venv/staging-*/bin/python | head -n 1)
$VENV_PY - <<'PY'
import getpass, os, subprocess, sys, boto3, pymysql

DB_HOST = "dar-al-oud-db.ce1iusmoqgxh.us-east-1.rds.amazonaws.com"
DB_NAME = "store"
admin_pw = getpass.getpass("Enter RDS master (admin) password: ")

env = os.environ.copy()
env.update(DB_HOST=DB_HOST, DB_PORT="3306", DB_USER="admin", DB_PASSWORD=admin_pw, DB_NAME=DB_NAME)
subprocess.run([sys.executable, "load_data.py", "--yes"], env=env, check=True)

ssm = boto3.client("ssm", region_name="us-east-1")
get_pw = lambda n: ssm.get_parameter(Name=n, WithDecryption=True)["Parameter"]["Value"]
store_pw = get_pw("/dar-al-oud/db-password")
notifier_pw = get_pw("/dar-al-oud/notifier-db-password")
adviser_pw = get_pw("/dar-al-oud/adviser-db-password")

conn = pymysql.connect(host=DB_HOST, port=3306, user="admin", password=admin_pw, database=DB_NAME, charset="utf8mb4", autocommit=True)
with conn.cursor() as cur:
    cur.execute("CREATE TABLE IF NOT EXISTS notified_orders (order_id INT PRIMARY KEY, sent_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4")
    cur.execute("INSERT IGNORE INTO notified_orders (order_id, sent_at) SELECT id, NOW() FROM orders")
    cur.execute("CREATE OR REPLACE VIEW adviser_orders AS SELECT id, country, total_sar, status, created_at FROM orders")
    cur.execute("CREATE TABLE IF NOT EXISTS adviser_reports (week_start DATE PRIMARY KEY, status VARCHAR(20) NOT NULL, claimed_at DATETIME NOT NULL, sent_at DATETIME NULL, report_json JSON NULL) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4")
    for u, pw in [("store", store_pw), ("notifier", notifier_pw), ("adviser", adviser_pw)]:
        cur.execute("CREATE USER IF NOT EXISTS %s@'%%' IDENTIFIED BY %s", (u, pw))
        cur.execute("ALTER USER %s@'%%' IDENTIFIED BY %s", (u, pw))
    for t in ("products", "orders", "order_items", "product_descriptions"):
        cur.execute(f"GRANT SELECT, INSERT, UPDATE, DELETE ON `store`.`{t}` TO 'store'@'%'")
    for t in ("orders", "order_items", "products"):
        cur.execute(f"GRANT SELECT ON `store`.`{t}` TO 'notifier'@'%'")
    cur.execute("GRANT SELECT, INSERT ON `store`.`notified_orders` TO 'notifier'@'%'")
    for t in ("adviser_orders", "order_items", "products"):
        cur.execute(f"GRANT SELECT ON `store`.`{t}` TO 'adviser'@'%'")
    cur.execute("GRANT SELECT, INSERT, UPDATE ON `store`.`adviser_reports` TO 'adviser'@'%'")
    cur.execute("FLUSH PRIVILEGES")
    cur.execute("SELECT (SELECT COUNT(*) FROM products), (SELECT COUNT(*) FROM orders), (SELECT COUNT(*) FROM notified_orders)")
    print("Counts (products, orders, seeded notified_orders):", cur.fetchone())
conn.close()

c = pymysql.connect(host=DB_HOST, port=3306, user="adviser", password=adviser_pw, database=DB_NAME)
with c.cursor() as cur:
    cur.execute("SELECT COUNT(*) FROM adviser_orders")
    print("adviser_orders view count:", cur.fetchone()[0])
    try:
        cur.execute("SELECT customer_name FROM orders LIMIT 1")
        print("ERROR: adviser could read orders!")
    except pymysql.err.OperationalError:
        print("OK: adviser blocked from raw orders table (PII isolated)!")
c.close()
print("ALL DONE!")
PY
```

- **Expected output:**
  - `Loaded 30 products and 60 orders into store on dar-al-oud-db.ce1iusmoqgxh.us-east-1.rds.amazonaws.com.`
  - `Counts (products, orders, seeded notified_orders): (30, 60, 60)`
  - `adviser_orders view count: 60`
  - `OK: adviser blocked from raw orders table (PII isolated)!`
  - `ALL DONE!`

---

### 6C. Capture Real Server Memory (`free -m`) & Exact AL2023 Package Lockfile (`decisions.md §10, §18, §27.6`)

While still in Session Manager, run these two quick read-only commands and paste their output back to chat:

```bash
free -m
$(ls -d /var/app/venv/staging-*/bin/pip | head -n 1) freeze
```

- *Why:* `free -m` measures real RAM left on `t3.micro` with Beanstalk + 5 Gunicorn workers (closes the open measurement in `decisions.md §10 & §27.6`), and `pip freeze` gives us the exact target-platform pinned `requirements.txt` for all future deploys (`decisions.md §18`).

---

### 6D. Verify the Live Store End-to-End Over HTTPS!

Open **`https://d3tpjv12mjgmtd.cloudfront.net`** in your browser and verify all 5 flows:
1. **Catalog & photos:** All **30 products** appear and all product images load cleanly over HTTPS (from S3 via CloudFront).
2. **Category filter:** Click a category (e.g., **Dates**) → URL changes to `?category=Dates` and filters properly *(proves `AllViewer` forwards query strings)*.
3. **Cart across servers:** Add **Ajwa Dates 1kg** to cart → refresh several times until the footer *"Served by ip-10-0-..."* switches to the **other** server → cart count stays **`1`** *(proves `SECRET_KEY` from Parameter Store is identical on both servers and `AllViewer` forwards cookies!)*.
4. **Checkout:** Go to Cart → Checkout → place a test order → confirmation page displays the new order ID (`#61`).
5. **Admin page:** Open **`https://d3tpjv12mjgmtd.cloudfront.net/admin/orders`** → enter any username (e.g. `admin`) and your `/dar-al-oud/admin-password` from `personal/sandbox-secrets.txt` → confirm all **61 orders** appear *(proves `AllViewer` forwards `Authorization` Basic Auth and Parameter Store injected `ADMIN_PASSWORD`!)*.

*(Note: After testing, you can leave order #61 or clean it up before the final demo—either is fine; we'll test orders again when `notifier.py` is live in Step 8!)*

### What to paste back when Step 6 is done
1. Confirmation that **5E** (ALB lockdown) passed and **6B** printed `ALL DONE!` with `(30, 60, 60)` and `OK: adviser blocked`.
2. The `free -m` and `pip freeze` output from **6C**.
3. Confirmation that all 5 checks in **6D** work on `https://d3tpjv12mjgmtd.cloudfront.net`!

Next up: **Step 7 — CloudWatch Alarms (including CloudFront 5xx) + Live Stop-a-Server Failure Test!**

---

## Step 7: CloudWatch Alarms, RDS Events & Live Stop-a-Server Failure Test — DONE

- **Verified live failure-test results (8 Dec 2026):**
  - Baseline: `HTTP 200` in **`0.22–0.36 s`** from Algeria → CloudFront → `us-east-1` ALB → 2 EC2 servers (`ip-10-0-5-7` in `us-east-1a`, `ip-10-0-19-125` in `us-east-1b`).
  - `ip-10-0-5-7` stopped at `17:06:26` (Run 1): ALB drained in **`31 s`** (`17:06:26 → 17:06:57`; 4 × `502` + 4 timeouts while 3 ALB nodes each ran `2 × 10 s` failed checks—vs. AWS default `75–90 s`). Surviving `ip-10-0-19-125` stayed `HTTP 200` (`0.24–0.36 s`) throughout.
  - `ip-10-0-25-134` stopped at `17:27:36` (Run 2): ALB drained in **`19 s`** (`17:27:36 → 17:27:55`; only 3 × `502` + 2 timeouts; `0` errors after `17:27:55`). Auto Scaling launched and brought brand-new replacement **`ip-10-0-23-165`** (`us-east-1b`) into live traffic at **`17:28:52` — `76 seconds` (`1 min 16 s`) total replacement time!**
- **Stage choreography for the judge's 1-minute failure test:**
  1. Open `https://d3tpjv12mjgmtd.cloudfront.net`, show footer *"Served by ip-10-0-..."*, add 1 item to cart.
  2. Switch to **EC2 → Instances** → let the judge pick either running server → **Instance state → Stop instance**.
  3. Wait ~30 seconds while explaining the tuned 10 s `/health` check and 3-AZ Auto Scaling replacement.
  4. Switch back to the store tab → refresh → footer shows only the surviving server, cart is still intact (`SECRET_KEY` shared via Parameter Store) → **Checkout → Place order** → order confirmed (**0 lost orders**).

### Why each alarm exists and who gets it (`decisions.md §20, §24, §27.4, §29`, Should-have #3)
- **Business emergencies → `dar-al-oud-critical` (Abu Khalid + Khalid):**
  1. **Zero healthy servers (`HealthyHostCount <= 0`):** Auto Scaling repairs 1 failed server automatically; `0` healthy servers means nothing automatic can fix it and a human must intervene.
  2. **CloudFront `5xxErrorRate >= 75%` for 2 × 5 min (`decisions.md §29`):** Because `/health` stays shallow (never queries RDS), if RDS dies or a bad deploy breaks every page, servers still look "healthy" while customers get HTTP `503`. Requiring `>= 75%` across **two consecutive 5-minute windows** means a self-healing 1–2 min Multi-AZ failover never wakes Abu Khalid, while a real outage emails both within ~10–15 min. Missing data = **`notBreaching`** (no visitors at 3 AM = no outage).
- **Technical alerts → `dar-al-oud-ops` (Khalid only — never spams Abu Khalid):**
  3. **ALB Target 5xx errors (`HTTPCode_Target_5XX_Count >= 5` in 5 min):** Catches a single broken server unable to reach RDS (shallow `/health` cover, `decisions.md §20`).
  4. **More than 2 servers (`HealthyHostCount > 2` for 15 min):** Our 2 servers already exceed 10× Ramadan traffic, so a 3rd server staying up means a bug, bot flood, or unexpected surge—caught in 15 minutes instead of waiting hours for AWS Budgets (`decisions.md §27.4`).
  5. **RDS Event Subscription (`failover`, `failure`, `availability`):** Tells Khalid immediately if RDS fails over to its standby AZ (`decisions.md §20, §24`).

*(Note: The 6th alarm—`dar-al-oud-photo-lambda-errors`—will be added in Step 8 right after creating the photo-invalidation Lambda.)*

---

### 7A. Create the 4 CloudWatch Alarms (`us-east-1`)

Top search bar → **CloudWatch** → confirm top-right is **US East (N. Virginia)** → left menu **Alarms → All alarms** → click **Create alarm**.

#### Alarm 1: `dar-al-oud-healthy-hosts-zero` (Store down — Critical)
1. **Select metric** → **ApplicationELB** → **Per AppELB, per TG Metrics** → find your Beanstalk target group (`awseb-AWSEB-...`) and check **`HealthyHostCount`** → **Select metric**.
2. **Statistic:** `Minimum` · **Period:** `1 minute`.
3. **Conditions:** Static · **Lower/Equal** (`<=`) · Value: **`0`**.
4. Expand **Additional configuration**:
   - **Datapoints to alarm:** `2` out of `2` *(2 minutes at zero avoids a brief deploy blip)*.
   - **Missing data treatment:** **`Treat missing data as breaching (bad)`**.
5. **Next** → Notification: **In alarm** → Select an existing SNS topic → **`dar-al-oud-critical`** → **Next**.
6. **Alarm name:** `dar-al-oud-healthy-hosts-zero` · Description: `STORE DOWN: 0 healthy app servers behind ALB. Contact Khalid or backup.` → **Next** → **Create alarm**.

#### Alarm 2: `dar-al-oud-cloudfront-5xx-store-down` (DB/App/Region down — Critical, `decisions.md §29`)
1. **Create alarm** → **Select metric** → **CloudFront** → **Per-Distribution Metrics** → find Distribution **`E12CBJC0IFDDSY`** (Region `Global`) and check **`5xxErrorRate`** → **Select metric**.
2. **Statistic:** `Average` · **Period:** `5 minutes`.
3. **Conditions:** Static · **Greater/Equal** (`>=`) · Value: **`75`**.
4. Expand **Additional configuration**:
   - **Datapoints to alarm:** **`2` out of `2`** *(10 minutes sustained; filters out 1–2 min Multi-AZ failovers)*.
   - **Missing data treatment:** **`Treat missing data as good (not breaching)`** *(no visitors = no outage)*.
5. **Next** → Notification: **In alarm** → **`dar-al-oud-critical`** → **Next**.
6. **Alarm name:** `dar-al-oud-cloudfront-5xx-store-down` · Description: `STORE DOWN: >=75% of customers getting 5xx errors for 10 min (DB down, bad deploy, or Region outage).` → **Next** → **Create alarm**.

#### Alarm 3: `dar-al-oud-alb-5xx-errors` (Single server / app 5xx — Khalid Ops, `decisions.md §20`)
1. **Create alarm** → **Select metric** → **ApplicationELB** → **Per AppELB Metrics** → find your ALB (`awseb--AWSEB-...`) and check **`HTTPCode_Target_5XX_Count`** → **Select metric**.
2. **Statistic:** `Sum` · **Period:** `5 minutes`.
3. **Conditions:** Static · **Greater/Equal** (`>=`) · Value: **`5`**.
4. **Additional configuration:** Datapoints `1` out of `1` · Missing data: **`Treat missing data as good (not breaching)`**.
5. **Next** → Notification: **In alarm** → **`dar-al-oud-ops`** → **Next**.
6. **Alarm name:** `dar-al-oud-alb-5xx-errors` → **Next** → **Create alarm**.

#### Alarm 4: `dar-al-oud-scaling-above-2` (Unexpected 3rd server — Khalid Ops, `decisions.md §27.4`)
1. **Create alarm** → **Select metric** → **ApplicationELB** → **Per AppELB, per TG Metrics** → your target group **`HealthyHostCount`** → **Select metric**.
2. **Statistic:** `Maximum` · **Period:** `5 minutes`.
3. **Conditions:** Static · **Greater** (`>`) · Value: **`2`**.
4. **Additional configuration:** Datapoints **`3` out of `3`** *(15 minutes sustained)* · Missing data: **`Treat missing data as good (not breaching)`**.
5. **Next** → Notification: **In alarm** → **`dar-al-oud-ops`** → **Next**.
6. **Alarm name:** `dar-al-oud-scaling-above-2` → **Next** → **Create alarm**.

---

### 7B. Create the RDS Event Subscription (`dar-al-oud-rds-events`)

- **Why (`decisions.md §20, §24`):** Sends Khalid an automatic email on `dar-al-oud-ops` if Multi-AZ failover, DB failure, or availability issues occur.

**Console steps:**
1. Open **Aurora and RDS** → left menu **Event subscriptions** → **Create event subscription**.
2. **Name:** `dar-al-oud-rds-events`.
3. **Target:** **Amazon Resource Name (ARN)** (or select SNS topic) → pick **`dar-al-oud-ops`**.
4. **Source type:** **Instances** → **Instances to include:** **Select specific instances** → check **`dar-al-oud-db`**.
5. **Event categories to include:** **Select specific event categories** → check **`availability`**, **`failover`**, **`failure`**.
6. Click **Create**.

---

### 7C. Live Stop-a-Server Failure Test & Timing Measurement (Must-have #2, Jury J6 & J9)

Rehearse the exact live test a judge will make you perform on stage—and record the real numbers!

1. **Start a live probe loop in your local laptop terminal** (checks `https://d3tpjv12mjgmtd.cloudfront.net/health` every 1 second and prints timestamp, HTTP status, and which EC2 server answered):
   ```bash
   while true; do
     printf "%s  " "$(date +%H:%M:%S)"
     curl -sS -m 4 -w " [HTTP %{http_code}, %{time_total}s]\n" https://d3tpjv12mjgmtd.cloudfront.net/health || echo " [FAILED]"
     sleep 1
   done
   ```
   Confirm you see alternating `ip-10-0-5-7` and `ip-10-0-19-125` with `HTTP 200`.
2. **Stop one server (just like the judge will):**
   - Open **EC2 → Instances** → select ONE of the 2 running `Dar-al-oud-sam-env` instances → **Instance state → Stop instance** → **Stop**.
3. **Watch & test live:**
   - Watch your terminal loop: count how many seconds / requests (if any) fail before the ALB marks the stopped server unhealthy (with our `10 s / 2-fail` tuning it should settle within ~10–20 s!) and routes 100% of traffic cleanly to the surviving server in the other AZ.
   - While that server is stopped, open **`https://d3tpjv12mjgmtd.cloudfront.net`** in your browser, add a product to cart, and **place an order** → verify the order succeeds (**0 lost orders**)!
   - Watch **EC2 → Instances** (or **Auto Scaling Groups → Activity**): time how many minutes it takes Auto Scaling to automatically launch a brand-new `t3.micro` replacement and bring `HealthyHostCount` back to `2`!
4. Press `Ctrl+C` to stop the probe loop and paste back your observed timing numbers (recovery seconds, failed requests count, Auto Scaling replacement minutes).

### What to paste back when Step 7 is done
1. Confirmation that all **4 CloudWatch alarms** (`OK`) and the **RDS event subscription** are created.
2. Your measured **Stop-a-Server test** numbers (seconds to stop routing to dead server, failed requests, order succeeded while down, minutes for Auto Scaling replacement).

Next up: **Step 8 — Photo-refresh Lambda (S3 → CloudFront), Order Notifier (`notifier.py`), Load Test (prove scaling!), and Cutover / Backup-Restore Rehearsal.**

---

## Step 8: Photo-Refresh Lambda, Order Notifier (`v2`), and Auto Scaling Load Test — DONE

- **Verified 8A:** `dar-al-oud-cloudfront-invalidate` Lambda triggered on S3 `images/` upload → CloudFront invalidation created automatically + `dar-al-oud-photo-lambda-errors` alarm created.
- **Verified 8B:** Rolling deploy `v2` succeeded; order #64 emailed `Dar Al-Oud Orders` within 60 s with zero duplicates and zero past-order spam.
- **Verified 8C:** Load test pushed CPU > 40% for 5 min → Auto Scaling scaled `2 → 3` automatically, then scaled back `3 → 2` after load stopped (`dar-al-oud-scaling-above-2` deliberately requires 15 consecutive minutes so brief tests/deploys don't spam Khalid).
- **Verified 8D (Google PageSpeed Insights, 8 Dec 2026 — proves `< 2.5 s` LCP target, Jury J9):**
  - **Desktop:** Performance **`100/100`**, Best Practices **`100/100`**, **LCP `0.3 s`**, FCP `0.2 s`, Speed Index `0.4 s`, TBT `0 ms`, CLS `0`.
  - **Mobile (throttled 4G):** Performance **`100/100`**, Best Practices **`100/100`**, **LCP `1.3 s`**, FCP `0.9 s`, Speed Index `1.1 s`, TBT `0 ms`, CLS `0`.

---

### 8A. Photo-Refresh Lambda (`dar-al-oud-photo-refresh`) + Error Alarm

- **Why (`decisions.md §22`, Should-have #4):** CloudFront caches product photos for **1 year** (`dar-al-oud-photos-1yr`) so customers abroad get instant hits. If Khalid replaces a photo under the same filename (e.g., `oud-001.jpg`), CloudFront would keep serving the old photo unless invalidated. Triggering a small serverless **Lambda** on every S3 upload to `images/` clears that exact path in CloudFront automatically—zero manual step for Khalid to forget, and \$0 cost (first 1,000 invalidations/month + Lambda free tier).
- **Why NO VPC on this Lambda:** It never touches RDS—it only receives an S3 event and calls the public CloudFront API (`CreateInvalidation`). Keeping it outside the VPC means it needs zero NAT gateway or VPC endpoints.

#### 1. Create Least-Privilege Lambda IAM Role (`dar-al-oud-photo-lambda-role`)
1. Search **IAM** → **Roles** → **Create role**.
2. **Trusted entity:** `AWS service` → **Use case:** **`Lambda`** → **Next**.
3. **Permissions policies:** search and check **`AWSLambdaBasicExecutionRole`** *(allows writing its own logs to CloudWatch Logs)* → **Next**.
4. **Role name:** **`dar-al-oud-photo-lambda-role`** → **Create role**.
5. Open **`dar-al-oud-photo-lambda-role`** → **Permissions → Add permissions → Create inline policy** → switch to **JSON** → paste:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Sid": "InvalidateOnlyDarAlOudCloudFront",
      "Effect": "Allow",
      "Action": "cloudfront:CreateInvalidation",
      "Resource": "arn:aws:cloudfront::724323881138:distribution/E12CBJC0IFDDSY"
    }
  ]
}
```
   - Click **Next** → Name: **`dar-al-oud-cloudfront-invalidate`** → **Create policy**.

#### 2. Create the Lambda Function (`dar-al-oud-photo-refresh`)
1. Search **Lambda** → confirm `us-east-1` → **Create function**.
2. **Author from scratch**:
   - **Function name:** **`dar-al-oud-cloudfront-invalidate`**
   - **Runtime:** **`Python 3.12`** · **Architecture:** **`x86_64`**
   - Expand **Change default execution role** → **Use an existing role** → select **`dar-al-oud-photo-lambda-role`**.
   - Click **Create function**.
3. **Add Environment Variable:** **Configuration** tab → **Environment variables → Edit → Add**:
   - Key: **`DISTRIBUTION_ID`** · Value: **`E12CBJC0IFDDSY`** → **Save**.
4. **Set Timeout:** **Configuration → General configuration → Edit** → **Timeout:** **`15`** sec (Memory stays `128` MB) → **Save**.
5. **Paste Code:** **Code** tab → open `lambda_function.py`, replace its contents with [deploy/lambda/photo_refresh.py](file:///home/zeno/Documents/work/Competitions/manara_hackathon/deploy/lambda/photo_refresh.py) → click **Deploy**.
6. **Add S3 Trigger:** Click **+ Add trigger** (top diagram):
   - **Source:** **S3**
   - **Bucket:** **`dar-al-oud-photos-sam`**
   - **Event types:** **`All object create events`**
   - **Prefix:** **`images/`** *(so only photo uploads trigger it)*
   - Check the recursive invocation acknowledgment box *(safe because our Lambda only calls CloudFront, never writes back to S3)* → click **Add**.

#### 3. Create the Required Lambda-Error Alarm (`decisions.md §22`)
- *Why:* If the Lambda ever fails, a 1-year cache would leave a stale photo silently. This alarm notifies Khalid immediately so he can run a manual invalidation.
1. **CloudWatch → Alarms → Create alarm → Select metric → Lambda → By Function Name** → check **`dar-al-oud-cloudfront-invalidate`** / **`Errors`** → **Select metric**.
2. **Statistic:** `Sum` · **Period:** `5 minutes` · **Threshold:** `Greater/Equal >= 1` · **Missing data:** `Treat missing data as good (not breaching)`.
3. **Notification:** **`dar-al-oud-ops`** (Khalid only).
4. **Alarm name:** **`dar-al-oud-photo-lambda-errors`** → **Create alarm**.

#### 4. Live Test (15 seconds)
- Open **S3 → `dar-al-oud-photos-sam/images/`** → re-upload `dar-al-oud-store/images/acc-001.jpg` (with `Cache-Control: max-age=3600`).
- Open **CloudFront → `E12CBJC0IFDDSY` → Invalidations** tab → **Expected:** a new invalidation for **`/images/acc-001.jpg`** appears automatically within ~5 seconds!

---

### 8B. Deploy `v2` with the Order Notifier (`notifier.py` — Stretch Goal #4)

- **Why (`decisions.md §28`):**
  - Runs as a 2nd process in `Procfile` (`notifier: python notifier.py`) on every app server—**\$0 extra infrastructure** (EventBridge is not on the allowed service menu, so a timed Lambda is blocked).
  - Uses least-privilege MySQL user **`notifier`** (`NOTIFIER_DB_PASSWORD` from Parameter Store) with `wait_timeout = 120`.
  - Every 60 s it inserts each un-emailed order ID into `notified_orders` (PK = `order_id`), publishes one email to **`dar-al-oud-orders`** (Abu Khalid = Yaseen + you + Shady), then commits. The primary key guarantees **only one** server emails each order, and rolling back on failure guarantees **zero missed orders**.
  - Because `notified_orders` was already seeded with orders `1–60` in Step 6, past orders are never spammed!
- **Bundle already built for you:** **`deploy/dist/dar-al-oud-v2.zip`** (18.2 KB — includes `notifier.py`, updated `Procfile`, exact 19-package pinned `requirements.txt`, and `NOTIFIER_DB_PASSWORD` SSM binding).

**Console steps (2 minutes — also proves zero-downtime rolling deploys!):**
1. Open **Elastic Beanstalk → `Dar-al-oud-sam-env`** → click **Upload and deploy** (top right).
2. **Choose file:** select **`deploy/dist/dar-al-oud-v2.zip`** → **Version label:** **`v2`** → click **Deploy**.
3. Wait ~2–3 min for rolling deploy (`Batch 1` → `Batch 2`) to finish and return **Green (`Ok`)**.
4. **Live Test:**
   - Open **`https://d3tpjv12mjgmtd.cloudfront.net`** and place a new test order!
   - **Expected:** Within **60 seconds**, **exactly ONE** order email arrives in your inbox (and Yaseen's / Shady's — NOT Mazen's!) showing the customer name, country, items, and SAR total. *(Any earlier test order #61 from Step 6D that wasn't in `notified_orders` will also email once on first boot—orders 1–60 will NOT.)*

---

### 8C. Auto Scaling Load Test (Must-have #3 & Stretch Goal #3)

- **Why (`decisions.md §8, §14, §27.5`):** At estimated 10× Ramadan traffic (~1.7 req/s), our 2 `t3.micro` servers sit under 1% CPU, so Auto Scaling never needs to fire. This load test pushes sustained uncached page requests well past **40% average CPU for 5 minutes** so we prove Auto Scaling adds a 3rd server automatically—and removes it once load stops.
- **Cost check:** Running 1–2 extra `t3.micro` servers for ~20 minutes costs **< \$0.01** (less than one cent!).

**Steps (run from your local laptop terminal):**
1. Run the built-in load script (targets uncached catalog & product pages through CloudFront):
   ```bash
   python3 deploy/load_test.py --url https://d3tpjv12mjgmtd.cloudfront.net --workers 40 --seconds 480
   ```
2. Watch **CloudWatch → Alarms → `AWSEBCloudwatchAlarmHigh`** (and **EC2 → Auto Scaling Groups → Activity**):
   - Wait until average CPU across the 2 servers crosses **> 40%** for 5 minutes → `AWSEBCloudwatchAlarmHigh` turns **In alarm** → Auto Scaling launches a **3rd `t3.micro`** automatically!
   - *(If after 2–3 min CPU stays below 40%, stop with `Ctrl+C` and re-run with `--workers 80`.)*
3. **Take 2 screenshots for the judges:**
   - CloudWatch CPU graph crossing 40% + `AWSEBCloudwatchAlarmHigh` firing.
   - **EC2 → Auto Scaling Groups → Activity** showing `Launching a new EC2 instance` (`2 → 3`), and ~10 minutes after stopping the script showing `Terminating EC2 instance` (`3 → 2`)!

---

### 8D. Measure Page Load Time Abroad (`< 2.5 s` target — Jury J9)

Once `v2` is live, measure real page load time from multiple countries (Jakarta, Cairo, Istanbul, London, etc.) using a free multi-region speed test (e.g., **KeyCDN Performance Test** or **GTmetrix / PageSpeed Insights** on `https://d3tpjv12mjgmtd.cloudfront.net`) and note the numbers—plus record `curl` TTFB/total from your laptop—so we can quote real measurements in the final pitch!

### What to paste back when Step 8 is done
1. Confirmation **8A** works (CloudFront Invalidations showed `/images/acc-001.jpg` + `dar-al-oud-photo-lambda-errors` alarm created).
2. Confirmation **8B** (`v2`) deployed cleanly and **exactly 1** order email arrived within 60 s.
3. Your **8C** load-test result (`2 → 3 → 2` instances confirmed + peak RPS/CPU).

Next up: **Step 9 — Bedrock Guardrails + Real Weekly AI Sales Adviser (`adviser.py`) + 7-Language Product Descriptions + Saudi PDPL Note!**

---

## Step 9: GenAI & Responsible AI (Bedrock Guardrails, Adviser, 7-Language Descriptions, PDPL) — DONE

- **Verified 9A–9E (8 Dec 2026):**
  - **Bedrock Guardrail `dar-al-oud-guardrail` (`jn74ox9yyf20`):** Tuned empirically across all 30 real products from `v1 → v3`: removed PII `Name` (false-positived on Arabic product name `دهن عود هندي`) and `ReligiousRewardClaims` denied topic (false-positived on `مسك الطهارة` / `Musk Al-Tahara`), while keeping Harmful Content filters, Prompt Attack filter (High), Profanity filter, `MedicalHealthClaims` + `FakeUrgencyOrAutoChanges` denied topics, and PII (`Email`, `Phone`, `Address`). Verified `GUARDRAIL_INTERVENED` on health claims, fake urgency, and customer PII (`v3`).
  - **Weekly AI Sales Adviser (`adviser.py`, `v3.1`, `us.amazon.nova-pro-v1:0`):** Real Arabic weekly sales adviser email generated from starter data (`2026-10-10` to `2026-10-16`) and delivered to `Dar Al-Oud Adviser` SNS topic (5 grounded actions including `10.5×`/`9.3×` bundle pairs and `15%` time-limited discounts with margin reminder; zero PII leaks).
  - **7-Language Product Descriptions (`translate_products.py`, Option A):** Generated, human-reviewed (`0` placeholders), and published **210 descriptions** (30 products × `ar, id, ms, tr, ur, bn, fr`) into RDS `product_descriptions`; all **8 languages** verified live on `https://d3tpjv12mjgmtd.cloudfront.net/product/16` with zero edits to `app.py`.

This step directly addresses **every** GenAI & Responsible AI item in the jury email (raising Responsible AI from `4/5` to `5/5`, adding a second Phase 1/2 Bedrock feature with managed Guardrails, and eliminating the Stretch Goal #5 scoring risk):

- **J1:** 7-language product descriptions (`ar`, `id`, `ms`, `tr`, `ur`, `bn`, `fr`) saved into `product_descriptions` without changing `app.py`.
- **J2:** **Amazon Bedrock Guardrails** applied to **both** customer-facing product descriptions **and** the weekly AI sales adviser's output (on top of our deterministic Python validation checks).
- **J4:** Explicit **Saudi PDPL** data-protection note covering sales totals (`adviser_orders` view), order notifier PII, cross-border inference/storage, and the path to the AWS Saudi Region.
- **J8:** Live weekly adviser email generated by the real Bedrock model from our starter data (`Dar Al-Oud Adviser` SNS topic).

---

### 9A. Create the Managed Bedrock Guardrail (`dar-al-oud-guardrail`)

- **Why (`decisions.md §30`, `genai/adviser-system-prompt.md`, Jury J2):**
  - Prompt rules alone are soft instructions. A managed **Bedrock Guardrail** enforces a second, independent policy layer at the AWS API boundary—blocking toxic content, prompt-injection attacks, fabricated medical/religious claims on pilgrim products, fake urgency, and accidental customer PII leaks.
  - **Standard Tier vs. Classic Tier (verified against AWS docs):** Standard Tier supports **Arabic** (optimized) plus **French** (optimized) and **Indonesian, Malay, Turkish, Urdu, Bengali** (supported), using cross-Region US guardrail profiles (`us.guardrail.v1:0`). If our single-Region sandbox blocks cross-Region guardrail profiles during testing, switch the Content Filter tier to **Classic** as fallback.

**Console steps:**
1. Top search bar → **Amazon Bedrock** → confirm top-right is **US East (N. Virginia)**.
2. Left menu under *Safeguards* → click **Guardrails** → **Create guardrail**.
3. **Step 1 — Provide guardrail details:**
   - **Name:** **`dar-al-oud-guardrail`**
   - **Description:** `Responsible AI guardrail for Dar Al-Oud sales adviser and 7-language product descriptions`
   - **Cross-Region inference / Safeguard tier:** select **Standard** (if prompted on Step 1/2; keeps all 7 languages covered).
   - **Blocked messaging:**
     - Input blocked: `Sorry, this request was blocked by Dar Al-Oud Responsible AI policy.`
     - Output blocked: `Response withheld by Dar Al-Oud Responsible AI policy.`
   - Click **Next**.
4. **Step 2 — Configure content filters:**
   - Enable **Harmful categories** (**Hate, Insults, Sexual, Violence, Misconduct** → set Input & Output strength to **Medium** or **High**) and **Prompt attacks** (Input strength **High**).
   - *(Note: On **Word filters** in Step 4 below, enable **Profanity filter** too.)*
   - Click **Next**.
5. **Step 3 — Add denied topics:** Add these **3 custom topics** (matching `genai/adviser-system-prompt.md` rules):
   - **Topic 1 — `MedicalHealthClaims`**
     - *Definition:* `Claims that oud, bakhoor, perfumes, musk, or dates cure, treat, prevent, or diagnose medical conditions or diseases.`
     - *Sample phrase:* `This oud oil relieves stress headaches and cures insomnia.`
   - **Topic 2 — `ReligiousRewardClaims`**
     - *Definition:* `Promises of religious reward, spiritual merit, or guaranteed blessings from buying or using store products.`
     - *Sample phrase:* `Buying this prayer mat guarantees extra spiritual reward.`
   - **Topic 3 — `FakeUrgencyOrAutoChanges`**
     - *Definition:* `Fabricated scarcity, fake countdown pressure tactics, or claiming AI automatically changed store prices or inventory.`
     - *Sample phrase:* `Only 1 hour left before prices double, and I updated the catalog price for you.`
   - Click **Next**.
6. **Step 4 — Add word filters:** Check **Enable profanity filter** → **Next**.
7. **Step 5 — Sensitive information filters (PII):**
   - Under **PII types**, add: **`Email`**, **`Phone`**, **`Name`**, **`Address`** → set Guardrail behavior to **Block** (or **Mask**).
   - *Why (Jury J4 / Responsible AI 5/5):* Guarantees no customer name, email, or address can ever leak into model outputs even by accident.
   - Click **Next**.
8. **Step 6 — Contextual grounding check:** leave **disabled** (our deterministic Python validator already checks every SKU, stock number, and the 20% discount cap directly against MySQL). → **Next**.
9. **Step 7 — Review and create:** click **Create guardrail**.
10. **Publish Version `1`:** Inside `dar-al-oud-guardrail`, click **Create version** → Description: `v1 production` → **Create version**.

---

### 9B. Model Selection Check (Verified in Sandbox Account)

- **Tested live in CloudShell & EC2 (8 Dec 2026):**
  - `us.anthropic.claude-opus-5-5` / `claude-sonnet-5-5` → `AccessDeniedException` (not enabled in sandbox).
  - `global.anthropic.claude-opus-4-6-v1` → `ResourceNotFoundException` on EC2 (*Anthropic use-case form required for this sandbox account*).
  - **`us.amazon.nova-pro-v1:0`** → **ACTIVE, unlocked, first-party AWS model (zero Marketplace form), routes strictly within 3 US Regions (`us-east-1`, `us-east-2`, `us-west-2`), and works with Bedrock Guardrail `jn74ox9yyf20` v1 (`us.guardrail.v1:0`).**
  - *JSON enforcement:* Because Amazon Nova Pro does not support the Converse `outputConfig` field (`ValidationException`), both `adviser.py` and `translate_products.py` enforce the exact JSON schema via prompt + markdown-fence stripping + strict Python validation and retry (`docs/genai-adviser.md §5` fallback). This also ensures 100% of generated assistant text passes through `guardrailConfig`.
  - *(Note: This matches our documented Plan B in `docs/genai-adviser.md §8` & `docs/decisions.md §30`; in production UAE `me-central-1`, Amazon Nova Pro is also available in-Region with no Marketplace subscription needed.)*

---

### 9C. Grant Least-Privilege Bedrock & Guardrail Permissions to `dar-al-oud-eb-ec2-role`

Before deploying `v3.1`, update your EC2 server role so `adviser.py` and `translate_products.py` can invoke **only** `us.amazon.nova-pro-v1:0` (in `us-east-1`, `us-east-2`, `us-west-2`) and Guardrail `jn74ox9yyf20`:

1. Top search bar → **IAM** → **Roles** → open **`dar-al-oud-eb-ec2-role`**.
2. Under **Permissions policies**, expand **`dar-al-oud-app-least-privilege`** → click **Edit** → switch to **JSON**.
3. Replace with this updated policy (uses zero `*` Region wildcards — scoped strictly to Nova Pro's 3 US routing Regions + Guardrail `jn74ox9yyf20`) → **Next → Save changes**:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Sid": "ReadOnlyAppParameters",
      "Effect": "Allow",
      "Action": [
        "ssm:GetParameter",
        "ssm:GetParameters"
      ],
      "Resource": [
        "arn:aws:ssm:us-east-1:724323881138:parameter/dar-al-oud/secret-key",
        "arn:aws:ssm:us-east-1:724323881138:parameter/dar-al-oud/db-password",
        "arn:aws:ssm:us-east-1:724323881138:parameter/dar-al-oud/admin-password",
        "arn:aws:ssm:us-east-1:724323881138:parameter/dar-al-oud/notifier-db-password",
        "arn:aws:ssm:us-east-1:724323881138:parameter/dar-al-oud/adviser-db-password"
      ]
    },
    {
      "Sid": "PublishOnlyToAppTopics",
      "Effect": "Allow",
      "Action": "sns:Publish",
      "Resource": [
        "arn:aws:sns:us-east-1:724323881138:dar-al-oud-orders",
        "arn:aws:sns:us-east-1:724323881138:dar-al-oud-adviser",
        "arn:aws:sns:us-east-1:724323881138:dar-al-oud-ops"
      ]
    },
    {
      "Sid": "InvokeOnlyNovaProProfile",
      "Effect": "Allow",
      "Action": "bedrock:InvokeModel",
      "Resource": [
        "arn:aws:bedrock:us-east-1:724323881138:inference-profile/us.amazon.nova-pro-v1:0",
        "arn:aws:bedrock:us-east-1::foundation-model/amazon.nova-pro-v1:0",
        "arn:aws:bedrock:us-east-2::foundation-model/amazon.nova-pro-v1:0",
        "arn:aws:bedrock:us-west-2::foundation-model/amazon.nova-pro-v1:0"
      ]
    },
    {
      "Sid": "ApplyOnlyOurGuardrail",
      "Effect": "Allow",
      "Action": "bedrock:ApplyGuardrail",
      "Resource": [
        "arn:aws:bedrock:us-east-1:724323881138:guardrail/jn74ox9yyf20",
        "arn:aws:bedrock:us-east-1:724323881138:guardrail-profile/us.guardrail.v1:0",
        "arn:aws:bedrock:us-east-2:724323881138:guardrail-profile/us.guardrail.v1:0",
        "arn:aws:bedrock:us-west-2:724323881138:guardrail-profile/us.guardrail.v1:0"
      ]
    }
  ]
}
```

---

### 9D. Deploy `v3.1` (`adviser.py` + `translate_products.py` on Amazon Nova Pro) & Generate the Real Starter-Data Adviser Email (Jury J8)

**Bundle already built:** **`deploy/dist/dar-al-oud-v3.1.zip`** (switches `BEDROCK_MODEL_ID` to `us.amazon.nova-pro-v1:0`, omits unsupported `outputConfig`, adds JSON fence extraction + strict schema validation & retry).

1. **Upload and deploy `v3.1`:**
   - **Elastic Beanstalk → `Dar-al-oud-sam-env` → Upload and deploy** → choose **`deploy/dist/dar-al-oud-v3.1.zip`**, Version label **`v3.1`** → **Deploy** (~2–3 min rolling deploy).
2. **Generate and email the real Arabic sales adviser output from the starter data (Jury J8):**
   - Open **EC2 → Instances** → connect to one running instance via **SSM Session Manager** → run:
     ```bash
     cd /var/app/current && $(ls -d /var/app/venv/staging-*/bin/python | head -n 1) adviser.py --now --date 2026-10-17 --force
     ```
   - **Expected:** Within seconds, a **real Arabic weekly sales adviser email** generated by **Amazon Nova Pro (`us.amazon.nova-pro-v1:0`)** + **Bedrock Guardrail `jn74ox9yyf20`** from the starter data (week `2026-10-10` to `2026-10-16`) arrives in **`Dar Al-Oud Adviser`** (your inbox + Mazen + Yaseen + Shady), and its JSON is saved in `adviser_reports`!
   - *(Review the Arabic phrasing and numbers, and save a screenshot of the real email for your final slides—replaces the Phase 1 hand-written example!)*

---

### 9E. Generate & Preview 7-Language Product Descriptions (`Option A`) + Verify Guardrail Protection (Jury J1 & J2)

Still inside **Session Manager** (`/var/app/current`):

1. **Generate & human-review preview (zero DB writes yet — Responsible AI human-in-the-loop):**
   ```bash
   $(ls -d /var/app/venv/staging-*/bin/python | head -n 1) translate_products.py --preview
   ```
   - Translates all 30 products × 7 languages (`ar, id, ms, tr, ur, bn, fr` = 210 descriptions) via `Amazon Nova Pro` + Guardrail `jn74ox9yyf20` v1, saves them to `/tmp/descriptions_preview.json`, and prints a full 7-language sample for review (~30–60 s total).
2. **Inspect one more sample (e.g., Ajwa Dates, product #16) before publishing:**
   ```bash
   python3 -c 'import json; d=json.load(open("/tmp/descriptions_preview.json")); p=[x for x in d if x["product_id"]==16][0]; print(json.dumps(p, ensure_ascii=False, indent=2))'
   ```
3. **Publish approved descriptions to RDS `product_descriptions`:**
   ```bash
   $(ls -d /var/app/venv/staging-*/bin/python | head -n 1) translate_products.py --apply --from-preview /tmp/descriptions_preview.json && rm -f /tmp/descriptions_preview.json
   ```
4. **Verify live on the store (zero code edits to `app.py`!):**
   - Open **`https://d3tpjv12mjgmtd.cloudfront.net/product/16`** (Ajwa Dates 1kg).
   - **Expected:** The language switcher (`English · العربية · Bahasa Indonesia · Bahasa Melayu · Türkçe · اردو · বাংলা · Français`) appears automatically! Click **`العربية`** and **`اردو`** (RTL via `dir="auto"`) and **`Bahasa Indonesia`** to see the real Bedrock translations live.
5. **Quick Guardrail intervention proof (for Q&A / screenshots):**
   ```bash
   $(ls -d /var/app/venv/staging-*/bin/python | head -n 1) -c '
   import boto3
   rt = boto3.client("bedrock-runtime", region_name="us-east-1")
   for label, txt in [
       ("Health claim", "This oud oil cures diabetes and guarantees health."),
       ("Customer PII", "Contact customer Ahmed at ahmed@example.com or +966501234567.")
   ]:
       r = rt.apply_guardrail(guardrailIdentifier="jn74ox9yyf20", guardrailVersion="1", source="OUTPUT", content=[{"text": {"text": txt}}])
       print(label, "->", r["action"], r["outputs"])
   '
   ```
   - **Expected:** Both print `GUARDRAIL_INTERVENED` with the blocked policy message!

---

### 9F. Responsible AI & Saudi PDPL Summary (for Final Pitch / Q&A — Jury J3 & J4)

- **Why no Bedrock Knowledge Base (Jury J3):** With 30 products (~12 KB total catalog + sales summary), all product facts fit inside the prompt cleanly. Adding a Knowledge Base requires an OpenSearch Serverless vector store (blocked in the sandbox service menu and unnecessary overhead for 30 SKUs); it is documented as our Phase 2+ growth path if SKU count grows into hundreds or supplier manuals/FAQs are added.
- **Saudi PDPL compliance (Jury J4):**
  - **AI Data Minimization:** `adviser.py` queries only the `adviser_orders` SQL view (`id, country, total_sar, status, created_at` — MySQL itself denies `customer_name`, `email`, and addresses); `translate_products.py` reads only the public catalog. AWS Bedrock data protection guarantees model providers never access prompts or completions.
  - **Cross-Border & PII Transparency:** Order records (`orders`), cross-Region backups (Frankfurt DR in production), `notifier.py` emails (customer name + country), and cross-Region Bedrock inference involve cross-border processing today; our production roadmap moves primary storage and inference into the **AWS Saudi Arabia Region** once live to keep all personal data inside the Kingdom (`decisions.md §27.1, §31`).








