"""Build olist.db (SQLite) from the CSVs in data/.

Usage: python build_database.py
The CSVs are the real Olist Brazilian E-Commerce dataset files
(orders, order_items, customers, products, payments, reviews and the
category translation table). Geolocation/sellers are not loaded.
"""
import csv
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
DB_PATH = ROOT / "olist.db"

TABLES = {
    "orders": ("olist_orders_dataset.csv", """
        order_id TEXT PRIMARY KEY, customer_id TEXT, order_status TEXT,
        order_purchase_timestamp TEXT, order_approved_at TEXT,
        order_delivered_carrier_date TEXT, order_delivered_customer_date TEXT,
        order_estimated_delivery_date TEXT"""),
    "order_items": ("olist_order_items_dataset.csv", """
        order_id TEXT, order_item_id INTEGER, product_id TEXT, seller_id TEXT,
        shipping_limit_date TEXT, price REAL, freight_value REAL"""),
    "customers": ("olist_customers_dataset.csv", """
        customer_id TEXT PRIMARY KEY, customer_unique_id TEXT,
        customer_zip_code_prefix TEXT, customer_city TEXT, customer_state TEXT"""),
    "products": ("olist_products_dataset.csv", """
        product_id TEXT PRIMARY KEY, product_category_name TEXT,
        product_name_lenght INTEGER, product_description_lenght INTEGER,
        product_photos_qty INTEGER, product_weight_g REAL,
        product_length_cm REAL, product_height_cm REAL, product_width_cm REAL"""),
    "payments": ("olist_order_payments_dataset.csv", """
        order_id TEXT, payment_sequential INTEGER, payment_type TEXT,
        payment_installments INTEGER, payment_value REAL"""),
    "reviews": ("olist_order_reviews_dataset.csv", """
        review_id TEXT, order_id TEXT, review_score INTEGER,
        review_comment_title TEXT, review_comment_message TEXT,
        review_creation_date TEXT, review_answer_timestamp TEXT"""),
    "category_translation": ("product_category_name_translation.csv", """
        product_category_name TEXT PRIMARY KEY,
        product_category_name_english TEXT"""),
}

INDEXES = [
    "CREATE INDEX idx_orders_customer ON orders(customer_id)",
    "CREATE INDEX idx_orders_status ON orders(order_status)",
    "CREATE INDEX idx_items_order ON order_items(order_id)",
    "CREATE INDEX idx_items_product ON order_items(product_id)",
    "CREATE INDEX idx_payments_order ON payments(order_id)",
    "CREATE INDEX idx_reviews_order ON reviews(order_id)",
    "CREATE INDEX idx_customers_unique ON customers(customer_unique_id)",
]


def main():
    if DB_PATH.exists():
        DB_PATH.unlink()
    conn = sqlite3.connect(DB_PATH)
    for table, (filename, schema) in TABLES.items():
        conn.execute(f"CREATE TABLE {table} ({schema})")
        with open(DATA / filename, newline="", encoding="utf-8-sig") as fh:
            reader = csv.reader(fh)
            header = next(reader)
            rows = [[v if v != "" else None for v in row] for row in reader]
        placeholders = ",".join("?" * len(header))
        conn.executemany(f"INSERT INTO {table} VALUES ({placeholders})", rows)
        print(f"{table}: {len(rows):,} rows")
    for idx in INDEXES:
        conn.execute(idx)
    conn.commit()
    conn.close()
    print(f"Built {DB_PATH} ({DB_PATH.stat().st_size / 1e6:.1f} MB)")


if __name__ == "__main__":
    main()
