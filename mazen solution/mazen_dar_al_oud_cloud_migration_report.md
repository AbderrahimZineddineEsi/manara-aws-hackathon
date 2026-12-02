# Dar Al-Oud Store Cloud Migration: Complete Architecture, Decision Record & Technical Report

This report documents every architectural, security, operational, migration, financial, and implementation decision made for migrating the **Dar Al-Oud Store** from a single back-office desktop PC to **AWS**.

Every decision strictly adheres to the hackathon constraints:
* **Zero modifications** to the Flask application code (`app.py`).
* **Strict compliance** with the Sandbox service allowlist and **small instance sizes** only.
* **Zero single points of failure (SPOF)** and survival of live fault injection.
* **Secure by default** (no public DB, no open SSH, no hardcoded credentials or Access Keys).
* **Financially viable** for a family-owned SME without relying on temporary Free Tier discounts.

---

## 1. Repository Findings & Critical Technical Constraints

Inspecting `README.md`, `requirements.txt`, and `store.sql` revealed seven critical technical details that directly shaped our architecture:

1. **Python 3.10+ Requirement:** The app requires Python 3.10 or newer, whereas Amazon Linux 2023 defaults to Python 3.9. We explicitly install **`python3.11`** in the EC2 User Data script.
2. **Pre-packaged Production Dependencies:** `requirements.txt` already includes `Flask==3.1.3`, `PyMySQL==1.2.4` (pure Python—no C headers required), `cryptography==50.0.1`, and `gunicorn==27.0.1`.
3. **Port & Health Check:** The production server runs on **Port `8000`** (`gunicorn -w 2 -b 0.0.0.0:8000 app:app`) and exposes a dedicated `/health` endpoint returning `{"status": "ok"}`. Additionally, the page footer displays which server answered the request—ideal for proving live failover to judges.
4. **Stateless Cart Persistence (`SECRET_KEY`):** Flask signs the shopping cart cookie using `SECRET_KEY` (which defaults to random on startup). To prevent customers from losing their carts when the ALB switches them between EC2 instances, we store a single unified `SECRET_KEY` in **SSM Parameter Store**.
5. **Database Least Privilege & TLS:** The store only needs `SELECT, INSERT, UPDATE, DELETE` on the `store` database and supports TLS certificate verification via `DB_SSL_CA`.
6. **Built-in Multilingual Support & Admin Panel:** Populating the empty `product_descriptions` table automatically activates a language switcher on product pages with zero code changes. Setting `ADMIN_PASSWORD` enables `/admin/orders` (latest 50 orders + total revenue).
7. **Historical Data Baseline:** `store.sql` contains 30 products and **60 past orders** from customers in Turkey, Pakistan, India, Indonesia, Malaysia, Bangladesh, Senegal, Morocco, Egypt, Kuwait, Jordan, and Lebanon. This directly informed our **7 target languages** (`ar, id, tr, ur, ms, bn, fr`) and our initial order-notification watermark (`LAST_ORDER_ID = 60`).

---

## 2. Target Architecture Overview

```text
Customers (Saudi Arabia / Indonesia / Egypt / Turkey / Pakistan / Malaysia / etc.)
          │  (HTTPS:443)
          ▼
[ Amazon CloudFront (Single Distribution, Dual Origins) ]
    ├── /images/* (CachingOptimized) ────► [ Amazon S3 (Private + OAC, 30 Product Images) ]
    └── * (CachingDisabled, AllViewer)
          │  (HTTP/HTTPS)
          ▼
[ Application Load Balancer (ALB) ]      (Public Subnets across 2 AZs | Port 80/443)
          │  (HTTP:8000 via dar-al-oud-app-sg only)
          ▼
[ EC2 Auto Scaling Group ]               (Private Subnets across 2 AZs | Min: 2, Max: 6 | t3.micro)
  (Unmodified Flask + Gunicorn) ◄─── [ SSM Parameter Store ] (Unified SECRET_KEY, DB creds, etc.)
          │                          [ IAM Role ] (Least Privilege, No Access Keys)
          │                          [ SSM Session Manager ] (No SSH / Port 22 Closed)
          │  (TLS/MySQL:3306 via dar-al-oud-rds-sg only)
          ▼
[ Amazon RDS for MySQL 8 (Multi-AZ) ]    (Private Subnets across 2 AZs | db.t3.micro | Automated Backups)

Decoupled Serverless Add-ons (Inside VPC, Zero App Code Changes):
• AWS Lambda (order_notifier.py) ──► RDS + SSM + Amazon SNS (Owner Order Emails)
• AWS Lambda (bedrock_translator.py) ──► RDS + Amazon Bedrock (Nova Lite, 7 Languages)

Monitoring & Cost Guardrails:
• CloudWatch Alarms + AWS Budgets ──► Amazon SNS (Khalid's Ops & Cost Alerts)
```

