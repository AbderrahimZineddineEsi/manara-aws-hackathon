"""One-time RDS initialization script (run via AWS Systems Manager Session Manager).

1. Loads store.sql (30 products, 60 orders) via load_data.py --yes using the RDS admin user.
2. Creates notified_orders (seeded with all existing orders before granting notifier),
   the privacy-preserving adviser_orders view (no customer_name/email), and adviser_reports.
3. Fetches app passwords from SSM Parameter Store and creates least-privilege MySQL users:
   - store:    SELECT/INSERT/UPDATE/DELETE on the 4 store tables only
   - notifier: SELECT on orders/order_items/products + SELECT/INSERT on notified_orders
   - adviser:  SELECT on adviser_orders/order_items/products + SELECT/INSERT/UPDATE on adviser_reports
4. Verifies row counts and least-privilege isolation (adviser denied on raw orders table).
"""
import getpass
import os
import subprocess
import sys

import boto3
import pymysql

DB_HOST = os.environ.get("DB_HOST", "dar-al-oud-db.ce1iusmoqgxh.us-east-1.rds.amazonaws.com")
DB_PORT = int(os.environ.get("DB_PORT", "3306"))
DB_NAME = os.environ.get("DB_NAME", "store")
REGION = os.environ.get("AWS_REGION", "us-east-1")


def get_ssm_secret(ssm, name):
    return ssm.get_parameter(Name=name, WithDecryption=True)["Parameter"]["Value"]


def main():
    admin_pw = getpass.getpass("Enter RDS master (admin) password: ")
    if not admin_pw:
        sys.exit("Aborted: empty admin password.")

    # 1. Run the starter kit's load_data.py --yes unchanged
    env = os.environ.copy()
    env.update(
        DB_HOST=DB_HOST,
        DB_PORT=str(DB_PORT),
        DB_USER="admin",
        DB_PASSWORD=admin_pw,
        DB_NAME=DB_NAME,
    )
    print("\n[1/4] Running load_data.py --yes ...")
    subprocess.run([sys.executable, "load_data.py", "--yes"], env=env, check=True)

    # 2. Fetch least-privilege user passwords from Parameter Store
    print("[2/4] Fetching app user passwords from SSM Parameter Store ...")
    ssm = boto3.client("ssm", region_name=REGION)
    store_pw = get_ssm_secret(ssm, "/dar-al-oud/db-password")
    notifier_pw = get_ssm_secret(ssm, "/dar-al-oud/notifier-db-password")
    adviser_pw = get_ssm_secret(ssm, "/dar-al-oud/adviser-db-password")

    # 3. Create tables, view, seed notified_orders, and grant least-privilege users
    print("[3/4] Creating tables, view, seeded notified_orders, and least-privilege users ...")
    conn = pymysql.connect(
        host=DB_HOST,
        port=DB_PORT,
        user="admin",
        password=admin_pw,
        database=DB_NAME,
        charset="utf8mb4",
        autocommit=True,
    )
    try:
        with conn.cursor() as cur:
            # Order notifier table (decisions.md §28)
            cur.execute("""
                CREATE TABLE IF NOT EXISTS notified_orders (
                    order_id INT PRIMARY KEY,
                    sent_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
            """)
            # CRITICAL (§28): Seed existing 60 orders BEFORE granting notifier access
            cur.execute("""
                INSERT IGNORE INTO notified_orders (order_id, sent_at)
                SELECT id, NOW() FROM orders
            """)

            # Adviser privacy view — excludes customer_name and email (decisions.md §30)
            cur.execute("""
                CREATE OR REPLACE VIEW adviser_orders AS
                SELECT id, country, total_sar, status, created_at FROM orders
            """)

            # Adviser reports table (docs/genai-adviser.md §3)
            cur.execute("""
                CREATE TABLE IF NOT EXISTS adviser_reports (
                    week_start DATE PRIMARY KEY,
                    status VARCHAR(20) NOT NULL,
                    claimed_at DATETIME NOT NULL,
                    sent_at DATETIME NULL,
                    report_json JSON NULL
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
            """)

            # Least-privilege MySQL users
            users = [
                ("store", store_pw),
                ("notifier", notifier_pw),
                ("adviser", adviser_pw),
            ]
            for user, pw in users:
                cur.execute("CREATE USER IF NOT EXISTS %s@'%%' IDENTIFIED BY %s", (user, pw))
                cur.execute("ALTER USER %s@'%%' IDENTIFIED BY %s", (user, pw))

            # Store app user: CRUD on the 4 store tables only (no DDL, no ops tables)
            for tbl in ("products", "orders", "order_items", "product_descriptions"):
                cur.execute(f"GRANT SELECT, INSERT, UPDATE, DELETE ON `{DB_NAME}`.`{tbl}` TO 'store'@'%'")

            # Order notifier user: read orders/items/products + read/insert notified_orders only
            for tbl in ("orders", "order_items", "products"):
                cur.execute(f"GRANT SELECT ON `{DB_NAME}`.`{tbl}` TO 'notifier'@'%'")
            cur.execute(f"GRANT SELECT, INSERT ON `{DB_NAME}`.`notified_orders` TO 'notifier'@'%'")

            # AI adviser user: read view (no PII) + items/products + manage adviser_reports only
            for tbl in ("adviser_orders", "order_items", "products"):
                cur.execute(f"GRANT SELECT ON `{DB_NAME}`.`{tbl}` TO 'adviser'@'%'")
            cur.execute(f"GRANT SELECT, INSERT, UPDATE ON `{DB_NAME}`.`adviser_reports` TO 'adviser'@'%'")

            cur.execute("FLUSH PRIVILEGES")

            cur.execute("SELECT COUNT(*) FROM products")
            n_products = cur.fetchone()[0]
            cur.execute("SELECT COUNT(*) FROM orders")
            n_orders = cur.fetchone()[0]
            cur.execute("SELECT COUNT(*) FROM notified_orders")
            n_seeded = cur.fetchone()[0]
            print(f"    Counts -> products={n_products}, orders={n_orders}, notified_orders(seeded)={n_seeded}")
    finally:
        conn.close()

    # 4. Verify least-privilege isolation
    print("[4/4] Verifying least-privilege DB isolation ...")
    c_store = pymysql.connect(host=DB_HOST, port=DB_PORT, user="store", password=store_pw, database=DB_NAME)
    with c_store.cursor() as cur:
        cur.execute("SELECT COUNT(*) FROM products")
        assert cur.fetchone()[0] == 30
    c_store.close()
    print("    OK: 'store' user reads 30 products.")

    c_adv = pymysql.connect(host=DB_HOST, port=DB_PORT, user="adviser", password=adviser_pw, database=DB_NAME)
    with c_adv.cursor() as cur:
        cur.execute("SELECT COUNT(*) FROM adviser_orders")
        assert cur.fetchone()[0] == 60
        try:
            cur.execute("SELECT customer_name FROM orders LIMIT 1")
            raise RuntimeError("SECURITY FAIL: adviser could read orders.customer_name!")
        except pymysql.err.OperationalError:
            print("    OK: 'adviser' user blocked from raw orders table (PII protected) and reads adviser_orders view.")
    c_adv.close()

    print("\nALL DONE! Database loaded and least-privilege users verified.")


if __name__ == "__main__":
    main()
