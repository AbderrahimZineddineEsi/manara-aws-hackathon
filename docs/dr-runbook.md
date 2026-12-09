# Dar Al-Oud — Disaster Recovery & 15-Minute Migration Cutover Runbook

> **Owner:** Khalid (technical maintainer) · **Approver:** Abu Khalid (store owner)  
> **Production Regions:** Primary UAE (`me-central-1`) · DR Frankfurt (`eu-central-1`)  
> **Authoritative Design References:** [decisions.md](decisions.md) (§3, §9, §21, §23, §27.1, §27.3, §29) · [decision-record.md](decision-record.md)  
> **Sandbox Note:** The hackathon AWS sandbox restricts resources to `us-east-1`, so Frankfurt DR is designed and documented here for Abu Khalid's production account and validated in the sandbox via a single-Region RDS snapshot-restore drill (Section 1.6).

---

## Part 1: Whole-Region Disaster Recovery Runbook (UAE → Frankfurt)

### 1.1 Objectives & Cost

| Item | Target / Value | Notes |
|---|---|---|
| **Strategy** | **Backup & Restore (Option B)** | Cross-Region automated DB backups + S3 CRR; compute rebuilt on demand |
| **RTO (Recovery Time Objective)** | **≤ 4 hours** | Notice (10–15 min) + wait threshold (30 min) + rebuild (60–90 min) + verify (30 min) |
| **RPO (Recovery Point Objective)** | **Minutes** | Continuous RDS transaction-log replication supports Point-in-Time Restore (PITR) |
| **Always-on DR Cost** | **~$0.52/month (≈ SAR 23/year)** | Replicated RDS automated backups + S3 CRR in `eu-central-1` (`decisions.md §26`) |
| **Optional Upgrade (Option C)** | **~$14.03/month (≈ SAR 631/year)** | Always-on Frankfurt RDS cross-Region read replica (~30–60 min RTO, seconds RPO) |

### 1.2 Pre-Positioned Assets (Always Running Before Any Outage)

These components remain active continuously so zero data is lost if `me-central-1` fails completely:

1. **Global CloudFront Distribution:** Survives a primary-Region failure. The store's HTTPS URL never changes, and **no DNS change is required** (Route 53 is outside the allowed service menu).
2. **Global Outage Alarm (`us-east-1`):** CloudWatch alarm `dar-al-oud-cloudfront-5xx-store-down` (`5xxErrorRate >= 75%` for `2 × 5 min` = 10 min sustained) publishes to `dar-al-oud-critical` (Abu Khalid + Khalid). Because CloudFront metrics live in `us-east-1`, this alarm fires even if `me-central-1` is completely dark (`decisions.md §29`).
3. **RDS Automated Backup Replication (`me-central-1` → `eu-central-1`):** Daily snapshots plus continuous transaction logs retained for **35 days**, enabling Point-in-Time Restore directly in Frankfurt.
4. **S3 Cross-Region Replication (`dar-al-oud-photos` → `dar-al-oud-photos-dr`):** Versioning enabled on both buckets; all 30+ product photos under `images/` replicate automatically to Frankfurt.
5. **Pinned Deployment Bundle & Offline Secret Vault:** The latest verified Elastic Beanstalk source bundle (built via `deploy/build_bundle.sh` with pinned `deploy/requirements.txt`) lives in Git, and the 6 application secrets (DB passwords, `SECRET_KEY`, `ADMIN_PASSWORD`, `X-Origin-Verify`) are stored in Khalid's encrypted offline password vault (never in Git).

### 1.3 Trigger Rule — When to Start DR

Most Regional incidents are partial or resolve in minutes. Starting a full Region rebuild too early wastes hours and creates split-brain risk.

**Start the Frankfurt rebuild ONLY when ALL three conditions are true:**
1. **`dar-al-oud-cloudfront-5xx-store-down` fires** (10 minutes of `>= 75%` 5xx errors) and manual HTTPS checks confirm the store is unreachable.
2. **Wait threshold `X = 30 minutes` has passed** with no recovery (rules out self-healing Multi-AZ RDS failover, which finishes in 1–2 minutes, and short transient AWS incidents).
3. **AWS Health Dashboard confirms** an active outage affecting `me-central-1` EC2/RDS/ALB with no imminent restoration ETA, **and Abu Khalid approves starting DR**.

