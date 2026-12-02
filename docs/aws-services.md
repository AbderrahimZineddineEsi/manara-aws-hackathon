# AWS services allowed in the challenge

This maps each allowed service to the problems it can address. It doesn't choose a design.

## The problems (from the one-PC setup)

| ID | Problem | Linked Must-have |
|---|---|---|
| **APP** | Run the Flask app as several replaceable copies that scale with traffic | No single point of failure (SPOF), Ramadan, nothing lost |
| **DB** | Keep the MySQL data safe, available across data centers, and private | No SPOF, nothing lost, secure |
| **PHOTOS** | Keep photos off replaceable servers and fast abroad | Nothing lost, fast abroad (should-have) |
| **SECRETS** | Keep settings and passwords out of code and identical on every server | Secure |
| **ENTRY** | One public address that spreads traffic and hides failures | No SPOF, HTTPS (should-have) |
| **BACKUP** | Daily automatic backups with point-in-time restore | Automatic backups |
| **ALERTS** | Email Khalid on downtime or overspend, and Abu Khalid on orders | Should-have and stretch goals |
| **COST** | Estimate, compare and watch spending | Business case |
| **MOVE** | Get the 30 products, 60 orders and 30 photos into AWS | Live on AWS, 7 Rs |
| **GENAI** | Write product descriptions in customers' languages | Optional bonus |

Background terms:
- **Region**: a geographic area, such as the one the organizers assign.
- **Availability Zone (AZ)**: one or more separate data centers inside a Region. "Survive a data-center failure" means running in **at least 2 AZs**.

---

## Compute

| Service | What it is | Problems | Notes |
|---|---|---|---|
| **Amazon EC2** | Virtual servers you rent by the second | APP | One instance alone is a single point of failure. It needs Auto Scaling and a load balancer around it to meet the Must-haves. |
| **EC2 Auto Scaling** | Keeps a group of EC2 instances at the right size: replaces unhealthy ones, adds or removes them by a metric (such as CPU), and spreads them across AZs | APP | It's what makes "Ready for Ramadan" and "any server can be replaced" automatic. |
| **AWS Elastic Beanstalk** | A managed platform: you upload the Python app and it creates the EC2 instances, Auto Scaling and load balancer for you | APP, ENTRY | Less to set up, less direct control. It can also create a database, but tying the DB's lifecycle to the app environment is risky. |
| **Amazon Lightsail** | Simple virtual servers at a fixed monthly price, with optional load balancer and managed DB | APP (partly) | Easy and cheap, but **no automatic scaling**, so it can't meet "Ready for Ramadan" alone. |
| **AWS Lambda** | Runs a function on an event, paying per call, with no server | GENAI, ALERTS, side tasks | Running the whole Flask store on it would mean changing how the app is packaged, and API Gateway isn't on the menu. A natural fit for small separate tools. |

## Networking

| Service | What it is | Problems | Notes |
|---|---|---|---|
| **Amazon VPC** (subnets, security groups) | Your private network in AWS. **Public subnets** are reachable from the internet and **private subnets** aren't. **Security groups** are per-resource firewalls ("only the app may reach the DB on port 3306"). | DB, SECRETS (security), APP | The core of "database cannot be reached from the internet" and "no open remote login". You create subnets in 2 or more AZs. |
| **Elastic Load Balancing** (Application Load Balancer, ALB) | One public entry point that spreads requests across healthy app servers and stops sending traffic to failed ones (health checks) | ENTRY, APP | It's what keeps the store up when the judge stops a server. HTTPS on the ALB needs a certificate, and ACM isn't on the menu, so check with the organizers. |
| **Amazon CloudFront** | A content delivery network (CDN): caches content at edge locations worldwide, close to customers | PHOTOS, ENTRY | Makes photos fast in Indonesia, Turkey and elsewhere. It gives **HTTPS for free** on its `*.cloudfront.net` address. It can sit in front of S3 and/or the load balancer. |

## Storage

