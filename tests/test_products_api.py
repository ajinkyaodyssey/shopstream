"""Day 7: inventory API tests, written on top of the framework layers."""
import pytest

from support.factories import make_product
from support.schemas import assert_is_product


@pytest.mark.smoke
def test_health_is_ok(api):
    response = api.health()
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


@pytest.mark.smoke
@pytest.mark.regression
def test_create_product_returns_201_and_matches_schema(api, cleanup):
    body = make_product()
    response = api.create_product(body)
    assert response.status_code == 201
    cleanup.append(response.json()["id"])
    assert_is_product(response.json())
    assert response.json()["name"] == body["name"]


@pytest.mark.regression
def test_get_product_by_id(api, new_product):
    response = api.get_product(new_product["id"])
    assert response.status_code == 200
    assert response.json() == new_product


@pytest.mark.regression
def test_missing_product_gives_404(api):
    response = api.get_product(9999999999999)
    assert response.status_code == 404


@pytest.mark.regression
def test_patch_changes_only_one_field(api, new_product):
    response = api.get_product(new_product["id"])
    assert response.status_code == 200
    old_name = response.json()["name"]

    new_response = api.update_product(response.json()["id"], {"stock": 7})
    assert new_response.status_code == 200
    assert old_name == new_response.json()["name"]
    assert new_response.json()["stock"] == 7


@pytest.mark.regression
def test_put_replaces_every_field(api, new_product):

    # Prepare replacement data
    body = make_product(price=999, stock=3)

    # Send PUT request
    response = api.replace_product(new_product["id"], body)

    # Verify successful response
    assert response.status_code == 200

    # Get returned product details
    updated_product = response.json()

    # Verify all fields
    assert updated_product["id"] == new_product["id"]
    assert updated_product["name"] == body["name"]
    assert updated_product["price"] == 999
    assert updated_product["stock"] == 3


@pytest.mark.regression
def test_deleted_product_is_gone(api):
    # 1. Create a product
    body = make_product()  # using make_product because new_product will delete resource automatically in teardown (see its code)
    create_response = api.create_product(body)

    assert create_response.status_code == 201


@pytest.mark.regression
def test_deleted_product_is_gone(api, cleanup):
    # 1. Create a product
    body = make_product()
    create_response = api.create_product(body)
    assert create_response.status_code == 201

    # 2. Save product ID before deleting
    product_id = create_response.json()["id"]
    cleanup.append(product_id)

    # 3. Delete the product
    delete_response = api.delete_product(product_id)
    assert delete_response.status_code == 204

    # 4. Remove from cleanup list because already deleted
    cleanup.remove(product_id)

    # 5. Verify product no longer exists
    get_response = api.get_product(product_id)

    assert get_response.status_code == 404


@pytest.mark.regression
def test_every_listed_product_matches_schema(api):

    response = api.list_products()

    assert response.status_code == 200

    products = response.json()

    for product in products:
        assert_is_product(product)
