# Tests for "Mon compte" account area: profile update, change password, portal, delete account, SEO/robots
import os
import uuid
from datetime import datetime, timezone, timedelta

import pytest
import requests
from pymongo import MongoClient
from dotenv import load_dotenv

load_dotenv('/app/backend/.env')
load_dotenv('/app/frontend/.env')
BASE_URL = os.environ.get('EXPO_PUBLIC_BACKEND_URL').rstrip('/')
SITE = 'http://localhost:8001/api/site'
mdb = MongoClient(os.environ['MONGO_URL'])[os.environ['DB_NAME']]

CREATED = []


def _register(name='TEST_Account User', password='Password123!', ref=None):
    email = f"test_acc_{uuid.uuid4().hex[:8]}@example.com"
    body = {'email': email, 'password': password, 'name': name}
    if ref:
        body['referral_code'] = ref
    r = requests.post(f"{BASE_URL}/api/auth/register", json=body)
    assert r.status_code == 200, r.text
    d = r.json()
    CREATED.append(d['user']['user_id'])
    return email, password, d['token'], d['user']


def _h(t):
    return {'Authorization': f'Bearer {t}'}


@pytest.fixture(scope='module', autouse=True)
def cleanup():
    yield
    for uid in CREATED:
        mdb.users.delete_one({'user_id': uid})
        mdb.subscriptions.delete_many({'user_id': uid, 'stripe_subscription_id': 'sub_fake'})
        mdb.referrals.delete_many({'$or': [{'referee_id': uid}, {'referrer_id': uid}]})
        mdb.notification_preferences.delete_many({'user_id': uid})


# Profile update
class TestProfile:
    def test_401_without_token(self):
        r = requests.put(f"{BASE_URL}/api/user/profile", json={'first_name': 'x'})
        assert r.status_code == 401

    def test_update_names(self):
        email, pw, tok, _ = _register()
        r = requests.put(f"{BASE_URL}/api/user/profile", headers=_h(tok), json={'first_name': ' TEST_Fatima ', 'last_name': 'Zahra'})
        assert r.status_code == 200, r.text
        d = r.json()
        assert d['first_name'] == 'TEST_Fatima' and d['last_name'] == 'Zahra' and d['name'] == 'TEST_Fatima Zahra'
        assert 'password_hash' not in d and '_id' not in d
        me = requests.get(f"{BASE_URL}/api/auth/me", headers=_h(tok)).json()
        assert me['name'] == 'TEST_Fatima Zahra'

    def test_empty_first_name(self):
        _, _, tok, _ = _register()
        r = requests.put(f"{BASE_URL}/api/user/profile", headers=_h(tok), json={'first_name': '   '})
        assert r.status_code == 400

    def test_email_change_password_rules(self):
        email, pw, tok, _ = _register()
        new = f"TEST_New_{uuid.uuid4().hex[:6]}@Example.com"
        r = requests.put(f"{BASE_URL}/api/user/profile", headers=_h(tok), json={'first_name': 'A', 'email': new})
        assert r.status_code == 400 and r.json()['detail'] == 'Mot de passe actuel incorrect'
        r = requests.put(f"{BASE_URL}/api/user/profile", headers=_h(tok), json={'first_name': 'A', 'email': new, 'current_password': 'bad'})
        assert r.status_code == 400 and r.json()['detail'] == 'Mot de passe actuel incorrect'
        r = requests.put(f"{BASE_URL}/api/user/profile", headers=_h(tok), json={'first_name': 'A', 'email': new, 'current_password': pw})
        assert r.status_code == 200, r.text
        assert r.json()['email'] == new.lower()
        assert 'password_hash' not in r.json()
        # login with new email
        lr = requests.post(f"{BASE_URL}/api/auth/login", json={'email': new.lower(), 'password': pw})
        assert lr.status_code == 200

    def test_duplicate_email(self):
        e1, _, _, _ = _register()
        _, pw2, tok2, _ = _register()
        r = requests.put(f"{BASE_URL}/api/user/profile", headers=_h(tok2), json={'first_name': 'A', 'email': e1, 'current_password': pw2})
        assert r.status_code == 400 and 'déjà' in r.json()['detail']


