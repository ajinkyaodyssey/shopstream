"""The 'menu photo': what a product response must look like."""
from jsonschema import validate

PRODUCT_SCHEMA = {
    "type": "object",
    "required": ["id", "name", "price", "stock"],
    "properties": {
        "id": {"type": "integer"},
        "name": {"type": "string"},
        "price": {"type": "number"},
        "stock": {"type": "integer"},
    },
    "additionalProperties": False,
}


def assert_is_product(data):
    """Raises an error (so the test fails) if data does not match the schema."""
    validate(instance=data, schema=PRODUCT_SCHEMA)