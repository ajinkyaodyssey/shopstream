"""The 'waiter': the only place that knows HOW to talk to the inventory service."""
import httpx


class ApiClient:
    def __init__(self, base_url):
        # One httpx.Client keeps the connection open, so calls are faster.
        self.http = httpx.Client(base_url=base_url, timeout=10)

    def health(self):
        return self.http.get("/health")

    def list_products(self, params=None):
        return self.http.get("/products", params=params)

    def get_product(self, product_id):
        return self.http.get(f"/products/{product_id}")

    def create_product(self, payload):
        return self.http.post("/products", json=payload)

    def replace_product(self, product_id, payload):
        return self.http.put(f"/products/{product_id}", json=payload)

    def update_product(self, product_id, payload):
        return self.http.patch(f"/products/{product_id}", json=payload)

    def delete_product(self, product_id):
        return self.http.delete(f"/products/{product_id}")

    def close(self):
        self.http.close()
