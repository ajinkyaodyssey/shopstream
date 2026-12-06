# WRITE
"""Day 8 (stretch): the database itself rejects bad data."""
import os
import psycopg
import pytest

ORDERS_DB_URL = os.getenv("ORDERS_DATABASE_URL", "postgresql://shop:shop@localhost:5433/orders")


@pytest.fixture
def db():
    conn = psycopg.connect(ORDERS_DB_URL)
    yield conn
    conn.rollback()     # undo everything the test did, so no junk is left
    conn.close()


def create_order(db):
    """Insert a valid order and return its id."""
    row = db.execute("INSERT INTO orders (customer_username, total) VALUES ('test-user',100) RETURNING id"
    ).fetchone()
    return row[0]


def test_new_order_defaults_to_created(db):
    row = db.execute(
        "INSERT INTO orders (customer_username, total) VALUES ('test-user', 100) RETURNING status"
    ).fetchone()
    assert row[0] == "CREATED"


def test_unknown_status_is_rejected(db):
    with pytest.raises(psycopg.errors.CheckViolation):
        db.execute(
            "INSERT INTO orders (customer_username, status, total) VALUES ('test-user', 'WRONG', 100)"
        )


def test_item_for_missing_order_is_rejected(db):
    with pytest.raises(psycopg.errors.ForeignKeyViolation):
        db.execute(
            "INSERT INTO order_items "
            "(order_id, product_id, quantity, unit_price) "
            "VALUES (%s, %s, %s, %s)",
            (999999, 1, 1, 10)
        )
     

def test_quantity_above_ten_is_rejected(db):
    order_id = create_order(db)
    with pytest.raises(psycopg.errors.CheckViolation):
        db.execute(
            "INSERT INTO order_items "
            "(order_id, product_id, quantity, unit_price) "
            "VALUES (%s, %s, %s, %s)",
            (order_id, 1, 11, 10)
        )