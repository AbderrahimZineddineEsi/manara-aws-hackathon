# Phase 2 requirements by tier

Source: the problem statement, "Phase 2: Build and judging day". The requirements say **what** the migrated store must do, not **how**. Finish every Must-have before moving on. Should-haves and Stretch goals earn points only when the Must-haves work.

## Rules and constraints (what's prohibited)

Source: the problem statement, "Service menu and rules".

| Rule | Exact wording / detail |
|---|---|
| **Allowed services only** | "Every service below is enabled in your sandbox account; anything else is blocked." Allowed: EC2, EC2 Auto Scaling, Elastic Beanstalk, Lightsail, Lambda, VPC (subnets, security groups), Elastic Load Balancing, CloudFront, S3, EBS, EFS, RDS (MySQL), DynamoDB, DMS, Snowball (discussion only, can't be ordered), IAM, Systems Manager (Session Manager, Parameter Store), CloudWatch, SNS, Pricing Calculator, Budgets, Cost Explorer, Bedrock (optional bonus only). So **not** allowed include: Route 53, ACM, Secrets Manager, SES, CloudFormation/CDK, API Gateway, Aurora. |
| **One Region** | "Work only in the Region your organizers assign." |
| **Small sizes only** | "Only small instance sizes are allowed." **"Small" isn't defined** in the brief (open question for the organizers). |
| **No access keys in code** | "Never put AWS access keys in your code or in GitHub." (Also Must-have #6: no access keys or passwords in code.) |
| **No rewrite** | "You may change the store's configuration and deployment, but not rewrite the store itself." |
| **Team and mentors** | Teams of 3 to 4. Mentors ask questions and point in a direction; they don't design or build. |
| **Hint cards** (Phase 2) | Stuck for more than 20 minutes? Ask for a hint card; each costs 2 points. |
| **Failure test must be live** (Phase 2) | Other parts can fall back with a small penalty, but the failure test must be live. |

## Must-have (required)

| # | Requirement | Detail from the brief |
|---|---|---|
| 1 | **Live on AWS** | Customers can browse products and place an order through a public link. All 30 products and the existing orders are there. |
| 2 | **No single point of failure** | If one server, or one whole data center, stops working, the store keeps taking orders. Demoed live by stopping a server. |
| 3 | **Ready for Ramadan** | During a peak (10x normal visitors), capacity is added automatically, and removed again afterwards so the shop stops paying for it. |
| 4 | **Nothing lost when a server dies** | Any server can be replaced at any time without losing orders or product photos. |
| 5 | **Automatic backups** | The database is backed up every day with no human action, and can be restored to an earlier point in time. |
| 6 | **Secure by default** | The database cannot be reached from the internet and only the store can talk to it. No server is open to remote login from anywhere. No access keys or passwords appear in code. |
| 7 | **Business case** | A yearly cost comparison of today's setup against your AWS setup, using the AWS Pricing Calculator, plus an architecture diagram and a decision record. |

## Should-have

| # | Requirement |
|---|---|
| 1 | The store is served over HTTPS. |
| 2 | Your cost estimate compares two pricing options for the always-on part (for example On-Demand against a 1-year Savings Plan). |
| 3 | Khalid gets an email automatically when the store goes down or when spending passes a limit. |
| 4 | Product photos load quickly for customers abroad. |

## Stretch goals

| # | Requirement |
|---|---|
| 1 | **Migration plan**: which of the 7 migration strategies ("7 Rs") you followed, and how you would switch customers over with minimal downtime. |
| 2 | **Disaster recovery plan**: what happens if the whole Region fails, with your target recovery time. |
| 3 | **Load test** that shows the store adding capacity on its own. |
| 4 | **Order email**: Abu Khalid receives an email for every new order. |
| 5 | **GenAI bonus** (optional): a separate small tool, for example a Lambda function, that uses Amazon Bedrock to write product descriptions in customers' languages and saves them to the database, without changing the store's code. |

## How they're scored

| Tier | Where the points are |
|---|---|
| Must-have | Spread across Working migration (25), Architecture (30), Security (15) and Business case (15). |
| Should-have and Stretch | **Extra features: 10 points** in total, "including the optional GenAI bonus". |

Hint cards (Phase 2) cost 2 points each.
