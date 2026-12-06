-- ORDERS database: owned by the order-service only.

CREATE TABLE orders (
    id SERIAL PRIMARY KEY,                       -- PK: unique, never empty, identifies the row
    customer_username TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'CREATED'
        CHECK (status IN ('CREATED', 'PAID', 'SHIPPED', 'DELIVERED', 'CANCELLED')),
    total NUMERIC(10, 2) NOT NULL CHECK (total >= 0),   -- NUMERIC for money, never FLOAT
    created_at TIMESTAMP NOT NULL DEFAULT NOW()
);

CREATE TABLE order_items (
    id SERIAL PRIMARY KEY,
    order_id INTEGER NOT NULL REFERENCES orders (id) ON DELETE CASCADE,  -- FK to orders
    product_id INTEGER NOT NULL,                 -- lives in the inventory DB, so no FK possible
    quantity INTEGER NOT NULL CHECK (quantity BETWEEN 1 AND 10),
    unit_price NUMERIC(10, 2) NOT NULL CHECK (unit_price > 0),  -- price at the time of order
    UNIQUE (order_id, product_id)                -- same product only once per order
);

CREATE TABLE payments (
    id SERIAL PRIMARY KEY,
    order_id INTEGER NOT NULL REFERENCES orders (id),   -- no CASCADE: money records must not vanish
    amount NUMERIC(10, 2) NOT NULL CHECK (amount > 0),
    status TEXT NOT NULL CHECK (status IN ('PENDING', 'SUCCESS', 'FAILED')),
    created_at TIMESTAMP NOT NULL DEFAULT NOW()
);