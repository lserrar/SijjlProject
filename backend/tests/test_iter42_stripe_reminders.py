# Iteration 42: unit tests for Stripe invoice failed/upcoming email dedupe (notifications mocked to count calls)
import asyncio
import os
import sys
import uuid
from datetime import datetime, timezone, timedelta

import pytest
from motor.motor_asyncio import AsyncIOMotorClient

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from utils import stripe_subscriptions as ss  # noqa: E402


def run(coro):
    return asyncio.get_event_loop().run_until_complete(coro) if False else asyncio.run(coro)


async def _setup(interval):
    client = AsyncIOMotorClient(os.environ.get('MONGO_URL', 'mongodb://localhost:27017'))
    db = client[os.environ.get('DB_NAME', 'test_database')]
    sub_id = f"sub_TEST_{uuid.uuid4().hex[:8]}"
    await db.subscriptions.insert_one({'stripe_subscription_id': sub_id, 'user_id': 'TEST_none', 'interval': interval})
    return client, db, sub_id


def _patch(monkeypatch):
    calls = {'failed': 0, 'renew': 0}

    async def f(db, sub):
        calls['failed'] += 1

    async def r(db, sub, at, amount):
        calls['renew'] += 1
    monkeypatch.setattr(ss.notifications, 'send_payment_failed', f)
    monkeypatch.setattr(ss.notifications, 'send_renewal_reminder', r)
    return calls


def _inv(sub_id, inv_id, ts):
    return {'id': inv_id, 'subscription': sub_id, 'next_payment_attempt': ts, 'amount_due': 9900,
            'parent': {'subscription_details': {'subscription': sub_id}}}


def test_invoice_failed_dedupe(monkeypatch):
    calls = _patch(monkeypatch)

    async def go():
        client, db, sub_id = await _setup('month')
        try:
            await ss._on_invoice_failed(db, _inv(sub_id, 'in_1', None))
            await ss._on_invoice_failed(db, _inv(sub_id, 'in_1', None))
            await ss._on_invoice_failed(db, _inv(sub_id, 'in_2', None))
            doc = await db.subscriptions.find_one({'stripe_subscription_id': sub_id})
            assert doc['last_payment_failed_invoice_id'] == 'in_2'
        finally:
            await db.subscriptions.delete_one({'stripe_subscription_id': sub_id})
            client.close()
    asyncio.run(go())
    assert calls['failed'] == 2


def test_upcoming_yearly_once_per_date(monkeypatch):
    calls = _patch(monkeypatch)
    ts = int((datetime.now(timezone.utc) + timedelta(days=7)).timestamp())
    ts2 = int((datetime.now(timezone.utc) + timedelta(days=372)).timestamp())

    async def go():
        client, db, sub_id = await _setup('year')
        try:
            await ss._on_invoice_upcoming(db, _inv(sub_id, 'in_u', ts))
            await ss._on_invoice_upcoming(db, _inv(sub_id, 'in_u', ts))
            doc = await db.subscriptions.find_one({'stripe_subscription_id': sub_id})
            assert doc['renewal_reminder_sent_for'] == datetime.fromtimestamp(ts, tz=timezone.utc).date().isoformat()
            await ss._on_invoice_upcoming(db, _inv(sub_id, 'in_u2', ts2))
        finally:
            await db.subscriptions.delete_one({'stripe_subscription_id': sub_id})
            client.close()
    asyncio.run(go())
    assert calls['renew'] == 2


def test_upcoming_monthly_no_reminder(monkeypatch):
    calls = _patch(monkeypatch)
    ts = int((datetime.now(timezone.utc) + timedelta(days=7)).timestamp())

    async def go():
        client, db, sub_id = await _setup('month')
        try:
            await ss._on_invoice_upcoming(db, _inv(sub_id, 'in_m', ts))
            doc = await db.subscriptions.find_one({'stripe_subscription_id': sub_id})
            assert doc.get('next_invoice_attempt') is not None
        finally:
            await db.subscriptions.delete_one({'stripe_subscription_id': sub_id})
            client.close()
    asyncio.run(go())
    assert calls['renew'] == 0