---

## 3. Complete Architecture Decision Record (ADR) & Trade-offs

This table covers every service in the Sandbox allowlist and answers *"Why didn't you use X?"*:

| Category | Chosen Service | Why We Chose It | Rejected Alternatives & Why |
| :--- | :--- | :--- | :--- |
| **Compute** | **EC2 (`t3.micro`) + EC2 Auto Scaling + ALB** | Full control over 2-AZ placement, automatic scaling for Ramadan (10x surge), clear live failover demonstration, and zero modification to the Flask codebase. | **• AWS Lambda (for the store):** Requires refactoring Flask into serverless and managing DB connection pooling (violates no-rewrite rule). *(Used only for decoupled add-ons)*.<br>**• Amazon Lightsail:** Lacks fine-grained VPC isolation, Multi-AZ Auto Scaling, and ALB integration.<br>**• Elastic Beanstalk:** Abstracts networking/security; direct EC2 + ASG gives full control over private subnets and zero-SSH security. |
| **Edge & Networking** | **Single CloudFront Distribution + 3-Tier VPC (2 AZs) + ALB + 1 NAT Gateway + S3 Gateway Endpoint** | One CloudFront URL provides free HTTPS without a custom domain, caches `/images/*` at global Edge Locations for overseas pilgrims, and offloads static traffic during Ramadan. Strict 3-tier isolation keeps EC2 and RDS completely private. | **• ALB without CloudFront:** Slow image loads for overseas customers and requires buying a domain + ACM certificate for HTTPS.<br>**• Public Subnets for EC2/RDS:** Violates secure-by-default.<br>**• 2 NAT Gateways:** Adds ~1,580 SAR/yr for outbound-only traffic; live customer traffic (`CloudFront → ALB → EC2 → RDS`) never uses NAT, so 1 NAT Gateway preserves store availability while saving cost. |
| **Storage** | **Amazon S3 (Private + OAC)** | 99.999999999% durability, decoupled from EC2 (stateless compute), near-zero cost for 30 JPEGs, native CloudFront integration. | **• Amazon EBS (for images):** Tied to a single EC2 instance and single AZ; images cannot be shared across Auto Scaling.<br>**• Amazon EFS:** Overkill and significantly more expensive for 30 static web images. |
| **Database** | **Amazon RDS for MySQL 8 (Multi-AZ, `db.t3.micro`)** | 100% compatible with `store.sql` and InnoDB ACID transactions, synchronous standby in AZ2 (auto-failover in 60–120s), automated daily backups with Point-in-Time Recovery (PITR), enforced TLS. | **• Amazon DynamoDB:** NoSQL; requires rewriting all SQL queries, joins, and transactions.<br>**• Self-managed MySQL on EC2:** Reintroduces SPOF, manual patching, and manual backups for Khalid. |
| **Migration** | **AWS DMS (Production) + `load_data.py` (Sandbox)** | DMS performs Full Load + Ongoing Replication (CDC) to cut over live customers with only 5–10 minutes of downtime. | **• AWS Snowball:** Physical appliance for tens of terabytes; Dar Al-Oud's entire dataset is only a few megabytes and transfers over the internet in seconds. |
| **Security & Secrets** | **IAM Roles + SSM (Session Manager & Parameter Store)** | Eliminates AWS Access Keys, closes SSH Port 22 completely, encrypts credentials (`SecureString`), and unifies `SECRET_KEY` across all instances. | **• SSH + Bastion Host:** Extra cost and larger attack surface.<br>**• Hardcoded `.env` in GitHub/AMI:** Major security violation and against hackathon rules. |
| **Monitoring & Cost** | **CloudWatch Alarms + AWS Budgets + SNS + Cost Explorer** | Proactive email alerts to Khalid on server failure, 5xx errors, or budget threshold breach (80%). | **• Manual Monitoring:** Forces Khalid to stay up late watching the server and risks surprise bills. |
| **Generative AI (Bonus)** | **AWS Lambda + Amazon Bedrock (`amazon.nova-lite-v1:0`)** | Translates all 30 products into 7 customer languages in 30 batched JSON calls (~30 seconds, <$0.05 / ~0.20 SAR) directly into `product_descriptions` with zero app code changes. | **• Self-hosting an LLM on EC2:** Requires expensive GPU instances (violates small-instance rule and SME budget). |

