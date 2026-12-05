# Test design: POST /orders (spec v1)       # COPY

Body: {"items": [{"product_id": 1, "quantity": 2}], "coupon": "SAVE10"}   (coupon is optional)

Rules
- R1 items: 1 to 10 lines
- R2 quantity per line: integer 1 to 10
- R3 product must exist, otherwise 404
- R4 stock must cover the quantity, otherwise 409
- R5 the same product_id twice in one order, otherwise 422
- R6 coupon optional. Valid: SAVE10 (10% off), WELCOME5 (5% off). Anything else: 422
- R7 success: 201, Location header, status CREATED, total = sum(price x quantity) after discount
- R8 no token or a bad token: 401

Order states: CREATED -> PAID -> SHIPPED -> DELIVERED, CREATED -> CANCELLED, PAID -> CANCELLED


## Equivalence partitions: quantity         # READ + EXPLAIN
| Partition | Example | Expected |
|---|---|---|
| below range | 0, -1 | 422 |
| valid 1 to 10 | 5 | 201 |
| above range | 11, 100 | 422 |
| not an integer | 2.5, "two", null | 422 |
| missing | (field absent) | 422 |

## Boundary values
| Field | Fence | Test values (below, on, above) | Expected |
|---|---|---|---|
| quantity | 1 | 0, 1, 2 | 422, 201, 201 |
| quantity | 10 | 9, 10, 11 | 201, 201, 422 |
| items count | 1 | 0, 1, 2 | 422, 201, 201 |
| items count | 10 | 9, 10, 11 | 201, 201, 422 |


## Decision table (valid token)         # READ + EXPLAIN
| # | Product exists | Stock enough | Coupon valid | Outcome |
|---|---|---|---|---|
| 1 | Y | Y | Y | 201 |
| 2 | Y | Y | N | 422 |
| 3 | Y | N | Y | 409 |
| 4 | Y | N | N | 422 (validation is checked first) |
| 5 | N | - | Y | 404 |
| 6 | N | - | N | 422 (validation is checked first) |
Rule chosen: validation (422), then existence (404), then stock (409).

## State transitions
| From | Event | To | Allowed? |
|---|---|---|---|
| CREATED | pay | PAID | yes |
| CREATED | cancel | CANCELLED | yes |
| PAID | ship | SHIPPED | yes |
| PAID | cancel | CANCELLED | yes |
| SHIPPED | deliver | DELIVERED | yes |
| SHIPPED | cancel | - | no (409) |
| DELIVERED | any | - | no (409) |
| CREATED | ship | - | no (409), cannot skip PAID |


## Scenarios                # WRITE
| ID | Technique | Input | Expected | Automate | Priority |
|---|---|---|---|---|---|
| TC-01 | Auth | no token | 401 | Y | P1 |
| TC-02 | Auth | customer token, valid body | 201 | Y | P1 |
| TC-05 | Body | empty body {} | 422 | Y | P1 |
| TC-10 | BVA items | 0 lines | 422 | Y | P1 |
| TC-11 | BVA items | 1 line | 201 | Y | P1 |
| TC-16 | BVA quantity | quantity 0 | 422 | Y | P1 |
| TC-17 | BVA quantity | quantity 1 | 201 | Y | P1 |
| TC-27 | Stock | stock exactly equals quantity | 201 | Y | P1 |
| TC-28 | Stock | stock one less than quantity | 409 | Y | P1 |
| TC-35 | State | PAID to SHIPPED | allowed | N | P2 |