> **Why manual switch instead of automatic CloudFront origin failover?** CloudFront origin groups only fail over automatically for `GET`/`HEAD`/`OPTIONS` — **never `POST`** (`decisions.md §9`). Checkout orders (`POST /checkout`) cannot fail over automatically, so Khalid switches both CloudFront origins cleanly after verifying the Frankfurt database.

### 1.4 Time Budget (≤ 4 Hours Total)

| Phase | Target Duration | Cumulative Time |
|---|---|---|
| Outage detection (`dar-al-oud-cloudfront-5xx-store-down` in `us-east-1`) | 10–15 min | 0:15 |
| Confirm AWS Health Dashboard + wait threshold (`X`) + Abu Khalid go-ahead | 30 min | 0:45 |
| Step 1–2: Create Frankfurt VPC/SGs + start RDS PITR restore from replicated backups | 20 min | 1:05 |
| Step 3–5: Recreate SSM secrets, SNS topics, IAM scope, Elastic Beanstalk app & ALB lockdown *(run while RDS restores)* | 30 min | 1:35 |
| Step 6–7: Verify Frankfurt DB users/views, attach DR S3 bucket OAC + Photo Lambda, switch CloudFront origins | 20 min | 1:55 |
| Step 8: End-to-end verification (catalog, 8 languages, cart, checkout, admin, order email) + safety buffer | 30–60 min | **2:25–2:55 (≤ 4:00 RTO)** |

### 1.5 Step-by-Step Frankfurt (`eu-central-1`) Rebuild Procedure

Switch the AWS Console Region selector to **Europe (Frankfurt) `eu-central-1`**.

1. **Create VPC & 3 Security Groups (~5 min):**
   - VPC → **Create VPC** (`VPC and more`): `dar-al-oud-vpc-dr`, CIDR `10.1.0.0/16`, **3 AZs**, **3 public subnets** (enable auto-assign public IPv4) + **3 private subnets**, **0 NAT gateways**, **0 VPC endpoints**.
   - Create the 3 Security Groups matching `decisions.md §17`:
     - `dar-al-oud-alb-sg`: Inbound HTTP `80` from `com.amazonaws.global.cloudfront.origin-facing` only.
     - `dar-al-oud-app-sg`: Inbound HTTP `80` from `dar-al-oud-alb-sg` only (**no port 22 / SSH**).
     - `dar-al-oud-db-sg`: Inbound TCP `3306` from `dar-al-oud-app-sg` only.
   - Create RDS DB Subnet Group `dar-al-oud-db-subnets-dr` containing the **3 private subnets only**.

2. **Start RDS MySQL Point-in-Time Restore (~15 min — start immediately so it runs in parallel with Steps 3–4):**
   - RDS (`eu-central-1`) → **Automated backups** → **Replicated** tab → select `dar-al-oud-db` → **Actions → Restore to point in time**.
   - Restore time: **Latest restorable time**.
   - DB identifier: `dar-al-oud-db-dr` · Class: `db.t4g.micro` (or `db.t3.micro` fallback) · **Multi-AZ DB instance: Yes** · Storage: `20 GiB gp3` (autoscale max `50 GiB`) · Encryption: Enabled (`aws/rds`).
   - Connectivity: `dar-al-oud-vpc-dr`, subnet group `dar-al-oud-db-subnets-dr`, **Publicly accessible: No**, Security Group `dar-al-oud-db-sg` only.
   - Copy the restored RDS endpoint once status becomes **Available**.

3. **Create Parameter Store Secrets & SNS Topics (~5 min):**
   - Systems Manager → Parameter Store (`eu-central-1`) → create the 6 `Standard` `SecureString` parameters using the values from Khalid's offline vault (keeping the **exact same `SECRET_KEY`** and `X-Origin-Verify` header value):
     - `/dar-al-oud/secret-key`
     - `/dar-al-oud/db-password`
     - `/dar-al-oud/admin-password`
     - `/dar-al-oud/notifier-db-password`
     - `/dar-al-oud/adviser-db-password`
     - `/dar-al-oud/cloudfront-secret`
   - SNS (`eu-central-1`) → create `dar-al-oud-critical`, `dar-al-oud-ops`, `dar-al-oud-orders`, `dar-al-oud-adviser` and confirm subscriptions.
   - IAM (global) → verify `dar-al-oud-eb-ec2-role` allows reading the 5 `eu-central-1` SSM parameters, publishing to the 3 `eu-central-1` SNS topics, and invoking Bedrock in `eu-central-1` (if adviser/translator is needed during DR).