---

## 4. Network, Security Groups & IAM Least-Privilege Design

### 4.1 Security Groups (Strict Chaining, Zero SSH)
| Security Group | Attached To | Inbound Rules | Security Purpose |
| :--- | :--- | :--- | :--- |
| **`dar-al-oud-alb-sg`** | Application Load Balancer | `HTTP (80)` & `HTTPS (443)` from `0.0.0.0/0` (or CloudFront Managed Prefix List) | Sole public entry point. |
| **`dar-al-oud-app-sg`** | EC2 Auto Scaling Fleet & VPC Lambdas | `TCP (8000)` from **`dar-al-oud-alb-sg` only** | Prevents direct internet access to Flask servers. |
| **`dar-al-oud-rds-sg`** | Amazon RDS (MySQL) | `MySQL/Aurora (3306)` from **`dar-al-oud-app-sg` only** | Complete database isolation. |

### 4.2 SSM Parameter Store Keys (`/dar-al-oud/*`)
| Parameter Name | Type | Purpose / Value |
| :--- | :--- | :--- |
| `/dar-al-oud/DB_HOST` | `String` | RDS Endpoint |
| `/dar-al-oud/DB_PORT` | `String` | `3306` |
| `/dar-al-oud/DB_NAME` | `String` | `store` |
| `/dar-al-oud/DB_USER` | `String` | `store_app` (least-privilege DB user) |
| `/dar-al-oud/DB_PASSWORD` | `SecureString` | Strong encrypted password for `store_app` |
| `/dar-al-oud/IMAGE_BASE_URL` | `String` | `/images` (served via single CloudFront distribution) or `https://<cloudfront-domain>/images` |
| `/dar-al-oud/SECRET_KEY` | `SecureString` | Unified random hex string (`openssl rand -hex 32`) for cart cookies |
| `/dar-al-oud/ADMIN_PASSWORD` | `SecureString` | Password enabling `/admin/orders` |
| `/dar-al-oud/LAST_ORDER_ID` | `String` | Initialized to `60` (prevents emailing historical orders) |
| `/dar-al-oud/OWNER_SNS_TOPIC_ARN` | `String` | ARN of `dar-al-oud-owner-orders` SNS Topic |

### 4.3 IAM Least-Privilege Policies

**1. EC2 Instance Policy (`DarAlOud-EC2-LeastPrivilege-Policy` — attached alongside `AmazonSSMManagedInstanceCore`):**
```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Sid": "ReadOnlyStoreParameters",
      "Effect": "Allow",
      "Action": [
        "ssm:GetParameter",
        "ssm:GetParameters",
        "ssm:GetParametersByPath"
      ],
      "Resource": "arn:aws:ssm:<REGION>:<ACCOUNT_ID>:parameter/dar-al-oud/*"
    },
    {
      "Sid": "DecryptSecureStrings",
      "Effect": "Allow",
      "Action": "kms:Decrypt",
      "Resource": "*",
      "Condition": {
        "StringEquals": {
          "kms:ViaService": "ssm.<REGION>.amazonaws.com"
        }
      }
    }
  ]
}
```

**2. Order Notifier Lambda Policy (`DarAlOud-OrderNotifier-Policy` — alongside `AWSLambdaVPCAccessExecutionRole`):**
```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Sid": "ReadStoreParams",
      "Effect": "Allow",
      "Action": "ssm:GetParameter",
      "Resource": "arn:aws:ssm:<REGION>:<ACCOUNT_ID>:parameter/dar-al-oud/*"
    },
    {
      "Sid": "UpdateLastOrderIdOnly",
      "Effect": "Allow",
      "Action": "ssm:PutParameter",
      "Resource": "arn:aws:ssm:<REGION>:<ACCOUNT_ID>:parameter/dar-al-oud/LAST_ORDER_ID"
    },
    {
      "Sid": "PublishToOwnerTopicOnly",
      "Effect": "Allow",
      "Action": "sns:Publish",
      "Resource": "arn:aws:sns:<REGION>:<ACCOUNT_ID>:dar-al-oud-owner-orders"
    }
  ]
}
```

**3. Bedrock Translator Lambda Policy (`DarAlOud-BedrockTranslator-Policy` — alongside `AWSLambdaVPCAccessExecutionRole`):**
```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Sid": "ReadDbParamsOnly",
      "Effect": "Allow",
      "Action": "ssm:GetParameter",
      "Resource": "arn:aws:ssm:<REGION>:<ACCOUNT_ID>:parameter/dar-al-oud/DB_*"
    },
    {
      "Sid": "InvokeSpecificBedrockModel",
      "Effect": "Allow",
      "Action": "bedrock:InvokeModel",
      "Resource": "arn:aws:bedrock:<REGION>::foundation-model/amazon.nova-lite-v1:0"
    }
  ]
}
```

