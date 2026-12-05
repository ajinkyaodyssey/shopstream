"""The 'ingredients': builds test data so tests never hard-code it."""
from faker import Faker

fake = Faker()


def make_product(name=None, price=None, stock=None):
    """Return a valid product body. Pass a value to override that field."""
    if name is None:
        # a random word plus a number, so two products never share a name
        name = fake.word() + "-" + str(fake.random_int(1000, 9999))
    if price is None:
        price = fake.random_int(100, 5000)
    if stock is None:
        stock = fake.random_int(0, 500)
    return {"name": name, "price": price, "stock": stock}
