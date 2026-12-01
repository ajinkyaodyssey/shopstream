"""Auth tests for order-service.

Run (service must be running on port 8002):
    pytest tests/test_order_auth.py -v
"""
import base64
import json
import os
import time

import httpx
import jwt
import pytest

BASE_URL = os.getenv("ORDER_BASE_URL", "http://localhost:8002")
JWT_SECRET = os.getenv("JWT_SECRET", "dev-only-secret-change-me")


# ---------- helpers ---------- (COPY + READ)
@pytest.fixture
def client():
    # one HTTP client per test; base_url lets us write client.get("/me")
    with httpx.Client(base_url=BASE_URL, timeout=10) as c:
        yield c


def login(client, username, password):
    return client.post("/auth/login", json={"username": username, "password": password})


def token_for(client, username, password):
    resp = login(client, username, password)
    assert resp.status_code == 200, resp.text
    return resp.json()["access_token"]


def auth_header(token):
    return {"Authorization": f"Bearer {token}"}


def make_token(username="alice", role="customer", expires_in=600, secret=JWT_SECRET):
    """Build a token ourselves, so we can make BAD ones on purpose."""
    now = int(time.time())
    claims = {"sub": username, "role": role, "iat": now, "exp": now + expires_in}
    return jwt.encode(claims, secret, algorithm="HS256")


def tamper_role_to_admin(token):
    """Change the payload to role=admin but keep the OLD signature (an attack)."""
    header, payload, signature = token.split(".")
    padded = payload + "=" * (-len(payload) % 4)       # base64 needs padding back
    claims = json.loads(base64.urlsafe_b64decode(padded))
    claims["role"] = "admin"
    new_payload = (
        base64.urlsafe_b64encode(json.dumps(claims).encode()).rstrip(b"=").decode()
    )
    return f"{header}.{new_payload}.{signature}"


# ---------- tests ---------- (WRITE)
def test_login_success_returns_token(client):
    resp = login(client, "alice", "alice-pass")
    assert resp.status_code == 200
    body = resp.json()
    assert body["token_type"] == "bearer"
    assert body["access_token"].count(".") == 2     # header.payload.signature

def test_me_without_token_is_401(client):
    assert client.get("/me").status_code == 401

def test_customer_on_admin_endpoint_is_403(client):
    token = token_for(client, "alice", "alice-pass")
    resp = client.get("/admin/reports", headers=auth_header(token))
    assert resp.status_code == 403

def test_admin_can_access_admin_endpoint(client):
    token = token_for(client, "admin", "admin-pass")
    resp = client.get("/admin/reports", headers=auth_header(token))
    assert resp.status_code == 200

def test_wrong_password_returns_401(client):
    resp = login(client, "alice", "wrong-password")
    assert resp.status_code == 401

def test_garbage_token_gives_401(client):
    resp = client.get("/admin/reports", headers=auth_header("81358103857018357"))
    assert resp.status_code == 401

def test_expired_token_gives_401_and_the_detail_is_token_expired(client):
    resp = client.get("/me", headers=auth_header(make_token(expires_in=-10)))
    assert resp.status_code == 401
    assert resp.json()["detail"] == "Token expired"

def test_tampered_token_is_401(client):
    token = token_for(client, "alice", "alice-pass")
    tampered_token = tamper_role_to_admin(token)
    resp = client.get("/admin/reports", headers=auth_header(tampered_token))
    assert resp.status_code == 401

def test_wrong_secret_token_is_401(client):
    token = make_token(role="admin", secret="attacker-secret")
    resp = client.get("/admin/reports", headers=auth_header(token))
    assert resp.status_code == 401