---

## 5. Deployment Scripts & Database Initialization

### 5.1 One-Time Database Setup (Least Privilege + Enforced TLS)
Executed once via **SSM Session Manager** from an EC2 instance using the RDS master user (`admin`):

```sql
CREATE DATABASE IF NOT EXISTS store CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

CREATE USER 'store_app'@'%' IDENTIFIED BY '<STRONG_PASSWORD>' REQUIRE SSL;
GRANT SELECT, INSERT, UPDATE, DELETE ON store.* TO 'store_app'@'%';
FLUSH PRIVILEGES;
```

Load the initial 30 products and 60 historical orders:
```bash
cd /opt/dar-al-oud
DB_HOST="<RDS_ENDPOINT>" DB_PORT="3306" DB_USER="admin" DB_PASSWORD="<MASTER_PASS>" DB_NAME="store" \
/opt/dar-al-oud/.venv/bin/python load_data.py --yes
```

### 5.2 EC2 Launch Template User Data Script
* **AMI:** Amazon Linux 2023 | **Instance Type:** `t3.micro` | **Key Pair:** None (SSM only).
* **ALB Target Group:** Port `8000`, Health Check Path `/health`, Interval `15s`, Unhealthy `2`, Healthy `2`.
* **Auto Scaling Group:** Min `2`, Desired `2`, Max `6`, ELB Health Checks enabled, Target Tracking CPU `50%`.

```bash
#!/bin/bash
set -e

# 1. Install Python 3.11 (app requires 3.10+) and basic tools
dnf update -y
dnf install -y python3.11 python3.11-pip git mariadb105

# 2. Clone the unmodified store repository
mkdir -p /opt/dar-al-oud
cd /opt/dar-al-oud
git clone https://github.com/AymanMahmoud33/dar-al-oud-store.git .

# 3. Download AWS RDS global CA bundle for TLS verification
curl -sS -o /opt/dar-al-oud/rds-global-bundle.pem \
  https://truststore.pki.rds.amazonaws.com/global/global-bundle.pem

# 4. Create virtual environment and install dependencies (includes gunicorn==27.0.1)
python3.11 -m venv /opt/dar-al-oud/.venv
/opt/dar-al-oud/.venv/bin/pip install --upgrade pip
/opt/dar-al-oud/.venv/bin/pip install -r /opt/dar-al-oud/requirements.txt

# 5. Fetch configuration securely from SSM Parameter Store via IAM Role (IMDSv2)
TOKEN=$(curl -sX PUT "http://169.254.169.254/latest/api/token" -H "X-aws-ec2-metadata-token-ttl-seconds: 21600")
REGION=$(curl -sH "X-aws-ec2-metadata-token: $TOKEN" http://169.254.169.254/latest/meta-data/placement/region)

get_param() {
  aws ssm get-parameter --name "$1" --with-decryption --region "$REGION" --query "Parameter.Value" --output text
}

cat <<EOF > /opt/dar-al-oud/.env
DB_HOST=$(get_param "/dar-al-oud/DB_HOST")
DB_PORT=$(get_param "/dar-al-oud/DB_PORT")
DB_USER=$(get_param "/dar-al-oud/DB_USER")
DB_PASSWORD=$(get_param "/dar-al-oud/DB_PASSWORD")
DB_NAME=$(get_param "/dar-al-oud/DB_NAME")
DB_SSL_CA=/opt/dar-al-oud/rds-global-bundle.pem
IMAGE_BASE_URL=$(get_param "/dar-al-oud/IMAGE_BASE_URL")
SECRET_KEY=$(get_param "/dar-al-oud/SECRET_KEY")
ADMIN_PASSWORD=$(get_param "/dar-al-oud/ADMIN_PASSWORD")
PORT=8000
EOF

chmod 600 /opt/dar-al-oud/.env
chown -R ec2-user:ec2-user /opt/dar-al-oud

# 6. Configure and start systemd service on Port 8000
cat <<EOF > /etc/systemd/system/dar-al-oud.service
[Unit]
Description=Dar Al-Oud Flask Store
After=network.target

[Service]
User=ec2-user
WorkingDirectory=/opt/dar-al-oud
EnvironmentFile=/opt/dar-al-oud/.env
ExecStart=/opt/dar-al-oud/.venv/bin/gunicorn -w 2 -b 0.0.0.0:8000 app:app
Restart=always
RestartSec=3

[Install]
WantedBy=multi-user.target
EOF

systemctl daemon-reload
systemctl enable dar-al-oud
systemctl start dar-al-oud
```