# Change password
class TestChangePassword:
    def test_change_password_flow(self):
        email, pw, tok, _ = _register()
        r = requests.post(f"{BASE_URL}/api/auth/change-password", headers=_h(tok), json={'current_password': 'wrong', 'new_password': 'NewPass123!'})
        assert r.status_code == 400
        r = requests.post(f"{BASE_URL}/api/auth/change-password", headers=_h(tok), json={'current_password': pw, 'new_password': 'short'})
        assert r.status_code == 400
        r = requests.post(f"{BASE_URL}/api/auth/change-password", headers=_h(tok), json={'current_password': pw, 'new_password': 'NewPass123!'})
        assert r.status_code == 200
        assert requests.post(f"{BASE_URL}/api/auth/login", json={'email': email, 'password': 'NewPass123!'}).status_code == 200
        assert requests.post(f"{BASE_URL}/api/auth/login", json={'email': email, 'password': pw}).status_code in (400, 401)

    def test_change_password_401(self):
        r = requests.post(f"{BASE_URL}/api/auth/change-password", json={'current_password': 'a', 'new_password': 'bbbbbbbbb'})
        assert r.status_code == 401


# Stripe portal
class TestPortal:
    def test_portal_401(self):
        assert requests.post(f"{BASE_URL}/api/subscription/portal", json={'return_url': 'https://x.com'}).status_code == 401

    def test_portal_no_customer(self):
        _, _, tok, _ = _register()
        r = requests.post(f"{BASE_URL}/api/subscription/portal", headers=_h(tok), json={'return_url': 'https://x.com'})
        assert r.status_code == 404 and r.json()['detail'] == 'Aucune facture pour le moment'

    def test_portal_missing_return_url(self):
        _, _, tok, user = _register()
        mdb.users.update_one({'user_id': user['user_id']}, {'$set': {'stripe_customer_id': 'cus_fake_test'}})
        r = requests.post(f"{BASE_URL}/api/subscription/portal", headers=_h(tok), json={})
        assert r.status_code == 400


# Delete account
class TestDeleteAccount:
    def test_blocked_with_active_sub_then_allowed(self):
        _, _, tok, user = _register()
        uid = user['user_id']
        mdb.subscriptions.insert_one({'user_id': uid, 'status': 'active', 'plan_id': 'founder_monthly', 'stripe_subscription_id': 'sub_fake', 'created_at': datetime.now(timezone.utc)})
        r = requests.delete(f"{BASE_URL}/api/user/delete-account", headers=_h(tok))
        assert r.status_code == 400
        mdb.subscriptions.update_one({'user_id': uid}, {'$set': {'cancel_at_period_end': True}})
        r = requests.delete(f"{BASE_URL}/api/user/delete-account", headers=_h(tok))
        assert r.status_code == 200
        assert mdb.users.find_one({'user_id': uid}) is None

    def test_delete_no_sub(self):
        _, _, tok, user = _register()
        r = requests.delete(f"{BASE_URL}/api/user/delete-account", headers=_h(tok))
        assert r.status_code == 200
        assert requests.get(f"{BASE_URL}/api/auth/me", headers=_h(tok)).status_code == 401


# Referral at register
class TestReferral:
    def test_referred_by_set(self):
        _, _, tok, user = _register()
        code = requests.get(f"{BASE_URL}/api/user/referral", headers=_h(tok)).json()['referral_code']
        _, _, _, u2 = _register(ref=code)
        assert mdb.users.find_one({'user_id': u2['user_id']})['referred_by'] == user['user_id']


# SEO
class TestSeo:
    def test_mon_compte_spa(self):
        r = requests.get(f"{SITE}/mon-compte")
        assert r.status_code == 200 and 'sijill-seo' not in r.text

    def test_robots(self):
        assert 'Disallow: /mon-compte' in requests.get(f"{SITE}/robots.txt").text
