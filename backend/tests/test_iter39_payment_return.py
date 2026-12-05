# Iter39: Stripe subscription return pages + /api/subscription/confirm
import os
import uuid
import pytest
import requests
from urllib.parse import urlparse, parse_qs

LOCAL = "http://localhost:8001"  # website SPA only served via backend in preview
BASE_URL = os.environ.get("REACT_APP_BACKEND_URL", os.environ.get("EXPO_PUBLIC_BACKEND_URL", LOCAL)).rstrip("/")


def _register():
    email = f"TEST_pay_{uuid.uuid4().hex[:8]}@example.com"
    r = requests.post(f"{LOCAL}/api/auth/register", json={"email": email, "password": "Test1234!", "name": "TEST_Pay"})
    assert r.status_code in (200, 201), r.text
    tok = r.json().get("token") or r.json().get("session_token") or r.json().get("access_token")
    assert tok, r.json()
    CREATED_USER_IDS.append(r.json()["user"]["user_id"])
    return email, tok


CREATED_USER_IDS = []


@pytest.fixture(scope="module", autouse=True)
def cleanup_created_users():
    """Delete only the users (and their checkout rows) this module created, by id."""
    yield
    if not CREATED_USER_IDS:
        return
    import asyncio
    from dotenv import dotenv_values
    from motor.motor_asyncio import AsyncIOMotorClient
    cfg = dotenv_values("/app/backend/.env")
    db = AsyncIOMotorClient(cfg["MONGO_URL"])[cfg["DB_NAME"]]

    async def _rm():
        await db.payment_transactions.delete_many({"user_id": {"$in": CREATED_USER_IDS}})
        await db.users.delete_many({"user_id": {"$in": CREATED_USER_IDS}})
    asyncio.run(_rm())


@pytest.fixture(scope="module")
def user_a():
    return _register()


@pytest.fixture(scope="module")
def user_b():
    return _register()


@pytest.fixture(scope="module")
def sessions(user_a):
    out = {}
    origin = f"{LOCAL}/api/site"
    for plan in ("founder_monthly", "founder_yearly"):
        r = requests.post(f"{LOCAL}/api/subscription/checkout",
                          json={"plan_id": plan, "origin_url": origin},
                          headers={"Authorization": f"Bearer {user_a[1]}"})
        assert r.status_code == 200, r.text
        out[plan] = r.json()
    return out


# Checkout creation (monthly + yearly)
@pytest.mark.parametrize("plan", ["founder_monthly", "founder_yearly"])
def test_checkout_returns_url_and_session(sessions, plan):
    d = sessions[plan]
    assert d.get("url", "").startswith("https://checkout.stripe.com"), d
    assert isinstance(d.get("session_id"), str) and d["session_id"].startswith("cs_")


def test_checkout_unauth():
    r = requests.post(f"{LOCAL}/api/subscription/checkout", json={"plan_id": "founder_monthly", "origin_url": "x"})
    assert r.status_code == 401


# Confirm endpoint
def test_confirm_requires_auth():
    r = requests.get(f"{LOCAL}/api/subscription/confirm", params={"session_id": "cs_test_x"})
    assert r.status_code == 401


def test_confirm_unknown_session(user_a):
    r = requests.get(f"{LOCAL}/api/subscription/confirm", params={"session_id": "cs_test_doesnotexist123"},
                     headers={"Authorization": f"Bearer {user_a[1]}"})
    assert r.status_code == 404, r.text


def test_confirm_missing_param(user_a):
    r = requests.get(f"{LOCAL}/api/subscription/confirm", headers={"Authorization": f"Bearer {user_a[1]}"})
    assert r.status_code == 422


@pytest.mark.parametrize("plan", ["founder_monthly", "founder_yearly"])
def test_confirm_open_session(sessions, user_a, plan):
    r = requests.get(f"{LOCAL}/api/subscription/confirm", params={"session_id": sessions[plan]["session_id"]},
                     headers={"Authorization": f"Bearer {user_a[1]}"})
    assert r.status_code == 200, r.text
    d = r.json()
    assert d["session_status"] == "open"
    assert d["active"] is False
    assert d["plan_id"] == plan


def test_confirm_other_user_forbidden(sessions, user_b):
    r = requests.get(f"{LOCAL}/api/subscription/confirm", params={"session_id": sessions["founder_monthly"]["session_id"]},
                     headers={"Authorization": f"Bearer {user_b[1]}"})
    assert r.status_code == 403, r.text


# Success URL on the Stripe session must point to /api/site/payment/success
def test_session_success_url(sessions):
    import stripe
    from dotenv import dotenv_values
    # backend process uses the key from backend/.env (read-only retrieve)
    stripe.api_key = dotenv_values("/app/backend/.env").get("STRIPE_API_KEY")
    sess = stripe.checkout.Session.retrieve(sessions["founder_yearly"]["session_id"])
    assert sess.get("success_url") == f"{LOCAL}/api/site/payment/success?session_id={{CHECKOUT_SESSION_ID}}", sess.get("success_url")
    assert sess.get("cancel_url") == f"{LOCAL}/api/site/payment/cancel", sess.get("cancel_url")


# SPA private routes
@pytest.mark.parametrize("path", ["/api/site/payment/success?session_id=x", "/api/site/payment/cancel"])
def test_payment_spa_routes(path):
    r = requests.get(f"{LOCAL}{path}")
    assert r.status_code == 200
    assert '<div id="root"' in r.text
    assert "sijill-seo" not in r.text


def test_robots_disallow_payment():
    r = requests.get(f"{LOCAL}/api/site/robots.txt")
    assert "Disallow: /payment/" in r.text
