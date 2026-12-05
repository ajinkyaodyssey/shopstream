# WRITE

"""Day 6 (stretch): pagination, filter and sort tests for GET /products."""
import os

import httpx
import pytest

BASE_URL = os.getenv("INVENTORY_BASE_URL", "http://localhost:8001")


@pytest.fixture
def client():
    with httpx.Client(base_url=BASE_URL, timeout=10) as c:
        yield c


def ids(resp):
    return [p["id"] for p in resp.json()]


def test_default_page_is_ordered_by_id(client):
    resp = client.get("/products")
    assert resp.status_code == 200
    assert ids(resp) == sorted(ids(resp))


def test_limit_returns_at_most_n_items(client):
    resp = client.get("/products", params={"limit": 2})
    assert len(resp.json()) == 2


def test_consecutive_pages_do_not_overlap_or_skip(client):
    first = ids(client.get("/products", params={"limit": 2, "offset": 0}))
    second = ids(client.get("/products", params={"limit": 2, "offset": 2}))
    everything = ids(client.get("/products", params={"limit": 100}))
    assert first + second == everything[:4]


# TC-04: Invalid pagination values
@pytest.mark.parametrize("params", [
    pytest.param({"limit": 0}, id="limit-zero"),
    pytest.param({"limit": 101}, id="limit-over-maximum"),
    pytest.param({"limit": -1}, id="limit-negative"),
    pytest.param({"offset": -1}, id="offset-negative"),
    pytest.param({"limit": "abc"}, id="limit-invalid-type"),
])
def test_invalid_paging_values_are_rejected(client, params):
    resp = client.get("/products", params=params)
    assert resp.status_code == 422


# TC-05: Sort by price ascending
def test_sort_by_price_ascending(client):
    resp = client.get("/products", params={"sort": "price"})

    assert resp.status_code == 200

    prices = [p["price"] for p in resp.json()]
    assert prices == sorted(prices)


# TC-06: Sort by price descending
def test_sort_by_price_descending(client):
    resp = client.get("/products", params={"sort": "-price"})

    assert resp.status_code == 200

    prices = [p["price"] for p in resp.json()]
    assert prices == sorted(prices, reverse=True)


# TC-07: Unknown sort field
def test_unknown_sort_field_is_rejected(client):
    resp = client.get("/products", params={"sort": "color"})

    assert resp.status_code == 422


# TC-08: Filter by minimum price
def test_filter_returns_only_matching_products(client):
    resp = client.get("/products", params={"min_price": 1000})

    assert resp.status_code == 200

    items = resp.json()

    assert len(items) > 0
    assert all(item["price"] >= 1000 for item in items)