| Service | What it is | Problems | Notes |
|---|---|---|---|
| **Amazon S3** | Object storage for files, very durable (copies across AZs), pay per GB | PHOTOS, BACKUP, MOVE | The app reads photos from `IMAGE_BASE_URL`, so photos can move here **without code changes**. Also useful for storing exports and scripts. |
| **Amazon EBS** | A virtual hard disk attached to **one** EC2 instance in **one** AZ | APP (server's own disk) | Every EC2 instance has one. Not a good home for shared photos, because it's tied to a single server and AZ. |
| **Amazon EFS** | A shared network folder that many EC2 instances in several AZs can mount at once | PHOTOS | Works with the app's local-folder mode (`IMAGE_DIR`). It costs more than S3 per GB and doesn't make photos fast abroad by itself. |

## Databases

| Service | What it is | Problems | Notes |
|---|---|---|---|
| **Amazon RDS for MySQL** | Managed MySQL: AWS handles installation, patching and backups. **Multi-AZ** keeps a standby copy in another AZ and fails over automatically. **Automated backups** run daily, with point-in-time restore. | DB, BACKUP | Same engine as today (MySQL 8), so no code change. It can live in private subnets. |
| **Amazon DynamoDB** | A NoSQL key-value database, serverless | none for the store | The store uses SQL queries and multi-table transactions, so using it would mean **rewriting the store**, which isn't allowed. A typical "Why not X?" question. |

## Migration

| Service | What it is | Problems | Notes |
|---|---|---|---|
| **AWS DMS** | Copies a database from a source to AWS and can keep replicating changes until you switch over (minimal downtime) | MOVE | Strong for a live cutover story (7 Rs, stretch goal). The data is tiny (`store.sql` is 16 KB), so a one-off load (`load_data.py`) is the simpler alternative. |
| **AWS Snowball** | A physical device shipped to you for terabytes of data | MOVE (discussion only) | Massive overkill for a 16 KB database. Mainly useful as a "rejected, and why" row. |

## Security and identity

| Service | What it is | Problems | Notes |
|---|---|---|---|
| **AWS IAM** | Who can do what in AWS. **Roles** give servers or functions permissions without any access keys. | SECRETS, security | An EC2 instance role is the standard way to keep "no keys in code". It's also how you show least privilege. |
| **Systems Manager Session Manager** | Terminal access to a server through the AWS console, with no SSH port open and no SSH keys | security | Directly meets "no server is open to remote login from anywhere". |
| **Systems Manager Parameter Store** | Central storage for settings. **SecureString** values are encrypted. | SECRETS | One place for `DB_PASSWORD`, `SECRET_KEY` and `ADMIN_PASSWORD`, so every server gets **the same** `SECRET_KEY` (the README requires this, or carts break). |

## Monitoring and alerts

| Service | What it is | Problems | Notes |
|---|---|---|---|
| **Amazon CloudWatch** | Metrics, logs and **alarms** for every service | ALERTS, APP | Its metrics drive Auto Scaling, and its alarms detect "store down". |
| **Amazon SNS** | Sends notifications (email, SMS) to subscribers, pay per message | ALERTS | CloudWatch alarm → SNS → email to Khalid. Also usable for order emails. |

## Cost

| Service | What it is | Problems | Notes |
|---|---|---|---|
| **AWS Pricing Calculator** | Estimates monthly and yearly cost before building | COST | Required by the brief (submit the link). |
| **AWS Budgets** | A spending limit with email alerts | COST, ALERTS | Meets "email when spending passes a limit". |
| **AWS Cost Explorer** | Charts of actual spending after deployment | COST | Useful on build day, less so in Phase 1. |

## Generative AI

| Service | What it is | Problems | Notes |
|---|---|---|---|
| **Amazon Bedrock** | Calls foundation models (Claude, Llama, Amazon Nova and others) through an API, with no servers | GENAI | Optional bonus. The store already shows rows from `product_descriptions` per language, so the AI only has to fill that table. Model availability varies by Region. |

---

## Not on the menu (blocked), so watch out

| Missing | Why it matters |
|---|---|
| Route 53 | No custom domain. You use AWS-provided addresses. |
| ACM (certificates) | HTTPS on the load balancer is harder. CloudFront's default certificate is the usual workaround. |
| Secrets Manager | Use Parameter Store SecureString instead. |
| SES | No dedicated email service. Email goes through SNS. |
| CloudFormation / CDK | Not listed. Confirm with the organizers whether infrastructure-as-code tooling is allowed. Otherwise, deployment scripts mean AWS CLI or bash. |
| API Gateway | Limits running the store on Lambda. |

## Problem → candidate services

| Problem | Candidates on the menu |
|---|---|
| APP | EC2 + Auto Scaling, Elastic Beanstalk, Lightsail (no autoscaling), Lambda (awkward) |
| DB | RDS MySQL, DynamoDB (rewrite required) |
| PHOTOS | S3, EFS, EBS (unsuitable), with CloudFront for speed |
| SECRETS | Parameter Store, IAM roles |
| ENTRY | ELB, CloudFront |
| BACKUP | RDS automated backups, S3 |
| ALERTS | CloudWatch + SNS, Budgets |
| COST | Pricing Calculator, Budgets, Cost Explorer |
| MOVE | DMS, `load_data.py` / mysqldump, Snowball (discussion only) |
| GENAI | Bedrock (+ Lambda) |