---

## 6. Decoupled Serverless Stretch Goals (Zero App Code Changes)

### 6.1 Multilingual Product Descriptions (`bedrock_translator.py`)
* **Runtime:** Python 3.11 | **Timeout:** 3 min | **Memory:** 256 MB | **VPC:** 2 Private Subnets + `dar-al-oud-app-sg`.
* **Cost & Speed:** 30 Bedrock Converse API calls (1 JSON call per product for all 7 languages) ≈ 30 seconds, <$0.05 (~0.20 SAR).

```python
import json
import os
import re
import boto3
import pymysql

REGION = os.environ.get("AWS_REGION", "us-east-1")
MODEL_ID = os.environ.get("BEDROCK_MODEL_ID", "amazon.nova-lite-v1:0")
TARGET_LANGS = {
    "ar": "Arabic (natural Gulf/MSA luxury retail tone)",
    "id": "Indonesian (Bahasa Indonesia)",
    "tr": "Turkish",
    "ur": "Urdu",
    "ms": "Malay (Bahasa Melayu)",
    "bn": "Bengali",
    "fr": "French",
}

ssm = boto3.client("ssm", region_name=REGION)
bedrock = boto3.client("bedrock-runtime", region_name=REGION)


def get_param(name):
    return ssm.get_parameter(Name=name, WithDecryption=True)["Parameter"]["Value"]


def get_db_connection():
    return pymysql.connect(
        host=get_param("/dar-al-oud/DB_HOST"),
        port=int(get_param("/dar-al-oud/DB_PORT")),
        user=get_param("/dar-al-oud/DB_USER"),
        password=get_param("/dar-al-oud/DB_PASSWORD"),
        database=get_param("/dar-al-oud/DB_NAME"),
        charset="utf8mb4",
        ssl={"ca": "/var/task/rds-global-bundle.pem"},
        cursorclass=pymysql.cursors.DictCursor,
    )


def translate_product(product):
    langs_list = "\n".join([f'- "{code}": {label}' for code, label in TARGET_LANGS.items()])
    prompt = f"""You are a luxury e-commerce copywriter for Dar Al-Oud, a traditional oud, perfume, and dates shop near Al-Masjid an-Nabawi in Madinah.
Translate and lightly adapt this product description for international pilgrims and customers. Keep each description concise (1-2 natural sentences), accurate, and culturally respectful.

Product (English): {product['name']}
Product (Arabic): {product['name_ar']}
Category: {product['category']}
Original Description: {product['description']}

Return ONLY a valid JSON object with these exact keys:
{langs_list}
Do not add any explanation or markdown outside the JSON."""

    response = bedrock.converse(
        modelId=MODEL_ID,
        messages=[{"role": "user", "content": [{"text": prompt}]}],
        inferenceConfig={"maxTokens": 1000, "temperature": 0.3},
    )
    raw_text = response["output"]["message"]["content"][0]["text"].strip()
    raw_text = re.sub(r"^```(?:json)?\s*|\s*```$", "", raw_text, flags=re.MULTILINE)
    return json.loads(raw_text)


def lambda_handler(event, context):
    conn = get_db_connection()
    inserted_rows = 0

    try:
        with conn.cursor() as cur:
            cur.execute("SELECT id, name, name_ar, category, description FROM products ORDER BY id")
            products = cur.fetchall()

            for product in products:
                translations = translate_product(product)
                for lang_code in TARGET_LANGS:
                    desc = translations.get(lang_code)
                    if desc:
                        cur.execute(
                            """
                            INSERT INTO product_descriptions (product_id, lang, description)
                            VALUES (%s, %s, %s)
                            ON DUPLICATE KEY UPDATE description = VALUES(description)
                            """,
                            (product["id"], lang_code, desc.strip()),
                        )
                        inserted_rows += 1
            conn.commit()
    finally:
        conn.close()

    return {
        "statusCode": 200,
        "body": json.dumps({
            "message": "Multilingual product descriptions generated successfully",
            "products_processed": len(products),
            "descriptions_saved": inserted_rows,
            "languages": list(TARGET_LANGS.keys()),
        }),
    }
```

