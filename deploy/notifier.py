"""Dar Al-Oud order email notifier (Stretch Goal #4, docs/decisions.md §28).

Runs as a second process on every Elastic Beanstalk app server via Procfile:
    notifier: python notifier.py

Every 60 seconds:
  1. Connects as least-privilege MySQL user `notifier` with wait_timeout=120.
  2. Finds orders that do not yet have a row in `notified_orders` (oldest first).
  3. Per order inside one transaction:
       INSERT INTO notified_orders (PK = order_id) -> SNS Publish -> COMMIT.
     - Primary key guarantees only ONE server sends each order.
     - Duplicate-key error (1062) means another server already sent it -> skip.
     - Failure before commit rolls back -> next cycle retries (zero missed orders).
"""
import logging
import os
import sys
import time

import boto3
from botocore.config import Config
import pymysql

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s [notifier] %(message)s")
log = logging.getLogger("dar-al-oud-notifier")

DB_HOST = os.environ["DB_HOST"]
DB_PORT = int(os.environ.get("DB_PORT", "3306"))
DB_NAME = os.environ.get("DB_NAME", "store")
DB_USER = os.environ.get("NOTIFIER_DB_USER", "notifier")
DB_PASSWORD = os.environ["NOTIFIER_DB_PASSWORD"]
AWS_REGION = os.environ.get("AWS_REGION", "us-east-1")
ORDERS_TOPIC_ARN = os.environ["ORDERS_TOPIC_ARN"]
POLL_SECONDS = int(os.environ.get("NOTIFIER_POLL_SECONDS", "60"))

sns = boto3.client(
    "sns",
    region_name=AWS_REGION,
    config=Config(connect_timeout=5, read_timeout=10, retries={"max_attempts": 2}),
)


def connect_db():
    conn = pymysql.connect(
        host=DB_HOST,
        port=DB_PORT,
        user=DB_USER,
        password=DB_PASSWORD,
        database=DB_NAME,
        charset="utf8mb4",
        cursorclass=pymysql.cursors.DictCursor,
        connect_timeout=5,
        read_timeout=15,
        write_timeout=15,
        autocommit=False,
    )
    with conn.cursor() as cur:
        cur.execute("SET SESSION wait_timeout = 120")
    conn.commit()
    return conn


def format_email(order, items):
    subject = f"Dar Al-Oud: New Order #{order['id']} ({order['total_sar']} SAR - {order['country']})"
    lines = [
        f"Assalamu Alaikum Abu Khalid,",
        "",
        f"A new order was placed on Dar Al-Oud:",
        f"  Order #:  {order['id']}",
        f"  Customer: {order['customer_name']}",
        f"  Country:  {order['country']}",
        f"  Total:    {order['total_sar']} SAR",
        f"  Time UTC: {order['created_at']}",
        "",
        "Items:",
    ]
    for it in items:
        lines.append(f"  - {it['quantity']} x {it['name']} ({it['unit_price_sar']} SAR)")
    lines.append("")
    lines.append("View all orders in the admin page.")
    return subject[:99], "\n".join(lines)


def poll_once():
    conn = connect_db()
    sent_count = 0
    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT o.id, o.customer_name, o.country, o.total_sar, o.created_at
                FROM orders o
                LEFT JOIN notified_orders n ON n.order_id = o.id
                WHERE n.order_id IS NULL
                ORDER BY o.id ASC
                """
            )
            pending = cur.fetchall()
        conn.commit()

        for order in pending:
            oid = order["id"]
            try:
                with conn.cursor() as cur:
                    cur.execute(
                        "INSERT INTO notified_orders (order_id, sent_at) VALUES (%s, NOW())",
                        (oid,),
                    )
                    cur.execute(
                        """
                        SELECT oi.quantity, oi.unit_price_sar, p.name
                        FROM order_items oi
                        JOIN products p ON p.id = oi.product_id
                        WHERE oi.order_id = %s
                        ORDER BY oi.id ASC
                        """,
                        (oid,),
                    )
                    items = cur.fetchall()

                subject, body = format_email(order, items)
                sns.publish(TopicArn=ORDERS_TOPIC_ARN, Subject=subject, Message=body)
                conn.commit()
                sent_count += 1
                log.info("Emailed order #%s (%s SAR, %s)", oid, order["total_sar"], order["country"])
            except pymysql.err.IntegrityError as exc:
                conn.rollback()
                if exc.args and exc.args[0] == 1062:
                    log.info("Order #%s already claimed by another server; skipped.", oid)
                else:
                    log.error("IntegrityError on order #%s: %s", oid, exc)
            except pymysql.err.OperationalError as exc:
                conn.rollback()
                log.warning("OperationalError (lock/failover) on order #%s: %s", oid, exc)
            except Exception as exc:
                conn.rollback()
                log.error("Failed sending order #%s (rolled back for retry): %s", oid, exc)
    finally:
        conn.close()
    return sent_count


def main():
    once = "--once" in sys.argv
    log.info("Order notifier started (poll=%ss, topic=%s)", POLL_SECONDS, ORDERS_TOPIC_ARN)
    while True:
        try:
            poll_once()
        except Exception as exc:
            log.error("Poll cycle error (will retry next cycle): %s", exc)
        if once:
            break
        time.sleep(POLL_SECONDS)


if __name__ == "__main__":
    main()
