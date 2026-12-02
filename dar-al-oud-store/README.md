# Dar Al-Oud online store

Starter code for the **Manara Cloud Computing Hackathon** challenge *Dar Al-Oud Store Cloud Migration*.

*Dar Al-Oud* is a fictional family shop near Al-Masjid an-Nabawi in Madinah that sells oud, perfume and dates. This repo is its online store: customers browse products, add them to a cart and place an order, with payment collected on delivery. Your challenge is to move this store from the shop's office PC to AWS. The full challenge, requirements and judging are in the hackathon brief shared by your organizers.

You may change how the store is configured and deployed, but not rewrite the store itself.

> The business, its figures and its customers are fictional. Product photos are simple illustrations.

## How it runs today

Everything runs on one desktop PC in the back office:

| Part | Where it lives today |
| --- | --- |
| Store app (this repo) | Started by Khalid with `python app.py` |
| MySQL 8 database (`store`) | Installed on the same PC |
| Product photos (`images/`) | A folder on the PC's disk |
| Backups | `mysqldump` copied to a USB drive, weekly |

## What's in this repo

```
app.py              The Flask store (all routes)
templates/          HTML pages
static/style.css    Styling
images/             30 product photos (600x600 JPEG)
store.sql           Database export: 30 products, 60 past orders
load_data.py        Loads store.sql into a new, empty database
requirements.txt    Python packages
.env.example        Every setting the app reads
docker-compose.yml  Optional: a local MySQL for development
```

## Run it locally

Requirements: Python 3.10 or newer, and MySQL 8 (or Docker to run one).

1. Start a database with the store data loaded. With Docker:

   ```bash
   docker compose up -d
   ```

   Without Docker, create an empty database and a user on your MySQL server, then load the data (see the next section).

2. Install the Python packages:

   ```bash
   python3 -m venv .venv
   source .venv/bin/activate        # Windows: .venv\Scripts\activate
   pip install -r requirements.txt
   ```

3. Set the settings. Copy `.env.example` to `.env`, edit it, then load it into your shell:

   ```bash
   cp .env.example .env
   set -a; source .env; set +a
   ```

4. Start the store:

   ```bash
   python app.py                                   # development server
   gunicorn -w 2 -b 0.0.0.0:8000 app:app           # production server (Linux/macOS)
   ```

5. Open http://localhost:8000

## Loading the data into a new database

`store.sql` drops and recreates the store tables, so load it **once**, into an empty database. Use either the `mysql` command:

```bash
mysql -u <user> -p store < store.sql
```

or the included Python loader, which reads the same settings as the app. Use a database user that can create tables:

```bash
python load_data.py --yes
```

## Settings

The app reads all settings from environment variables, so it can run anywhere without code changes.

| Variable | Default | What it does |
| --- | --- | --- |
| `DB_HOST` | `localhost` | MySQL server address |
| `DB_PORT` | `3306` | MySQL port |
| `DB_USER` | `store` | MySQL user |
| `DB_PASSWORD` | (empty) | MySQL password |
| `DB_NAME` | `store` | Database name |
| `DB_SSL_CA` | (empty) | Path to a CA certificate file. The connection is encrypted whenever the database supports TLS; set this to also verify the database server's certificate |
| `IMAGE_BASE_URL` | `/images` | Base URL for product photos. The default serves them from the local `images/` folder |
| `IMAGE_DIR` | `./images` | Folder used when photos are served locally |
| `SECRET_KEY` | random at startup | Signs the cart cookie. Must be set, and identical everywhere the store runs, or carts get lost |
| `ADMIN_PASSWORD` | (empty) | Enables `/admin/orders`. Empty means the page is switched off |
| `PORT` | `8000` | Port for the development server |

The store needs only `SELECT`, `INSERT`, `UPDATE` and `DELETE` on the `store` database. Creating tables (loading the data) needs more.

## Pages

| URL | Purpose |
| --- | --- |
| `/` | Product catalog, filter by category |
| `/product/<id>` | Product details and "Add to cart" |
| `/cart` | Cart |
| `/checkout` | Customer details and "Place order" |
| `/order/<id>` | Order confirmation (only for the customer who placed it) |
| `/lang/<code>` | Chooses the language for product descriptions, such as `id` or `tr` |
| `/admin/orders` | Latest 50 orders and total revenue (password protected) |
| `/health` | Returns `{"status": "ok"}` if the app is running. Does not check the database |
| `/images/<file>` | Product photos, when served locally |

The footer of every page shows which server answered the request.

## Database

Four tables, all InnoDB with `utf8mb4`:

- `products`: catalog, price in SAR and stock
- `orders`: one row per order
- `order_items`: the products in each order
- `product_descriptions`: optional product descriptions in other languages (empty to start)

Placing an order reduces stock and writes the order in a single transaction. If the database cannot be reached, customers see a "We'll be right back" page (HTTP 503) instead of an error.

## Product descriptions in other languages

Many customers order from abroad. The store can show each product's description in the customer's language, with no code change: add rows to `product_descriptions`.

| Column | Type | Example |
| --- | --- | --- |
| `product_id` | INT, the product's `id` | `16` |
| `lang` | Language code | `id`, `tr`, `ur`, `ar`, `ms`, `bn`, `fr` |
| `description` | Text | `Kurma Ajwa lembut dan gelap dari kebun di Madinah.` |

```sql
INSERT INTO product_descriptions (product_id, lang, description)
VALUES (16, 'id', 'Kurma Ajwa lembut dan gelap dari kebun di Madinah.');
```

As soon as the table has rows, product pages show a language switcher with English plus every language that has at least one description. A product without a description in the chosen language falls back to English. While the table is empty, nothing changes.
