# COPY + READ
"""Day 6: test design for POST /products (EP, BVA) automated with parametrize.   

Run (inventory-service must be running on port 8001):
    pytest tests/test_inventory_create.py -v
"""
import os

import httpx
import pytest

BASE_URL = os.getenv("INVENTORY_BASE_URL", "http://localhost:8001")


# ---------- fixtures ----------
@pytest.fixture
def client():
    with httpx.Client(base_url=BASE_URL, timeout=10) as c:
        yield c


@pytest.fixture
def cleanup(client):
    """A list a test can add product ids to; everything in it is deleted afterwards."""
    created_ids = []
    yield created_ids                      # the test runs here
    for product_id in created_ids:         # runs after the test, pass or fail
        client.delete(f"/products/{product_id}")


# ---------- helper: change ONE thing at a time ----------
MISSING = object()                         # marker meaning "leave this field out"
VALID = {"name": "Desk Lamp", "price": 899, "stock": 40}


def body(**changes):
    """Start from a valid body, then change or remove fields."""
    result = dict(VALID)
    for field, value in changes.items():
        if value is MISSING:
            result.pop(field, None)
        else:
            result[field] = value
    return result

# Write
CASES = [
    # --- valid partitions and boundaries ---
    pytest.param(body(), 201, id="valid-typical"),
    pytest.param(body(price=0.01), 201, id="price-min-valid-0.01"),
    pytest.param(body(stock=0), 201, id="stock-min-valid-0"),
    pytest.param(body(name="A"), 201, id="name-min-length-1"),
    # --- invalid, just outside a boundary ---
    pytest.param(body(price=0), 422, id="price-zero"),
    pytest.param(body(price=-1), 422, id="price-negative"),
    pytest.param(body(stock=-1), 422, id="stock-negative"),
    pytest.param(body(name=""), 422, id="name-empty"),
    pytest.param(body(name=MISSING), 422, id="name-missing"),
    pytest.param(body(price=MISSING), 422, id="price-missing"),
    pytest.param(body(price="abc"), 422, id="price-wrong-type"),
    pytest.param(body(stock=5.5), 422, id="stock-not-integer"),
    pytest.param(body(price=0.001), 422, id="price-below-one-cent",
                 marks=pytest.mark.xfail(strict=True, reason="BUG-1: 0.001 accepted, stored as 0.00")),
    pytest.param(body(price=100000000), 422, id="price-over-column-limit",
                 marks=pytest.mark.xfail(strict=True, reason="BUG-2: price above 99999999.99 gives 500")),
    pytest.param(body(stock=2147483648), 422, id="stock-over-int-limit",
                 marks=pytest.mark.xfail(strict=True, reason="BUG-3: stock above 2147483647 gives 500")),
]

@pytest.mark.parametrize("payload, expected_status", CASES)
def test_create_product_validation(client, cleanup, payload, expected_status):
    resp = client.post("/products", json=payload)
    if resp.status_code == 201:
        cleanup.append(resp.json()["id"])          # always clean up what we created
    assert resp.status_code == expected_status