### 6.2 Owner New-Order Email Notifier (`order_notifier.py`)
* **Runtime:** Python 3.11 | **VPC:** 2 Private Subnets + `dar-al-oud-app-sg`.
* **Trigger:** CloudWatch Events / EventBridge `rate(1 minute)` (or direct invocation if EventBridge is restricted in the Sandbox).

```python
import json
import os
import boto3
import pymysql

REGION = os.environ.get("AWS_REGION", "us-east-1")
ssm = boto3.client("ssm", region_name=REGION)
sns = boto3.client("sns", region_name=REGION)


def get_param(name):
    return ssm.get_parameter(Name=name, WithDecryption=True)["Parameter"]["Value"]


def get_db_connection():
    return pymysql.connect(
        host=get_param("/dar-al-oud/DB_HOST"),
        port=int(get_param("/dar-al-oud/DB_PORT")),
        user=get_param("/dar-al-oud/DB_USER"),
        password=get_param("/dar-al-oud/DB_PASSWORD"),
        database=get_param("/dar-al-oud/DB_NAME"),
        charset="utf8mb4",
        ssl={"ca": "/var/task/rds-global-bundle.pem"},
        cursorclass=pymysql.cursors.DictCursor,
    )


def lambda_handler(event, context):
    last_id = int(get_param("/dar-al-oud/LAST_ORDER_ID"))
    topic_arn = get_param("/dar-al-oud/OWNER_SNS_TOPIC_ARN")

    conn = get_db_connection()
    notified = 0
    max_id = last_id

    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT o.id, o.customer_name, o.email, o.country, o.total_sar, o.created_at,
                       GROUP_CONCAT(CONCAT(p.name_ar, ' (×', oi.quantity, ')') SEPARATOR '، ') AS items
                FROM orders o
                JOIN order_items oi ON oi.order_id = o.id
                JOIN products p ON p.id = oi.product_id
                WHERE o.id > %s
                GROUP BY o.id, o.customer_name, o.email, o.country, o.total_sar, o.created_at
                ORDER BY o.id ASC
                """,
                (last_id,),
            )
            new_orders = cur.fetchall()

        for order in new_orders:
            subject = f"طلب جديد في متجر دار العود #{order['id']} - {order['total_sar']} ريال"
            message = (
                f"السلام عليكم أبو خالد،\n\n"
                f"وصل طلب جديد في متجر دار العود الإلكتروني:\n"
                f"• رقم الطلب: #{order['id']}\n"
                f"• اسم العميل: {order['customer_name']}\n"
                f"• الدولة: {order['country']}\n"
                f"• البريد الإلكتروني: {order['email']}\n"
                f"• المنتجات: {order['items']}\n"
                f"• الإجمالي: {order['total_sar']} ريال سعودي (الدفع عند الاستلام)\n"
                f"• الوقت: {order['created_at']}\n"
            )
            sns.publish(TopicArn=topic_arn, Subject=subject[:100], Message=message)
            max_id = max(max_id, order["id"])
            notified += 1

        if max_id > last_id:
            ssm.put_parameter(
                Name="/dar-al-oud/LAST_ORDER_ID",
                Value=str(max_id),
                Type="String",
                Overwrite=True,
            )
    finally:
        conn.close()

    return {"statusCode": 200, "notified_orders": notified, "last_order_id": max_id}
```

### 6.3 Linux-Compatible Lambda Packaging (Built on EC2)
To avoid binary mismatches for `cryptography`, build the ZIP directly on the Amazon Linux 2023 EC2 instance:
```bash
mkdir -p /tmp/lambda_build && cd /tmp/lambda_build
python3.11 -m pip install PyMySQL==1.2.4 cryptography==50.0.1 -t .
cp /opt/dar-al-oud/rds-global-bundle.pem .
# Place bedrock_translator.py or order_notifier.py here as lambda_function.py, then:
zip -r /tmp/function.zip .
```

---

## 7. Migration Strategy (7 Rs), Resilience & Disaster Recovery

### 7.1 Migration Strategy: Replatform (Minimal Downtime Cutover)
* **Why Replatform:** We keep the Flask application code untouched (not *Refactor*), while upgrading infrastructure components to managed cloud services (not a raw *Rehost*).
* **Cutover Runbook (5–10 Minutes Downtime):**
  1. **Pre-staging (Zero Downtime):** Provision VPC, RDS Multi-AZ, S3 + CloudFront, and ASG. Upload `images/` via `aws s3 sync`.
  2. **Continuous Sync (Zero Downtime):** Run **AWS DMS (Full Load + CDC)** from the office PC's MySQL (with `binlog` enabled) to RDS.
  3. **Shadow Testing:** Verify 30 products and 60+ orders, place and delete a test order, and lower DNS TTL to **60 seconds** 24 hours prior.
  4. **Cutover Window (4:00 AM Madinah Time):** Put the old store in read-only mode, verify final DMS sync, point DNS to CloudFront, and stop DMS.
  5. **Rollback Plan:** Keep the office PC in read-only mode for 48 hours; revert DNS within 60 seconds if a critical issue occurs.