4. **Deploy Elastic Beanstalk in Frankfurt (~10 min):**
   - Build or grab the latest verified zip (`bash deploy/build_bundle.sh dr`, updating `DB_HOST`, `AWS_REGION="eu-central-1"`, and `eu-central-1` SSM/SNS ARNs in `deploy/.ebextensions/01-environment.config`).
   - Elastic Beanstalk (`eu-central-1`) → **Create environment** (Web server, Python 3.12 AL2023):
     - VPC: `dar-al-oud-vpc-dr`, ALB + EC2 in the 3 public subnets, EC2 SG `dar-al-oud-app-sg`.
     - Capacity: Load balanced, Min `2` / Max `5`, `t4g.micro` (`t3.micro` fallback), CPU scaling `40%` up / `20%` down (5 min, 360 s cooldown), Rolling deploy batch `1`, ASG ELB health checks ON.
     - Service access: `aws-elasticbeanstalk-service-role` + instance profile `dar-al-oud-eb-ec2-role`.
     - Health check path `/health` (`10 s` interval, `5 s` timeout, `2/2` thresholds).
   - Wait for environment status **Green (`Ok`)** and note the new Frankfurt ALB DNS name.

5. **Lock Down the Frankfurt ALB (~3 min):**
   - EC2 → Load Balancers (`eu-central-1`) → select the new Beanstalk ALB:
     - Listener HTTP `80` → Priority `1` rule: `HTTP header X-Origin-Verify == <cloudfront-secret>` → **Forward to target group**.
     - Default rule: **Return fixed response `403 Access denied`**.
     - Security tab: replace SG with `dar-al-oud-alb-sg` only.

6. **Enable S3 DR Bucket OAC Access & Photo Lambda (~5 min):**
   - S3 → `dar-al-oud-photos-dr` → confirm bucket policy grants `s3:GetObject` to CloudFront Origin Access Control scoped strictly to the production CloudFront distribution ARN.
   - Deploy `deploy/lambda/photo_refresh.py` in `eu-central-1` with `DISTRIBUTION_ID` and S3 `images/` trigger (plus `dar-al-oud-photo-lambda-errors` alarm).

7. **Switch Global CloudFront Origins to Frankfurt (~5 min):**
   - CloudFront (global) → open the store distribution → **Origins** tab:
     - Edit the **ALB origin** → change Origin domain to the **Frankfurt ALB DNS name** (keep HTTP:80 and custom header `X-Origin-Verify`).
     - Edit the **S3 origin** (`/images/*`) → change Origin domain to **`dar-al-oud-photos-dr`** with OAC enabled.
   - Wait ~2–5 minutes for CloudFront status to return to **Deployed**.

8. **Verify Live Store End-to-End (~10 min):**
   - Open the existing `https://<store-cloudfront-url>` (no URL change for customers!).
   - Verify:
     1. All 30 products and all product images load cleanly over HTTPS.
     2. Language switcher shows all **8 languages** (`product_descriptions` restored intact from RDS PITR).
     3. Cart survives page refreshes across both Frankfurt app servers (`SECRET_KEY` identical).
     4. Place 1 smoke-test order → confirm order ID appears and **exactly 1** order email arrives on `dar-al-oud-orders` (zero old-order spam because `notified_orders` was restored intact from RDS!).
     5. `/admin/orders` Basic Auth works and shows all historical orders up to the outage minute.
   - Set up the 4 Regional CloudWatch alarms + RDS Event Subscription in `eu-central-1` so monitoring is active while running on DR.

9. **Failback Once UAE (`me-central-1`) Recovers (Planned Quiet Window):**
   - **Do NOT fail back during peak Ramadan/evening traffic.** Keep running smoothly in Frankfurt until AWS confirms `me-central-1` is fully stable and a quiet off-peak hour arrives.
   - Rebuild/verify the UAE stack, then execute **Part 2 (15-Minute Cutover)** in reverse (`mysqldump` from Frankfurt RDS → load into UAE RDS via Session Manager → verify counts → switch CloudFront origins back to UAE → delete temporary Frankfurt EC2/ALB/RDS stack while keeping S3 CRR and RDS backup replication active).

### 1.6 Annual Pre-Ramadan Drill & Hackathon Sandbox Restore Drill

