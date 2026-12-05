## BUG-1: price below one cent is accepted and stored as 0.00
- Severity: High (free product possible)
- Steps: POST /products with {"name": "X", "price": 0.001, "stock": 1}
- Expected: 422 (minimum price is 0.01)
- Actual: 201, and GET shows price 0.00
- Cause: the validation allows any price above 0; the database stores 2 decimals
- Test: test_inventory_create.py::price-below-one-cent (xfail, strict)  ans

## BUG-2: price exceeding database column limit causes server error
- Severity: Medium (unhandled input causes a 500 error)
- Steps: POST /products with {"name": "X", "price": 100000000, "stock": 1}
- Expected: 422 (price must not exceed 99999999.99)
- Actual: 500 Internal Server Error
- Cause: The API does not validate the maximum price supported by the database DECIMAL column
- Test: test_inventory_create.py::price-over-column-limit (xfail, strict)

## BUG-3: stock exceeding integer limit causes server error
- Severity: Medium (unhandled input causes a 500 error)
- Steps: POST /products with {"name": "X", "price": 100, "stock": 2147483648}
- Expected: 422 (stock must not exceed 2147483647)
- Actual: 500 Internal Server Error
- Cause: The API does not validate the maximum value supported by the database integer column
- Test: test_inventory_create.py::stock-over-int-limit (xfail, strict)