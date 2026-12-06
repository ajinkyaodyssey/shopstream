"""Fill the orders database with repeatable fake data.

Run from the repo root (orders-db must be running):
    python tools/seed_orders.py
"""
import os
import random
from decimal import Decimal

import psycopg
from faker import Faker

DATABASE_URL = os.getenv(
    "ORDERS_DATABASE_URL", "postgresql://shop:shop@localhost:5433/orders"
)
ORDER_COUNT = 1000
STATUSES = ["CREATED", "PAID", "SHIPPED", "DELIVERED", "CANCELLED"]

# Product id -> price. Copied from the inventory seed data.
# Decimal (not float) because this is money.
PRODUCT_PRICES = {
    1: Decimal("799.00"),
    2: Decimal("3499.00"),
    3: Decimal("299.00"),
    4: Decimal("1299.00"),
    5: Decimal("2199.00"),
}


def main():
    fake = Faker()
    Faker.seed(42)       # same fake data on every run
    random.seed(42)      # same random choices on every run
    usernames = ["alice", "bob"] + [fake.user_name() for _ in range(40)]

    with psycopg.connect(DATABASE_URL) as conn:
        with conn.cursor() as cur:
            # Start clean, so running the script twice gives the same result.
            cur.execute("TRUNCATE payments, order_items, orders RESTART IDENTITY")

            for _ in range(ORDER_COUNT):
                status = random.choice(STATUSES)
                created_at = fake.date_time_between(start_date="-90d", end_date="now")

                # 1 to 4 different products per order, quantity 1 to 10 each
                product_ids = random.sample(list(PRODUCT_PRICES), random.randint(1, 4))
                lines = []
                total = Decimal("0.00")
                for product_id in product_ids:
                    quantity = random.randint(1, 10)
                    price = PRODUCT_PRICES[product_id]
                    lines.append((product_id, quantity, price))
                    total = total + quantity * price

                cur.execute(
                    "INSERT INTO orders (customer_username, status, total, created_at) "
                    "VALUES (%s, %s, %s, %s) RETURNING id",
                    (random.choice(usernames), status, total, created_at),
                )
                order_id = cur.fetchone()[0]

                for product_id, quantity, price in lines:
                    cur.execute(
                        "INSERT INTO order_items (order_id, product_id, quantity, unit_price) "
                        "VALUES (%s, %s, %s, %s)",
                        (order_id, product_id, quantity, price),
                    )

                # Orders that were paid or later have one successful payment.
                if status in ("PAID", "SHIPPED", "DELIVERED"):
                    cur.execute(
                        "INSERT INTO payments (order_id, amount, status, created_at) "
                        "VALUES (%s, %s, 'SUCCESS', %s)",
                        (order_id, total, created_at),
                    )

            # ---- Problems planted ON PURPOSE, for Day 9 to find ----
            # 3 PAID orders lose their payment
            cur.execute("SELECT id FROM orders WHERE status = 'PAID' ORDER BY id LIMIT 3")
            paid_ids = [row[0] for row in cur.fetchall()]
            cur.execute("DELETE FROM payments WHERE order_id = ANY(%s)", (paid_ids,))
            # 3 orders whose total no longer matches their items
            cur.execute("UPDATE orders SET total = total + 10 WHERE id IN (7, 77, 777)")

            for table in ("orders", "order_items", "payments"):
                cur.execute(f"SELECT count(*) FROM {table}")
                print(table, cur.fetchone()[0])
    print("planted: 3 PAID orders without payment (ids %s), 3 wrong totals (7, 77, 777)" % paid_ids)


if __name__ == "__main__":
    main()