### 7.2 Resilience Matrix
| Failure / Load Scenario | Automated AWS Response | Recovery Time & Customer Impact |
| :--- | :--- | :--- |
| **Single Server Failure (or Live Judge Termination)** | ALB detects failure via `/health` in ~30s, routes to AZ2; ASG launches replacement; cart stays intact (`SECRET_KEY`); CloudWatch → SNS emails Khalid. | **0 seconds** store downtime; zero lost orders or images. |
| **Full Data Center Outage (AZ Failure)** | ALB routes all traffic to healthy AZ; RDS Multi-AZ promotes Standby replica automatically; S3 & CloudFront are inherently multi-AZ/global. | **60–120 seconds** DB failover; store continues operating. |
| **Ramadan 10x Spike (300 → 3,000 visitors/day)** | CloudFront absorbs image traffic; ASG adds `t3.micro` instances up to 6 when CPU > 50%, then scales back to 2 after Eid. | Fast, stable performance; pay only for peak days. |
| **Accidental Data Deletion / Full Region Outage** | RDS Automated Daily Backups (7-day retention + second-level PITR) replace USB backups. Full-Region DR uses **Backup & Restore / Warm Templates** (RDS Cross-Region Backups + S3 CRR + Launch Templates in GitHub). | **RPO ≤ 15 minutes**, **RTO ≤ 45 minutes** for full-region disaster. |

---

## 8. Financial Analysis & Business Case (No Free Tier Reliance)

All estimates use **3.75 SAR/USD** and intentionally **exclude Free Tier discounts** so the numbers remain honest in Year 2+.

| Component | Operating Profile | Current Office PC | AWS On-Demand | AWS 1-Year Savings Plan + RDS RI |
| :--- | :--- | :--- | :--- | :--- |
| **EC2 (`2 × t3.micro` + `40 GB gp3`)** | Always-On (24/7) | 1,500 SAR (4,500 PC ÷ 3 yrs) | ~829 SAR/yr (~$18.4/mo) | **~623 SAR/yr** (~$13.8/mo) |
| **RDS MySQL (`db.t3.micro` Multi-AZ + `20 GB`)** | Always-On (24/7) | *(Included on PC)* | ~1,328 SAR/yr (~$29.5/mo) | **~968 SAR/yr** (~$21.5/mo) |
| **Application Load Balancer (`1 × ALB`, `1 LCU`)** | Always-On (24/7) | — | ~1,005 SAR/yr (~$22.3/mo) | **~1,005 SAR/yr** |
| **NAT Gateway (`1 × NAT GW`)** | Always-On (24/7) | — | ~1,579 SAR/yr (~$35.1/mo) | **~1,579 SAR/yr** |
| **Internet, Electricity & Khalid's Time** | Fixed Monthly | 4,200 Internet + 480 Power + 6,000 Khalid | **0 SAR** | **0 SAR** |
| **Ramadan Peak (`+2 × t3.micro` for 10 days)** | **Elastic (Peak Only)** | *(Crashes / Cannot Scale)* | **~23 SAR/yr** | **~23 SAR/yr** |
| **S3 + CloudFront + CloudWatch + SNS + Bedrock** | **Pay-per-use** | *(Manual USB Backups)* | **~206 SAR/yr** | **~206 SAR/yr** |
| **Total Annual Operating Cost** | — | **12,180 SAR/yr** | **~4,970 SAR/yr** | **~4,404 SAR/yr** |
| **Total Including 1 Ramadan Outage (18,000 SAR)** | — | **30,180 SAR/yr** | **~4,970 SAR/yr** | **~4,404 SAR/yr** |

### Key Business Takeaways for Abu Khalid
1. **64% Operational Savings from Day 1:** Drops fixed annual costs from **12,180 SAR** to **~4,404 SAR/year** (~7,776 SAR saved annually) with **Zero CapEx**.
2. **Sensitivity Analysis (Defending Against Internet-Line Pushback):** Even if the physical shop keeps its 4,200 SAR/year internet line, the remaining local server cost is **7,980 SAR/year**—meaning AWS still saves **>3,500 SAR/year**.
3. **Insurance Against Downtime:** The entire annual AWS bill (~4,404 SAR) is **less than 25% of a single 2-day Ramadan outage (18,000 SAR)**, and scaling for the last 10 nights of Ramadan costs only **~23 SAR**.

