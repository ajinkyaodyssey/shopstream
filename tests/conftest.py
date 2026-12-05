"""The 'kitchen prep': fixtures every test file can use."""
import os

import pytest

from support.api_client import ApiClient
from support.factories import make_product

BASE_URL = os.getenv("INVENTORY_BASE_URL", "http://localhost:8001")


@pytest.fixture(scope="session")
def api():
    """ONE client shared by the whole run (cheap to share, nothing to isolate)."""
    client = ApiClient(BASE_URL)
    yield client            # tests run here
    client.close()          # runs once, at the very end


@pytest.fixture
def new_product(api):
    """A fresh product for ONE test, deleted afterwards (data stays isolated)."""
    response = api.create_product(make_product())
    assert response.status_code == 201, response.text
    product = response.json()
    yield product                         # the test uses it here
    api.delete_product(product["id"])     # cleanup, even if the test failed


@pytest.fixture
def cleanup(api):
    """A list a test fills with ids it created; they are deleted afterwards."""
    created_ids = []
    yield created_ids
    for product_id in created_ids:
        api.delete_product(product_id)