- **Production policy (`decisions.md §9`):** Khalid runs one practice rebuild in Frankfurt once a year before Ramadan (cost: a few dollars of temporary AWS usage + 2–3 hours of Khalid's time, deleted immediately after) to confirm the guide stays current and measure real recovery time.
- **Hackathon Sandbox Drill (Single-Region `us-east-1`, ~10 min, `< $0.01`):**
  1. RDS (`us-east-1`) → `dar-al-oud-db` → **Actions → Take snapshot** (`dar-al-oud-drill-snap`). Record start/end time.
  2. Snapshots → select `dar-al-oud-drill-snap` → **Actions → Restore snapshot** → Identifier `dar-al-oud-db-restore-test`, `db.t3.micro`, Single-AZ (for cheap drill), same `dar-al-oud-db-subnets` and `dar-al-oud-db-sg`, Publicly accessible **No**. Record restore duration (~6–10 min).
  3. From Session Manager on an EC2 server, verify row counts against `dar-al-oud-db-restore-test`:
     ```bash
     $(ls -d /var/app/venv/staging-*/bin/python | head -n 1) -c '
     import boto3, pymysql
     pw = boto3.client("ssm", region_name="us-east-1").get_parameter(Name="/dar-al-oud/db-password", WithDecryption=True)["Parameter"]["Value"]
     c = pymysql.connect(host="<RESTORE_TEST_ENDPOINT>", user="store", password=pw, database="store")
     with c.cursor() as cur:
         cur.execute("SELECT (SELECT COUNT(*) FROM products), (SELECT COUNT(*) FROM orders), (SELECT COUNT(*) FROM product_descriptions)")
         print("Restored DB counts (products, orders, descriptions):", cur.fetchone())
     c.close()
     '
     ```
     Expected: `(30, 60+, 210)`.
  4. **Delete `dar-al-oud-db-restore-test` immediately** (skip final snapshot) and delete `dar-al-oud-drill-snap` to keep sandbox spend minimal.

---

## Part 2: Rehearsed 15-Minute Live Migration Cutover Runbook (Office PC → AWS)

> **Reference:** `decisions.md §3, §23` · **Target Downtime:** **5–15 minutes** during a quiet off-season hour (well before Ramadan/Hajj) · **Lost Orders:** **0**

### 2.1 Days Before Cutover (Full Rehearsal)

1. Provision the complete AWS environment (VPC, Multi-AZ RDS, S3 with all 30 photos + `Cache-Control: max-age=3600`, CloudFront HTTPS + locked ALB, Parameter Store secrets, SNS topics, Elastic Beanstalk, CloudWatch alarms, Photo Lambda, Bedrock Guardrail).
2. Lower the store domain's DNS TTL to **60–300 seconds** at least one old-TTL period before cutover day.
3. Run a full dry-run rehearsal against a copy of the office database:
   - Export with `mysqldump`, load into private RDS via Session Manager, run `deploy/init_db.py` (least-privilege users + `notified_orders` + `adviser_orders`), run `translate_products.py --preview` and human-review all 210 translations, and save the approved JSON file.
   - Test catalog, photos, 8 languages, cart across both servers, test order, order email, and `/admin/orders` over CloudFront.
   - Time every step so cutover day only repeats verified commands.
4. Prepare a tiny static HTML file (`maintenance.html`) on the office PC:
   - Bilingual Arabic/English message: *"نحن ننتقل إلى خادم أسرع وأكثر أماناً — نعود خلال دقائق قليلة / We are moving to a faster, more reliable server — back in a few minutes."*

### 2.2 Cutover Window Execution (T+0 to T+15 Minutes)

| Time | Action | Verification / Safety Gate |
|---|---|---|
| **T+00 min** | **Freeze writes on office PC:** Stop the Flask store process on Abu Khalid's PC and start the tiny static server serving `maintenance.html` on port 80/443. | Confirm store URL shows `"We're moving"` page. **Zero new orders can land in the old DB.** |
| **T+01 min** | **Final database dump:** Run `mysqldump --single-transaction --routines --triggers -u root -p store > store_final.sql` on the office PC and record exact row counts (`products`, `orders`, `order_items`). | Confirm dump file is non-empty and record counts (e.g., `30` products, `N` orders). |
| **T+03 min** | **Load into private AWS RDS via Session Manager (zero SSH):** Transfer `store_final.sql` securely (via private S3 staging key deleted right after, or Session Manager) and load into RDS as `admin`. | Confirm `mysql` exits with status `0` and row counts in RDS **exactly match** the office PC counts. |
| **T+06 min** | **Initialize ops tables, least-privilege users & 8 languages:** Seed `notified_orders` with all existing orders `1..N` (so past orders are never emailed), verify `adviser_orders` view + `store`/`notifier`/`adviser` grants, and apply the pre-reviewed 7-language descriptions (`translate_products.py --apply --from-preview approved.json`). | Confirm `COUNT(*) FROM notified_orders == N` and `COUNT(*) FROM product_descriptions == 210`. |
| **T+09 min** | **Final smoke test on CloudFront URL:** Open catalog, filter category, check `/product/16` in Arabic/Urdu/Indonesian, add to cart and refresh across both servers, open `/admin/orders` and confirm latest order `#N` is present. | **GO / NO-GO gate:** If ANY check fails here, trigger Pre-Switch Rollback (Section 2.3). |
| **T+12 min** | **Switch store address to CloudFront:** Update DNS / store link to point to CloudFront. | Verify `https://<store-domain>/health` returns `HTTP 200` from AWS EC2 (`ip-10-0-...`). |
| **T+15 min** | **Confirm live traffic & retire office PC:** Confirm real traffic arrives in CloudWatch/ALB logs. Keep `maintenance.html` running on the office PC until the old DNS TTL expires everywhere, then shut down the old web server. **Keep the office MySQL database untouched as an offline rollback backup.** | Cutover complete — **0 lost orders**, **~12–15 min total maintenance window**. |

### 2.3 Rollback Plan

- **Failure BEFORE T+12 (before switching DNS/link):** Stop `maintenance.html` and restart Flask on the office PC. **Zero downtime impact beyond the failed check, zero lost orders**, and retry another day.
- **Critical issue AFTER T+12 (after switching DNS/link):** Point DNS/link back to the office PC and restart Flask there. Export any orders created on AWS during the brief window (`SELECT * FROM orders WHERE id > N`) and copy them back into the office DB before retiring the failed attempt.

---

## Part 3: Pre-Judging Sandbox Cleanup (Remove Test Orders Without Dropping Translations)

> **CRITICAL WARNING:** **NEVER** re-run `load_data.py --yes` after generating the 7-language descriptions — `store.sql` runs `DROP TABLE IF EXISTS product_descriptions;` and would wipe all **210 Bedrock translations**!

Right before final judging, run this safe stock-restoring cleanup in **Session Manager** (`/var/app/current`) to remove test orders (`id > 60`) while keeping all 30 products, 60 starter orders, and all 210 multilingual descriptions intact:

```bash
cd /var/app/current && $(ls -d /var/app/venv/staging-*/bin/python | head -n 1) - <<'PY'
import getpass, pymysql

DB_HOST = "dar-al-oud-db.ce1iusmoqgxh.us-east-1.rds.amazonaws.com"
admin_pw = getpass.getpass("Enter RDS master (admin) password: ")

conn = pymysql.connect(host=DB_HOST, port=3306, user="admin", password=admin_pw, database="store", charset="utf8mb4", autocommit=False)
try:
    with conn.cursor() as cur:
        # 1. Restore product stock consumed by test orders (id > 60)
        cur.execute("""
            UPDATE products p
            JOIN (
                SELECT product_id, SUM(quantity) AS qty
                FROM order_items
                WHERE order_id > 60
                GROUP BY product_id
            ) t ON t.product_id = p.id
            SET p.stock = p.stock + t.qty
        """)
        # 2. Delete test orders from child/ops tables, then orders
        cur.execute("DELETE FROM order_items WHERE order_id > 60")
        cur.execute("DELETE FROM notified_orders WHERE order_id > 60")
        cur.execute("DELETE FROM orders WHERE id > 60")
        cur.execute("ALTER TABLE orders AUTO_INCREMENT = 61")
        conn.commit()
        cur.execute("""
            SELECT
                (SELECT COUNT(*) FROM products),
                (SELECT COUNT(*) FROM orders),
                (SELECT COUNT(*) FROM notified_orders),
                (SELECT COUNT(*) FROM product_descriptions)
        """)
        print("Clean counts (products, orders, notified_orders, descriptions):", cur.fetchone())
finally:
    conn.close()
PY
```

**Expected output:** `Clean counts (products, orders, notified_orders, descriptions): (30, 60, 60, 210)`.