---

## 9. Problem Analysis, Customer Journey, Vision 2030 & KPIs

### 9.1 Why Adding a Second Office PC Fails
1. **Shared Physical SPOF:** Both PCs share the same office power outlet and internet line; a power cut takes both down.
2. **No Automatic Failover or Sync:** Without an ALB and synchronous DB replication, orders and stock conflict.
3. **Doubles Khalid's Burden:** Doubles manual maintenance and USB backup complexity.
4. **No Global Speed or Elasticity:** Still slow for overseas pilgrims and cannot auto-scale 10x for Ramadan.

### 9.2 Customer Journey (Persona: Abu Khalid, 52 – Store Owner)
* **Before:** Relies on one office PC → 2-day Ramadan power outage costs 18,000 SAR → constant financial stress, late-night calls to Khalid, forgotten USB backups, slow site for overseas pilgrims.
* **During:** Structured Replatform migration with zero app rewrite, zero upfront hardware cost, and a 5–10 minute cutover at 4:00 AM.
* **After:** 24/7 resilient store costing ~4,404 SAR/year (>60% savings), automatic Ramadan scaling, instant email alerts for every new order, 7-language product descriptions for international pilgrims, and automated backups/alerts so Khalid sleeps peacefully.

### 9.3 Saudi Vision 2030 Alignment & Measurable KPIs
* **Thriving Economy:** Accelerates SME digital transformation, reduces operational overhead, and enables global e-commerce exports.
* **Vibrant Society:** Supports the **Pilgrim Experience Program (برنامج خدمة ضيوف الرحمن)** by connecting returning pilgrims with Madinah products reliably in their native languages.
* **National Capabilities & Scalability:** Upskills Saudi youth (Khalid transitions from manual PC maintenance to cloud engineering) and creates a repeatable blueprint for hundreds of family shops around Al-Masjid an-Nabawi and Makkah.

| Measurable KPI | Current State (Office PC) | Post-Migration (AWS) |
| :--- | :--- | :--- |
| **Uptime / Availability** | 2 days downtime/yr (~99.4%) | **≥ 99.95%** (Zero SPOF) |
| **Server Failure Recovery (RTO)** | **48 hours** (last Ramadan) | **0 seconds** (EC2) / **< 2 minutes** (AZ) |
| **Annual Operating Cost** | **12,180 SAR** (+18,000 outage risk) | **~4,404 SAR** (~64% savings) |
| **Potential Data Loss (RPO)** | Up to **7 days** (weekly USB) | **Seconds** (Multi-AZ + daily PITR) |
| **Khalid's Monthly Maintenance** | **~10 hours/month** | **< 2 hours/month** |
| **Overseas Image Load Speed** | Slow (local office internet) | **Fast globally** (CloudFront Edge) |

---

## 10. Final Verification & Live Demo Checklist

1. **Store & Data Integrity:** Open `https://<cloudfront-domain>/` → verify all **30 products** and images load; open `/admin/orders` → verify **60 past orders**; place a new test order and confirm stock decreases.
2. **Cart Persistence (`SECRET_KEY`):** Add items to cart, refresh multiple times, observe the server hostname changing in the footer while the cart remains intact.
3. **Live Fault Injection:** Terminate one EC2 instance in front of the judges → refresh store immediately and place a new order → confirm zero errors, footer hostname switches, ASG launches a replacement, and Khalid receives the SNS alert email.
4. **Ramadan Load Test:** Run `ab -n 20000 -c 50 https://<cloudfront-domain>/` → verify CPU > 50% triggers ASG scale-out to 3+ instances, then scales back to 2 after traffic stops.
5. **Automated Backups:** Verify RDS Automated Backups are active with an automated snapshot and `Restore to point in time` available.
6. **Security Audit:** Confirm `nc -zv <RDS_ENDPOINT> 3306` times out from the public internet; confirm Port `22` is absent from all Security Groups; run `SHOW GRANTS FOR 'store_app'@'%';` to verify least privilege.
7. **Alerts & Owner Notifications:** Place a new order, trigger `order_notifier`, confirm Abu Khalid receives the Arabic order email, and verify CloudWatch Alarms + AWS Budget are linked to SNS.
8. **GenAI Multilingual Bonus:** Trigger `bedrock_translator` once → open any product page → verify the 7-language switcher appears and switches descriptions cleanly.